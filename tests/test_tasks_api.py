from uuid import uuid4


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


def test_delete_task_removes_it(client):
    task = create(client)

    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404


def test_delete_unknown_task_answers_not_found(client):
    assert client.delete(f"/v1/tasks/{uuid4()}").status_code == 404
