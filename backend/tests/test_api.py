import os
import tempfile
from pathlib import Path
import pytest
import json
from openpyxl import Workbook

from fastapi.testclient import TestClient

from app.main import create_app
from app.core.security import USER_REPOSITORY
from app.services.backup_service import BackupService


@pytest.fixture(autouse=True)
def restore_user_store_path():
    original = USER_REPOSITORY.store.file_path
    yield
    USER_REPOSITORY.store.file_path = original


def make_client(tmp_path: Path) -> tuple[TestClient, dict]:
    students = tmp_path / "students.json"
    groups = tmp_path / "groups.json"
    users = tmp_path / "users.json"
    students.write_text("[]", encoding="utf-8")
    groups.write_text("[]", encoding="utf-8")
    users.write_text("[]", encoding="utf-8")
    os.environ["BOOTSTRAP_ADMIN_SECRET"] = "test-bootstrap-secret"
    users_store = USER_REPOSITORY.store
    users_store.file_path = tmp_path / "users.json"
    users_store.file_path.write_text("[]", encoding="utf-8")
    client = TestClient(create_app(students, groups, users, tmp_path / "backups"))
    bootstrap = client.post(
        "/api/auth/bootstrap-admin",
        headers={"X-Bootstrap-Secret": "test-bootstrap-secret"},
        json={"login": "admin", "password": "test-password", "full_name": "Test Admin"},
    )
    assert bootstrap.status_code == 201
    login = client.post("/api/auth/login", json={"login": "admin", "password": "test-password"})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return client, headers


