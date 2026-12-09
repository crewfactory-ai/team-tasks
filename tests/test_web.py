import re
from datetime import UTC, datetime
from uuid import uuid4

from app.db.models import Task

FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def add(client, title, notes=""):
    response = client.post(
        "/tasks",
        content=f"title={title}&notes={notes}",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    return response


def first_task_id(client):
    return client.get("/v1/tasks").json()["items"][0]["id"]


def test_added_task_shows_on_the_list_page(client):
    add(client, "Buy+milk")

    assert "Buy milk" in client.get("/").text


def test_list_page_escapes_titles(client):
    add(client, "%3Cscript%3E")

    page = client.get("/").text

    assert "<script>" not in page
    assert "&lt;script&gt;" in page


def test_add_task_without_title_answers_bad_request(client):
    response = client.post("/tasks", content="title=&notes=", headers=FORM)

    assert response.status_code == 400


def test_detail_page_shows_the_task(client):
    add(client, "Plan+sprint", "Monday+10am")

    page = client.get(f"/tasks/{first_task_id(client)}").text

    assert "Plan sprint" in page
    assert "Monday 10am" in page


def test_detail_page_of_unknown_task_answers_not_found(client):
    assert client.get(f"/tasks/{uuid4()}").status_code == 404
    assert client.get("/tasks/not-an-id").status_code == 404


def test_status_button_moves_the_task_forward(client):
    add(client, "Ship")
    task_id = first_task_id(client)

    client.post(
        f"/tasks/{task_id}/status",
        content="status=doing",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert client.get(f"/v1/tasks/{task_id}").json()["status"] == "doing"


def block(client, task_id):
    client.patch(f"/v1/tasks/{task_id}", json={"status": "blocked"})


def test_t01_ac_1_blocked_task_is_red_on_the_board_list(client):
    add(client, "Stuck")
    block(client, first_task_id(client))

    page = client.get("/").text

    assert '<li class="blocked">' in page
    assert "status-blocked" in page


def test_t01_ac_2_blocked_task_is_red_on_its_task_page(client):
    add(client, "Stuck")
    task_id = first_task_id(client)
    block(client, task_id)

    page = client.get(f"/tasks/{task_id}").text

    assert "status-blocked" in page
    assert 'class="card task-blocked"' in page


def test_t01_ac_3_task_that_is_not_blocked_keeps_its_look(client):
    add(client, "Fine")
    task_id = first_task_id(client)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    assert '<li class="todo">' in board
    assert "status-blocked" not in board.split("</style>")[1]
    assert "status-blocked" not in page.split("</style>")[1]
    assert "task-blocked" not in page.split("</style>")[1]
    assert "Start</button>" in page


def test_t01_ac_4_task_page_offers_mark_blocked_and_unblock(client):
    add(client, "Toggle")
    task_id = first_task_id(client)

    page = client.get(f"/tasks/{task_id}").text
    assert "Mark blocked</button>" in page
    assert 'name="status" value="blocked"' in page
    assert "Unblock</button>" not in page

    client.post(f"/tasks/{task_id}/status", content="status=blocked", headers=FORM)
    assert client.get(f"/v1/tasks/{task_id}").json()["status"] == "blocked"

    page = client.get(f"/tasks/{task_id}").text
    assert "Unblock</button>" in page
    assert "Mark blocked</button>" not in page

    client.post(f"/tasks/{task_id}/status", content="status=todo", headers=FORM)
    assert client.get(f"/v1/tasks/{task_id}").json()["status"] == "todo"


def test_t01_ac_6_blocked_values_are_escaped_and_no_javascript(client):
    add(client, "%3Cscript%3Ex%3C%2Fscript%3E")
    task_id = first_task_id(client)
    block(client, task_id)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    for html in (board, page):
        assert "<script" not in html
        assert "&lt;script&gt;" in html


COLUMNS = ["todo", "doing", "done", "blocked"]


def column(page, status):
    found = re.search(rf'<section class="column column-{status}">(.*?)</section>', page, re.S)
    assert found, f"no {status} column"
    return found.group(1)


def move(client, title, status):
    items = client.get("/v1/tasks", params={"limit": 100}).json()["items"]
    task_id = next(task["id"] for task in items if task["title"] == title)
    client.patch(f"/v1/tasks/{task_id}", json={"status": status})
    return task_id


def test_t02_ac_1_board_shows_four_columns_with_their_tasks_and_counts(client):
    for title in ("Alpha", "Bravo", "Charlie", "Delta", "Echo"):
        add(client, title)
    move(client, "Bravo", "doing")
    move(client, "Charlie", "done")
    move(client, "Delta", "blocked")

    page = client.get("/").text

    headings = re.findall(r"<h2>(.*?) <span", page)
    assert headings == ["To do", "Doing", "Done", "Blocked"]
    assert [page.index(f"column-{status}\"") for status in COLUMNS] == sorted(
        page.index(f"column-{status}\"") for status in COLUMNS
    )
    assert "Alpha" in column(page, "todo") and "Echo" in column(page, "todo")
    assert "(2)" in column(page, "todo")
    assert "Bravo" in column(page, "doing") and "(1)" in column(page, "doing")
    assert "Charlie" in column(page, "done") and "(1)" in column(page, "done")
    assert "Delta" in column(page, "blocked") and "(1)" in column(page, "blocked")
    assert "Bravo" not in column(page, "todo")
    assert "Alpha" not in column(page, "doing")


def test_t02_ac_2_tasks_are_oldest_first_and_link_to_their_pages(client):
    ids = {}
    for title in ("First", "Second", "Third"):
        add(client, title)
        ids[title] = move(client, title, "todo")

    todo = column(client.get("/").text, "todo")

    assert todo.index("First") < todo.index("Second") < todo.index("Third")
    for title, task_id in ids.items():
        assert f'<a href="/tasks/{task_id}">{title}</a>' in todo


def test_t02_ac_3_empty_column_shows_a_message(client):
    page = client.get("/").text
    for status in COLUMNS:
        assert "No tasks." in column(page, status)

    add(client, "Only")
    move(client, "Only", "done")
    page = client.get("/").text

    assert "No tasks." in column(page, "todo")
    assert "No tasks." not in column(page, "done")


def test_t02_ac_4_column_shows_at_most_100_tasks_and_its_real_total(client):
    add(client, "Finished")
    move(client, "Finished", "done")
    for number in range(101):
        add(client, f"Task+{number:03d}")

    page = client.get("/").text
    todo = column(page, "todo")

    assert "(101)" in todo
    assert todo.count('<a href="/tasks/') == 100
    assert "Task 099" in todo
    assert "Task 100" not in todo
    assert "(1)" in column(page, "done")


def test_t02_ac_5_filter_links_are_gone_and_a_status_in_the_address_changes_nothing(client):
    for title in ("Open", "Shut"):
        add(client, title)
    move(client, "Shut", "done")
    board = client.get("/")

    assert "/?status=" not in board.text
    assert 'class="filters"' not in board.text
    for value in ("done", "blocked", "nonsense"):
        filtered = client.get("/", params={"status": value})
        assert filtered.status_code == 200
        assert filtered.text == board.text


def test_t02_ac_6_blocked_tasks_are_red(client):
    add(client, "Stuck")
    add(client, "Free")
    move(client, "Stuck", "blocked")

    page = client.get("/").text

    assert '<li class="blocked">' in column(page, "blocked")
    assert '<li class="todo">' in column(page, "todo")
    assert "li.blocked a { color: #c92a2a; }" in page


def test_t02_ac_1_board_escapes_every_value(client):
    add(client, "%3Cb%3Ebold%3C%2Fb%3E")

    page = client.get("/").text

    assert "<b>bold</b>" not in page
    assert "&lt;b&gt;bold&lt;/b&gt;" in page


def start_doing(client, count):
    for number in range(count):
        response = client.post("/v1/tasks", json={"title": f"Busy {number}", "status": "doing"})
        assert response.status_code == 201


def task_status(client, task_id):
    return client.get(f"/v1/tasks/{task_id}").json()["status"]


def post_status(client, task_id, status):
    return client.post(
        f"/tasks/{task_id}/status", content=f"status={status}", headers=FORM, follow_redirects=False
    )


def test_t03_ac_1_refused_start_answers_409_with_message_and_link_back(client):
    start_doing(client, 3)
    add(client, "Fourth")
    task_id = move(client, "Fourth", "todo")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 409
    assert "Finish or move one of the three tasks in Doing first." in response.text
    assert f'<a href="/tasks/{task_id}">Back to the task</a>' in response.text
    assert task_status(client, task_id) == "todo"
    assert "(3)" in column(client.get("/").text, "doing")


def test_t03_ac_1_refused_start_of_a_blocked_task_keeps_it_blocked(client):
    start_doing(client, 3)
    add(client, "Stuck")
    task_id = move(client, "Stuck", "blocked")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 409
    assert task_status(client, task_id) == "blocked"


def test_t03_ac_2_start_with_fewer_than_three_in_doing_works_as_before(client):
    start_doing(client, 2)
    add(client, "Third")
    task_id = move(client, "Third", "todo")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 303
    assert response.headers["location"] == f"/tasks/{task_id}"
    assert task_status(client, task_id) == "doing"


def test_t03_ac_3_mark_done_and_mark_blocked_work_when_doing_is_full(client):
    start_doing(client, 3)
    items = client.get("/v1/tasks", params={"status": "doing"}).json()["items"]

    assert post_status(client, items[0]["id"], "done").status_code == 303
    assert post_status(client, items[1]["id"], "blocked").status_code == 303

    assert task_status(client, items[0]["id"]) == "done"
    assert task_status(client, items[1]["id"]) == "blocked"


def test_t03_ac_3_mark_done_and_mark_blocked_work_when_doing_is_over_the_limit(client, session):
    start_doing(client, 3)
    over = [str(uuid4()) for _ in range(2)]
    for number, over_id in enumerate(over):
        session.add(
            Task(
                id=over_id,
                title=f"Over {number}",
                status="doing",
                created_at=datetime.now(UTC),
            )
        )
    session.commit()

    assert post_status(client, over[0], "done").status_code == 303
    assert post_status(client, over[1], "blocked").status_code == 303

    assert task_status(client, over[0]) == "done"
    assert task_status(client, over[1]) == "blocked"


def test_t03_ac_3_a_freed_place_lets_the_next_start_work(client):
    start_doing(client, 3)
    add(client, "Waiting")
    waiting = move(client, "Waiting", "todo")
    doing = client.get("/v1/tasks", params={"status": "doing"}).json()["items"]
    assert post_status(client, waiting, "doing").status_code == 409

    post_status(client, doing[0]["id"], "done")

    assert post_status(client, waiting, "doing").status_code == 303
    assert task_status(client, waiting) == "doing"


def test_t03_ac_4_new_task_from_the_board_starts_in_todo_even_when_doing_is_full(client):
    start_doing(client, 3)

    add(client, "Fresh")

    task_id = move(client, "Fresh", "todo")
    assert task_status(client, task_id) == "todo"
    page = client.get("/").text
    assert "Fresh" in column(page, "todo")
    assert "Fresh" not in column(page, "doing")


def test_t03_ac_4_a_status_sent_with_a_new_task_is_ignored(client):
    start_doing(client, 3)

    response = client.post(
        "/tasks", content="title=Sneaky&notes=&status=doing", headers=FORM, follow_redirects=False
    )

    assert response.status_code == 303
    assert "Sneaky" in column(client.get("/").text, "todo")


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
