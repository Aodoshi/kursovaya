from fastapi import APIRouter, Depends

from app.services.dashboard_service import DashboardService
from app.core.security import get_current_user
from app.models.user import User


def configure(service: DashboardService) -> APIRouter:
    router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])
    @router.get("")
    def get_dashboard(user: User = Depends(get_current_user)) -> dict:
        return service.get(user)

    return router
