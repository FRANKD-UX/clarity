from datetime import date

from sqlalchemy import case, func, or_, select

from ..models import Note, Project, Task

PRIORITY_ORDER = case((Task.priority == "high", 0), (Task.priority == "medium", 1), else_=2)


def focus_key(task, as_of):
    due = task.dueDate
    priority = {"high": 0, "medium": 1, "low": 2}[task.priority]
    stable = (task.createdAt, task.id)
    if due and due < as_of:
        return (0, due, *stable)
    if due == as_of:
        return (1, priority, *stable)
    if priority == 0:
        return (2, due or date.max, *stable)
    if due:
        return (3, due, *stable)
    return (4, priority, *stable)


def due_condition(bucket, as_of):
    return {
        "overdue": Task.dueDate < as_of,
        "today": Task.dueDate == as_of,
        "upcoming": Task.dueDate > as_of,
        "none": Task.dueDate.is_(None),
    }[bucket]


def task_query(
    status=None,
    project=None,
    priority=None,
    due=None,
    owner=None,
    q=None,
    sort="due",
    as_of=None,
    global_search=False,
):
    query = select(Task)
    if status:
        query = query.where(Task.status == status)
    if project:
        query = query.where(Task.projectId == (None if project == "none" else project))
    if priority:
        query = query.where(Task.priority == priority)
    if due:
        query = query.where(due_condition(due, as_of))
    if owner:
        query = query.where(
            Task.owner.is_(None) if owner == "none" else func.lower(Task.owner) == owner.lower()
        )
    if q:
        matches = [
            Task.title.icontains(q, autoescape=True),
            Task.owner.icontains(q, autoescape=True),
        ]
        if not global_search:
            query = query.outerjoin(Project, Project.id == Task.projectId)
            matches.extend(
                [
                    Note.title.icontains(q, autoescape=True),
                    Project.name.icontains(q, autoescape=True),
                ]
            )
        query = query.where(or_(*matches))
    order = {
        "due": (Task.dueDate.is_(None), Task.dueDate, Task.createdAt),
        "priority": (PRIORITY_ORDER, Task.createdAt),
        "newest": (Task.createdAt.desc(),),
    }[sort]
    return query.order_by(*order, Task.id)
