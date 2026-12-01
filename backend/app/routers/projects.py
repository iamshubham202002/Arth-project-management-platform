from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.database.connection import get_db
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectDetailResponse,
    ProjectMemberAdd,
    ProjectMemberResponse,
    ProjectSummaryResponse,
    ProjectUpdate,
)
from app.services.auth_service import get_current_user
from app.services.project_service import (
    add_project_member,
    create_project,
    delete_project,
    get_project_detail,
    list_accessible_projects,
    list_project_members,
    remove_project_member,
    update_project,
)

router = APIRouter(prefix="/api/projects", tags=["Projects & Members"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ProjectSummaryResponse],
    summary="Create a new project",
)
def create_project_endpoint(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = create_project(db, current_user, payload)
    return success_response(
        data=project,
        message="Project created successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[List[ProjectSummaryResponse]],
    summary="List projects accessible to the authenticated user",
)
def list_projects_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    projects = list_accessible_projects(db, current_user)
    return success_response(
        data=projects,
        message="Projects retrieved successfully",
    )


@router.get(
    "/{project_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[ProjectDetailResponse],
    summary="Retrieve details for a specific project (PBAC: project:view)",
)
def get_project_endpoint(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = get_project_detail(db, current_user, project_id)
    return success_response(
        data=project,
        message="Project details retrieved successfully",
    )


@router.put(
    "/{project_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[ProjectSummaryResponse],
    summary="Update project details (PBAC: project:update)",
)
def update_project_endpoint(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = update_project(db, current_user, project_id, payload)
    return success_response(
        data=project,
        message="Project updated successfully",
    )


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[None],
    summary="Delete a project (PBAC: project:delete)",
)
def delete_project_endpoint(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    delete_project(db, current_user, project_id)
    return success_response(
        data=None,
        message="Project deleted successfully",
    )


@router.get(
    "/{project_id}/members",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[List[ProjectMemberResponse]],
    summary="List project members (PBAC: project:view)",
)
def list_members_endpoint(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    members = list_project_members(db, current_user, project_id)
    return success_response(
        data=members,
        message="Project members retrieved successfully",
    )


@router.post(
    "/{project_id}/members",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[ProjectMemberResponse],
    summary="Add a registered user to a project (PBAC: project:manage_members)",
)
def add_member_endpoint(
    project_id: int,
    payload: ProjectMemberAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = add_project_member(db, current_user, project_id, payload)
    return success_response(
        data=member,
        message="Project member added successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[None],
    summary="Remove a member from a project (PBAC: project:manage_members)",
)
def remove_member_endpoint(
    project_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    remove_project_member(db, current_user, project_id, user_id)
    return success_response(
        data=None,
        message="Project member removed successfully",
    )
