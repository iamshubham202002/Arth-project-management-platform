import logging
import math
from typing import Any, Dict, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import is_project_member
from app.core.exceptions import BusinessValidationError, ResourceNotFoundError
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import UserBrief
from app.schemas.task import (
    PaginatedTasksResponse,
    TaskCreate,
    TaskPatch,
    TaskResponse,
    TaskUpdate,
)
from app.services.project_service import get_project_or_404

logger = logging.getLogger(__name__)


def _to_task_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name if task.project else None,
        title=task.title,
        description=task.description,
        created_by=task.created_by,
        assignee_id=task.assignee_id,
        priority=task.priority,
        status=task.status,
        due_date=task.due_date,
        created_at=task.created_at,
        updated_at=task.updated_at,
        creator=UserBrief.model_validate(task.creator),
        assignee=UserBrief.model_validate(task.assignee) if task.assignee else None,
    )


def get_task_or_404(db: Session, task_id: int) -> Task:
    task = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.id == task_id)
        .first()
    )
    if task is None:
        raise ResourceNotFoundError(f"Task with id {task_id} was not found")
    return task


def _validate_assignee(db: Session, project: Project, assignee_id: Optional[int]) -> None:
    """Ensure the assignee exists and belongs to the task's project."""
    if assignee_id is None:
        return
    assignee = db.query(User).filter(User.id == assignee_id).first()
    if assignee is None:
        raise ResourceNotFoundError(f"Assignee user with id {assignee_id} was not found")
    if not is_project_member(assignee, project, db=db):
        raise BusinessValidationError(
            message="Assignee must be a member of the task's project",
            details={"assignee_id": assignee_id, "project_id": project.id},
        )


def create_task(
    db: Session,
    current_user: User,
    project_id: int,
    payload: TaskCreate,
) -> TaskResponse:
    """Create a task within a project after enforcing PBAC task:create."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "task:create", project, db=db)

    _validate_assignee(db, project, payload.assignee_id)

    task = Task(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        created_by=current_user.id,
        assignee_id=payload.assignee_id,
        priority=payload.priority.value,
        status=TaskStatus.TODO.value,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    task = get_task_or_404(db, task.id)
    logger.info(
        "Created task id=%s in project_id=%s by user_id=%s",
        task.id,
        project_id,
        current_user.id,
    )
    return _to_task_response(task)


def get_task_detail(db: Session, current_user: User, task_id: int) -> TaskResponse:
    """Retrieve a single task after enforcing PBAC task:view."""
    task = get_task_or_404(db, task_id)
    authorize(current_user, "task:view", task, db=db)
    return _to_task_response(task)


def list_tasks(
    db: Session,
    current_user: User,
    *,
    project_id: Optional[int] = None,
    search: Optional[str] = None,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    assigned_to_me: bool = False,
    page: int = 1,
    limit: int = 10,
) -> PaginatedTasksResponse:
    """Search, filter, and paginate tasks strictly within projects accessible to current_user."""
    if project_id is not None:
        project = get_project_or_404(db, project_id)
        authorize(current_user, "project:view", project, db=db)

    accessible_project_ids = db.query(ProjectMember.project_id).filter(
        ProjectMember.user_id == current_user.id
    )

    query = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.project_id.in_(accessible_project_ids))
    )

    if project_id is not None:
        query = query.filter(Task.project_id == project_id)
    if status is not None:
        query = query.filter(Task.status == status.value)
    if priority is not None:
        query = query.filter(Task.priority == priority.value)
    if assigned_to_me:
        query = query.filter(Task.assignee_id == current_user.id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Task.title.ilike(pattern),
                Task.description.ilike(pattern),
            )
        )

    total_records = query.count()
    total_pages = math.ceil(total_records / limit) if total_records > 0 else 1
    offset = (page - 1) * limit

    tasks = (
        query.order_by(Task.updated_at.desc(), Task.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return PaginatedTasksResponse(
        tasks=[_to_task_response(t) for t in tasks],
        current_page=page,
        page_size=limit,
        total_records=total_records,
        total_pages=total_pages,
    )


def update_task(
    db: Session,
    current_user: User,
    task_id: int,
    payload: TaskUpdate | TaskPatch,
    *,
    partial: bool = False,
) -> TaskResponse:
    """Update or patch a task after enforcing PBAC task:update and task:complete."""
    task = get_task_or_404(db, task_id)
    authorize(current_user, "task:update", task, db=db)

    updates: Dict[str, Any] = payload.model_dump(exclude_unset=partial)

    if "priority" in updates and isinstance(updates["priority"], TaskPriority):
        updates["priority"] = updates["priority"].value
    if "status" in updates and isinstance(updates["status"], TaskStatus):
        updates["status"] = updates["status"].value

    if "assignee_id" in updates:
        _validate_assignee(db, task.project, updates["assignee_id"])

    target_status = updates.get("status", task.status)
    if target_status == TaskStatus.COMPLETED.value:
        authorize(
            current_user,
            "task:complete",
            task,
            db=db,
            context=updates,
        )

    for field, value in updates.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    task = get_task_or_404(db, task.id)
    logger.info("Updated task id=%s by user_id=%s", task.id, current_user.id)
    return _to_task_response(task)


def delete_task(db: Session, current_user: User, task_id: int) -> None:
    """Delete a task after enforcing PBAC task:delete (Todo status + project owner)."""
    task = get_task_or_404(db, task_id)
    authorize(current_user, "task:delete", task, db=db)

    db.delete(task)
    db.commit()
    logger.info("Deleted task id=%s by user_id=%s", task_id, current_user.id)
