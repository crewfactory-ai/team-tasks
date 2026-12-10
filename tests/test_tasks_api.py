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


def fill_doing(client, count=3):
    return [create(client, title=f"Doing {n}", status="doing") for n in range(count)]


def status_of(client, task_id):
    return client.get(f"/v1/tasks/{task_id}").json()["status"]


def test_t01_ac_1_update_fourth_task_to_doing_answers_409_and_keeps_status(client):
    fill_doing(client)
    task = create(client, title="Fourth")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert "three" in response.json()["message"]
    assert status_of(client, task["id"]) == "todo"


def test_t01_ac_2_create_in_doing_is_refused_when_doing_holds_three(client):
    fill_doing(client)

    response = client.post("/v1/tasks", json={"title": "Fourth", "status": "doing"})

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get("/v1/tasks", params={"status": "doing"}).json()["total"] == 3


def test_t01_ac_2_create_in_doing_is_allowed_below_the_limit(client):
    fill_doing(client, 2)

    assert create(client, title="Third", status="doing")["status"] == "doing"


def test_t01_ac_3_task_already_in_doing_can_still_be_edited(client):
    tasks = fill_doing(client)

    response = client.patch(
        f"/v1/tasks/{tasks[0]['id']}", json={"notes": "Still going", "status": "doing"}
    )

    assert response.status_code == 200
    assert response.json()["notes"] == "Still going"
    assert response.json()["status"] == "doing"


def test_t01_ac_4_moving_out_of_doing_frees_a_slot(client):
    tasks = fill_doing(client)
    fourth = create(client, title="Fourth")

    client.patch(f"/v1/tasks/{tasks[0]['id']}", json={"status": "done"})
    first = client.patch(f"/v1/tasks/{fourth['id']}", json={"status": "doing"})

    client.patch(f"/v1/tasks/{tasks[1]['id']}", json={"status": "blocked"})
    fifth = create(client, title="Fifth")
    second = client.patch(f"/v1/tasks/{fifth['id']}", json={"status": "doing"})

    assert first.status_code == 200
    assert second.status_code == 200


def test_t01_ac_4_blocked_tasks_do_not_count_against_the_limit(client):
    for n in range(4):
        create(client, title=f"Stuck {n}", status="blocked")
    fill_doing(client)
    task = create(client, title="Fourth")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.status_code == 409
    assert client.get("/v1/tasks", params={"status": "blocked"}).json()["total"] == 4


def test_t01_ac_5_over_the_limit_leaves_tasks_alone_and_refuses_one_more(client, session):
    from app.db.models import Task

    tasks = fill_doing(client)
    extra = create(client, title="Extra")
    session.get(Task, extra["id"]).status = "doing"
    session.commit()
    assert client.get("/v1/tasks", params={"status": "doing"}).json()["total"] == 4
    other = create(client, title="Other")

    refused = client.patch(f"/v1/tasks/{other['id']}", json={"status": "doing"})
    edited = client.patch(f"/v1/tasks/{extra['id']}", json={"notes": "fine"})

    assert refused.status_code == 409
    assert edited.status_code == 200
    assert client.get("/v1/tasks", params={"status": "doing"}).json()["total"] == 4
    assert status_of(client, tasks[0]["id"]) == "doing"


def test_t01_ac_6_api_docs_list_the_409_answer_for_create_and_update(client):
    paths = client.get("/openapi.json").json()["paths"]

    create_responses = paths["/v1/tasks"]["post"]["responses"]
    update_responses = paths["/v1/tasks/{task_id}"]["patch"]["responses"]

    assert "409" in create_responses
    assert "409" in update_responses
    assert "ErrorOut" in str(update_responses["409"])


def test_t01_ac_7_adr_0008_extends_adr_0004():
    from pathlib import Path

    adrs = list((Path(__file__).parent.parent / "docs" / "adr").glob("0008-*.md"))

    assert len(adrs) == 1
    text = adrs[0].read_text(encoding="utf-8")
    assert "0004" in text
    assert "doing_limit_reached" in text


def test_delete_task_removes_it(client):
    task = create(client)

    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404


def test_delete_unknown_task_answers_not_found(client):
    assert client.delete(f"/v1/tasks/{uuid4()}").status_code == 404
