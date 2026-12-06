import re
from datetime import date
from uuid import UUID, uuid4

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationApiError
from app.models.student import Student
from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.student import StudentCreate, StudentUpdate
from app.models.user import User, UserRole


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
        include_archived: bool = False,
        archived_only: bool = False,
        user: User | None = None,
    ) -> tuple[list[Student], int]:
        items = self.students.list()
        if user is not None:
            items = [item for item in items if self._can_access_student(item, user)]
        if archived_only:
            items = [item for item in items if item.is_archived]
        else:
            items = [item for item in items if include_archived or not item.is_archived]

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

    def get(self, student_id: UUID, user: User | None = None) -> Student:
        student = self.students.get(student_id)
        if not student:
            raise NotFoundError("Student", str(student_id))
        if user is not None:
            self._assert_student_access(student, user)
        return student

    def create(self, payload: StudentCreate, user: User | None = None) -> Student:
        if user is not None:
            self._assert_group_access(payload.group_id, user)
            if user.role == UserRole.curator:
                raise ConflictError("Curators cannot create students")
        self._validate_group(payload.group_id, specialty=payload.specialty)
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
            is_archived=False,
        )
        return self.students.create(student)

    def import_many(self, payloads: list[StudentCreate], user: User) -> list[Student]:
        staged_keys: set[tuple] = set()
        staged_counts: dict[str, int] = {}
        students: list[Student] = []
        for payload in payloads:
            self._assert_group_access(payload.group_id, user)
            if payload.group_id:
                group = self.groups.get(payload.group_id)
                if not group:
                    raise NotFoundError("Group", str(payload.group_id))
                if not self._specialties_match(payload.specialty, group.specialty):
                    raise ConflictError("Student specialty does not match the selected group")
            self._prevent_duplicate(
                payload.last_name,
                payload.first_name,
                payload.middle_name,
                payload.birth_date,
            )
            key = (
                re.sub(r"\s+", " ", payload.last_name).strip().lower(),
                re.sub(r"\s+", " ", payload.first_name).strip().lower(),
                re.sub(r"\s+", " ", payload.middle_name or "").strip().lower(),
                payload.birth_date,
            )
            if key in staged_keys:
                raise ConflictError("The Excel file contains duplicate student records")
            staged_keys.add(key)
            if payload.group_id:
                group_id = str(payload.group_id)
                existing_count = sum(
                    1 for item in self.students.list()
                    if not item.is_archived and str(item.group_id) == group_id
                )
                staged_count = staged_counts.get(group_id, 0)
                if existing_count + staged_count >= self.groups.get(payload.group_id).max_students:
                    raise ConflictError("The target group has reached maximum capacity")
                staged_counts[group_id] = staged_count + 1
            students.append(Student(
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
                is_archived=False,
            ))
        return self.students.create_many(students)

    def update(self, student_id: UUID, payload: StudentUpdate, user: User | None = None) -> Student:
        existing = self.get(student_id, user)
        if user is not None and user.role == UserRole.curator:
            if payload.phone != existing.phone or payload.email != str(existing.email) or payload.address != existing.address:
                pass
            if (
                payload.birth_date != existing.birth_date
                or payload.gender.value != existing.gender
                or payload.last_name != existing.last_name
                or payload.first_name != existing.first_name
                or payload.middle_name != existing.middle_name
                or payload.enrollment_date != existing.enrollment_date
                or payload.specialty != existing.specialty
                or (str(payload.group_id) if payload.group_id else None) != existing.group_id
                or payload.status.value != existing.status
            ):
                raise ConflictError("Curators may edit only phone, email and address")
        self._validate_group(payload.group_id, specialty=payload.specialty, excluded_id=existing.id, user=user)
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

    def delete(self, student_id: UUID, user: User | None = None) -> None:
        student = self.archive(student_id, "Удалён пользователем", user)
        if not student:
            raise NotFoundError("Student", str(student_id))

    def archive(self, student_id: UUID, reason: str | None = None, user: User | None = None) -> Student:
        student = self.get(student_id, user)
        student.is_archived = True
        student.archived_at = date.today()
        student.archive_reason = reason.strip() if reason and reason.strip() else None
        return self.students.update(student)

    def restore(self, student_id: UUID, user: User | None = None) -> Student:
        student = self.get(student_id, user)
        if not student.is_archived:
            return student
        if student.group_id:
            group = self.groups.get(UUID(str(student.group_id)))
            if not group:
                raise ConflictError("Cannot restore student: assigned group no longer exists")
            if not self._specialties_match(student.specialty, group.specialty):
                raise ConflictError("Cannot restore student: specialty does not match the assigned group")
            count = sum(
                1 for item in self.students.list()
                if not item.is_archived and str(item.group_id) == str(group.id)
                and item.id != student.id
            )
            if count >= group.max_students:
                raise ConflictError("Cannot restore student: assigned group has reached maximum capacity")
        student.is_archived = False
        student.archived_at = None
        student.archive_reason = None
        return self.students.update(student)

    def move_to_group(self, student_id: UUID, group_id: UUID | None, user: User | None = None) -> Student:
        student = self.get(student_id, user)
        if user is not None:
            self._assert_group_access(group_id, user)
            if user.role == UserRole.curator:
                raise ConflictError("Curators cannot transfer students")
        if group_id is None:
            student.group_id = None
            return self.students.update(student)
        self._validate_group(group_id, specialty=student.specialty)
        if str(student.group_id) == str(group_id):
            return student
        group = self.groups.get(group_id)
        if group is None:
            raise NotFoundError("Group", str(group_id))
        count = sum(
            1 for item in self.students.list()
            if not item.is_archived and str(item.group_id) == str(group_id)
        )
        if count >= group.max_students:
            raise ConflictError("The target group has reached maximum capacity")
        student.group_id = str(group_id)
        return self.students.update(student)

    def _can_access_student(self, student: Student, user: User) -> bool:
        if user.role == UserRole.admin:
            return True
        if not student.group_id:
            return False
        group = self.groups.get(UUID(str(student.group_id)))
        if not group:
            return False
        if user.role == UserRole.head:
            return bool(user.department_id) and group.department_id == user.department_id
        if user.role == UserRole.curator:
            return bool(user.group_id) and str(group.id) == user.group_id
        return False

    def _assert_student_access(self, student: Student, user: User) -> None:
        if not self._can_access_student(student, user):
            raise ForbiddenError("You do not have access to this student")

    def _assert_group_access(self, group_id: UUID | None, user: User) -> None:
        if user.role == UserRole.admin:
            return
        if group_id is None:
            raise ForbiddenError("This role cannot access students without a group")
        group = self.groups.get(group_id)
        if not group:
            raise NotFoundError("Group", str(group_id))
        if user.role == UserRole.head:
            if not user.department_id or group.department_id != user.department_id:
                raise ForbiddenError("You do not have access to this department")
        elif user.role == UserRole.curator:
            if not user.group_id or str(group.id) != user.group_id:
                raise ForbiddenError("You do not have access to this group")

    def _validate_group(
        self,
        group_id: UUID | None,
        specialty: str | None = None,
        excluded_id: UUID | None = None,
        user: User | None = None,
    ) -> None:
        if user is not None:
            self._assert_group_access(group_id, user)
        if group_id is not None:
            group = self.groups.get(group_id)
            if not group:
                raise NotFoundError("Group", str(group_id))
            if specialty is not None and not self._specialties_match(specialty, group.specialty):
                raise ConflictError("Student specialty does not match the selected group")
            count = sum(
                1
                for item in self.students.list()
                if not item.is_archived
                and str(item.group_id) == str(group_id)
                and item.id != excluded_id
            )
            if count >= group.max_students:
                raise ConflictError("The target group has reached maximum capacity")

    @staticmethod
    def _specialties_match(left: str, right: str) -> bool:
        normalize = lambda value: re.sub(r"\s+", " ", value).strip().lower()
        return normalize(left) == normalize(right)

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
                re.sub(r"\s+", " ", student.last_name).strip().lower() == re.sub(r"\s+", " ", last_name).strip().lower()
                and re.sub(r"\s+", " ", student.first_name).strip().lower() == re.sub(r"\s+", " ", first_name).strip().lower()
                and re.sub(r"\s+", " ", student.middle_name or "").strip().lower() == re.sub(r"\s+", " ", middle_name or "").strip().lower()
                and student.birth_date == birth_date
            ):
                raise ConflictError("A student with the same full name and birth date already exists")
