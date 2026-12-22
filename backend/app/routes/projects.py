from fastapi import APIRouter, Request
from sqlalchemy import select

from ..demo import MAX_PROJECTS
from ..errors import Problem
from ..models import Project
from ..repository import count, get, projects
from ..schemas import EmptyInput, ProjectInput, ProjectOutput

router = APIRouter(prefix="/projects", tags=["projects"])


def single(session, identifier):
    result = projects(session, select(Project).where(Project.id == identifier))
    if not result:
        raise Problem(404, "NOT_FOUND", "Project not found.")
    return result[0]


def update_name(session, project, data):
    name_key = data.name.casefold()
    existing = session.scalar(select(Project).where(Project.nameKey == name_key))
    if existing and existing.id != project.id:
        raise Problem(409, "PROJECT_NAME_TAKEN", "A project with that name already exists.")
    project.name = data.name
    project.nameKey = name_key
    project.colour = data.colour


@router.get("")
def index(request: Request) -> list[ProjectOutput]:
    with request.state.workspace_db.read() as session:
        return projects(session, select(Project).order_by(Project.nameKey, Project.id))


@router.post("", status_code=201)
def create(data: ProjectInput, request: Request) -> ProjectOutput:
    with request.state.workspace_db.write() as session:
        if request.app.state.demo and count(session, Project) >= MAX_PROJECTS:
            raise Problem(
                429, "DEMO_PROJECT_LIMIT", "This workspace has reached its project limit."
            )
        project = Project()
        update_name(session, project, data)
        session.add(project)
        session.commit()
        return single(session, project.id)


@router.get("/{identifier}")
def detail(identifier: str, request: Request) -> ProjectOutput:
    with request.state.workspace_db.read() as session:
        return single(session, identifier)


@router.patch("/{identifier}")
def edit(identifier: str, data: ProjectInput, request: Request) -> ProjectOutput:
    with request.state.workspace_db.write() as session:
        project = get(session, Project, identifier)
        update_name(session, project, data)
        session.commit()
        return single(session, identifier)


def archive_state(identifier, request, archived):
    with request.state.workspace_db.write() as session:
        project = get(session, Project, identifier)
        project.archived = archived
        session.commit()
        return single(session, identifier)


@router.post("/{identifier}/archive")
def archive(identifier: str, request: Request, _data: EmptyInput) -> ProjectOutput:
    return archive_state(identifier, request, True)


@router.post("/{identifier}/restore")
def restore(identifier: str, request: Request, _data: EmptyInput) -> ProjectOutput:
    return archive_state(identifier, request, False)
