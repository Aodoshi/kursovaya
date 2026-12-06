import re
from datetime import date
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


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

    @field_validator("last_name", "first_name", "middle_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = re.sub(r"\s+", " ", value).strip()
        if not value:
            raise ValueError("Name cannot contain only spaces")
        if not re.fullmatch(r"[A-Za-zА-Яа-яЁё\- ]+", value):
            raise ValueError("Name contains digits or invalid special characters")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not re.fullmatch(r"[+\d\s()-]+", value):
            raise ValueError("Phone contains invalid characters")
        digits = re.sub(r"\D", "", value)
        if not 5 <= len(digits) <= 15:
            raise ValueError("Phone number length must be from 5 to 15 digits")
        return re.sub(r"\s+", " ", value).strip()

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Birth date cannot be in the future")
        return value

    @field_validator("enrollment_date")
    @classmethod
    def validate_enrollment_date(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Enrollment date cannot be in the future")
        return value

    @model_validator(mode="after")
    def validate_dates(self) -> "StudentBase":
        if self.enrollment_date < self.birth_date:
            raise ValueError("Enrollment date cannot be earlier than birth date")
        age = self.enrollment_date.year - self.birth_date.year - (
            (self.enrollment_date.month, self.enrollment_date.day)
            < (self.birth_date.month, self.birth_date.day)
        )
        if age < 14:
            raise ValueError("Student must be at least 14 years old at enrollment")
        return self


class StudentCreate(StudentBase):
    pass


class StudentUpdate(StudentBase):
    pass


class StudentResponse(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: UUID
    last_name: str
    first_name: str
    middle_name: str | None = None
    birth_date: date
    gender: str
    phone: str
    email: str
    address: str
    enrollment_date: date
    specialty: str
    group_id: UUID | None = None
    status: str
    is_archived: bool = False
    archived_at: date | None = None
    archive_reason: str | None = None
