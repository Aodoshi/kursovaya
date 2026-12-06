from fastapi import APIRouter, Depends, Query, status
from fastapi import File, UploadFile
from openpyxl import load_workbook
from io import BytesIO
from fastapi.responses import StreamingResponse
import csv
import io
from uuid import UUID

from app.core.exceptions import ValidationApiError
from app.schemas.student import StudentCreate, StudentResponse, StudentUpdate
from app.schemas.group import MoveStudentRequest
from app.services.student_service import StudentService
from app.core.security import get_current_user, require_roles
from app.models.user import UserRole
from app.models.user import User


def configure(service: StudentService) -> APIRouter:
    router = APIRouter(prefix="/api/students", tags=["students"])
    @router.get("")
    def list_students(
        search: str | None = None,
        group_id: str | None = None,
        course: int | None = Query(default=None, ge=1, le=6),
        status_filter: str | None = Query(default=None, alias="status"),
        sort: str = Query(default="name"),
        page: int = Query(default=1, ge=1),
        size: int = Query(default=20, ge=1, le=100),
        include_archived: bool = False,
        archived_only: bool = False,
        user: User = Depends(get_current_user),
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
            include_archived=include_archived,
            archived_only=archived_only,
            user=user,
        )
        return {
            "items": [StudentResponse.model_validate(student, from_attributes=True) for student in students],
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }

    @router.get("/{student_id:uuid}", response_model=StudentResponse)
    def get_student(student_id: UUID, user: User = Depends(get_current_user)) -> StudentResponse:
        student = service.get(student_id, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
    def create_student(payload: StudentCreate, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> StudentResponse:
        student = service.create(payload, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.put("/{student_id}", response_model=StudentResponse)
    def update_student(student_id: UUID, payload: StudentUpdate, user: User = Depends(require_roles(UserRole.admin, UserRole.head, UserRole.curator))) -> StudentResponse:
        student = service.update(student_id, payload, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_student(student_id: UUID, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> None:
        service.delete(student_id, user)

    @router.post("/{student_id}/archive", response_model=StudentResponse)
    def archive_student(student_id: UUID, reason: str | None = None, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> StudentResponse:
        student = service.archive(student_id, reason, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.post("/{student_id}/restore", response_model=StudentResponse)
    def restore_student(student_id: UUID, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> StudentResponse:
        student = service.restore(student_id, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    @router.get("/export/csv")
    def export_csv(
        search: str | None = None,
        group_id: str | None = None,
        course: int | None = Query(default=None, ge=1, le=6),
        status_filter: str | None = Query(default=None, alias="status"),
        sort: str = Query(default="name"),
        include_archived: bool = False,
        user: User = Depends(get_current_user),
    ):
        items, _ = service.list(
            search=search,
            group_id=group_id,
            course=course,
            status=status_filter,
            sort=sort,
            page=1,
            size=100000,
            include_archived=include_archived,
            user=user,
        )
        output = io.StringIO(newline="")
        writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_ALL)
        writer.writerow(["ФИО", "Дата рождения", "Группа", "Статус", "Телефон", "Email"])
        for student in items:
            writer.writerow([
                student.full_name,
                student.birth_date.isoformat(),
                student.group_id or "",
                student.status,
                student.phone,
                student.email,
            ])
        output.seek(0)
        return StreamingResponse(
            iter(["\ufeff", output.getvalue()]),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="students.csv"'},
        )

    @router.post("/import/xlsx")
    def import_xlsx(
        file: UploadFile = File(...),
        user: User = Depends(require_roles(UserRole.admin, UserRole.head)),
    ) -> dict:
        if not file.filename or not file.filename.lower().endswith(".xlsx"):
            raise ValidationApiError("Upload an Excel .xlsx file")
        try:
            workbook = load_workbook(BytesIO(file.file.read()), read_only=True, data_only=True)
        except Exception as exc:
            raise ValidationApiError(f"Cannot read Excel file: {exc}")
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            return {"total": 0, "created": 0, "skipped": 0, "errors": []}
        headers = [str(value).strip() if value is not None else "" for value in rows[0]]
        aliases = {
            "фамилия": "last_name", "last_name": "last_name",
            "имя": "first_name", "first_name": "first_name",
            "отчество": "middle_name", "middle_name": "middle_name",
            "дата рождения": "birth_date", "birth_date": "birth_date",
            "пол": "gender", "gender": "gender",
            "телефон": "phone", "phone": "phone",
            "email": "email", "адрес": "address", "address": "address",
            "дата поступления": "enrollment_date", "enrollment_date": "enrollment_date",
            "специальность": "specialty", "specialty": "specialty",
            "group_id": "group_id", "группа": "group_id",
            "статус": "status", "status": "status",
        }
        indexes = {
            aliases.get(header.lower(), header.lower()): index
            for index, header in enumerate(headers)
            if aliases.get(header.lower(), header.lower())
        }
        required = {"last_name", "first_name", "birth_date", "gender", "phone", "email", "address", "enrollment_date", "specialty"}
        missing = sorted(required - set(indexes))
        if missing:
            raise ValidationApiError("Missing required columns: " + ", ".join(missing))

        data_rows = rows[1:]
        errors: list[dict] = []
        validated: list[StudentCreate] = []
        for row_number, row in enumerate(data_rows, start=2):
            try:
                def value(name: str):
                    index = indexes.get(name)
                    if index is None or index >= len(row):
                        return None
                    result = row[index]
                    if hasattr(result, "isoformat"):
                        return result.isoformat()
                    return result

                payload = StudentCreate.model_validate({
                    "last_name": value("last_name"),
                    "first_name": value("first_name"),
                    "middle_name": value("middle_name"),
                    "birth_date": value("birth_date"),
                    "gender": value("gender"),
                    "phone": str(value("phone")) if value("phone") is not None else None,
                    "email": value("email"),
                    "address": value("address"),
                    "enrollment_date": value("enrollment_date"),
                    "specialty": value("specialty"),
                    "group_id": str(value("group_id")) if value("group_id") not in (None, "") else None,
                    "status": value("status") or "обучается",
                })
                validated.append(payload)
            except Exception as exc:
                errors.append({"row": row_number, "error": str(exc)})

        created = 0
        if errors:
            created = 0
        else:
            try:
                created_students = service.import_many(validated, user)
                created = len(created_students)
            except Exception as exc:
                detail = getattr(exc, "detail", str(exc))
                errors.append({"row": 0, "error": f"Atomic import rejected: {detail}"})

        workbook.close()
        total = len(data_rows)
        return {
            "total": total,
            "created": created,
            "skipped": total - created,
            "errors": errors,
        }

    @router.patch("/{student_id}/group", response_model=StudentResponse)
    def move_student(student_id: UUID, payload: MoveStudentRequest, user: User = Depends(require_roles(UserRole.admin, UserRole.head))) -> StudentResponse:
        student = service.move_to_group(student_id, payload.group_id, user)
        return StudentResponse.model_validate(student, from_attributes=True)

    return router
