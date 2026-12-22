import hashlib
import re
import secrets
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    delete,
    func,
    insert,
    select,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.schema import CreateSchema, DropSchema
from sqlalchemy.orm import Session

from .config import ROOT
from .db import SCHEMA_VERSION, advisory_lock, ensure_settings
from .errors import Problem
from .models import Base, Note, Project, Settings, Task

COOKIE = "__Host-clarity"
SESSION_TTL = timedelta(hours=24)
MAX_WORKSPACES = 48
SESSION_REQUESTS = 8
DAILY_REQUESTS = 20
DAILY_INPUT = 75_000
DAILY_OUTPUT = 24_000
CONCURRENCY = 2
MAX_NOTES = 32
MAX_PROJECTS = 16
MAX_TASKS = 160
CONTROL = "clarity_control"
DEMO_LOCK = "clarity:demo:control"

metadata = MetaData(schema=CONTROL)
schema_version = Table(
    "schema_version",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("version", Integer, nullable=False),
)
reviewers = Table(
    "reviewers",
    metadata,
    Column("schema", String(35), primary_key=True),
    Column("token_hash", String(64), unique=True, nullable=False),
    Column("expires", DateTime(timezone=True), nullable=False),
)
usage = Table(
    "usage",
    metadata,
    Column("day", Date, primary_key=True),
    Column("workspace", String(40), primary_key=True),
    Column("requests", Integer, nullable=False),
    Column("input_tokens", Integer, nullable=False),
    Column("output_tokens", Integer, nullable=False),
)
leases = Table(
    "leases",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("workspace", String(35), nullable=False),
    Column("note_id", String(36), nullable=False),
    Column("expires", DateTime(timezone=True), nullable=False),
)


def clock():
    return datetime.now(timezone.utc)


