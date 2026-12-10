"""T01 (#86): at most three tasks in Doing, enforced in the repository and answered as 409."""

import contextlib
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import repository
from app.db.migrate import apply_migrations
from app.db.models import Task
from app.schemas import TaskIn, TaskUpdate

LIMIT_MESSAGE = "At most 3 tasks may be in Doing. Move a task out of Doing first."


def create(client, **fields):
    return client.post("/v1/tasks", json={"title": "Write the report", **fields})


def fill_doing(client, count):
    return [create(client, title=f"Doing {n}", status="doing").json() for n in range(count)]


def set_status(client, task, status):
    return client.patch(f"/v1/tasks/{task['id']}", json={"status": status})


def seed(engine, status, count):
    with Session(engine, expire_on_commit=False) as session:
        for n in range(count):
            session.add(
                Task(
                    id=str(uuid4()),
                    title=f"Old {n}",
                    notes=None,
                    status=status,
                    created_at=datetime.now(UTC),
                )
            )
        session.commit()


def test_t01_ac_1_moving_into_doing_succeeds_at_zero_one_and_two_in_doing(client):
    tasks = [create(client, title=f"Task {n}").json() for n in range(3)]

    for already, task in enumerate(tasks):
        response = set_status(client, task, "doing")

        assert response.status_code == 200, f"{already} tasks were in doing"
        assert response.json()["status"] == "doing"


def test_t01_ac_1_creating_into_doing_succeeds_at_zero_one_and_two_in_doing(client):
    for n in range(3):
        response = create(client, title=f"Doing {n}", status="doing")

        assert response.status_code == 201
        assert response.json()["status"] == "doing"


def test_t01_ac_2_fourth_task_is_refused_on_create_with_the_standard_body(client):
    fill_doing(client, 3)

    response = create(client, title="Fourth", status="doing")

    assert response.status_code == 409
    assert response.json() == {"code": "doing_limit_reached", "message": LIMIT_MESSAGE}
    titles = [t["title"] for t in client.get("/v1/tasks", params={"limit": 100}).json()["items"]]
    assert "Fourth" not in titles


def test_t01_ac_2_fourth_task_is_refused_on_update_and_stays_unchanged(client):
    fill_doing(client, 3)
    task = create(client, title="Waiting", notes="keep").json()

    response = client.patch(
        f"/v1/tasks/{task['id']}", json={"title": "Renamed", "notes": "lost", "status": "doing"}
    )

    assert response.status_code == 409
    assert response.json() == {"code": "doing_limit_reached", "message": LIMIT_MESSAGE}
    stored = client.get(f"/v1/tasks/{task['id']}").json()
    assert stored["title"] == "Waiting"
    assert stored["notes"] == "keep"
    assert stored["status"] == "todo"


def test_t01_ac_2_the_refusal_is_documented_in_the_openapi_schema(client):
    paths = client.get("/openapi.json").json()["paths"]

    assert "409" in paths["/v1/tasks"]["post"]["responses"]
    assert "409" in paths["/v1/tasks/{task_id}"]["patch"]["responses"]


def test_t01_ac_3_reopening_a_done_task_into_doing_at_the_limit_is_refused(client):
    fill_doing(client, 3)
    done = create(client, title="Finished", status="done").json()

    response = set_status(client, done, "doing")

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get(f"/v1/tasks/{done['id']}").json()["status"] == "done"


def test_t01_ac_3_unblocking_a_blocked_task_into_doing_at_the_limit_is_refused(client):
    fill_doing(client, 3)
    blocked = create(client, title="Stuck", status="blocked").json()

    response = set_status(client, blocked, "doing")

    assert response.status_code == 409
    assert response.json()["code"] == "doing_limit_reached"
    assert client.get(f"/v1/tasks/{blocked['id']}").json()["status"] == "blocked"


def test_t01_ac_4_a_task_already_in_doing_set_to_doing_again_is_not_refused(client):
    tasks = fill_doing(client, 3)

    response = set_status(client, tasks[0], "doing")

    assert response.status_code == 200
    assert response.json()["status"] == "doing"


