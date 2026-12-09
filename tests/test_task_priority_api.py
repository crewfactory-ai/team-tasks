"""T01 (#38): task priority in the API and the database, and user stories 14-20 of #37."""

from datetime import UTC, datetime

from sqlalchemy import create_engine, text

from app.db.migrate import MIGRATIONS_DIR, apply_migrations


def create(client, **fields):
    response = client.post("/v1/tasks", json={"title": "Write the report", **fields})
    assert response.status_code == 201
    return response.json()


def titles(page):
    return [task["title"] for task in page["items"]]


# T01-ac-1 and user story 14: the migration


def test_t01_ac_1_migration_adds_priority_and_existing_tasks_become_medium(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    first = sorted(MIGRATIONS_DIR.glob("*.sql"))[0]
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE schema_migrations (name TEXT PRIMARY KEY)"))
        for statement in first.read_text().split(";"):
            if statement.strip():
                connection.execute(text(statement))
        connection.execute(
            text("INSERT INTO schema_migrations (name) VALUES (:name)"), {"name": first.name}
        )
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, notes, status, created_at) "
                "VALUES ('old-task', 'Old task', NULL, 'todo', :now)"
            ),
            {"now": datetime.now(UTC)},
        )

    applied = apply_migrations(engine)

    assert any("priority" in name for name in applied)
    with engine.connect() as connection:
        priority = connection.scalar(text("SELECT priority FROM tasks WHERE id = 'old-task'"))
        columns = {
            row[1]: row for row in connection.execute(text("PRAGMA table_info(tasks)"))
        }
    assert priority == "medium"
    assert columns["priority"][3] == 1  # notnull
    assert columns["priority"][4] == "'medium'"  # default
    engine.dispose()


def test_us_14_tasks_that_existed_before_are_medium(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'story.db'}")
    first = sorted(MIGRATIONS_DIR.glob("*.sql"))[0]
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE schema_migrations (name TEXT PRIMARY KEY)"))
        for statement in first.read_text().split(";"):
            if statement.strip():
                connection.execute(text(statement))
        connection.execute(
            text("INSERT INTO schema_migrations (name) VALUES (:name)"), {"name": first.name}
        )
        for number in range(2):
            connection.execute(
                text(
                    "INSERT INTO tasks (id, title, notes, status, created_at) "
                    "VALUES (:id, 'Old', NULL, 'done', :now)"
                ),
                {"id": f"old-{number}", "now": datetime.now(UTC)},
            )

    apply_migrations(engine)

    with engine.connect() as connection:
        values = list(connection.scalars(text("SELECT priority FROM tasks")))
    assert values == ["medium", "medium"]
    engine.dispose()


# T01-ac-2 and user stories 15, 16, 17: create and answers


def test_t01_ac_2_create_accepts_a_priority(client):
    assert create(client, priority="high")["priority"] == "high"


def test_t01_ac_2_create_without_priority_is_medium(client):
    assert create(client)["priority"] == "medium"


def test_t01_ac_2_every_task_answer_includes_priority(client):
    task = create(client, priority="super_high")

    got = client.get(f"/v1/tasks/{task['id']}").json()
    listed = client.get("/v1/tasks").json()["items"][0]
    patched = client.patch(f"/v1/tasks/{task['id']}", json={"title": "Renamed"}).json()

    assert got["priority"] == "super_high"
    assert listed["priority"] == "super_high"
    assert patched["priority"] == "super_high"


def test_us_15_api_user_gives_a_priority_on_create(client):
    for level in ["low", "medium", "high", "super_high"]:
        assert create(client, priority=level)["priority"] == level


def test_us_16_task_created_without_priority_is_medium(client):
    task = create(client, notes="Old client")

    assert client.get(f"/v1/tasks/{task['id']}").json()["priority"] == "medium"


def test_us_17_priority_is_in_every_task_answer(client):
    create(client, priority="low")
    create(client)

    items = client.get("/v1/tasks").json()["items"]

    assert [task["priority"] for task in items] == ["low", "medium"]


# T01-ac-3 and user story 18: PATCH


def test_t01_ac_3_patch_changes_the_priority(client):
    task = create(client)

    response = client.patch(f"/v1/tasks/{task['id']}", json={"priority": "high"})

    assert response.status_code == 200
    assert response.json()["priority"] == "high"
    assert client.get(f"/v1/tasks/{task['id']}").json()["priority"] == "high"


