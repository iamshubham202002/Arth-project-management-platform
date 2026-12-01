from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.database.connection import get_db
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import DashboardStatsResponse
from app.services.auth_service import get_current_user
from app.services.dashboard_service import get_dashboard_stats

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get(
    "/stats",
    status_code=status.HTTP_200_OK,
    response_model=ApiResponse[DashboardStatsResponse],
    summary="Retrieve user-specific project and task statistics",
)
def dashboard_stats_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stats = get_dashboard_stats(db, current_user)
    return success_response(
        data=stats,
        message="Dashboard statistics retrieved successfully",
    )
