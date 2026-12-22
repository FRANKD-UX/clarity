from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def uid():
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[str] = mapped_column(primary_key=True, default=uid)
    createdAt: Mapped[str] = mapped_column(default=now)
    updatedAt: Mapped[str] = mapped_column(default=now, onupdate=now)


class Settings(Base, Record):
    __tablename__ = "settings"
    __table_args__ = (CheckConstraint("id = 'workspace' AND theme IN ('system','dark','light')"),)
    displayName: Mapped[str] = mapped_column(default="Frank")
    theme: Mapped[str] = mapped_column(default="system")
    timezone: Mapped[str]


class Project(Base, Record):
    __tablename__ = "projects"
    name: Mapped[str]
    nameKey: Mapped[str] = mapped_column(unique=True)
    colour: Mapped[str]
    archived: Mapped[bool] = mapped_column(default=False)


class Note(Base, Record):
    __tablename__ = "notes"
    __table_args__ = (
        Index("notes_state_updated", "state", "updatedAt"),
        CheckConstraint("revision >= 1 AND state IN ('draft','review','processed','archived')"),
    )
    projectId: Mapped[str | None] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str]
    body: Mapped[str]
    author: Mapped[str | None]
    referenceDate: Mapped[date]
    timezone: Mapped[str]
    state: Mapped[str] = mapped_column(default="draft")
    revision: Mapped[int] = mapped_column(default=1)
    analysis: Mapped[dict | None] = mapped_column(JSON)
    summary: Mapped[str | None]
    keyPoints: Mapped[list | None] = mapped_column(JSON)
    processedAt: Mapped[str | None]
    archivedAt: Mapped[str | None]


class Task(Base, Record):
    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint("noteId", "candidateId"),
        Index("tasks_status_due", "status", "dueDate"),
        CheckConstraint("priority IN ('high','medium','low')"),
        CheckConstraint(
            "(status = 'open' AND \"completedAt\" IS NULL) OR (status = 'completed' AND \"completedAt\" IS NOT NULL)"
        ),
    )
    noteId: Mapped[str] = mapped_column(ForeignKey("notes.id"), index=True)
    candidateId: Mapped[str]
    projectId: Mapped[str | None] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    owner: Mapped[str | None]
    dueDate: Mapped[date | None]
    priority: Mapped[str]
    status: Mapped[str] = mapped_column(default="open")
    sourceQuote: Mapped[str]
    original: Mapped[dict] = mapped_column(JSON)
    editedFields: Mapped[list] = mapped_column(JSON)
    completedAt: Mapped[str | None]
