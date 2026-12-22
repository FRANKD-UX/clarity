import logging
from threading import Lock
from time import monotonic
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from ..demo import MAX_NOTES, MAX_TASKS
from ..errors import Problem
from ..models import Note, Task, now
from ..providers.azure import input_reservation
from ..repository import assign_project, count, get, note_detail, notes, workspace
from ..schemas import (
    Confirmation,
    EmptyInput,
    NoteDetail,
    NoteEdit,
    NoteInput,
    NoteOutput,
    Revision,
    State,
    TaskFields,
)
from ..services.dates import today
from ..services.extraction import NoteContext, validate_analysis

router = APIRouter(prefix="/notes", tags=["notes"])
log = logging.getLogger("clarity.inference")


def editable(note):
    if note.state not in ("draft", "review"):
        raise Problem(409, "INVALID_STATE", "Only drafts and unconfirmed notes can be edited.")


def check_revision(note, revision):
    if note.revision != revision:
        raise Problem(409, "STALE_REVISION", "This note changed. Reopen it before trying again.")


def set_state(note, state):
    note.state = state
    note.revision += 1
    note.updatedAt = now()


def fields(data):
    return data.model_dump(include=set(NoteInput.model_fields))


def check_demo_length(request, body):
    config = request.app.state.config
    if config.demo and len(body) > config.note_limit:
        raise Problem(
            422, "NOTE_LENGTH", f"Demo notes can contain at most {config.note_limit:,} characters."
        )


@router.get("")
def index(
    request: Request, state: State | None = None, projectId: str | None = None
) -> list[NoteOutput]:
    query = select(Note).order_by(Note.updatedAt.desc(), Note.id)
    if state:
        query = query.where(Note.state == state)
    if projectId:
        query = query.where(Note.projectId == projectId)
    with request.state.workspace_db.read() as session:
        return notes(session, query)


@router.post("", status_code=201)
def create(data: NoteInput, request: Request) -> NoteDetail:
    check_demo_length(request, data.body)
    with request.state.workspace_db.write() as session:
        if request.app.state.demo and count(session, Note) >= MAX_NOTES:
            raise Problem(
                429,
                "DEMO_NOTE_LIMIT",
                "Delete an unconfirmed note or reset this demo workspace to add another note.",
            )
        assign_project(session, data.projectId)
        timezone = workspace(session).timezone
        values = fields(data)
        values["referenceDate"] = data.referenceDate or today(timezone)
        note = Note(**values, timezone=timezone)
        session.add(note)
        session.commit()
        return note_detail(session, note)


@router.get("/{identifier}")
def detail(identifier: str, request: Request) -> NoteDetail:
    with request.state.workspace_db.read() as session:
        return note_detail(session, get(session, Note, identifier))


@router.patch("/{identifier}")
def edit(identifier: str, data: NoteEdit, request: Request) -> NoteDetail:
    check_demo_length(request, data.body)
    with request.state.workspace_db.write() as session:
        note = get(session, Note, identifier)
        editable(note)
        check_revision(note, data.revision)
        values = data.model_dump(exclude_unset=True, exclude={"revision"})
        assign_project(session, values.get("projectId", note.projectId), note.projectId)
        if values.get("referenceDate", note.referenceDate) is None:
            values["referenceDate"] = note.referenceDate
        if any(getattr(note, key) != value for key, value in values.items()):
            for key, value in values.items():
                setattr(note, key, value)
            note.analysis = None
            set_state(note, "draft")
        session.commit()
        return note_detail(session, note)


@router.delete("/{identifier}", status_code=204)
def delete(identifier: str, request: Request) -> Response:
    with request.state.workspace_db.write() as session:
        note = get(session, Note, identifier)
        editable(note)
        session.delete(note)
        session.commit()
    return Response(status_code=204)


class InferenceGuard:
    def __init__(self):
        self.lock = Lock()
        self.running = set()

    def claim(self, identifier):
        with self.lock:
            if identifier in self.running:
                raise Problem(
                    409,
                    "AI_IN_PROGRESS",
                    "This note is already being processed. Wait for the result.",
                    True,
                )
            self.running.add(identifier)

    def release(self, identifier):
        with self.lock:
            self.running.remove(identifier)