def test_group_capacity_student_flow(tmp_path):
    client, headers = make_client(tmp_path)
    group_response = client.post(
        "/api/groups",
        headers=headers,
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
        headers=headers,
        json={
            "last_name": "Иванов", "first_name": "Иван", "middle_name": "Иванович",
            "birth_date": "2007-05-12", "gender": "мужской", "phone": "+7 (900) 123-45-67",
            "email": "ivan@example.ru", "address": "г. Москва",
            "enrollment_date": "2026-09-01", "specialty": "Информационные системы",
            "group_id": group_id, "status": "обучается",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/students",
        headers=headers,
        json={
            "last_name": "Петров", "first_name": "Петр", "middle_name": None,
            "birth_date": "2007-06-12", "gender": "мужской", "phone": "+7 900 555-55-55",
            "email": "petr@example.ru", "address": "г. Москва",
            "enrollment_date": "2026-09-01", "specialty": "Информационные системы",
            "group_id": group_id, "status": "обучается",
        },
    )
    assert second.status_code == 409

    dashboard = client.get("/api/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["student_count"] == 1

    delete_group = client.delete(f"/api/groups/{group_id}", headers=headers)
    assert delete_group.status_code == 409


def test_duplicate_and_name_validation(tmp_path):
    client, headers = make_client(tmp_path)
    invalid = client.post(
        "/api/students",
        headers=headers,
        json={
            "last_name": "Иванов2", "first_name": "Иван", "middle_name": None,
            "birth_date": "2007-05-12", "gender": "мужской", "phone": "12345",
            "email": "bad@", "address": "Москва", "enrollment_date": "2026-09-01",
            "specialty": "ИС", "group_id": None, "status": "обучается",
        },
    )
    assert invalid.status_code == 422


def login(client, login_name, password):
    response = client.post("/api/auth/login", json={"login": login_name, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_private_routes_and_role_isolation(tmp_path):
    client, admin_headers = make_client(tmp_path)

    no_token = client.get("/api/students")
    assert no_token.status_code == 401

    invalid_token = client.get("/api/students", headers={"Authorization": "Bearer invalid.token.value"})
    assert invalid_token.status_code == 401

    dep1 = client.post("/api/groups", headers=admin_headers, json={
        "name": "ИС-11",
        "specialty": "Информационные системы",
        "course": 1,
        "enrollment_year": 2026,
        "max_students": 20,
        "department_id": "dep-1",
    })
    assert dep1.status_code == 201
    group1_id = dep1.json()["id"]

    dep2 = client.post("/api/groups", headers=admin_headers, json={
        "name": "ИС-21",
        "specialty": "Информационные системы",
        "course": 2,
        "enrollment_year": 2026,
        "max_students": 20,
        "department_id": "dep-2",
    })
    assert dep2.status_code == 201
    group2_id = dep2.json()["id"]

    head_create = client.post("/api/auth/users", headers=admin_headers, json={
        "login": "head1",
        "password": "head-password",
        "full_name": "Заведующий 1",
        "role": "заведующий",
        "department_id": "dep-1",
    })
    assert head_create.status_code == 201

    curator_create = client.post("/api/auth/users", headers=admin_headers, json={
        "login": "curator1",
        "password": "curator-password",
        "full_name": "Куратор 1",
        "role": "куратор",
        "department_id": "dep-1",
        "group_id": group1_id,
    })
    assert curator_create.status_code == 201

    student1 = client.post("/api/students", headers=admin_headers, json={
        "last_name": "Петров",
        "first_name": "Петр",
        "middle_name": None,
        "birth_date": "2008-01-10",
        "gender": "мужской",
        "phone": "+7 900 111-22-33",
        "email": "petrov@example.ru",
        "address": "Москва",
        "enrollment_date": "2026-09-01",
        "specialty": "Информационные системы",
        "group_id": group1_id,
        "status": "обучается",
    })
    assert student1.status_code == 201

    student2 = client.post("/api/students", headers=admin_headers, json={
        "last_name": "Сидоров",
        "first_name": "Сергей",
        "middle_name": None,
        "birth_date": "2008-02-10",
        "gender": "мужской",
        "phone": "+7 900 222-33-44",
        "email": "sidorov@example.ru",
        "address": "Москва",
        "enrollment_date": "2026-09-01",
        "specialty": "Информационные системы",
        "group_id": group2_id,
        "status": "обучается",
    })
    assert student2.status_code == 201

    head_headers = login(client, "head1", "head-password")
    head_list = client.get("/api/students", headers=head_headers)
    assert head_list.status_code == 200
    assert head_list.json()["total"] == 1
    assert client.get(f"/api/students/{student2.json()['id']}", headers=head_headers).status_code == 403

    foreign_move = client.patch(
        f"/api/students/{student1.json()['id']}/group",
        headers=head_headers,
        json={"group_id": group2_id},
    )
    assert foreign_move.status_code == 403

    curator_headers = login(client, "curator1", "curator-password")
    curator_list = client.get("/api/students", headers=curator_headers)
    assert curator_list.status_code == 200
    assert curator_list.json()["total"] == 1
    assert client.get(f"/api/students/{student2.json()['id']}", headers=curator_headers).status_code == 403

    backup = client.get("/api/backups", headers=curator_headers)
    assert backup.status_code == 403


def test_old_student_names_do_not_break_list(tmp_path):
    client, headers = make_client(tmp_path)
    students_file = tmp_path / "students.json"
    students_file.write_text(json.dumps([{
        "id": "11111111-1111-1111-1111-111111111111",
        "last_name": "Тест2",
        "first_name": "Иван2",
        "middle_name": "Иван2тест",
        "birth_date": "2007-05-12",
        "gender": "мужской",
        "phone": "12345",
        "email": "test@example.ru",
        "address": "Москва",
        "enrollment_date": "2026-09-01",
        "specialty": "ИС",
        "group_id": None,
        "status": "обучается",
        "is_archived": False,
        "archived_at": None,
        "archive_reason": None,
    }]), encoding="utf-8")

    response = client.get("/api/students", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_excel_atomic_import(tmp_path):
    client, headers = make_client(tmp_path)
    group = client.post("/api/groups", headers=headers, json={
        "name": "ИС-31",
        "specialty": "ИС",
        "course": 3,
        "enrollment_year": 2026,
        "max_students": 1,
        "department_id": None,
    })
    assert group.status_code == 201
    group_id = group.json()["id"]

    workbook = Workbook()
    sheet = workbook.active
    sheet.append([
        "Фамилия", "Имя", "Отчество", "Дата рождения", "Пол",
        "Телефон", "Email", "Адрес", "Дата поступления",
        "Специальность", "Группа", "Статус",
    ])
    sheet.append([
        "Иванов", "Иван", None, "2007-05-12", "мужской",
        "+7 900 123-45-67", "ivan@example.ru", "Москва", "2026-09-01",
        "ИС", group_id, "обучается",
    ])
    excel_path = tmp_path / "mixed.xlsx"
    workbook.save(excel_path)

    response = client.post(
        "/api/students/import/xlsx",
        headers=headers,
        files={"file": (excel_path.name, excel_path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert response.status_code == 200
    assert response.json()["created"] == 1

    workbook = Workbook()
    sheet = workbook.active
    sheet.append([
        "Фамилия", "Имя", "Отчество", "Дата рождения", "Пол",
        "Телефон", "Email", "Адрес", "Дата поступления",
        "Специальность", "Группа", "Статус",
    ])
    sheet.append([
        "Петров", "Петр", None, "2007-05-12", "мужской",
        "+7 900 111-22-33", "petr@example.ru", "Москва", "2026-09-01",
        "ИС", group_id, "обучается",
    ])
    sheet.append([
        "Сидоров", "Сергей", None, "2030-01-01", "мужской",
        "12345", "bad@", "Москва", "2026-09-01",
        "ИС", "11111111-1111-1111-1111-111111111111", "обучается",
    ])
    excel_path = tmp_path / "invalid.xlsx"
    workbook.save(excel_path)
    before = json.loads((tmp_path / "students.json").read_text(encoding="utf-8"))

    response = client.post(
        "/api/students/import/xlsx",
        headers=headers,
        files={"file": (excel_path.name, excel_path.read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    after = json.loads((tmp_path / "students.json").read_text(encoding="utf-8"))
    assert response.status_code == 200
    assert response.json()["created"] == 0
    assert response.json()["errors"]
    assert after == before


def test_excel_duplicate_students_are_rejected_atomically(tmp_path):
    client, headers = make_client(tmp_path)

    workbook = Workbook()
    sheet = workbook.active
    sheet.append([
        "Фамилия", "Имя", "Отчество", "Дата рождения", "Пол",
        "Телефон", "Email", "Адрес", "Дата поступления",
        "Специальность", "Группа", "Статус",
    ])
    duplicate_row = [
        "Смирнов", "Анна", "Петровна", "2008-03-15", "женский",
        "+7 900 111-22-33", "anna@example.ru", "Москва", "2026-09-01",
        "Информационные системы", None, "обучается",
    ]
    sheet.append(duplicate_row)
    sheet.append(duplicate_row)
    excel_path = tmp_path / "duplicates.xlsx"
    workbook.save(excel_path)

    students_file = tmp_path / "students.json"
    before = json.loads(students_file.read_text(encoding="utf-8"))

    response = client.post(
        "/api/students/import/xlsx",
        headers=headers,
        files={
            "file": (
                excel_path.name,
                excel_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    after = json.loads(students_file.read_text(encoding="utf-8"))
    assert response.status_code == 200
    assert response.json()["created"] == 0
    assert any(
        "duplicate" in str(error["error"]).lower()
        or "дубликат" in str(error["error"]).lower()
        for error in response.json()["errors"]
    )
    assert after == before


def test_excel_group_capacity_is_rejected_atomically(tmp_path):
    client, headers = make_client(tmp_path)
    group = client.post("/api/groups", headers=headers, json={
        "name": "ИС-лимит",
        "specialty": "Информационные системы",
        "course": 1,
        "enrollment_year": 2026,
        "max_students": 1,
        "department_id": None,
    })
    assert group.status_code == 201
    group_id = group.json()["id"]

    workbook = Workbook()
    sheet = workbook.active
    sheet.append([
        "Фамилия", "Имя", "Отчество", "Дата рождения", "Пол",
        "Телефон", "Email", "Адрес", "Дата поступления",
        "Специальность", "Группа", "Статус",
    ])
    sheet.append([
        "Иванов", "Иван", None, "2007-05-12", "мужской",
        "+7 900 111-22-33", "ivan.capacity@example.ru", "Москва", "2026-09-01",
        "Информационные системы", group_id, "обучается",
    ])
    sheet.append([
        "Петров", "Петр", None, "2007-06-12", "мужской",
        "+7 900 222-33-44", "petr.capacity@example.ru", "Москва", "2026-09-01",
        "Информационные системы", group_id, "обучается",
    ])
    excel_path = tmp_path / "capacity.xlsx"
    workbook.save(excel_path)

    students_file = tmp_path / "students.json"
    before = json.loads(students_file.read_text(encoding="utf-8"))

    response = client.post(
        "/api/students/import/xlsx",
        headers=headers,
        files={
            "file": (
                excel_path.name,
                excel_path.read_bytes(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    after = json.loads(students_file.read_text(encoding="utf-8"))
    assert response.status_code == 200
    assert response.json()["created"] == 0
    assert any(
        "capacity" in str(error["error"]).lower()
        or "вместимость" in str(error["error"]).lower()
        or "maximum" in str(error["error"]).lower()
        for error in response.json()["errors"]
    )
    assert after == before


def test_backup_all_files_old_backup_and_damage(tmp_path):
    students = tmp_path / "students.json"
    groups = tmp_path / "groups.json"
    users = tmp_path / "users.json"
    students.write_text('[{"id":"1"}]', encoding="utf-8")
    groups.write_text('[{"id":"1"}]', encoding="utf-8")
    users.write_text('[{"login":"admin"}]', encoding="utf-8")
    backups = tmp_path / "backups"
    service = BackupService(backups, [students, groups, users])

    first = service.create()
    assert (backups / first["name"] / "students.json").exists()
    assert (backups / first["name"] / "groups.json").exists()
    assert (backups / first["name"] / "users.json").exists()

    students.write_text("changed", encoding="utf-8")
    groups.write_text("changed", encoding="utf-8")
    users.write_text("changed", encoding="utf-8")
    restored = service.restore(first["name"])
    assert restored["safety_backup"]
    assert json.loads(students.read_text(encoding="utf-8")) == [{"id": "1"}]
    assert json.loads(groups.read_text(encoding="utf-8")) == [{"id": "1"}]
    assert json.loads(users.read_text(encoding="utf-8")) == [{"login": "admin"}]

    old = backups / "old-backup"
    old.mkdir()
    (old / "students.json").write_text('[{"id":"old"}]', encoding="utf-8")
    (old / "groups.json").write_text('[{"id":"old"}]', encoding="utf-8")
    users.write_text('[{"login":"keep"}]', encoding="utf-8")
    old_result = service.restore("old-backup")
    assert old_result["legacy_users_unchanged"] is True
    assert json.loads(users.read_text(encoding="utf-8")) == [{"login": "keep"}]

    damaged = backups / "damaged"
    damaged.mkdir()
    (damaged / "students.json").write_text("{broken", encoding="utf-8")
    (damaged / "groups.json").write_text("[]", encoding="utf-8")
    (damaged / "users.json").write_text("[]", encoding="utf-8")
    before_users = users.read_text(encoding="utf-8")
    try:
        service.restore("damaged")
        raise AssertionError("Damaged backup was accepted")
    except ValueError:
        pass
    assert users.read_text(encoding="utf-8") == before_users
