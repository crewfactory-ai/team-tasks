"""T01: the REST API refuses a fourth task in Doing (issue #77)."""

from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.db.models import Task


def make(client: TestClient, status: str = "todo", title: str = "task") -> dict:
    response = client.post("/v1/tasks", json={"title": title, "status": status})
    assert response.status_code == 201
    return response.json()


def fill_doing(client: TestClient, count: int = 3) -> list[dict]:
    return [make(client, "doing", f"doing {i}") for i in range(count)]


def set_status(client: TestClient, task_id: str, status: str):
    return client.patch(f"/v1/tasks/{task_id}", json={"status": status})


def test_t01_ac_1_third_task_enters_doing_and_fourth_is_refused(client: TestClient) -> None:
    fill_doing(client, 2)
    third = make(client)
    fourth = make(client, title="fourth")

    assert set_status(client, third["id"], "doing").status_code == 200

    response = set_status(client, fourth["id"], "doing")
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == "doing_limit_reached"
    assert body["message"]
    assert client.get(f"/v1/tasks/{fourth['id']}").json()["status"] == "todo"


def test_t01_ac_2_create_with_status_doing_is_refused_when_full(client: TestClient) -> None:
    fill_doing(client)

    response = client.post("/v1/tasks", json={"title": "late", "status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get("/v1/tasks").json()["total"] == 3


def test_t01_ac_3_another_task_may_enter_after_one_leaves(client: TestClient) -> None:
    doing = fill_doing(client)
    waiting = make(client)
    assert set_status(client, waiting["id"], "doing").status_code == 409

    assert set_status(client, doing[0]["id"], "done").status_code == 200

    response = set_status(client, waiting["id"], "doing")
    assert response.status_code == 200
    assert response.json()["status"] == "doing"


def test_t01_ac_4_patch_title_of_doing_task_works_when_full(client: TestClient) -> None:
    doing = fill_doing(client)

    response = client.patch(f"/v1/tasks/{doing[0]['id']}", json={"title": "renamed"})
    assert response.status_code == 200
    assert response.json()["title"] == "renamed"

    same = set_status(client, doing[1]["id"], "doing")
    assert same.status_code == 200


def test_t01_ac_5_over_limit_start_allows_other_changes_and_refuses_moves_in(
    client: TestClient, engine: Engine
) -> None:
    with Session(engine) as session:
        for i in range(5):
            session.add(
                Task(
                    id=f"00000000-0000-0000-0000-00000000000{i}",
                    title=f"old {i}",
                    notes=None,
                    status="doing",
                    created_at=datetime(2024, 1, 1 + i),
                )
            )
        session.commit()
    waiting = make(client)
    first = "00000000-0000-0000-0000-000000000000"

    assert client.patch(f"/v1/tasks/{first}", json={"title": "new"}).status_code == 200
    assert client.patch(f"/v1/tasks/{first}", json={"notes": "n"}).status_code == 200
    assert client.patch(f"/v1/tasks/{waiting['id']}", json={"title": "x"}).status_code == 200
    assert set_status(client, waiting["id"], "doing").status_code == 409

    assert set_status(client, first, "done").status_code == 200  # 4 left
    assert set_status(client, waiting["id"], "doing").status_code == 409
    for i in (1, 2):
        id_ = f"00000000-0000-0000-0000-00000000000{i}"
        assert set_status(client, id_, "blocked").status_code == 200  # 2 left
    assert set_status(client, waiting["id"], "doing").status_code == 200


def test_t01_ac_6_existing_endpoints_fields_and_codes_stay(client: TestClient) -> None:
    created = make(client, title="plain")
    assert set(created) == {"id", "title", "notes", "status", "created_at"}
    assert client.get(f"/v1/tasks/{created['id']}").status_code == 200
    assert client.get("/v1/tasks?status=todo").json()["total"] == 1
    assert client.patch(f"/v1/tasks/{created['id']}", json={"status": "nope"}).status_code == 400
    missing = client.get("/v1/tasks/00000000-0000-0000-0000-0000000000ff")
    assert missing.status_code == 404
    assert missing.json()["code"] == "task_not_found"
    assert client.delete(f"/v1/tasks/{created['id']}").status_code == 204


def test_t01_ac_6_delete_frees_a_place_in_doing(client: TestClient) -> None:
    doing = fill_doing(client)
    assert client.delete(f"/v1/tasks/{doing[0]['id']}").status_code == 204
    assert make(client, "doing", "again")["status"] == "doing"


def test_t01_ac_7_refusal_is_documented_in_openapi(client: TestClient) -> None:
    spec = client.get("/openapi.json").json()
    assert "409" in spec["paths"]["/v1/tasks"]["post"]["responses"]
    assert "409" in spec["paths"]["/v1/tasks/{task_id}"]["patch"]["responses"]
