from fastapi import APIRouter

from app.services.dashboard_service import DashboardService


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def configure(service: DashboardService) -> APIRouter:
    @router.get("")
    def get_dashboard() -> dict:
        return service.get()

    return router
