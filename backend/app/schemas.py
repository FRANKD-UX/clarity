from datetime import date
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
)


def zone(value: str):
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("Use a valid IANA timezone, such as Africa/Johannesburg.") from exc
    return value


def blank_to_none(value: str | None):
    return value or None


def calendar_date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Use a calendar date in YYYY-MM-DD format.")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Use a calendar date in YYYY-MM-DD format.")
    return parsed


Date = Annotated[date, BeforeValidator(calendar_date)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Person = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None,
    AfterValidator(blank_to_none),
]
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=36)]
Priority = Literal["high", "medium", "low"]
State = Literal["draft", "review", "processed", "archived"]
Status = Literal["open", "completed"]
Theme = Literal["system", "light", "dark"]
Colour = Literal["sage", "ochre", "clay", "lilac", "slate", "rose"]
Summary = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]
Point = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
Points = Annotated[list[Point], Field(max_length=6)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyInput(Input):
    pass


class SettingsInput(Input):
    displayName: Name
    theme: Theme
    timezone: Annotated[str, StringConstraints(max_length=80), AfterValidator(zone)]


class ProjectInput(Input):
    name: Name
    colour: Colour


class NoteInput(Input):
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)] = ""
    body: Annotated[str, StringConstraints(max_length=20000)] = ""
    author: Person = None
    referenceDate: Date | None = None
    projectId: Identifier | None = None


class Revision(Input):
    revision: Annotated[int, Field(strict=True, ge=1)]


class NoteEdit(NoteInput, Revision):
    pass


class TaskFields(Input):
    title: Title
    owner: Person
    dueDate: Date | None
    priority: Priority
    projectId: Identifier | None


class Selection(TaskFields):
    candidateId: Identifier


class Confirmation(Revision):
    summary: Summary
    keyPoints: Points
    selectedActions: Annotated[list[Selection], Field(max_length=30)]


class TaskUpdate(Input):
    title: Title = ""
    owner: Person = None
    dueDate: Date | None = None
    priority: Priority = "medium"
    projectId: Identifier | None = None
    status: Status = "open"


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RecordOutput(Output):
    id: str
    createdAt: str
    updatedAt: str


class SettingsOutput(RecordOutput):
    displayName: str
    theme: Theme
    timezone: str


class ProjectOutput(RecordOutput):
    name: str
    colour: Colour
    archived: bool
    taskCount: int
    noteCount: int


class NoteOutput(RecordOutput):
    projectId: str | None
    title: str
    author: str | None
    referenceDate: date
    state: State
    revision: int
    taskCount: int


class TaskOutput(RecordOutput):
    noteId: str
    candidateId: str
    projectId: str | None
    title: str
    owner: str | None
    dueDate: date | None
    priority: Priority
    status: Status
    sourceQuote: str
    original: dict
    editedFields: list[str]
    completedAt: str | None
    noteTitle: str


class Candidate(Output):
    id: str
    title: str
    kind: Literal["explicit", "suggested"]
    sourceQuote: str
    owner: str | None
    dueDate: date | None
    dueText: str | None
    priority: Priority
    flags: list[str]
    selected: bool
    projectId: str | None
    evidence: dict[str, str | None]


class Analysis(Output):
    summary: str
    keyPoints: list[str]
    candidates: list[Candidate]
    warnings: list[str]
    promptVersion: str
    model: str


class NoteDetail(NoteOutput):
    body: str
    timezone: str
    analysis: Analysis | None
    summary: str | None
    keyPoints: list[str] | None
    processedAt: str | None
    archivedAt: str | None
    tasks: list[TaskOutput]


class Dashboard(Output):
    asOf: date
    open: int
    dueToday: int
    completed: int
    overdue: int
    focus: list[TaskOutput]
    recent: list[NoteOutput]


class Search(Output):
    notes: list[NoteOutput]
    tasks: list[TaskOutput]
    projects: list[ProjectOutput]


class Health(Output):
    storage: Literal["ok"] = "ok"
    aiConfigured: bool
    provider: str
