import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from contextlib import contextmanager
from typing import Iterator, TypeVar


T = TypeVar("T")


class JsonStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._lock = RLock()
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self.file_path.write_text("[]", encoding="utf-8")

    def read(self) -> list[dict]:
        with self._lock:
            try:
                with self.file_path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
                if not isinstance(data, list):
                    raise ValueError("JSON root must be a list")
                if not all(isinstance(row, dict) for row in data):
                    raise ValueError("JSON array must contain only objects")
                return data
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Corrupted JSON data in {self.file_path.name}: {exc.msg}") from exc
            except OSError as exc:
                raise RuntimeError(f"Unable to read {self.file_path.name}: {exc}") from exc
            except ValueError as exc:
                if str(exc).startswith("JSON root") or str(exc).startswith("JSON array"):
                    raise RuntimeError(f"Invalid JSON structure in {self.file_path.name}: {exc}") from exc
                raise

    def write(self, data: list[dict]) -> None:
        with self._lock:
            fd, temp_path = tempfile.mkstemp(
                prefix=f".{self.file_path.name}.",
                suffix=".tmp",
                dir=str(self.file_path.parent),
                text=True,
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as file:
                    json.dump(data, file, ensure_ascii=False, indent=2)
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temp_path, self.file_path)
            except OSError as exc:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise RuntimeError(f"Unable to save {self.file_path.name}: {exc}") from exc

    @contextmanager
    def transaction(self) -> Iterator[list[dict]]:
        """Lock the complete read-modify-write sequence inside this process."""
        with self._lock:
            rows = self.read()
            yield rows
            self.write(rows)
