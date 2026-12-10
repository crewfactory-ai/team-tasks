import threading
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.migrate import apply_migrations
from app.db.session import get_session
from app.main import app


def create(client, **fields):
    response = client.post("/v1/tasks", json={"title": "Write the report", **fields})
    assert response.status_code == 201
    return response.json()


def test_create_task_answers_the_task_with_defaults(client):
    task = create(client)

    assert task["title"] == "Write the report"
    assert task["notes"] is None
    assert task["status"] == "todo"


def test_create_task_without_title_is_invalid(client):
    response = client.post("/v1/tasks", json={"title": ""})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def fill_doing(client, count=3):
    return [create(client, title=f"Doing {n}", status="doing") for n in range(count)]


def statuses(client):
    page = client.get("/v1/tasks", params={"limit": 100}).json()
    return {task["id"]: task["status"] for task in page["items"]}


def test_get_task_answers_the_created_task(client):
    task = create(client, notes="Due Friday")

    response = client.get(f"/v1/tasks/{task['id']}")

    assert response.status_code == 200
    assert response.json()["notes"] == "Due Friday"


def test_get_unknown_task_answers_not_found(client):
    response = client.get(f"/v1/tasks/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["code"] == "task_not_found"


def test_list_tasks_pages_in_creation_order(client):
    for title in ["One", "Two", "Three"]:
        create(client, title=title)

    page = client.get("/v1/tasks", params={"offset": 1, "limit": 1}).json()

    assert [task["title"] for task in page["items"]] == ["Two"]
    assert page["total"] == 3


def test_list_tasks_filters_by_status(client):
    create(client, title="Open")
    create(client, title="Finished", status="done")

    page = client.get("/v1/tasks", params={"status": "done"}).json()

    assert [task["title"] for task in page["items"]] == ["Finished"]
    assert page["total"] == 1


def test_update_task_changes_only_the_given_fields(client):
    task = create(client, notes="Keep me")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.status_code == 200
    assert response.json()["status"] == "doing"
    assert response.json()["notes"] == "Keep me"


def test_update_task_with_unknown_status_is_invalid(client):
    task = create(client)

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "later"})

    assert response.status_code == 400


def test_t00_ac_1_create_task_as_blocked_answers_blocked(client):
    task = create(client, status="blocked")

    assert task["status"] == "blocked"


def test_t00_ac_2_update_task_to_blocked_and_back_to_todo(client):
    task = create(client)

    blocked = client.patch(f"/v1/tasks/{task['id']}", json={"status": "blocked"})
    back = client.patch(f"/v1/tasks/{task['id']}", json={"status": "todo"})

    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"
    assert back.json()["status"] == "todo"