def test_t01_ac_4_edits_of_title_and_notes_are_never_refused_with_four_from_before(
    client, engine
):
    seed(engine, "doing", 4)
    task = client.get("/v1/tasks", params={"status": "doing"}).json()["items"][0]

    response = client.patch(
        f"/v1/tasks/{task['id']}", json={"title": "New title", "notes": "New notes"}
    )
    same_status = client.patch(f"/v1/tasks/{task['id']}", json={"status": "doing"})

    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert response.json()["notes"] == "New notes"
    assert same_status.status_code == 200


def test_t01_ac_4_edits_of_a_task_outside_doing_are_never_refused_at_the_limit(client):
    fill_doing(client, 3)
    task = create(client, title="Waiting").json()

    response = client.patch(f"/v1/tasks/{task['id']}", json={"title": "Renamed", "status": "done"})

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed"


def test_t01_ac_4_with_four_from_before_new_moves_wait_until_fewer_than_three_remain(
    client, engine
):
    seed(engine, "doing", 4)
    waiting = create(client, title="Waiting").json()
    doing = client.get("/v1/tasks", params={"status": "doing"}).json()["items"]

    assert set_status(client, waiting, "doing").status_code == 409
    assert set_status(client, doing[0], "done").status_code == 200
    assert set_status(client, waiting, "doing").status_code == 409
    assert set_status(client, doing[1], "todo").status_code == 200
    assert set_status(client, waiting, "doing").status_code == 200


def test_t01_ac_5_moving_a_task_out_of_doing_makes_room_again(client):
    tasks = fill_doing(client, 3)
    fourth = create(client, title="Fourth").json()
    assert set_status(client, fourth, "doing").status_code == 409

    assert set_status(client, tasks[0], "done").status_code == 200

    assert set_status(client, fourth, "doing").status_code == 200


def test_t01_ac_6_two_concurrent_requests_cannot_both_pass_at_two_tasks(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'race.db'}", connect_args={"check_same_thread": False}
    )
    apply_migrations(engine)
    seed(engine, "doing", 2)

    for round_number in range(20):
        with Session(engine) as session:
            for task in session.query(Task).filter(Task.status == "doing").offset(2):
                session.delete(task)
            session.commit()
        outcomes: list[str] = []
        barrier = threading.Barrier(2)

        def worker(barrier: threading.Barrier, outcomes: list[str]) -> None:
            with Session(engine, expire_on_commit=False) as session:
                barrier.wait()
                try:
                    repository.create_task(session, TaskIn(title="Racer", status="doing"))
                    outcomes.append("created")
                except repository.DoingLimitReachedError:
                    outcomes.append("refused")

        threads = [threading.Thread(target=worker, args=(barrier, outcomes)) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        with Session(engine) as session:
            _, doing = repository.list_tasks(session, offset=0, limit=1, status="doing")
        assert sorted(outcomes) == ["created", "refused"], f"round {round_number}"
        assert doing == 3
    engine.dispose()


def test_t01_ac_6_the_repository_checks_and_writes_under_one_lock(session):
    seed(session.get_bind(), "doing", 3)
    task = repository.create_task(session, TaskIn(title="Waiting"))

    assert repository.DOING_LOCK.acquire(blocking=False)
    repository.DOING_LOCK.release()
    with contextlib.suppress(repository.DoingLimitReachedError):
        repository.update_task(session, task, TaskUpdate(status="doing"))
    assert repository.DOING_LOCK.acquire(blocking=False), "the lock is released after a refusal"
    repository.DOING_LOCK.release()


def test_t01_ac_7_adr_0004_states_the_limit_of_three_in_doing():
    text = (Path(__file__).parent.parent / "docs/adr/0004-task-status.md").read_text()

    assert "doing_limit_reached" in text
    assert "three" in text


def test_t01_ac_7_no_migration_is_added():
    migrations = sorted(p.name for p in (Path(__file__).parent.parent / "migrations").iterdir())

    assert migrations == ["0001_create_tasks.sql"]


def test_t01_ac_7_the_list_endpoint_is_unchanged_and_lists_refused_tasks_as_before(client):
    fill_doing(client, 3)
    create(client, title="Refused", status="doing")

    page = client.get("/v1/tasks", params={"status": "doing"}).json()

    assert set(page) == {"items", "offset", "limit", "total"}
    assert page["total"] == 3
    assert set(page["items"][0]) == {"id", "title", "notes", "status", "created_at"}
