from typing import List
from pydantic import BaseModel

from app.schemas.project import ProjectSummaryResponse
from app.schemas.task import TaskResponse


class DashboardStatsResponse(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    recent_projects: List[ProjectSummaryResponse]
    recent_tasks: List[TaskResponse]
