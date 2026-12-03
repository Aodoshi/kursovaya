from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_group_capacity_and_student_flow():
    # Reset data for a deterministic test run.
    from app.core.config import GROUPS_FILE, STUDENTS_FILE

    GROUPS_FILE.write_text("[]", encoding="utf-8")
    STUDENTS_FILE.write_text("[]", encoding="utf-8")

    group_response = client.post(
        "/api/groups",
        json={
            "name": "ИС-21",
            "specialty": "Информационные системы",
            "course": 1,
            "enrollment_year": 2026,
            "max_students": 1,
        },
    )
    assert group_response.status_code == 201
    group_id = group_response.json()["id"]

    first = client.post(
        "/api/students",
        json={
            "last_name": "Иванов",
            "first_name": "Иван",
            "middle_name": "Иванович",
            "birth_date": "2007-05-12",
            "gender": "мужской",
            "phone": "+7 (900) 123-45-67",
            "email": "ivan@example.ru",
            "address": "г. Москва",
            "enrollment_date": "2026-09-01",
            "specialty": "Информационные системы",
            "group_id": group_id,
            "status": "обучается",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/students",
        json={
            "last_name": "Петров",
            "first_name": "Петр",
            "middle_name": None,
            "birth_date": "2007-06-12",
            "gender": "мужской",
            "phone": "+7 900 555-55-55",
            "email": "petr@example.ru",
            "address": "г. Москва",
            "enrollment_date": "2026-09-01",
            "specialty": "Информационные системы",
            "group_id": group_id,
            "status": "обучается",
        },
    )
    assert second.status_code == 409

    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["student_count"] == 1

    delete_group = client.delete(f"/api/groups/{group_id}")
    assert delete_group.status_code == 409