def test_t00_ac_3_unknown_status_is_refused_as_before(client):
    response = client.post("/v1/tasks", json={"title": "X", "status": "later"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_t00_ac_4_list_filtered_by_blocked_returns_only_blocked(client):
    create(client, title="Open")
    create(client, title="Stuck", status="blocked")
    create(client, title="Finished", status="done")

    page = client.get("/v1/tasks", params={"status": "blocked"}).json()

    assert [task["title"] for task in page["items"]] == ["Stuck"]
    assert page["total"] == 1


def test_t00_ac_5_other_statuses_are_unchanged(client):
    for status in ["todo", "doing", "done"]:
        assert create(client, status=status)["status"] == status


def test_t01_ac_1_fourth_doing_task_is_refused_on_create(client):
    fill_doing(client)

    response = client.post("/v1/tasks", json={"title": "Fourth", "status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert response.json()["message"]
    assert client.get("/v1/tasks").json()["total"] == 3


def test_t01_ac_1_fourth_doing_task_is_refused_on_patch_and_stays_unchanged(client):
    fill_doing(client)
    task = create(client, title="Waiting", notes="Keep me")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"title": "Renamed", "status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    after = client.get(f"/v1/tasks/{task['id']}").json()
    assert after["status"] == "todo"
    assert after["title"] == "Waiting"
    assert after["notes"] == "Keep me"


def test_t01_ac_2_third_task_is_accepted(client):
    fill_doing(client, 2)

    response = client.post("/v1/tasks", json={"title": "Third", "status": "doing"})

    assert response.status_code == 201
    assert response.json()["status"] == "doing"


def test_t01_ac_2_slot_is_free_again_after_a_task_leaves_doing(client):
    first, *_ = fill_doing(client)
    waiting = create(client, title="Waiting")
    assert client.patch(f"/v1/tasks/{waiting['id']}", json={"status": "doing"}).status_code == 409

    assert client.patch(f"/v1/tasks/{first['id']}", json={"status": "done"}).status_code == 200
    response = client.patch(f"/v1/tasks/{waiting['id']}", json={"status": "doing"})

    assert response.status_code == 200
    assert response.json()["status"] == "doing"


def test_t01_ac_3_task_already_doing_can_be_patched(client):
    first, *_ = fill_doing(client)

    title = client.patch(f"/v1/tasks/{first['id']}", json={"title": "New title"})
    notes = client.patch(f"/v1/tasks/{first['id']}", json={"notes": "More"})
    same = client.patch(f"/v1/tasks/{first['id']}", json={"status": "doing"})

    assert [title.status_code, notes.status_code, same.status_code] == [200, 200, 200]
    assert same.json()["title"] == "New title"
    assert same.json()["notes"] == "More"


def test_t01_ac_4_moves_to_done_blocked_and_todo_are_accepted_when_three_are_doing(client):
    first, second, third = fill_doing(client)

    for task, status in [(first, "done"), (second, "blocked"), (third, "todo")]:
        response = client.patch(f"/v1/tasks/{task['id']}", json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status
        client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    for status in ["todo", "done", "blocked"]:
        assert create(client, title=f"New {status}", status=status)["status"] == status


def test_t01_ac_5_limit_counts_all_tasks_whatever_the_filter(client):
    fill_doing(client)
    create(client, title="Done one", status="done")
    waiting = create(client, title="Waiting")

    filtered = client.get("/v1/tasks", params={"status": "done"}).json()
    response = client.patch(f"/v1/tasks/{waiting['id']}", json={"status": "doing"})

    assert filtered["total"] == 1
    assert response.status_code == 409
    assert list(statuses(client).values()).count("doing") == 3


def test_t01_ac_5_two_requests_at_once_never_give_four_doing(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'race.db'}", connect_args={"check_same_thread": False}
    )
    apply_migrations(engine)

    def session_override():
        with Session(engine, expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_session] = session_override
    try:
        with TestClient(app) as client:
            fill_doing(client, 2)
            barrier = threading.Barrier(2)
            codes = []

            def post(title):
                barrier.wait()
                response = client.post("/v1/tasks", json={"title": title, "status": "doing"})
                codes.append(response.status_code)

            threads = [threading.Thread(target=post, args=(f"Race {n}",)) for n in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()

            assert sorted(codes) == [201, 409]
            assert list(statuses(client).values()).count("doing") == 3
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_t01_ac_6_refusal_is_in_openapi_for_create_and_patch(client):
    paths = client.get("/openapi.json").json()["paths"]

    for operation in [paths["/v1/tasks"]["post"], paths["/v1/tasks/{task_id}"]["patch"]]:
        schema = operation["responses"]["409"]["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorOut"}


def test_t01_ac_7_decision_record_states_the_exception_for_doing():
    text = (Path(__file__).parent.parent / "docs/adr/0004-task-status.md").read_text()

    assert "doing_limit_reached" in text
    assert "three" in text


def test_delete_task_removes_it(client):
    task = create(client)

    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404


def test_delete_unknown_task_answers_not_found(client):
    assert client.delete(f"/v1/tasks/{uuid4()}").status_code == 404
