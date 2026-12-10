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


def test_t01_ac_2_create_defaults_to_high_and_accepts_a_level(client):
    assert create(client)["priority"] == "high"
    assert create(client, priority="super_high")["priority"] == "super_high"
    assert create(client, priority="medium")["priority"] == "medium"
    assert create(client, priority="low")["priority"] == "low"


def test_t01_ac_2_update_with_only_priority_changes_only_priority(client):
    task = create(client, notes="Keep me", status="doing")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"priority": "low"})

    assert response.status_code == 200
    body = response.json()
    assert body["priority"] == "low"
    assert body["title"] == "Write the report"
    assert body["notes"] == "Keep me"
    assert body["status"] == "doing"


def test_t01_ac_2_update_without_priority_keeps_priority(client):
    task = create(client, priority="medium")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "done"})

    assert response.json()["priority"] == "medium"


def test_t01_ac_3_every_task_response_carries_priority(client):
    task = create(client, priority="low")

    fetched = client.get(f"/v1/tasks/{task['id']}").json()
    listed = client.get("/v1/tasks").json()["items"]

    assert task["priority"] == "low"
    assert fetched["priority"] == "low"
    assert [item["priority"] for item in listed] == ["low"]


def test_t01_ac_4_list_filters_by_priority_alone(client):
    create(client, title="Urgent", priority="super_high")
    create(client, title="Normal")
    create(client, title="Later", priority="low")

    page = client.get("/v1/tasks", params={"priority": "super_high"}).json()

    assert [task["title"] for task in page["items"]] == ["Urgent"]
    assert page["total"] == 1


def test_t01_ac_4_list_filters_by_priority_and_status(client):
    create(client, title="High todo")
    create(client, title="High done", status="done")
    create(client, title="Low done", status="done", priority="low")

    page = client.get("/v1/tasks", params={"priority": "high", "status": "done"}).json()

    assert [task["title"] for task in page["items"]] == ["High done"]
    assert page["total"] == 1


def test_t01_ac_4_filtered_total_counts_matching_and_order_is_oldest_first(client):
    for title in ["One", "Two", "Three"]:
        create(client, title=title, priority="medium")
    create(client, title="Other", priority="low")

    page = client.get("/v1/tasks", params={"priority": "medium", "offset": 1, "limit": 1}).json()

    assert [task["title"] for task in page["items"]] == ["Two"]
    assert page["total"] == 3


def test_t01_ac_5_create_with_unknown_priority_answers_400(client):
    response = client.post("/v1/tasks", json={"title": "X", "priority": "urgent"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_t01_ac_5_update_with_unknown_priority_answers_400(client):
    task = create(client)

    response = client.patch(f"/v1/tasks/{task['id']}", json={"priority": "urgent"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_t01_ac_5_list_with_unknown_priority_answers_400(client):
    response = client.get("/v1/tasks", params={"priority": "urgent"})

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_t01_ac_6_api_docs_list_the_four_levels(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]

    assert schemas["TaskIn"]["properties"]["priority"]["default"] == "high"
    assert schemas["TaskOut"]["properties"]["priority"]["enum"] == [
        "super_high",
        "high",
        "medium",
        "low",
    ]


def test_delete_task_removes_it(client):
    task = create(client)

    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404


def test_delete_unknown_task_answers_not_found(client):
    assert client.delete(f"/v1/tasks/{uuid4()}").status_code == 404
