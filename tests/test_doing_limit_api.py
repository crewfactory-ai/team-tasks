from pathlib import Path

from app.main import app

ADR_4 = Path(__file__).parent.parent / "docs" / "adr" / "0004-task-status.md"


def create(client, **fields):
    response = client.post("/v1/tasks", json={"title": "Write the report", **fields})
    assert response.status_code == 201
    return response.json()


def fill_doing(client, count=3):
    return [create(client, title=f"Doing {n}", status="doing") for n in range(count)]


def titles(client, status):
    page = client.get("/v1/tasks", params={"status": status}).json()
    return [task["title"] for task in page["items"]]


def test_t01_ac_1_patch_fourth_task_to_doing_answers_409_and_keeps_status(client):
    fill_doing(client)
    task = create(client, title="Fourth")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert response.json()["message"]
    assert client.get(f"/v1/tasks/{task['id']}").json()["status"] == "todo"


def test_t01_ac_2_post_fourth_task_in_doing_answers_409_and_stores_nothing(client):
    fill_doing(client)

    response = client.post("/v1/tasks", json={"title": "Fourth", "status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get("/v1/tasks", params={"limit": 100}).json()["total"] == 3


def test_t01_ac_3_third_task_is_accepted(client):
    fill_doing(client, 2)

    third = client.post("/v1/tasks", json={"title": "Third", "status": "doing"})

    assert third.status_code == 201
    assert len(titles(client, "doing")) == 3


def test_t01_ac_3_new_task_is_accepted_after_a_task_leaves_doing(client):
    first, *_ = fill_doing(client)
    client.patch(f"/v1/tasks/{first['id']}", json={"status": "done"})

    response = client.post("/v1/tasks", json={"title": "Next", "status": "doing"})

    assert response.status_code == 201
    assert len(titles(client, "doing")) == 3


def test_t01_ac_3_other_statuses_are_not_limited(client):
    fill_doing(client)

    for status in ["todo", "done", "blocked"]:
        assert client.post("/v1/tasks", json={"title": "X", "status": status}).status_code == 201


def test_t01_ac_4_saving_a_doing_task_again_as_doing_is_accepted(client):
    first, *_ = fill_doing(client)

    response = client.patch(
        f"/v1/tasks/{first['id']}", json={"status": "doing", "title": "Renamed"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed"
    assert response.json()["status"] == "doing"


def test_t01_ac_5_board_over_the_limit_still_lets_tasks_leave_doing(client, session):
    from datetime import UTC, datetime

    from app.db.models import Task

    for n in range(5):
        session.add(
            Task(id=f"00000000-0000-0000-0000-00000000000{n}", title=f"D{n}", notes=None,
                 status="doing", created_at=datetime.now(UTC))
        )
    session.commit()

    out = client.patch("/v1/tasks/00000000-0000-0000-0000-000000000000", json={"status": "done"})
    blocked = client.patch(
        "/v1/tasks/00000000-0000-0000-0000-000000000001", json={"status": "blocked"}
    )
    todo = client.patch("/v1/tasks/00000000-0000-0000-0000-000000000002", json={"status": "todo"})

    assert [out.status_code, blocked.status_code, todo.status_code] == [200, 200, 200]
    assert len(titles(client, "doing")) == 2


def test_t01_ac_6_409_is_documented_on_create_and_update():
    paths = app.openapi()["paths"]

    for operation in [paths["/v1/tasks"]["post"], paths["/v1/tasks/{task_id}"]["patch"]]:
        assert "409" in operation["responses"]
        schema = operation["responses"]["409"]["content"]["application/json"]["schema"]
        assert schema["$ref"].endswith("/ErrorOut")


def test_t01_ac_6_status_adr_records_the_doing_limit():
    text = ADR_4.read_text(encoding="utf-8")

    assert "doing_limit_reached" in text
    assert "409" in text
