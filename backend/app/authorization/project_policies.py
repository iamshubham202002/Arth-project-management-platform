from typing import Optional

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User


def is_project_member(
    user: User,
    project: Project,
    db: Optional[Session] = None,
) -> bool:
    """Return True if the user has a membership record for the project."""
    if project is None or user is None:
        return False

    if db is not None:
        exists = (
            db.query(ProjectMember.id)
            .filter(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == user.id,
            )
            .first()
        )
        return exists is not None

    return any(member.user_id == user.id for member in getattr(project, "members", []))


def is_project_owner(user: User, project: Project) -> bool:
    """Return True if the user is the owner of the project."""
    if project is None or user is None:
        return False
    return project.owner_id == user.id
