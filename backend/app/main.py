from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import DEFAULT_CORS_ORIGINS, GROUPS_FILE, STUDENTS_FILE
from app.core.json_store import JsonStore
from app.repositories.group_repository import GroupRepository
from app.repositories.student_repository import StudentRepository
from app.routers import dashboard, groups, students
from app.services.dashboard_service import DashboardService
from app.services.group_service import GroupService
from app.services.student_service import StudentService


def create_app() -> FastAPI:
    app = FastAPI(title="Student Management System", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=DEFAULT_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    student_repository = StudentRepository(JsonStore(STUDENTS_FILE))
    group_repository = GroupRepository(JsonStore(GROUPS_FILE))
    student_service = StudentService(student_repository, group_repository)
    group_service = GroupService(group_repository, student_repository)
    dashboard_service = DashboardService(student_repository, group_repository)

    app.include_router(students.configure(student_service))
    app.include_router(groups.configure(group_service))
    app.include_router(dashboard.configure(dashboard_service))

    @app.exception_handler(RuntimeError)
    async def runtime_error_handler(_: Request, exc: RuntimeError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": str(exc)})

    return app


app = create_app()
