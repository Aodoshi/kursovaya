from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class GroupBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=50)
    specialty: str = Field(min_length=1, max_length=200)
    course: int = Field(ge=1, le=6)
    enrollment_year: int = Field(ge=2000, le=2100)
    max_students: int = Field(ge=1, le=500)


class GroupCreate(GroupBase):
    pass


class GroupUpdate(GroupBase):
    pass


class GroupResponse(GroupBase):
    id: UUID


class GroupWithCount(GroupResponse):
    student_count: int


class MoveStudentRequest(BaseModel):
    group_id: UUID | None
