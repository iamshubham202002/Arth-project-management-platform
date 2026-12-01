from typing import Any, Optional

from sqlalchemy.orm import Session

from app.authorization.project_policies import is_project_member, is_project_owner
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User

VALID_PRIORITIES = {p.value for p in TaskPriority}


def _get_field(task: Task, context: Optional[dict[str, Any]], field: str) -> Any:
    """Resolve effective field value using proposed update context when present."""
    if context and field in context:
        return context[field]
    return getattr(task, field, None)


def is_task_project_member(
    user: User,
    task: Task,
    db: Optional[Session] = None,
) -> bool:
    """Return True if the user is a member of the task's parent project."""
    if task is None:
        return False
    project: Optional[Project] = getattr(task, "project", None)
    if project is None and db is not None:
        project = db.query(Project).filter(Project.id == task.project_id).first()
    if project is None:
        return False
    return is_project_member(user, project, db=db)


def is_task_project_owner(
    user: User,
    task: Task,
    db: Optional[Session] = None,
) -> bool:
    """Return True if the user owns the task's parent project."""
    if task is None:
        return False
    project: Optional[Project] = getattr(task, "project", None)
    if project is None and db is not None:
        project = db.query(Project).filter(Project.id == task.project_id).first()
    if project is None:
        return False
    return is_project_owner(user, project)


def is_task_creator(user: User, task: Task) -> bool:
    """Return True if the user created the task."""
    if task is None or user is None:
        return False
    return task.created_by == user.id


def is_task_assignee(user: User, task: Task) -> bool:
    """Return True if the task is currently assigned to the user."""
    if task is None or user is None:
        return False
    return task.assignee_id is not None and task.assignee_id == user.id


def task_status_is_todo(task: Task) -> bool:
    """Return True if the task's current status is Todo."""
    if task is None:
        return False
    return task.status == TaskStatus.TODO.value


def task_has_assignee(
    task: Task,
    context: Optional[dict[str, Any]] = None,
) -> bool:
    """Return True if the task (including pending update fields) has an assignee."""
    if task is None:
        return False
    assignee_id = _get_field(task, context, "assignee_id")
    return assignee_id is not None


def task_required_info_complete(
    task: Task,
    context: Optional[dict[str, Any]] = None,
) -> bool:
    """Verify required fields for completion: title, description, priority, and due_date."""
    if task is None:
        return False

    title = _get_field(task, context, "title")
    description = _get_field(task, context, "description")
    priority = _get_field(task, context, "priority")
    due_date = _get_field(task, context, "due_date")

    has_title = isinstance(title, str) and len(title.strip()) > 0
    has_description = isinstance(description, str) and len(description.strip()) > 0
    has_valid_priority = priority in VALID_PRIORITIES
    has_due_date = due_date is not None

    return has_title and has_description and has_valid_priority and has_due_date
