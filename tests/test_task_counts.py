from app.db import repository
from app.schemas import TaskIn

STATUSES = ["todo", "doing", "done", "blocked"]


def create(client, **fields):
    response = client.post("/v1/tasks", json={"title": "Write the report", **fields})
    assert response.status_code == 201
    return response.json()


def counts(client):
    response = client.get("/v1/tasks/counts")
    assert response.status_code == 200
    return response.json()


def test_t01_ac_1_empty_database_counts_zero(client):
    assert counts(client) == {"todo": 0, "doing": 0, "done": 0, "blocked": 0}


def test_t01_ac_2_each_status_gives_the_right_count(client):
    for status, number in [("todo", 1), ("doing", 2), ("done", 3), ("blocked", 4)]:
        for _ in range(number):
            create(client, status=status)

    assert counts(client) == {"todo": 1, "doing": 2, "done": 3, "blocked": 4}


def test_t01_ac_2_answer_always_holds_four_integer_members(client):
    create(client, status="done")

    body = counts(client)

    assert sorted(body) == sorted(STATUSES)
    assert all(type(body[status]) is int for status in STATUSES)
    assert body["done"] == 1
    assert body["todo"] == 0


def test_t01_ac_2_repository_count_by_status_fills_all_four(session):
    assert repository.count_by_status(session) == {
        "todo": 0,
        "doing": 0,
        "done": 0,
        "blocked": 0,
    }
    repository.create_task(session, TaskIn(title="A", status="blocked"))

    assert repository.count_by_status(session) == {
        "todo": 0,
        "doing": 0,
        "done": 0,
        "blocked": 1,
    }


def test_t01_ac_3_adding_a_task_changes_the_counts(client):
    create(client)

    assert counts(client) == {"todo": 1, "doing": 0, "done": 0, "blocked": 0}


def test_t01_ac_3_moving_a_task_changes_the_counts(client):
    task = create(client)

    client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert counts(client) == {"todo": 0, "doing": 1, "done": 0, "blocked": 0}


def test_t01_ac_3_blocking_a_task_changes_the_counts(client):
    task = create(client)

    client.patch(f"/v1/tasks/{task['id']}", json={"status": "blocked"})

    assert counts(client) == {"todo": 0, "doing": 0, "done": 0, "blocked": 1}


def test_t01_ac_3_deleting_a_task_changes_the_counts(client):
    task = create(client, status="done")
    create(client, status="done")

    client.delete(f"/v1/tasks/{task['id']}")

    assert counts(client) == {"todo": 0, "doing": 0, "done": 1, "blocked": 0}


def test_t01_ac_4_task_list_answer_is_unchanged(client):
    task = create(client, notes="Keep")

    page = client.get("/v1/tasks").json()

    assert sorted(page) == ["items", "limit", "offset", "total"]
    assert page["total"] == 1
    assert page["items"] == [client.get(f"/v1/tasks/{task['id']}").json()]
    assert page["items"][0]["id"] == task["id"]
    assert page["items"][0]["notes"] == "Keep"
    assert sorted(page["items"][0]) == ["created_at", "id", "notes", "status", "title"]


def test_t01_ac_5_endpoint_shows_in_api_documentation_with_its_model(client):
    spec = client.get("/openapi.json").json()

    operation = spec["paths"]["/v1/tasks/counts"]["get"]
    schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/TaskCounts"}
    model = spec["components"]["schemas"]["TaskCounts"]
    assert sorted(model["properties"]) == sorted(STATUSES)
    assert all(model["properties"][status]["type"] == "integer" for status in STATUSES)
