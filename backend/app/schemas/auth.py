from pydantic import BaseModel, Field

from app.models.user import UserRole


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    login: str
    full_name: str
    role: UserRole
    department_id: str | None = None
    group_id: str | None = None


class BootstrapAdminRequest(BaseModel):
    login: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=200)
    full_name: str = Field(min_length=1, max_length=200)


class CreateUserRequest(BaseModel):
    login: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=200)
    full_name: str = Field(min_length=1, max_length=200)
    role: UserRole
    department_id: str | None = None
    group_id: str | None = None


class UpdateUserRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    role: UserRole
    department_id: str | None = None
    group_id: str | None = None
    password: str | None = Field(default=None, min_length=6, max_length=200)
