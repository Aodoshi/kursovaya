from uuid import UUID, uuid4

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.group import StudentGroup
from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.group import GroupCreate, GroupUpdate
from app.models.user import User, UserRole


class GroupService:
    def __init__(self, group_repository: GroupRepository, student_repository: StudentRepository):
        self.groups = group_repository
        self.student_repository = student_repository

    def list(self, user: User | None = None) -> list[dict]:
        return [
            {
                "id": str(group.id),
                "name": group.name,
                "specialty": group.specialty,
                "course": group.course,
                "enrollment_year": group.enrollment_year,
                "max_students": group.max_students,
                "student_count": self._count(group.id),
                "department_id": group.department_id,
            }
            for group in self.groups.list()
            if user is None or self._can_access_group(group, user)
        ]

    def get(self, group_id: UUID, user: User | None = None) -> dict:
        group = self.groups.get(group_id)
        if not group:
            raise NotFoundError("Group", str(group_id))
        if user is not None:
            self._assert_group_access(group, user)
        return {
            "id": str(group.id),
            "name": group.name,
            "specialty": group.specialty,
            "course": group.course,
            "enrollment_year": group.enrollment_year,
            "max_students": group.max_students,
            "student_count": self._count(group.id),
            "department_id": group.department_id,
        }

    def create(self, payload: GroupCreate, user: User | None = None) -> StudentGroup:
        self._prevent_duplicate_name(payload.name)
        if user is not None:
            if user.role == UserRole.curator:
                raise ConflictError("Curators cannot create groups")
            if user.role == UserRole.head:
                if not user.department_id or payload.department_id != user.department_id:
                    raise ConflictError("A head may create groups only in their department")
        group = StudentGroup(
            id=uuid4(),
            name=payload.name,
            specialty=payload.specialty,
            course=payload.course,
            enrollment_year=payload.enrollment_year,
            max_students=payload.max_students,
            department_id=payload.department_id,
        )
        return self.groups.create(group)

    def update(self, group_id: UUID, payload: GroupUpdate, user: User | None = None) -> StudentGroup:
        existing = self.groups.get(group_id)
        if not existing:
            raise NotFoundError("Group", str(group_id))
        if user is not None:
            self._assert_group_access(existing, user)
            if user.role == UserRole.curator:
                raise ConflictError("Curators cannot edit groups")
            if user.role == UserRole.head and payload.department_id != existing.department_id:
                raise ConflictError("A head cannot change the department of a group")
        self._prevent_duplicate_name(payload.name, excluded_id=group_id)
        count = self._count(group_id)
        if payload.max_students < count:
            raise ConflictError("Maximum capacity cannot be lower than the current student count")
        existing.name = payload.name
        existing.specialty = payload.specialty
        if payload.specialty.strip().lower() != existing.specialty.strip().lower():
            mismatch = [
                student for student in self.student_repository.list()
                if not student.is_archived
                and str(student.group_id) == str(group_id)
                and student.specialty.strip().lower() != payload.specialty.strip().lower()
            ]
            if mismatch:
                raise ConflictError("Cannot change specialty: the group contains students with another specialty")
        existing.course = payload.course
        existing.enrollment_year = payload.enrollment_year
        existing.max_students = payload.max_students
        existing.department_id = payload.department_id
        return self.groups.update(existing)

    def delete(self, group_id: UUID, user: User | None = None) -> None:
        existing = self.groups.get(group_id)
        if not existing:
            raise NotFoundError("Group", str(group_id))
        if user is not None:
            self._assert_group_access(existing, user)
            if user.role != UserRole.admin:
                raise ConflictError("Only administrators can delete groups")
        if self._count(group_id):
            raise ConflictError("Cannot delete a group that contains students")
        if not self.groups.delete(group_id):
            raise NotFoundError("Group", str(group_id))

    def students(self, group_id: UUID, user: User | None = None) -> list:
        group = self.groups.get(group_id)
        if not group:
            raise NotFoundError("Group", str(group_id))
        if user is not None:
            self._assert_group_access(group, user)
        return [
            student for student in self.student_repository.list()
            if not student.is_archived and str(student.group_id) == str(group_id)
        ]

    def _count(self, group_id: UUID) -> int:
        return sum(
            1 for student in self.student_repository.list()
            if not student.is_archived and str(student.group_id) == str(group_id)
        )

    def _prevent_duplicate_name(self, name: str, excluded_id: UUID | None = None) -> None:
        for group in self.groups.list():
            if excluded_id and group.id == excluded_id:
                continue
            if " ".join(group.name.split()).lower() == " ".join(name.split()).lower():
                raise ConflictError("A group with this name already exists")

    @staticmethod
    def _can_access_group(group: StudentGroup, user: User) -> bool:
        if user.role == UserRole.admin:
            return True
        if user.role == UserRole.head:
            return bool(user.department_id) and group.department_id == user.department_id
        if user.role == UserRole.curator:
            return bool(user.group_id) and str(group.id) == user.group_id
        return False

    def _assert_group_access(self, group: StudentGroup, user: User) -> None:
        if not self._can_access_group(group, user):
            raise ForbiddenError("You do not have access to this group")
