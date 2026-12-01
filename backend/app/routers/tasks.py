from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.database.connection import get_db
from app.models.task import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.task import (
    PaginatedTasksResponse,
    TaskCreate,
    TaskPatch,
    TaskResponse,
    TaskUpdate,
)
from app.services.auth_service import get_current_user
from app.services.task_service import (
    create_task,
    delete_task,
    get_task_detail,
    list_tasks,
    update_task,
)

router = APIRouter(prefix="/api", tags=["Tasks"])


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[TaskResponse],
    summary="Create a task in a project (PBAC: task:create)",
)
def create_project_task_endpoint(
    project_id: int,
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = create_task(db, current_user, project_id, payload)
    return success_response(
        data=task,
        message="Task created successfully",
        status_code=status.HTTP_201_CREATED,
    )


@router.get(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[PaginatedTasksResponse],
    summary="List, search, filter, and paginate tasks in a project (PBAC: project:view)",
)
def list_project_tasks_endpoint(
    project_id: int,
    search: Optional[str] = Query(default=None, max_length=200),
    task_status: Optional[TaskStatus] = Query(default=None, alias="status"),
    priority: Optional[TaskPriority] = Query(default=None),
    assigned_to_me: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = list_tasks(
        db,
        current_user,
        project_id=project_id,
        search=search,
        status=task_status,
        priority=priority,
        assigned_to_me=assigned_to_me,
        page=page,
        limit=limit,
    )
    return success_response(
        data=result,
        message="Project tasks retrieved successfully",
    )


@router.get(
    "/tasks",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[PaginatedTasksResponse],
    summary="Search, filter, and paginate tasks across all accessible projects",
)
def list_all_tasks_endpoint(
    project_id: Optional[int] = Query(default=None, gt=0),
    search: Optional[str] = Query(default=None, max_length=200),
    task_status: Optional[TaskStatus] = Query(default=None, alias="status"),
    priority: Optional[TaskPriority] = Query(default=None),
    assigned_to_me: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = list_tasks(
        db,
        current_user,
        project_id=project_id,
        search=search,
        status=task_status,
        priority=priority,
        assigned_to_me=assigned_to_me,
        page=page,
        limit=limit,
    )
    return success_response(
        data=result,
        message="Tasks retrieved successfully",
    )


@router.get(
    "/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[TaskResponse],
    summary="Get a single task (PBAC: task:view)",
)
def get_task_endpoint(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_task_detail(db, current_user, task_id)
    return success_response(
        data=task,
        message="Task retrieved successfully",
    )


@router.put(
    "/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[TaskResponse],
    summary="Replace/update a task (PBAC: task:update, task:complete)",
)
def update_task_endpoint(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = update_task(db, current_user, task_id, payload, partial=False)
    return success_response(
        data=task,
        message="Task updated successfully",
    )


@router.patch(
    "/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[TaskResponse],
    summary="Partially update a task (PBAC: task:update, task:complete)",
)
def patch_task_endpoint(
    task_id: int,
    payload: TaskPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = update_task(db, current_user, task_id, payload, partial=True)
    return success_response(
        data=task,
        message="Task updated successfully",
    )


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[None],
    summary="Delete a Todo task as project owner (PBAC: task:delete)",
)
def delete_task_endpoint(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    delete_task(db, current_user, task_id)
    return success_response(
        data=None,
        message="Task deleted successfully",
    )
