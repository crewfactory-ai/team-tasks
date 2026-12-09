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


def test_t01_ac_1_us_1_create_task_with_due_date_stores_and_answers_it(client):
    task = create(client, due_date="2026-12-31")

    assert task["due_date"] == "2026-12-31"
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] == "2026-12-31"


def test_t01_ac_1_us_2_us_4_create_task_without_due_date_answers_null(client):
    task = create(client)

    assert "due_date" in task
    assert task["due_date"] is None


def test_t01_ac_2_us_3_every_task_answer_includes_due_date(client):
    dated = create(client, title="Dated", due_date="2026-05-01")
    undated = create(client, title="Undated")

    one = client.get(f"/v1/tasks/{dated['id']}").json()
    page = client.get("/v1/tasks").json()
    patched = client.patch(f"/v1/tasks/{undated['id']}", json={"status": "doing"}).json()

    assert one["due_date"] == "2026-05-01"
    assert [(t["title"], t["due_date"]) for t in page["items"]] == [
        ("Dated", "2026-05-01"),
        ("Undated", None),
    ]
    assert "due_date" in patched
    assert patched["due_date"] is None


def test_t01_ac_3_us_5_patch_due_date_changes_it(client):
    task = create(client, due_date="2026-05-01")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": "2026-06-15"})

    assert response.status_code == 200
    assert response.json()["due_date"] == "2026-06-15"
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] == "2026-06-15"


def test_t01_ac_3_us_6_patch_due_date_null_removes_it(client):
    task = create(client, due_date="2026-05-01")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"due_date": None})

    assert response.status_code == 200
    assert response.json()["due_date"] is None
    assert client.get(f"/v1/tasks/{task['id']}").json()["due_date"] is None


def test_t01_ac_3_us_7_patch_without_due_date_keeps_it(client):
    task = create(client, due_date="2026-05-01")

    response = client.patch(f"/v1/tasks/{task['id']}", json={"title": "Renamed"})

    assert response.json()["title"] == "Renamed"
    assert response.json()["due_date"] == "2026-05-01"


BAD_DAYS = [
    "2026-02-30",
    "2026-13-01",
    "2026-05-01T10:00:00",
    "2026-05-01 10:00",
    "next friday",
    "2026-5-1",
    "",
    1767225600,
]


def test_t01_ac_4_us_8_create_with_invalid_due_date_is_refused_and_stores_nothing(client):
    for bad in BAD_DAYS:
        response = client.post("/v1/tasks", json={"title": "X", "due_date": bad})

        assert response.status_code == 400, bad
        assert response.json()["code"] == "invalid_request"

    assert client.get("/v1/tasks").json()["total"] == 0


def test_t01_ac_4_us_9_patch_with_invalid_due_date_is_refused_and_changes_nothing(client):
    task = create(client, due_date="2026-05-01")

    for bad in BAD_DAYS:
        response = client.patch(
            f"/v1/tasks/{task['id']}", json={"title": "Changed", "due_date": bad}
        )

        assert response.status_code == 400, bad
        assert response.json()["code"] == "invalid_request"

    after = client.get(f"/v1/tasks/{task['id']}").json()
    assert after["title"] == "Write the report"
    assert after["due_date"] == "2026-05-01"


def test_t01_ac_6_only_the_repository_queries_the_database():
    from pathlib import Path

    app_dir = Path(__file__).resolve().parents[1] / "app"
    query_words = ("session.get(", "session.scalar", "session.execute", "select(", "session.add(")
    offenders = [
        str(path.relative_to(app_dir))
        for path in app_dir.rglob("*.py")
        if path.name not in {"repository.py", "migrate.py"}
        and any(word in path.read_text(encoding="utf-8") for word in query_words)
    ]

    assert offenders == []


def test_delete_task_removes_it(client):
    task = create(client)

    assert client.delete(f"/v1/tasks/{task['id']}").status_code == 204
    assert client.get(f"/v1/tasks/{task['id']}").status_code == 404


def test_delete_unknown_task_answers_not_found(client):
    assert client.delete(f"/v1/tasks/{uuid4()}").status_code == 404
