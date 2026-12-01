import logging
from typing import List

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.authorization.policy_engine import authorize
from app.core.exceptions import BusinessValidationError, ConflictError, ResourceNotFoundError
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.common import UserBrief
from app.schemas.project import (
    ProjectCreate,
    ProjectDetailResponse,
    ProjectMemberAdd,
    ProjectMemberResponse,
    ProjectSummaryResponse,
    ProjectUpdate,
)

logger = logging.getLogger(__name__)


def _build_project_summary(db: Session, project: Project) -> ProjectSummaryResponse:
    """Assemble project metadata with member and task counts."""
    member_count = (
        db.query(func.count(ProjectMember.id))
        .filter(ProjectMember.project_id == project.id)
        .scalar()
        or 0
    )
    task_count = (
        db.query(func.count(Task.id))
        .filter(Task.project_id == project.id)
        .scalar()
        or 0
    )
    completed_task_count = (
        db.query(func.count(Task.id))
        .filter(Task.project_id == project.id, Task.status == TaskStatus.COMPLETED.value)
        .scalar()
        or 0
    )
    return ProjectSummaryResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        owner_id=project.owner_id,
        owner=UserBrief.model_validate(project.owner),
        member_count=member_count,
        task_count=task_count,
        completed_task_count=completed_task_count,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def get_project_or_404(db: Session, project_id: int) -> Project:
    project = (
        db.query(Project)
        .options(joinedload(Project.owner))
        .filter(Project.id == project_id)
        .first()
    )
    if project is None:
        raise ResourceNotFoundError(f"Project with id {project_id} was not found")
    return project


def create_project(db: Session, current_user: User, payload: ProjectCreate) -> ProjectSummaryResponse:
    """Create a project and automatically register the owner as a project member."""
    project = Project(
        name=payload.name,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.flush()

    owner_membership = ProjectMember(
        project_id=project.id,
        user_id=current_user.id,
    )
    db.add(owner_membership)
    db.commit()
    db.refresh(project)

    project = get_project_or_404(db, project.id)
    logger.info("Created project id=%s by user_id=%s", project.id, current_user.id)
    return _build_project_summary(db, project)


def list_accessible_projects(db: Session, current_user: User) -> List[ProjectSummaryResponse]:
    """List only projects in which the authenticated user holds membership."""
    projects = (
        db.query(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .options(joinedload(Project.owner))
        .filter(ProjectMember.user_id == current_user.id)
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .all()
    )
    return [_build_project_summary(db, project) for project in projects]


def get_project_detail(
    db: Session, current_user: User, project_id: int
) -> ProjectDetailResponse:
    """Retrieve project details after enforcing PBAC project:view policy."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:view", project, db=db)

    summary = _build_project_summary(db, project)
    members = list_project_members(db, current_user, project_id)
    return ProjectDetailResponse(
        **summary.model_dump(),
        members=members,
    )


def update_project(
    db: Session, current_user: User, project_id: int, payload: ProjectUpdate
) -> ProjectSummaryResponse:
    """Update project metadata after enforcing PBAC project:update policy."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:update", project, db=db)

    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description

    db.commit()
    db.refresh(project)
    project = get_project_or_404(db, project.id)
    logger.info("Updated project id=%s by user_id=%s", project.id, current_user.id)
    return _build_project_summary(db, project)


def delete_project(db: Session, current_user: User, project_id: int) -> None:
    """Delete a project (and cascade members/tasks) after enforcing PBAC project:delete."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:delete", project, db=db)

    db.delete(project)
    db.commit()
    logger.info("Deleted project id=%s by user_id=%s", project_id, current_user.id)


def list_project_members(
    db: Session, current_user: User, project_id: int
) -> List[ProjectMemberResponse]:
    """List members of a project after verifying project:view PBAC policy."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:view", project, db=db)

    memberships = (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user))
        .filter(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at.asc(), ProjectMember.id.asc())
        .all()
    )
    return [ProjectMemberResponse.model_validate(m) for m in memberships]


def add_project_member(
    db: Session, current_user: User, project_id: int, payload: ProjectMemberAdd
) -> ProjectMemberResponse:
    """Add an existing user to a project after enforcing PBAC project:manage_members."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:manage_members", project, db=db)

    if payload.user_id is not None:
        target_user = db.query(User).filter(User.id == payload.user_id).first()
    else:
        target_user = db.query(User).filter(User.email == payload.email).first()

    if target_user is None:
        raise ResourceNotFoundError("Target user was not found")

    existing = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == target_user.id,
        )
        .first()
    )
    if existing is not None:
        raise ConflictError("User is already a member of this project")

    membership = ProjectMember(
        project_id=project_id,
        user_id=target_user.id,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)

    membership = (
        db.query(ProjectMember)
        .options(joinedload(ProjectMember.user))
        .filter(ProjectMember.id == membership.id)
        .one()
    )
    logger.info(
        "Added user_id=%s to project_id=%s by owner_id=%s",
        target_user.id,
        project_id,
        current_user.id,
    )
    return ProjectMemberResponse.model_validate(membership)


def remove_project_member(
    db: Session, current_user: User, project_id: int, user_id: int
) -> None:
    """Remove a project member and unassign their tasks in that project."""
    project = get_project_or_404(db, project_id)
    authorize(current_user, "project:manage_members", project, db=db)

    if user_id == project.owner_id:
        raise BusinessValidationError(
            message="The project owner cannot be removed from the project",
            status_code=400,
        )

    membership = (
        db.query(ProjectMember)
        .filter(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
        .first()
    )
    if membership is None:
        raise ResourceNotFoundError("Membership record was not found for this user")

    # Prevent dangling non-member assignees by clearing assignee_id on project tasks
    db.query(Task).filter(
        Task.project_id == project_id,
        Task.assignee_id == user_id,
    ).update({Task.assignee_id: None}, synchronize_session=False)

    db.delete(membership)
    db.commit()
    logger.info(
        "Removed user_id=%s from project_id=%s by owner_id=%s",
        user_id,
        project_id,
        current_user.id,
    )
