from dataclasses import dataclass
from uuid import UUID


@dataclass
class StudentGroup:
    id: UUID
    name: str
    specialty: str
    course: int
    enrollment_year: int
    max_students: int
    department_id: str | None = None




