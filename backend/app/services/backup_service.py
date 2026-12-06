import json
import shutil
import tempfile
import os
from datetime import datetime
from pathlib import Path


class BackupService:
    def __init__(self, backup_dir: Path, source_files: list[Path]):
        self.backup_dir = backup_dir
        self.source_files = source_files
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create(self) -> dict:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        folder = self.backup_dir / timestamp
        while folder.exists():
            timestamp += "-1"
            folder = self.backup_dir / timestamp
        folder.mkdir(parents=True)
        for source in self.source_files:
            shutil.copy2(source, folder / source.name)
        return {"name": folder.name, "path": str(folder), "files": [source.name for source in self.source_files]}

    def list(self) -> list[dict]:
        return [
            {"name": folder.name, "files": sorted(path.name for path in folder.iterdir() if path.is_file())}
            for folder in sorted(self.backup_dir.iterdir(), reverse=True)
            if folder.is_dir()
        ]

    def restore(self, name: str) -> dict:
        folder = (self.backup_dir / name).resolve()
        backup_root = self.backup_dir.resolve()
        if folder.parent != backup_root or not folder.is_dir():
            raise ValueError("Backup not found")
        validated: dict[Path, Path] = {}
        legacy_without_users = False
        for source in self.source_files:
            backup_file = folder / source.name
            if not backup_file.is_file():
                if source.name == "users.json":
                    legacy_without_users = True
                    continue
                raise ValueError(f"Backup is missing {source.name}")
            try:
                data = json.loads(backup_file.read_text(encoding="utf-8"))
                if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
                    raise ValueError("Backup JSON root must be an array of objects")
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in backup file {source.name}: {exc.msg}") from exc
            validated[source] = backup_file

        safety = self.create()
        staged: dict[Path, Path] = {}
        try:
            for source, backup_file in validated.items():
                fd, temp_path = tempfile.mkstemp(
                    prefix=f".restore-{source.name}.",
                    suffix=".tmp",
                    dir=str(source.parent),
                    text=True,
                )
                os.close(fd)
                staged[source] = Path(temp_path)
                shutil.copy2(backup_file, Path(temp_path))
            for source, temp_path in staged.items():
                os.replace(temp_path, source)
        except Exception:
            for temp_path in staged.values():
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise
        return {
            "restored": name,
            "safety_backup": safety["name"],
            "legacy_users_unchanged": legacy_without_users,
        }