def digest(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def validated_schema(name):
    if not re.fullmatch(r"cw_[0-9a-f]{32}", name):
        raise RuntimeError("Invalid demo schema in session registry.")
    return name


class DemoSessions:
    def __init__(self, database):
        self.database = database
        self.engine = database.engine

    def migrate(self):
        with self.engine.begin() as connection:
            advisory_lock(connection, DEMO_LOCK)
            connection.execute(CreateSchema(CONTROL, if_not_exists=True))
            metadata.create_all(connection)
            version = connection.scalar(
                select(schema_version.c.version).where(schema_version.c.id == 1)
            )
            if version is None:
                connection.execute(insert(schema_version).values(id=1, version=SCHEMA_VERSION))
            elif version != SCHEMA_VERSION:
                raise RuntimeError("Unsupported hosted workspace schema version.")

    def lookup(self, token):
        if not token or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            return None
        with self.engine.connect() as connection:
            name = connection.scalar(
                select(reviewers.c.schema).where(
                    reviewers.c.token_hash == digest(token),
                    reviewers.c.expires > clock(),
                )
            )
        return validated_schema(name) if name else None

    def create(self):
        name = f"cw_{secrets.token_hex(16)}"
        token = secrets.token_urlsafe(32)
        now = clock()
        with self.engine.begin() as connection:
            advisory_lock(connection, DEMO_LOCK)
            self.prune(connection, now)
            if connection.scalar(select(func.count()).select_from(reviewers)) >= MAX_WORKSPACES:
                raise Problem(
                    503,
                    "DEMO_CAPACITY",
                    "All reviewer workspaces are in use. Try again later.",
                    True,
                )
            connection.execute(CreateSchema(name))
            scoped = connection.execution_options(schema_translate_map={None: name})
            Base.metadata.create_all(scoped, checkfirst=False)
            self.seed(scoped)
            connection.execute(
                insert(reviewers).values(
                    schema=name, token_hash=digest(token), expires=now + SESSION_TTL
                )
            )
        return token

    def prune(self, connection, now):
        for name in connection.scalars(
            select(reviewers.c.schema).where(reviewers.c.expires <= now)
        ):
            name = validated_schema(name)
            advisory_lock(connection, f"clarity:workspace:{name}")
            connection.execute(DropSchema(name, cascade=True))
            connection.execute(delete(reviewers).where(reviewers.c.schema == name))
        connection.execute(delete(leases).where(leases.c.expires <= now))
        connection.execute(delete(usage).where(usage.c.day < now.date() - timedelta(days=1)))

    def seed(self, connection):
        ensure_settings(
            connection, Settings(id="workspace", displayName="You", timezone=self.database.timezone)
        )
        with Session(connection) as session:
            for filename, title, author in (
                ("01-product-meeting.txt", "Product sync — 22 Dec", None),
                ("02-voice-transcript.txt", "Course outline voice note", "Frank"),
                ("03-personal-brain-dump.txt", "Personal brain dump", None),
            ):
                session.add(
                    Note(
                        title=title,
                        author=author,
                        body=(ROOT / "samples" / filename).read_text(encoding="utf-8"),
                        referenceDate=date(2026, 12, 22),
                        timezone=self.database.timezone,
                    )
                )
            session.flush()

    def reset(self, name):
        with self.database.workspace(name).write() as session:
            for model in (Task, Note, Project, Settings):
                session.execute(delete(model))
            self.seed(session.connection())
            session.commit()

    def reserve(self, workspace, note_id, input_tokens, output_tokens, timeout):
        now = clock()
        reservation = secrets.token_hex(16)
        with self.engine.begin() as connection:
            advisory_lock(connection, DEMO_LOCK)
            if not connection.scalar(
                select(reviewers.c.schema).where(
                    reviewers.c.schema == workspace, reviewers.c.expires > now
                )
            ):
                raise Problem(
                    401,
                    "DEMO_EXPIRED",
                    "This reviewer session expired. Reload to start a fresh one.",
                )
            connection.execute(delete(leases).where(leases.c.expires <= now))
            active = connection.execute(select(leases.c.workspace, leases.c.note_id)).all()
            if (workspace, note_id) in active:
                raise Problem(409, "AI_IN_PROGRESS", "This note is already being processed.", True)
            if len(active) >= CONCURRENCY:
                raise Problem(
                    429, "AI_BUSY", "The demo is processing other notes. Try again shortly.", True
                )
            current = {
                row.workspace: row
                for row in connection.execute(
                    select(usage).where(
                        usage.c.day == now.date(), usage.c.workspace.in_([workspace, "global"])
                    )
                )
            }
            reviewer = current.get(workspace)
            total = current.get("global")
            if reviewer and reviewer.requests >= SESSION_REQUESTS:
                raise Problem(
                    429,
                    "DEMO_SESSION_QUOTA",
                    "You have reached this workspace’s daily AI limit. Try again after midnight UTC.",
                )
            if (
                (total.requests if total else 0) >= DAILY_REQUESTS
                or (total.input_tokens if total else 0) + input_tokens > DAILY_INPUT
                or (total.output_tokens if total else 0) + output_tokens > DAILY_OUTPUT
            ):
                raise Problem(
                    429,
                    "DEMO_GLOBAL_QUOTA",
                    "The demo’s shared AI budget has been used. Try again after midnight UTC.",
                )
            for scope in (workspace, "global"):
                connection.execute(
                    pg_insert(usage)
                    .values(
                        day=now.date(),
                        workspace=scope,
                        requests=1,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                    )
                    .on_conflict_do_update(
                        index_elements=[usage.c.day, usage.c.workspace],
                        set_={
                            "requests": usage.c.requests + 1,
                            "input_tokens": usage.c.input_tokens + input_tokens,
                            "output_tokens": usage.c.output_tokens + output_tokens,
                        },
                    )
                )
            connection.execute(
                insert(leases).values(
                    id=reservation,
                    workspace=workspace,
                    note_id=note_id,
                    expires=now + timedelta(seconds=timeout + 30),
                )
            )
        return reservation

    def release(self, reservation):
        with self.engine.begin() as connection:
            connection.execute(delete(leases).where(leases.c.id == reservation))
