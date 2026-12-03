from uuid import UUID
from fastapi import APIRouter, status

from app.schemas.group import GroupCreate, GroupResponse, GroupUpdate, GroupWithCount
from app.schemas.student import StudentResponse
from app.services.group_service import GroupService


router = APIRouter(prefix="/api/groups", tags=["groups"])


def configure(service: GroupService) -> APIRouter:
    @router.get("", response_model=list[GroupWithCount])
    def list_groups() -> list[dict]:
        return service.list()

    @router.get("/{group_id}", response_model=GroupWithCount)
    def get_group(group_id: UUID) -> dict:
        return service.get(group_id)

    @router.get("/{group_id}/students", response_model=list[StudentResponse])
    def get_group_students(group_id: UUID) -> list[StudentResponse]:
        students = service.students(group_id)
        return [StudentResponse.model_validate(student, from_attributes=True) for student in students]

    @router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
    def create_group(payload: GroupCreate) -> GroupResponse:
        group = service.create(payload)
        return GroupResponse.model_validate(group, from_attributes=True)

    @router.put("/{group_id}", response_model=GroupResponse)
    def update_group(group_id: UUID, payload: GroupUpdate) -> GroupResponse:
        group = service.update(group_id, payload)
        return GroupResponse.model_validate(group, from_attributes=True)

    @router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_group(group_id: UUID) -> None:
        service.delete(group_id)

    return router
