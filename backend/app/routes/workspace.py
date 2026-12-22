from typing import Annotated

from fastapi import APIRouter, Query, Request, Response
from sqlalchemy import or_, select, text
from sqlalchemy.exc import SQLAlchemyError

from ..demo import schema_version
from ..errors import Problem
from ..models import Note, Project, Task
from ..repository import contains, count, notes, projects, tasks, workspace
from ..schemas import Dashboard, Health, Search, SettingsInput, SettingsOutput
from ..services.dates import today
from ..services.organiser import focus_key, task_query

router = APIRouter(tags=["workspace"])


@router.get("/ready", status_code=204)
def ready() -> Response:
    # Uvicorn accepts requests only after its lifespan migrations succeed.
    return Response(status_code=204)


@router.get("/health")
def health(request: Request) -> Health:
    app = request.app.state
    try:
        with app.db.default.read() as session:
            query = (
                select(schema_version.c.version)
                if app.demo
                else select(text("1")).select_from(Note).limit(1)
            )
            session.execute(query).all()
    except SQLAlchemyError:
        raise Problem(
            503, "STORAGE_UNAVAILABLE", "Workspace storage is unavailable.", True
        ) from None
    return Health(
        aiConfigured=app.config.ai_enabled and app.provider.configured, provider=app.provider.label
    )


@router.get("/settings")
def settings(request: Request) -> SettingsOutput:
    with request.state.workspace_db.read() as session:
        return SettingsOutput.model_validate(workspace(session))


@router.patch("/settings")
def update_settings(data: SettingsInput, request: Request) -> SettingsOutput:
    with request.state.workspace_db.write() as session:
        record = workspace(session)
        for key, value in data.model_dump().items():
            setattr(record, key, value)
        session.commit()
        return SettingsOutput.model_validate(record)


@router.get("/dashboard")
def dashboard(request: Request) -> Dashboard:
    with request.state.workspace_db.read() as session:
        as_of = today(workspace(session).timezone)
        opened = tasks(session, select(Task).where(Task.status == "open"))
        recent = notes(
            session,
            select(Note)
            .where(Note.state != "archived")
            .order_by(Note.createdAt.desc(), Note.id)
            .limit(5),
        )
        return Dashboard(
            asOf=as_of,
            open=len(opened),
            dueToday=sum(task.dueDate == as_of for task in opened),
            overdue=sum(bool(task.dueDate and task.dueDate < as_of) for task in opened),
            completed=count(session, Task, Task.status == "completed"),
            focus=sorted(opened, key=lambda task: focus_key(task, as_of))[:6],
            recent=recent,
        )


@router.get("/search")
def search(request: Request, q: Annotated[str, Query(max_length=200)] = "") -> Search:
    query = q.strip()
    if not query:
        return Search(notes=[], tasks=[], projects=[])
    with request.state.workspace_db.read() as session:
        return Search(
            notes=notes(
                session,
                select(Note)
                .where(
                    or_(
                        contains(Note.title, query),
                        contains(Note.body, query),
                        contains(Note.summary, query),
                    )
                )
                .order_by(Note.updatedAt.desc(), Note.id)
                .limit(12),
            ),
            tasks=tasks(session, task_query(q=query, sort="newest", global_search=True).limit(12)),
            projects=projects(
                session,
                select(Project)
                .where(contains(Project.name, query))
                .order_by(Project.nameKey)
                .limit(12),
            ),
        )
