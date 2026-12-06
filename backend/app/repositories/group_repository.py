from uuid import UUID

from app.core.json_store import JsonStore
from app.models.group import StudentGroup


class GroupRepository:
    def __init__(self, store: JsonStore):
        self.store = store

    def list(self) -> list[StudentGroup]:
        return [self._to_model(row) for row in self.store.read()]

    def get(self, group_id: UUID) -> StudentGroup | None:
        return next((group for group in self.list() if group.id == group_id), None)

    def create(self, group: StudentGroup) -> StudentGroup:
        with self.store.transaction() as rows:
            rows.append(self._to_dict(group))
        return group

    def update(self, group: StudentGroup) -> StudentGroup:
        with self.store.transaction() as rows:
            for index, row in enumerate(rows):
                if UUID(str(row["id"])) == group.id:
                    rows[index] = self._to_dict(group)
                    return group
        raise KeyError(str(group.id))

    def delete(self, group_id: UUID) -> bool:
        with self.store.transaction() as rows:
            filtered = [row for row in rows if UUID(str(row["id"])) != group_id]
            if len(filtered) == len(rows):
                return False
            rows[:] = filtered
        return True

    @staticmethod
    def _to_model(row: dict) -> StudentGroup:
        return StudentGroup(
            id=UUID(str(row["id"])),
            name=row["name"],
            specialty=row["specialty"],
            course=int(row["course"]),
            enrollment_year=int(row["enrollment_year"]),
            max_students=int(row["max_students"]),
            department_id=row.get("department_id"),
        )

    @staticmethod
    def _to_dict(group: StudentGroup) -> dict:
        return {
            "id": str(group.id),
            "name": group.name,
            "specialty": group.specialty,
            "course": group.course,
            "enrollment_year": group.enrollment_year,
            "max_students": group.max_students,
            "department_id": group.department_id,
        }
