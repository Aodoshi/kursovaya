from fastapi import APIRouter, Depends, Header, HTTPException, status
from uuid import uuid4
import os

from app.core.security import (
    USER_REPOSITORY,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.schemas.auth import (
    BootstrapAdminRequest,
    CreateUserRequest,
    LoginRequest,
    TokenResponse,
    UpdateUserRequest,
    UserResponse,
)
from app.core.security import require_roles
from uuid import UUID


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    user = USER_REPOSITORY.get_by_login(payload.login)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid login or password")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(
        id=str(user.id),
        login=user.login,
        full_name=user.full_name,
        role=user.role,
        department_id=user.department_id,
        group_id=user.group_id,
    )


@router.post("/bootstrap-admin", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def bootstrap_admin(payload: BootstrapAdminRequest, x_bootstrap_secret: str | None = Header(default=None)):
    expected = os.getenv("BOOTSTRAP_ADMIN_SECRET")
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Bootstrap is disabled")
    if not x_bootstrap_secret or x_bootstrap_secret != expected:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid bootstrap secret")
    if USER_REPOSITORY.list():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An administrator already exists")
    user = User(
        id=uuid4(),
        login=payload.login.strip().lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=UserRole.admin,
    )
    USER_REPOSITORY.create(user)
    return UserResponse(id=str(user.id), login=user.login, full_name=user.full_name, role=user.role)


@router.get("/users", response_model=list[UserResponse])
def list_users(_: User = Depends(require_roles(UserRole.admin))):
    return [
        UserResponse(
            id=str(user.id),
            login=user.login,
            full_name=user.full_name,
            role=user.role,
            department_id=user.department_id,
            group_id=user.group_id,
        )
        for user in USER_REPOSITORY.list()
    ]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(payload: CreateUserRequest, _: User = Depends(require_roles(UserRole.admin))):
    if USER_REPOSITORY.get_by_login(payload.login):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A user with this login already exists")
    user = User(
        id=uuid4(),
        login=payload.login.strip().lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        department_id=payload.department_id,
        group_id=payload.group_id,
    )
    USER_REPOSITORY.create(user)
    return UserResponse(
        id=str(user.id),
        login=user.login,
        full_name=user.full_name,
        role=user.role,
        department_id=user.department_id,
        group_id=user.group_id,
    )


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: UUID, payload: UpdateUserRequest, _: User = Depends(require_roles(UserRole.admin))):
    user = USER_REPOSITORY.get(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.full_name = payload.full_name
    user.role = payload.role
    user.department_id = payload.department_id
    user.group_id = payload.group_id
    if payload.password:
        user.password_hash = hash_password(payload.password)
    USER_REPOSITORY.update(user)
    return UserResponse(
        id=str(user.id),
        login=user.login,
        full_name=user.full_name,
        role=user.role,
        department_id=user.department_id,
        group_id=user.group_id,
    )


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: UUID, _: User = Depends(require_roles(UserRole.admin))):
    if len(USER_REPOSITORY.list()) <= 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot delete the last user")
    if not USER_REPOSITORY.delete(user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
