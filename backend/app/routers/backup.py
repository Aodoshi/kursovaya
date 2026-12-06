from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.config import BACKUPS_DIR, GROUPS_FILE, STUDENTS_FILE, USERS_FILE
from app.core.security import require_roles
from app.models.user import UserRole
from app.services.backup_service import BackupService


router = APIRouter(prefix="/api/backups", tags=["backups"])


class RestoreRequest(BaseModel):
    name: str


def configure(service: BackupService) -> APIRouter:
    @router.get("")
    def list_backups(_: object = Depends(require_roles(UserRole.admin))):
        return service.list()

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_backup(_: object = Depends(require_roles(UserRole.admin))):
        return service.create()

    @router.post("/restore")
    def restore_backup(payload: RestoreRequest, _: object = Depends(require_roles(UserRole.admin))):
        try:
            return service.restore(payload.name)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return router
