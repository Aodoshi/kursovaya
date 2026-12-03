from uuid import UUID, uuid4

from app.core.exceptions import ConflictError, NotFoundError, ValidationApiError
from app.models.student import Student
from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.student import StudentCreate, StudentUpdate


class StudentService:
    def __init__(self, student_repository: StudentRepository, group_repository: GroupRepository):
        self.students = student_repository
        self.groups = group_repository

    def list(
        self,
        search: str | None = None,
        group_id: str | None = None,
        course: int | None = None,
        status: str | None = None,
        sort: str = "name",
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Student], int]:
        items = self.students.list()

        if search:
            query = search.strip().lower()
            items = [item for item in items if query in item.full_name.lower()]
        if group_id:
            items = [item for item in items if str(item.group_id) == group_id]
        if status:
            items = [item for item in items if item.status == status]
        if course:
            group_ids = {
                str(group.id)
                for group in self.groups.list()
                if group.course == course
            }
            items = [item for item in items if str(item.group_id) in group_ids]

        if sort == "name_desc":
            items.sort(key=lambda item: item.full_name, reverse=True)
        elif sort == "enrollment_date":
            items.sort(key=lambda item: item.enrollment_date)
        elif sort == "enrollment_date_desc":
            items.sort(key=lambda item: item.enrollment_date, reverse=True)
        else:
            items.sort(key=lambda item: item.full_name)

        total = len(items)
        start = (page - 1) * size
        return items[start:start + size], total

    def get(self, student_id: UUID) -> Student:
        student = self.students.get(student_id)
        if not student:
            raise NotFoundError("Student", str(student_id))
        return student

    def create(self, payload: StudentCreate) -> Student:
        self._validate_group(payload.group_id)
        self._prevent_duplicate(payload.last_name, payload.first_name, payload.middle_name, payload.birth_date)
        student = Student(
            id=uuid4(),
            last_name=payload.last_name,
            first_name=payload.first_name,
            middle_name=payload.middle_name,
            birth_date=payload.birth_date,
            gender=payload.gender.value,
            phone=payload.phone,
            email=str(payload.email),
            address=payload.address,
            enrollment_date=payload.enrollment_date,
            specialty=payload.specialty,
            group_id=str(payload.group_id) if payload.group_id else None,
            status=payload.status.value,
        )
        return self.students.create(student)

    def update(self, student_id: UUID, payload: StudentUpdate) -> Student:
        existing = self.get(student_id)
        self._validate_group(payload.group_id, excluded_id=existing.id)
        self._prevent_duplicate(
            payload.last_name,
            payload.first_name,
            payload.middle_name,
            payload.birth_date,
            excluded_id=existing.id,
        )
        existing.last_name = payload.last_name
        existing.first_name = payload.first_name
        existing.middle_name = payload.middle_name
        existing.birth_date = payload.birth_date
        existing.gender = payload.gender.value
        existing.phone = payload.phone
        existing.email = str(payload.email)
        existing.address = payload.address
        existing.enrollment_date = payload.enrollment_date
        existing.specialty = payload.specialty
        existing.group_id = str(payload.group_id) if payload.group_id else None
        existing.status = payload.status.value
        return self.students.update(existing)

    def delete(self, student_id: UUID) -> None:
        self.get(student_id)
        if not self.students.delete(student_id):
            raise NotFoundError("Student", str(student_id))

    def move_to_group(self, student_id: UUID, group_id: UUID | None) -> Student:
        student = self.get(student_id)
        if group_id is None:
            student.group_id = None
            return self.students.update(student)
        self._validate_group(group_id)
        if str(student.group_id) == str(group_id):
            return student
        group = self.groups.get(group_id)
        if group is None:
            raise NotFoundError("Group", str(group_id))
        count = sum(1 for item in self.students.list() if str(item.group_id) == str(group_id))
        if count >= group.max_students:
            raise ConflictError("The target group has reached maximum capacity")
        student.group_id = str(group_id)
        return self.students.update(student)

    def _validate_group(self, group_id: UUID | None, excluded_id: UUID | None = None) -> None:
        if group_id is not None:
            group = self.groups.get(group_id)
            if not group:
                raise NotFoundError("Group", str(group_id))
            count = sum(
                1
                for item in self.students.list()
                if str(item.group_id) == str(group_id) and item.id != excluded_id
            )
            if count >= group.max_students:
                raise ConflictError("The target group has reached maximum capacity")

    def _prevent_duplicate(
        self,
        last_name: str,
        first_name: str,
        middle_name: str | None,
        birth_date,
        excluded_id: UUID | None = None,
    ) -> None:
        for student in self.students.list():
            if excluded_id and student.id == excluded_id:
                continue
            if (
                student.last_name.lower() == last_name.lower()
                and student.first_name.lower() == first_name.lower()
                and (student.middle_name or "").lower() == (middle_name or "").lower()
                and student.birth_date == birth_date
            ):
                raise ConflictError("A student with the same full name and birth date already exists")
