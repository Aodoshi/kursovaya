import re
from datetime import date
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class StudentStatus(str, Enum):
    studying = "обучается"
    expelled = "отчислен"
    leave = "академический отпуск"
    graduate = "выпускник"


class Gender(str, Enum):
    male = "мужской"
    female = "женский"


class StudentBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    birth_date: date
    gender: Gender
    phone: str = Field(min_length=5, max_length=30)
    email: EmailStr
    address: str = Field(min_length=1, max_length=300)
    enrollment_date: date
    specialty: str = Field(min_length=1, max_length=200)
    group_id: UUID | None = None
    status: StudentStatus = StudentStatus.studying

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not re.fullmatch(r"[+\d\s()-]+", value):
            raise ValueError("Phone contains invalid characters")
        return value

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if value >= date.today():
            raise ValueError("Birth date must be before today")
        return value


class StudentCreate(StudentBase):
    pass


class StudentUpdate(StudentBase):
    pass


class StudentResponse(StudentBase):
    id: UUID
