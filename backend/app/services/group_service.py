from uuid import UUID, uuid4

from app.core.exceptions import ConflictError, NotFoundError
from app.models.group import StudentGroup
from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.group import GroupCreate, GroupUpdate


class GroupService:
    def __init__(self, group_repository: GroupRepository, student_repository: StudentRepository):
        self.groups = group_repository
        self.students = student_repository

    def list(self) -> list[dict]:
        return [
            {
                "id": str(group.id),
                "name": group.name,
                "specialty": group.specialty,
                "course": group.course,
                "enrollment_year": group.enrollment_year,
                "max_students": group.max_students,
                "student_count": self._count(group.id),
            }
            for group in self.groups.list()
        ]

    def get(self, group_id: UUID) -> dict:
        group = self.groups.get(group_id)
        if not group:
            raise NotFoundError("Group", str(group_id))
        return {
            "id": str(group.id),
            "name": group.name,
            "specialty": group.specialty,
            "course": group.course,
            "enrollment_year": group.enrollment_year,
            "max_students": group.max_students,
            "student_count": self._count(group.id),
        }

    def create(self, payload: GroupCreate) -> StudentGroup:
        self._prevent_duplicate_name(payload.name)
        group = StudentGroup(
            id=uuid4(),
            name=payload.name,
            specialty=payload.specialty,
            course=payload.course,
            enrollment_year=payload.enrollment_year,
            max_students=payload.max_students,
        )
        return self.groups.create(group)

    def update(self, group_id: UUID, payload: GroupUpdate) -> StudentGroup:
        existing = self.groups.get(group_id)
        if not existing:
            raise NotFoundError("Group", str(group_id))
        self._prevent_duplicate_name(payload.name, excluded_id=group_id)
        count = self._count(group_id)
        if payload.max_students < count:
            raise ConflictError("Maximum capacity cannot be lower than the current student count")
        existing.name = payload.name
        existing.specialty = payload.specialty
        existing.course = payload.course
        existing.enrollment_year = payload.enrollment_year
        existing.max_students = payload.max_students
        return self.groups.update(existing)

    def delete(self, group_id: UUID) -> None:
        if not self.groups.get(group_id):
            raise NotFoundError("Group", str(group_id))
        if self._count(group_id):
            raise ConflictError("Cannot delete a group that contains students")
        if not self.groups.delete(group_id):
            raise NotFoundError("Group", str(group_id))

    def students(self, group_id: UUID) -> list:
        if not self.groups.get(group_id):
            raise NotFoundError("Group", str(group_id))
        return [student for student in self.students.list() if str(student.group_id) == str(group_id)]

    def _count(self, group_id: UUID) -> int:
        return sum(1 for student in self.students.list() if str(student.group_id) == str(group_id))

    def _prevent_duplicate_name(self, name: str, excluded_id: UUID | None = None) -> None:
        for group in self.groups.list():
            if excluded_id and group.id == excluded_id:
                continue
            if group.name.lower() == name.lower():
                raise ConflictError("A group with this name already exists")
