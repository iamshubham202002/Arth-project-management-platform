from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.dashboard import DashboardStatsResponse
from app.services.project_service import _build_project_summary
from app.services.task_service import _to_task_response


def get_dashboard_stats(db: Session, current_user: User) -> DashboardStatsResponse:
    """
    Compute user-specific dashboard statistics strictly from accessible projects.

    Definitions:
    - Active Projects: Accessible projects that have at least one task whose status != 'Completed'.
    - Pending Tasks: Tasks in accessible projects whose status != 'Completed'.
    """
    accessible_projects_query = (
        db.query(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .options(joinedload(Project.owner))
        .filter(ProjectMember.user_id == current_user.id)
    )

    accessible_projects = accessible_projects_query.order_by(
        Project.updated_at.desc(), Project.id.desc()
    ).all()
    accessible_project_ids = [p.id for p in accessible_projects]

    total_projects = len(accessible_projects)

    if not accessible_project_ids:
        return DashboardStatsResponse(
            total_projects=0,
            active_projects=0,
            total_tasks=0,
            completed_tasks=0,
            pending_tasks=0,
            recent_projects=[],
            recent_tasks=[],
        )

    active_projects = (
        db.query(func.count(func.distinct(Task.project_id)))
        .filter(
            Task.project_id.in_(accessible_project_ids),
            Task.status != TaskStatus.COMPLETED.value,
        )
        .scalar()
        or 0
    )

    total_tasks = (
        db.query(func.count(Task.id))
        .filter(Task.project_id.in_(accessible_project_ids))
        .scalar()
        or 0
    )

    completed_tasks = (
        db.query(func.count(Task.id))
        .filter(
            Task.project_id.in_(accessible_project_ids),
            Task.status == TaskStatus.COMPLETED.value,
        )
        .scalar()
        or 0
    )

    pending_tasks = total_tasks - completed_tasks

    recent_projects = [
        _build_project_summary(db, p) for p in accessible_projects[:5]
    ]

    recent_task_rows = (
        db.query(Task)
        .options(
            joinedload(Task.project),
            joinedload(Task.creator),
            joinedload(Task.assignee),
        )
        .filter(Task.project_id.in_(accessible_project_ids))
        .order_by(Task.updated_at.desc(), Task.id.desc())
        .limit(5)
        .all()
    )
    recent_tasks = [_to_task_response(t) for t in recent_task_rows]

    return DashboardStatsResponse(
        total_projects=total_projects,
        active_projects=active_projects,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        recent_projects=recent_projects,
        recent_tasks=recent_tasks,
    )
