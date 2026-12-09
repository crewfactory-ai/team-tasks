import shutil

from sqlalchemy import create_engine, text

from app.db import migrate
from tests.test_tasks_api import create


def test_t01_ac_1_migration_adds_due_date_and_old_tasks_have_none(tmp_path, monkeypatch):
    shutil.copy(migrate.MIGRATIONS_DIR / "0001_create_tasks.sql", tmp_path)
    monkeypatch.setattr(migrate, "MIGRATIONS_DIR", tmp_path)
    engine = create_engine("sqlite://")
    migrate.apply_migrations(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_at)"
                " VALUES ('old', 'Old task', 'todo', '2026-01-01 00:00:00')"
            )
        )
    monkeypatch.undo()

    applied = migrate.apply_migrations(engine)

    assert applied == ["0002_add_task_due_date.sql"]
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT due_date FROM tasks WHERE id = 'old'")) is None


def test_t01_ac_2_create_with_due_date_stores_it(client):
    task = create(client, due_date="2026-12-31")

    assert task["due_date"] == "2026-12-31"
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] == "2026-12-31"


def test_t01_ac_2_create_with_past_due_date_stores_it(client):
    task = create(client, due_date="2001-02-03")

    assert task["due_date"] == "2001-02-03"


def test_t01_ac_2_create_without_due_date_has_none(client):
    task = create(client)

    assert task["due_date"] is None


def test_t01_ac_3_patch_sets_a_new_due_date(client):
    task = create(client, due_date="2026-12-31")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": "2027-01-15"})

    assert response.status_code == 200
    assert response.json()["due_date"] == "2027-01-15"
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] == "2027-01-15"


def test_t01_ac_3_patch_null_clears_the_due_date(client):
    task = create(client, due_date="2026-12-31")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": None})

    assert response.status_code == 200
    assert response.json()["due_date"] is None
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] is None


def test_t01_ac_3_patch_without_the_field_keeps_the_due_date(client):
    task = create(client, due_date="2026-12-31")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"title": "New title"})

    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert response.json()["due_date"] == "2026-12-31"


def test_t01_ac_4_every_task_answer_includes_due_date(client):
    with_date = create(client, title="With", due_date="2026-12-31")
    without = create(client, title="Without")

    page = client.get("/v1/tasks").json()

    by_title = {task["title"]: task for task in page["items"]}
    assert by_title["With"]["due_date"] == "2026-12-31"
    assert "due_date" in by_title["Without"]
    assert by_title["Without"]["due_date"] is None
    assert client.get(f"/v1/tasks/{with_date['id']}").json()["due_date"] == "2026-12-31"
    assert client.get(f"/v1/tasks/{without['id']}").json()["due_date"] is None
    patched = client.patch(f"/v1/tasks/{without['id']}", json={"notes": "x"}).json()
    assert patched["due_date"] is None


def test_t01_ac_5_create_with_invalid_date_is_refused_and_not_created(client):
    response = client.post("/v1/tasks", json={"title": "Bad", "due_date": "2026-02-30"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"
    assert client.get("/v1/tasks").json()["total"] == 0


def test_t01_ac_5_create_with_badly_formatted_date_is_refused(client):
    response = client.post("/v1/tasks", json={"title": "Bad", "due_date": "next friday"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_t01_ac_5_patch_with_invalid_date_is_refused_and_task_unchanged(client):
    task = create(client, due_date="2026-12-31")

    response = client.patch(
        f"/v1/tasks/{task['id']}", json={"title": "Changed", "due_date": "2026-13-01"}
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"
    after = client.get(f"/v1/tasks/{task['id']}").json()
    assert after["title"] == "Write the report"
    assert after["due_date"] == "2026-12-31"


def test_us_1_give_a_task_a_due_date_through_the_api(client):
    assert create(client, due_date="2026-06-30")["due_date"] == "2026-06-30"


def test_us_2_a_task_can_have_no_due_date(client):
    assert create(client)["due_date"] is None


def test_us_3_change_a_due_date_later(client):
    task = create(client, due_date="2026-06-30")

    changed = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": "2026-07-31"}).json()

    assert changed["due_date"] == "2026-07-31"


def test_us_4_clear_a_due_date(client):
    task = create(client, due_date="2026-06-30")

    cleared = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": None}).json()

    assert cleared["due_date"] is None


def test_us_5_enter_a_task_with_a_past_due_date(client):
    assert create(client, due_date="1999-12-31")["due_date"] == "1999-12-31"


def test_us_9_due_date_is_a_calendar_date_without_time(client):
    response = client.post("/v1/tasks", json={"title": "T", "due_date": "2026-06-30"})

    assert response.json()["due_date"] == "2026-06-30"
    assert len(response.json()["due_date"]) == len("YYYY-MM-DD")


def test_us_10_every_task_answer_includes_the_due_date(client):
    task = create(client, due_date="2026-06-30")

    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] == "2026-06-30"
    assert client.get("/v1/tasks").json()["items"][0]["due_date"] == "2026-06-30"


def test_us_11_invalid_due_date_is_refused_with_a_clear_error(client):
    response = client.post("/v1/tasks", json={"title": "T", "due_date": "2026-00-10"})

    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "invalid_request"
    assert body["message"]
    assert client.get("/v1/tasks").json()["total"] == 0
