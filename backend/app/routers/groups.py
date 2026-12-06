from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.schemas.group import GroupCreate, GroupResponse, GroupUpdate, GroupWithCount
from app.schemas.student import StudentResponse
from app.services.group_service import GroupService
from app.core.security import require_roles
from app.models.user import UserRole
from app.models.user import User
from app.core.security import get_current_user


def configure(service: GroupService) -> APIRouter:
    router = APIRouter(prefix="/api/groups", tags=["groups"])
    @router.get("", response_model=list[GroupWithCount])
    def list_groups(user: User = Depends(get_current_user)) -> list[dict]:
        return service.list(user)

    @router.get("/{group_id}", response_model=GroupWithCount)
    def get_group(group_id: UUID, user: User = Depends(get_current_user)) -> dict:
        return service.get(group_id, user)

    @router.get("/{group_id}/students", response_model=list[StudentResponse])
    def get_group_students(group_id: UUID, user: User = Depends(get_current_user)) -> list[StudentResponse]:
        students = service.students(group_id, user)
        return [StudentResponse.model_validate(student, from_attributes=True) for student in students]

    @router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
    def create_group(payload: GroupCreate, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> GroupResponse:
        group = service.create(payload, user)
        return GroupResponse.model_validate(group, from_attributes=True)

    @router.put("/{group_id}", response_model=GroupResponse)
    def update_group(group_id: UUID, payload: GroupUpdate, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> GroupResponse:
        group = service.update(group_id, payload, user)
        return GroupResponse.model_validate(group, from_attributes=True)

    @router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_group(group_id: UUID, user: User = Depends(require_roles(UserRole.admin))) -> None:
        service.delete(group_id, user)

    return router
