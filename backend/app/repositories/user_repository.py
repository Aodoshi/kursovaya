from uuid import UUID

from app.core.json_store import JsonStore
from app.models.user import User, UserRole


class UserRepository:
    def __init__(self, store: JsonStore):
        self.store = store

    def list(self) -> list[User]:
        return [self._to_model(row) for row in self.store.read()]

    def get(self, user_id: UUID) -> User | None:
        return next((user for user in self.list() if user.id == user_id), None)

    def get_by_login(self, login: str) -> User | None:
        normalized = login.strip().lower()
        return next((user for user in self.list() if user.login.lower() == normalized), None)

    def create(self, user: User) -> User:
        with self.store.transaction() as rows:
            rows.append(self._to_dict(user))
        return user

    def update(self, user: User) -> User:
        with self.store.transaction() as rows:
            for index, row in enumerate(rows):
                if UUID(str(row["id"])) == user.id:
                    rows[index] = self._to_dict(user)
                    return user
        raise KeyError(str(user.id))

    def delete(self, user_id: UUID) -> bool:
        with self.store.transaction() as rows:
            filtered = [row for row in rows if UUID(str(row["id"])) != user_id]
            if len(filtered) == len(rows):
                return False
            rows[:] = filtered
        return True

    @staticmethod
    def _to_model(row: dict) -> User:
        return User(
            id=UUID(str(row["id"])),
            login=row["login"],
            password_hash=row["password_hash"],
            full_name=row["full_name"],
            role=UserRole(row["role"]),
            department_id=row.get("department_id"),
            group_id=row.get("group_id"),
        )

    @staticmethod
    def _to_dict(user: User) -> dict:
        return {
            "id": str(user.id),
            "login": user.login,
            "password_hash": user.password_hash,
            "full_name": user.full_name,
            "role": user.role.value,
            "department_id": user.department_id,
            "group_id": user.group_id,
        }
