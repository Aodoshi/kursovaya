from datetime import date
from uuid import UUID

from app.core.json_store import JsonStore
from app.models.student import Student


class StudentRepository:
    def __init__(self, store: JsonStore):
        self.store = store

    def list(self) -> list[Student]:
        return [self._to_model(row) for row in self.store.read()]

    def get(self, student_id: UUID) -> Student | None:
        return next((student for student in self.list() if student.id == student_id), None)

    def create(self, student: Student) -> Student:
        rows = self.store.read()
        rows.append(self._to_dict(student))
        self.store.write(rows)
        return student

    def update(self, student: Student) -> Student:
        rows = self.store.read()
        for index, row in enumerate(rows):
            if UUID(str(row["id"])) == student.id:
                rows[index] = self._to_dict(student)
                self.store.write(rows)
                return student
        raise KeyError(str(student.id))

    def delete(self, student_id: UUID) -> bool:
        rows = self.store.read()
        filtered = [row for row in rows if UUID(str(row["id"])) != student_id]
        if len(filtered) == len(rows):
            return False
        self.store.write(filtered)
        return True

    @staticmethod
    def _to_model(row: dict) -> Student:
        return Student(
            id=UUID(str(row["id"])),
            last_name=row["last_name"],
            first_name=row["first_name"],
            middle_name=row.get("middle_name"),
            birth_date=date.fromisoformat(row["birth_date"]),
            gender=row["gender"],
            phone=row["phone"],
            email=row["email"],
            address=row["address"],
            enrollment_date=date.fromisoformat(row["enrollment_date"]),
            specialty=row["specialty"],
            group_id=row.get("group_id"),
            status=row["status"],
        )

    @staticmethod
    def _to_dict(student: Student) -> dict:
        return {
            "id": str(student.id),
            "last_name": student.last_name,
            "first_name": student.first_name,
            "middle_name": student.middle_name,
            "birth_date": student.birth_date.isoformat(),
            "gender": student.gender,
            "phone": student.phone,
            "email": student.email,
            "address": student.address,
            "enrollment_date": student.enrollment_date.isoformat(),
            "specialty": student.specialty,
            "group_id": str(student.group_id) if student.group_id else None,
            "status": student.status,
        }
