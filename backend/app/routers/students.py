from fastapi import APIRouter, HTTPException, Query, status
from uuid import UUID

from app.core.exceptions import ValidationApiError
from app.schemas.student import StudentCreate, StudentResponse, StudentUpdate
from app.schemas.group import MoveStudentRequest
from app.services.student_service import StudentService


router = APIRouter(prefix="/api/students", tags=["students"])


def configure(service: StudentService) -> APIRouter:
    @router.get("")
    def list_students(
        search: str | None = None,
        group_id: str | None = None,
        course: int | None = Query(default=None, ge=1, le=6),
        status_filter: str | None = Query(default=None, alias="status"),
        sort: str = Query(default="name"),
        page: int = Query(default=1, ge=1),
        size: int = Query(default=20, ge=1, le=100),
    ) -> dict:
        allowed_sorts = {"name", "name_desc", "enrollment_date", "enrollment_date_desc"}
        if sort not in allowed_sorts:
            raise ValidationApiError("Invalid sort parameter")
        students, total = service.list(
            search=search,
            group_id=group_id,
            course=course,
            status=status_filter,
            sort=sort,
            page=page,
            size=size,
        )
        return {
            "items": [StudentResponse.model_validate(student, from_attributes=True) for student in students],
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }

    @router.get("/{student_id}", response_model=StudentResponse)
    def get_student(student_id: UUID) -> StudentResponse:
        student = service.get(student_id)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
    def create_student(payload: StudentCreate) -> StudentResponse:
        student = service.create(payload)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.put("/{student_id}", response_model=StudentResponse)
    def update_student(student_id: UUID, payload: StudentUpdate) -> StudentResponse:
        student = service.update(student_id, payload)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_student(student_id: UUID) -> None:
        service.delete(student_id)

    @router.patch("/{student_id}/group", response_model=StudentResponse)
    def move_student(student_id: UUID, payload: MoveStudentRequest) -> StudentResponse:
        student = service.move_to_group(student_id, payload.group_id)
        return StudentResponse.model_validate(student, from_attributes=True)

    return router
