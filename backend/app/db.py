from pathlib import Path

from certifi import where as ca_bundle
from sqlalchemy import create_engine, event, make_url, text
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import Session

from .models import Base, Settings

SCHEMA_VERSION = 1


def advisory_lock(connection, key):
    connection.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": key}
    )


def ensure_settings(connection, settings):
    with Session(connection) as session:
        if session.get(Settings, "workspace") is None:
            session.add(settings)
            session.flush()


class WorkspaceDatabase:
    def __init__(self, engine, schema=None):
        self.schema = schema
        self.engine = (
            engine.execution_options(schema_translate_map={None: schema}) if schema else engine
        )

    def read(self):
        return Session(self.engine)

    def write(self):
        session = Session(self.engine, expire_on_commit=False)
        try:
            connection = session.connection()
            if self.schema:
                advisory_lock(connection, f"clarity:workspace:{self.schema}")
            else:
                connection.exec_driver_sql("BEGIN IMMEDIATE")
        except Exception:
            session.close()
            raise
        return session


class Database:
    def __init__(self, config):
        try:
            location = make_url(config.database)
        except (ArgumentError, ValueError):
            raise ValueError("Invalid DATABASE_URL.") from None
        self.demo = config.demo
        self.timezone = config.timezone
        if location.get_backend_name() in {"postgresql", "postgres"}:
            if set(location.query) - {"sslmode", "channel_binding"}:
                raise ValueError("DATABASE_URL includes unsupported PostgreSQL connection options.")
            options = {"connect_timeout": 12, "prepare_threshold": None}
            if config.demo:
                location = location.update_query_dict({"sslmode": "verify-full"})
                options["sslrootcert"] = ca_bundle()
            self.engine = create_engine(
                location.set(drivername="postgresql+psycopg"),
                connect_args=options,
                pool_size=4,
                max_overflow=0,
                pool_timeout=10,
                pool_pre_ping=True,
                pool_recycle=240,
                hide_parameters=True,
            )
            self.default = self.workspace("public")
            return
        if self.demo:
            raise ValueError("Hosted demo requires PostgreSQL. SQLite fallback is disabled.")
        if (
            location.drivername != "sqlite"
            or not location.database
            or location.database == ":memory:"
        ):
            raise ValueError("DATABASE_URL must select PostgreSQL or a SQLite file.")
        Path(location.database).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(location, connect_args={"timeout": 5}, hide_parameters=True)
        self.default = WorkspaceDatabase(self.engine)

        @event.listens_for(self.engine, "connect")
        def configure(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.create_function(
                "casefold",
                1,
                lambda value: value.casefold() if value is not None else None,
                deterministic=True,
            )
            connection.create_function(
                "strpos",
                2,
                lambda value, needle: value.find(needle) + 1 if value is not None else None,
                deterministic=True,
            )

    def workspace(self, schema):
        return WorkspaceDatabase(self.engine, schema)

    def migrate(self):
        if self.demo:
            return  # hosted control schema is migrated by DemoSessions
        with self.default.engine.begin() as connection:
            if self.engine.dialect.name == "sqlite":
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
                if version == 0:
                    Base.metadata.create_all(connection)
                    connection.exec_driver_sql(f"PRAGMA user_version={SCHEMA_VERSION}")
                elif version != SCHEMA_VERSION:
                    raise RuntimeError("Unsupported SQLite workspace version.")
            else:
                advisory_lock(connection, "clarity:workspace:public")
                connection.exec_driver_sql(
                    "CREATE TABLE IF NOT EXISTS public.clarity_workspace_version (id int PRIMARY KEY CHECK (id = 1), version int NOT NULL)"
                )
                version = connection.exec_driver_sql(
                    "SELECT version FROM public.clarity_workspace_version WHERE id=1"
                ).scalar_one_or_none()
                if version is None:
                    Base.metadata.create_all(connection)
                    connection.execute(
                        text("INSERT INTO public.clarity_workspace_version VALUES (1, :version)"),
                        {"version": SCHEMA_VERSION},
                    )
                elif version != SCHEMA_VERSION:
                    raise RuntimeError("Unsupported PostgreSQL workspace version.")
            ensure_settings(connection, Settings(id="workspace", timezone=self.timezone))
