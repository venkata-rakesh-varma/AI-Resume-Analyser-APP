from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.models import User
from app.schemas.dashboard_schema import DashboardAnalyticsResponse
from app.services.dashboard_service import compute_dashboard_analytics

router = APIRouter()


@router.get("/analytics", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return aggregated analytics for the authenticated user's dashboard."""
    return compute_dashboard_analytics(db=db, user=current_user)
