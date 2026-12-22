from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response
from sqlalchemy import select

from ..errors import Problem
from ..models import Task, now
from ..repository import assign_project, get, tasks, workspace
from ..schemas import Priority, Status, TaskOutput, TaskUpdate
from ..services.dates import today
from ..services.organiser import task_query

router = APIRouter(prefix="/tasks", tags=["tasks"])


def single(session, identifier):
    result = tasks(session, select(Task).where(Task.id == identifier))
    if not result:
        raise Problem(404, "NOT_FOUND", "Task not found.")
    return result[0]


@router.get("")
def index(
    request: Request,
    status: Status | None = None,
    project: Annotated[str | None, Query(max_length=36)] = None,
    priority: Priority | None = None,
    due: Literal["overdue", "today", "upcoming", "none"] | None = None,
    owner: Annotated[str | None, Query(max_length=100)] = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    sort: Literal["due", "priority", "newest"] = "due",
) -> list[TaskOutput]:
    with request.state.workspace_db.read() as session:
        return tasks(
            session,
            task_query(
                status,
                project,
                priority,
                due,
                owner,
                q.strip() if q else None,
                sort,
                today(workspace(session).timezone),
            ),
        )


@router.get("/{identifier}")
def detail(identifier: str, request: Request) -> TaskOutput:
    with request.state.workspace_db.read() as session:
        return single(session, identifier)


@router.patch("/{identifier}")
def edit(identifier: str, data: TaskUpdate, request: Request) -> TaskOutput:
    with request.state.workspace_db.write() as session:
        task = get(session, Task, identifier)
        values = data.model_dump(exclude_unset=True)
        assign_project(session, values.get("projectId", task.projectId), task.projectId)
        if "status" in values and task.status != data.status:
            task.completedAt = now() if data.status == "completed" else None
        for key, value in values.items():
            setattr(task, key, value)
        serial = data.model_dump(mode="json", exclude_unset=True, exclude={"status"})
        changed = set(task.editedFields)
        for field, value in serial.items():
            if task.original[field] != value:
                changed.add(field)
            else:
                changed.discard(field)
        task.editedFields = sorted(changed)
        session.commit()
        return single(session, identifier)


@router.delete("/{identifier}", status_code=204)
def delete(identifier: str, request: Request) -> Response:
    with request.state.workspace_db.write() as session:
        session.delete(get(session, Task, identifier))
        session.commit()
    return Response(status_code=204)