def test_t01_ac_3_patch_without_priority_keeps_it(client):
    task = create(client, priority="low")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.json()["priority"] == "low"
    assert response.json()["status"] == "doing"


def test_t01_ac_3_patch_with_null_priority_is_refused(client):
    task = create(client, priority="high")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"priority": None})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"
    assert client.get(f"/v1/tasks/{task['id']}").json()["priority"] == "high"


def test_us_18_patch_changes_priority_and_leaving_it_out_keeps_it(client):
    task = create(client)

    client.patch(f"/v1/tasks/{task['id']}", json={"priority": "super_high"})
    kept = client.patch(f"/v1/tasks/{task['id']}", json={"notes": "Later"}).json()

    assert kept["priority"] == "super_high"
    assert kept["notes"] == "Later"


# T01-ac-4 and user story 19: the filter


def test_t01_ac_4_filter_by_priority_alone(client):
    create(client, title="A", priority="high")
    create(client, title="B", priority="low")
    create(client, title="C", priority="high")

    page = client.get("/v1/tasks", params={"priority": "high"}).json()

    assert titles(page) == ["A", "C"]
    assert page["total"] == 2


def test_t01_ac_4_filter_by_priority_and_status(client):
    create(client, title="A", priority="high", status="doing")
    create(client, title="B", priority="high", status="todo")
    create(client, title="C", priority="low", status="doing")
    create(client, title="D", priority="high", status="doing")

    page = client.get("/v1/tasks", params={"priority": "high", "status": "doing"}).json()

    assert titles(page) == ["A", "D"]
    assert page["total"] == 2


def test_t01_ac_4_filter_with_offset_and_limit_counts_all_matches(client):
    for title in ["One", "Two", "Three"]:
        create(client, title=title, priority="super_high")
    create(client, title="Other", priority="low")

    page = client.get(
        "/v1/tasks", params={"priority": "super_high", "offset": 1, "limit": 1}
    ).json()

    assert titles(page) == ["Two"]
    assert page["total"] == 3
    assert page["offset"] == 1
    assert page["limit"] == 1


def test_us_19_filter_by_priority_with_status_offset_and_limit(client):
    create(client, title="One", priority="medium", status="blocked")
    create(client, title="Skip", priority="low", status="blocked")
    create(client, title="Two", priority="medium", status="blocked")
    create(client, title="Three", priority="medium", status="blocked")

    page = client.get(
        "/v1/tasks",
        params={"priority": "medium", "status": "blocked", "offset": 1, "limit": 2},
    ).json()

    assert titles(page) == ["Two", "Three"]
    assert page["total"] == 3


# T01-ac-5 and user story 20: invalid values


def test_t01_ac_5_invalid_priority_on_create_is_refused_and_stores_nothing(client):
    response = client.post("/v1/tasks", json={"title": "X", "priority": "urgent"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"
    assert client.get("/v1/tasks").json()["total"] == 0


def test_t01_ac_5_invalid_priority_on_patch_is_refused_and_changes_nothing(client):
    task = create(client, priority="low")

    response = client.patch(
        f"/v1/tasks/{task['id']}", json={"priority": "Super high", "title": "Changed"}
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"
    after = client.get(f"/v1/tasks/{task['id']}").json()
    assert after["priority"] == "low"
    assert after["title"] == "Write the report"


def test_t01_ac_5_invalid_priority_filter_is_refused(client):
    create(client)

    response = client.get("/v1/tasks", params={"priority": "HIGH"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_us_20_priority_outside_the_four_levels_is_refused_with_invalid_request(client):
    task = create(client)
    bodies = [
        client.post("/v1/tasks", json={"title": "X", "priority": "critical"}),
        client.post("/v1/tasks", json={"title": "X", "priority": 3}),
        client.patch(f"/v1/tasks/{task['id']}", json={"priority": "none"}),
        client.get("/v1/tasks", params={"priority": "super-high"}),
    ]

    assert [response.status_code for response in bodies] == [400, 400, 400, 400]
    assert {response.json()["code"] for response in bodies} == {"invalid_request"}
    page = client.get("/v1/tasks").json()
    assert page["total"] == 1
    assert page["items"][0]["priority"] == "medium"