@router.post("/{identifier}/analyze")
def analyze(identifier: str, data: Revision, request: Request) -> NoteDetail:
    app = request.app.state
    db = request.state.workspace_db
    guard_key = (db.schema, identifier)
    app.inferences.claim(guard_key)
    reservation = None
    started = monotonic()
    correlation = uuid4().hex[:12]
    try:
        with db.read() as session:
            note = get(session, Note, identifier)
            editable(note)
            check_revision(note, data.revision)
            if not note.body.strip() or len(note.body) > app.config.note_limit:
                raise Problem(
                    422,
                    "NOTE_LENGTH",
                    f"Enter between 1 and {app.config.note_limit:,} characters before processing.",
                )
            context = NoteContext(
                note.body, note.title, note.author, note.referenceDate, note.timezone
            )
            project_id = note.projectId
        if not app.config.ai_enabled:
            raise Problem(
                503, "AI_DISABLED", "AI extraction is currently disabled. Your note is saved."
            )
        if app.demo:
            if not app.provider.configured:
                raise Problem(
                    503,
                    "AI_NOT_CONFIGURED",
                    "Azure is not configured for this demo. Your note is saved.",
                )
            reservation = app.demo.reserve(
                db.schema,
                identifier,
                input_reservation(context),
                app.config.token_limit,
                app.config.timeout,
            )
        analysis = validate_analysis(
            app.provider.analyze(context), context, project_id, app.provider.model
        )
        with db.write() as session:
            note = get(session, Note, identifier)
            editable(note)
            check_revision(note, data.revision)
            note.analysis = analysis.model_dump(mode="json")
            set_state(note, "review")
            session.commit()
            log.info(
                "analysis id=%s duration=%.2fs candidates=%d",
                correlation,
                monotonic() - started,
                len(analysis.candidates),
            )
            return note_detail(session, note)
    except Problem as exc:
        log.info(
            "analysis id=%s duration=%.2fs status=%s",
            correlation,
            monotonic() - started,
            exc.error["code"],
        )
        raise
    finally:
        app.inferences.release(guard_key)
        if reservation:
            try:
                app.demo.release(reservation)
            except SQLAlchemyError:
                log.warning("Could not remove inference lease; it will expire.")


@router.post("/{identifier}/discard-analysis")
def discard(identifier: str, data: Revision, request: Request) -> NoteDetail:
    with request.state.workspace_db.write() as session:
        note = get(session, Note, identifier)
        check_revision(note, data.revision)
        if note.state != "review":
            raise Problem(409, "INVALID_STATE", "This note does not have a review to discard.")
        note.analysis = None
        set_state(note, "draft")
        session.commit()
        return note_detail(session, note)


@router.post("/{identifier}/confirm")
def confirm(identifier: str, data: Confirmation, request: Request) -> NoteDetail:
    with request.state.workspace_db.write() as session:
        note = get(session, Note, identifier)
        if note.state in ("processed", "archived"):
            return note_detail(session, note)
        check_revision(note, data.revision)
        if note.state != "review" or not note.analysis:
            raise Problem(409, "INVALID_STATE", "Process this note before confirming actions.")
        originals = {action["id"]: action for action in note.analysis["candidates"]}
        selected = {selection.candidateId for selection in data.selectedActions}
        if request.app.state.demo and count(session, Task) + len(selected) > MAX_TASKS:
            raise Problem(
                429,
                "DEMO_TASK_LIMIT",
                "Delete actions or reset this demo workspace to save more actions.",
            )
        if len(selected) != len(data.selectedActions) or not selected <= originals.keys():
            raise Problem(
                422, "INVALID_SELECTION", "Select each candidate at most once from this review."
            )
        for selection in data.selectedActions:
            original = originals[selection.candidateId]
            assign_project(session, selection.projectId, original["projectId"])
            serial = selection.model_dump(mode="json", include=set(TaskFields.model_fields))
            session.add(
                Task(
                    **selection.model_dump(),
                    noteId=note.id,
                    sourceQuote=original["sourceQuote"],
                    original=original,
                    editedFields=[
                        field for field, value in serial.items() if original[field] != value
                    ],
                )
            )
        set_state(note, "processed")
        note.summary = data.summary
        note.keyPoints = data.keyPoints
        note.processedAt = now()
        session.commit()
        return note_detail(session, note)


def archive_state(identifier, request, archive):
    with request.state.workspace_db.write() as session:
        note = get(session, Note, identifier)
        target, source = ("archived", "processed") if archive else ("processed", "archived")
        if note.state != target:
            if note.state != source:
                raise Problem(
                    409, "INVALID_STATE", "Only confirmed notes can be archived or restored."
                )
            set_state(note, target)
            note.archivedAt = now() if archive else None
        session.commit()
        return note_detail(session, note)


@router.post("/{identifier}/archive")
def archive(identifier: str, request: Request, _data: EmptyInput) -> NoteDetail:
    return archive_state(identifier, request, True)


@router.post("/{identifier}/restore")
def restore(identifier: str, request: Request, _data: EmptyInput) -> NoteDetail:
    return archive_state(identifier, request, False)
