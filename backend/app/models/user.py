from dataclasses import dataclass
from enum import Enum
from uuid import UUID


class UserRole(str, Enum):
    admin = "администратор"
    head = "заведующий"
    curator = "куратор"


@dataclass
class User:
    id: UUID
    login: str
    password_hash: str
    full_name: str
    role: UserRole
    department_id: str | None = None
    group_id: str | None = None
