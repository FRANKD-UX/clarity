from sqlalchemy import func, select
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.functions import FunctionElement
from sqlalchemy.types import String

from .errors import Problem
from .models import Note, Project, Settings, Task
from .schemas import NoteDetail, NoteOutput, ProjectOutput, TaskOutput


class fold(FunctionElement):
    type = String()
    inherit_cache = True


@compiles(fold, "sqlite")
def sqlite_fold(element, compiler, **kw):
    (column,) = element.clauses
    return f"casefold({compiler.process(column, **kw)})"


@compiles(fold, "postgresql")
def postgres_fold(element, compiler, **kw):
    (column,) = element.clauses
    return f"replace(replace(lower({compiler.process(column, **kw)}), 'ß', 'ss'), 'ς', 'σ')"


def contains(column, value):
    return func.strpos(fold(column), value.casefold()) > 0


def get(session, model, identifier):
    record = session.get(model, identifier)
    if record is None:
        raise Problem(404, "NOT_FOUND", f"{model.__name__} not found.")
    return record


def workspace(session):
    return get(session, Settings, "workspace")


def assign_project(session, identifier, existing=None):
    if identifier is None or identifier == existing:
        return
    project = session.get(Project, identifier)
    if project is None or project.archived:
        raise Problem(422, "INVALID_PROJECT", "Choose an active project or No project.")


def count(session, model, *where):
    return session.scalar(select(func.count()).select_from(model).where(*where))


def notes(session, query):
    tasks = select(func.count(Task.id)).where(Task.noteId == Note.id).scalar_subquery()
    return [
        NoteOutput.model_validate(dict(vars(note), taskCount=total))
        for note, total in session.execute(query.add_columns(tasks))
    ]


def projects(session, query):
    tasks = select(func.count(Task.id)).where(Task.projectId == Project.id).scalar_subquery()
    notes = select(func.count(Note.id)).where(Note.projectId == Project.id).scalar_subquery()
    return [
        ProjectOutput.model_validate(
            dict(vars(project), taskCount=task_count, noteCount=note_count)
        )
        for project, task_count, note_count in session.execute(query.add_columns(tasks, notes))
    ]


def tasks(session, query):
    return [
        TaskOutput.model_validate(dict(vars(task), noteTitle=title))
        for task, title in session.execute(
            query.add_columns(Note.title).join(Note, Note.id == Task.noteId)
        )
    ]


def note_detail(session, note):
    linked = tasks(
        session, select(Task).where(Task.noteId == note.id).order_by(Task.createdAt, Task.id)
    )
    values = {
        key: getattr(note, key)
        for key in NoteDetail.model_fields
        if key not in {"taskCount", "tasks"}
    }
    return NoteDetail.model_validate(dict(values, taskCount=len(linked), tasks=linked))
