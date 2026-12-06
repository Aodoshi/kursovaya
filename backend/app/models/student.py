from dataclasses import dataclass
from datetime import date
from uuid import UUID


@dataclass
class Student:
    id: UUID
    last_name: str
    first_name: str
    middle_name: str | None
    birth_date: date
    gender: str
    phone: str
    email: str
    address: str
    enrollment_date: date
    specialty: str
    group_id: str | None
    status: str
    is_archived: bool = False
    archived_at: date | None = None
    archive_reason: str | None = None

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.last_name, self.first_name, self.middle_name) if part)





