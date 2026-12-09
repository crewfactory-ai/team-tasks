"""T01 (#50): the API refuses a fourth task in Doing."""

from app.db import repository
from app.db.models import Task
from app.schemas import TaskIn, TaskUpdate


def create(client, **fields):
    response = client.post("/v1/tasks", json={"title": "Write the report", **fields})
    return response


def make(client, **fields):
    response = create(client, **fields)
    assert response.status_code == 201
    return response.json()


def fill_doing(client, count=3):
    return [make(client, title=f"Doing {n}", status="doing") for n in range(count)]


def move(client, task, status):
    return client.patch(f"/v1/tasks/{task['id']}", json={"status": status})


def status_of(client, task):
    return client.get(f"/v1/tasks/{task['id']}").json()["status"]


def test_t01_ac_1_fourth_move_into_doing_answers_409_and_keeps_status(client):
    fill_doing(client)
    task = make(client, title="Fourth")

    response = move(client, task, "doing")

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert status_of(client, task) == "todo"


def test_t01_ac_1_refused_move_from_blocked_keeps_status(client):
    fill_doing(client)
    task = make(client, title="Stuck", status="blocked")

    response = move(client, task, "doing")

    assert response.status_code == 409
    assert status_of(client, task) == "blocked"


def test_t01_ac_2_third_move_into_doing_is_accepted(client):
    fill_doing(client, 2)
    task = make(client, title="Third")

    response = move(client, task, "doing")

    assert response.status_code == 200
    assert response.json()["status"] == "doing"


def test_t01_ac_3_create_with_status_doing_is_accepted_below_the_limit(client):
    fill_doing(client, 2)

    assert create(client, status="doing").status_code == 201


def test_t01_ac_3_create_with_status_doing_is_refused_when_doing_is_full(client):
    fill_doing(client)

    response = create(client, title="Fourth", status="doing")

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get("/v1/tasks", params={"status": "doing"}).json()["total"] == 3


def test_t01_ac_4_change_that_keeps_a_task_in_doing_is_accepted_when_full(client):
    doing = fill_doing(client)

    by_title = client.patch(f"/v1/tasks/{doing[0]['id']}", json={"title": "Renamed"})
    by_status = move(client, doing[1], "doing")

    assert by_title.status_code == 200
    assert by_title.json()["title"] == "Renamed"
    assert by_status.status_code == 200
    assert by_status.json()["status"] == "doing"


def test_t01_ac_4_a_task_in_doing_stays_when_doing_is_over_the_limit(client, session):
    for n in range(4):
        repository.create_task(session, TaskIn(title=f"Old {n}"))
    for task in session.query(Task).all():
        task.status = "doing"
    session.commit()
    first = session.query(Task).first()

    response = client.patch(f"/v1/tasks/{first.id}", json={"status": "doing", "notes": "x"})

    assert response.status_code == 200


def test_t01_ac_5_moving_out_of_doing_is_accepted_when_doing_holds_more_than_three(
    client, session
):
    for n in range(5):
        repository.create_task(session, TaskIn(title=f"Old {n}"))
    for task in session.query(Task).all():
        task.status = "doing"
    session.commit()
    ids = [task.id for task in session.query(Task).order_by(Task.created_at, Task.id)]

    out = client.patch(f"/v1/tasks/{ids[0]}", json={"status": "done"})

    assert out.status_code == 200
    assert out.json()["status"] == "done"
    assert client.get("/v1/tasks", params={"status": "doing"}).json()["total"] == 4


def test_t01_ac_5_moving_out_of_doing_frees_a_place(client):
    doing = fill_doing(client)
    task = make(client, title="Waiting")
    assert move(client, task, "doing").status_code == 409

    assert move(client, doing[0], "done").status_code == 200

    assert move(client, task, "doing").status_code == 200


def test_t01_ac_6_error_body_has_a_code_and_a_message_naming_the_limit(client):
    fill_doing(client)

    body = create(client, status="doing").json()

    assert set(body) == {"code", "message"}
    assert "three" in body["message"]


def test_t01_ac_6_list_endpoint_with_status_parameter_is_unchanged(client):
    fill_doing(client)
    make(client, title="Open")
    make(client, title="Stuck", status="blocked")

    doing = client.get("/v1/tasks", params={"status": "doing"}).json()
    blocked = client.get("/v1/tasks", params={"status": "blocked"}).json()
    everything = client.get("/v1/tasks").json()

    assert doing["total"] == 3
    assert [task["title"] for task in blocked["items"]] == ["Stuck"]
    assert set(everything) == {"items", "offset", "limit", "total"}
    assert everything["total"] == 5


def test_t01_ac_1_repository_update_refuses_and_keeps_the_status(client, session):
    fill_doing(client)
    task = repository.create_task(session, TaskIn(title="Fourth"))

    try:
        repository.update_task(session, task, TaskUpdate(status="doing"))
    except repository.DoingLimitReachedError:
        pass
    else:
        raise AssertionError("expected DoingLimitReachedError")

    assert task.status == "todo"
