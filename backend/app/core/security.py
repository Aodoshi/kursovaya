import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import binascii
from datetime import timedelta
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status

from app.core.config import USERS_FILE
from app.core.json_store import JsonStore
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository


JWT_SECRET = os.getenv("JWT_SECRET", "development-only-change-me")
JWT_ALGORITHM = "HS256"
USER_REPOSITORY = UserRepository(JsonStore(USERS_FILE))


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000)
    return f"pbkdf2_sha256${salt}${base64.b64encode(digest).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt, digest = encoded.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000)
        return hmac.compare_digest(base64.b64encode(actual).decode(), digest)
    except (ValueError, UnicodeDecodeError):
        return False


def _b64(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def create_access_token(user_id: UUID) -> str:
    now = int(time.time())
    header = _b64({"alg": JWT_ALGORITHM, "typ": "JWT"})
    payload = _b64({"sub": str(user_id), "iat": now, "exp": now + int(timedelta(hours=8).total_seconds())})
    signing_input = f"{header}.{payload}".encode()
    signature = hmac.new(JWT_SECRET.encode(), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def get_current_user(authorization: str | None = Header(default=None)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        header, payload, signature = token.split(".")
        header_data = json.loads(base64.urlsafe_b64decode(header + "=" * (-len(header) % 4)))
        if header_data.get("alg") != JWT_ALGORITHM:
            raise ValueError
        signing_input = f"{header}.{payload}".encode()
        actual = hmac.new(JWT_SECRET.encode(), signing_input, hashlib.sha256).digest()
        expected = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
        if not hmac.compare_digest(actual, expected):
            raise ValueError
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if int(data["exp"]) < int(time.time()):
            raise ValueError
        user = USER_REPOSITORY.get(UUID(str(data["sub"])))
        if not user:
            raise ValueError
        return user
    except (ValueError, KeyError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


def require_roles(*roles: UserRole):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return dependency
