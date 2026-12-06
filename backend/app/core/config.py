from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STUDENTS_FILE = DATA_DIR / "students.json"
GROUPS_FILE = DATA_DIR / "groups.json"
USERS_FILE = DATA_DIR / "users.json"
BACKUPS_DIR = DATA_DIR / "backups"
DEFAULT_CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
