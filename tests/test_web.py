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


def test_list_page_shows_an_empty_board(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "No tasks yet." in response.text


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


def test_list_page_filters_by_status(client):
    add(client, "Open+task")
    client.patch(f"/v1/tasks/{first_task_id(client)}", json={"status": "done"})
    add(client, "Still+open")

    page = client.get("/", params={"status": "done"}).text

    assert "Open task" in page
    assert "Still open" not in page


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
    assert "Blocked</span>" in page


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


def test_t01_ac_5_board_has_a_filter_link_for_blocked(client):
    add(client, "Stuck")
    block(client, first_task_id(client))
    add(client, "Free")

    page = client.get("/").text
    filtered = client.get("/", params={"status": "blocked"}).text

    assert '<a href="/?status=blocked" class="">Blocked</a>' in page
    assert "Stuck" in filtered
    assert "Free" not in filtered


def test_t01_ac_6_blocked_values_are_escaped_and_no_javascript(client):
    add(client, "%3Cscript%3Ex%3C%2Fscript%3E")
    task_id = first_task_id(client)
    block(client, task_id)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    for html in (board, page):
        assert "<script" not in html
        assert "&lt;script&gt;" in html


COLUMN_KEYS = ["todo", "doing", "done", "blocked"]


def add_with_status(client, title, status):
    known = {item["id"] for item in client.get("/v1/tasks").json()["items"]}
    add(client, title)
    tasks = client.get("/v1/tasks").json()["items"]
    task_id = next(item["id"] for item in tasks if item["id"] not in known)
    client.patch(f"/v1/tasks/{task_id}", json={"status": status})
    return task_id


def column(page, key):
    start = page.index(f'<div class="column column-{key}"')
    return page[start : page.index("</div>", start)]


def test_t02_ac_1_board_shows_four_columns_in_order_with_counts_and_tasks(client):
    add_with_status(client, "Plan", "todo")
    add_with_status(client, "Write+code", "doing")
    add_with_status(client, "Review", "doing")
    add_with_status(client, "Ship", "done")
    add_with_status(client, "Wait+for+legal", "blocked")

    page = client.get("/").text

    positions = [page.index(f'class="column column-{key}"') for key in COLUMN_KEYS]
    assert positions == sorted(positions)
    assert "<h2>To do <span" in column(page, "todo")
    assert "(1)" in column(page, "todo")
    assert "<h2>In progress <span" in column(page, "doing")
    assert "(2)" in column(page, "doing")
    assert "<h2>Done <span" in column(page, "done")
    assert "(1)" in column(page, "done")
    assert "<h2>Blocked <span" in column(page, "blocked")
    assert "(1)" in column(page, "blocked")
    assert "Plan" in column(page, "todo")
    assert "Write code" in column(page, "doing")
    assert "Review" in column(page, "doing")
    assert "Ship" in column(page, "done")
    assert "Wait for legal" in column(page, "blocked")
    assert "Ship" not in column(page, "todo")


def test_t02_ac_2_empty_column_shows_a_no_tasks_message(client):
    add_with_status(client, "Ship", "done")

    page = client.get("/").text

    for key in ("todo", "doing", "blocked"):
        assert "No tasks yet." in column(page, key)
        assert "(0)" in column(page, key)
    assert "No tasks yet." not in column(page, "done")


def test_t02_ac_3_blocked_tasks_are_marked_red_in_their_column(client):
    add_with_status(client, "Stuck", "blocked")
    add_with_status(client, "Fine", "todo")

    page = client.get("/").text

    assert '<li class="blocked">' in column(page, "blocked")
    assert "status-blocked" in column(page, "blocked")
    assert "Stuck" in column(page, "blocked")
    assert "status-blocked" not in column(page, "todo")
    assert '<li class="todo">' in column(page, "todo")


def test_t02_ac_4_card_opens_the_task_page_and_the_add_form_works(client):
    task_id = add_with_status(client, "Open+me", "doing")

    page = client.get("/").text

    assert f'<a href="/tasks/{task_id}">Open me</a>' in column(page, "doing")
    assert client.get(f"/tasks/{task_id}").status_code == 200
    assert '<form method="post" action="/tasks">' in page
    add(client, "Added+later")
    assert "Added later" in column(client.get("/").text, "todo")


def test_t02_ac_5_filter_links_stay_and_a_filter_shows_only_the_chosen_column(client):
    add_with_status(client, "Working", "doing")
    add_with_status(client, "Planned", "todo")

    page = client.get("/").text
    filtered = client.get("/", params={"status": "doing"}).text

    assert '<a href="/" class="current">All</a>' in page
    for key in COLUMN_KEYS:
        assert f'<a href="/?status={key}"' in page
    assert '<a href="/?status=doing" class="current">In progress</a>' in filtered
    assert "Working" in column(filtered, "doing")
    assert "Planned" not in filtered
    assert 'class="column column-todo"' not in filtered


def test_t02_ac_6_card_titles_are_escaped_in_their_column(client):
    add_with_status(client, "%3Cb%3Ebold%3C%2Fb%3E", "doing")

    page = client.get("/").text

    assert "<b>bold</b>" not in page
    assert "&lt;b&gt;bold&lt;/b&gt;" in column(page, "doing")


def set_status(client, task_id, status):
    return client.post(
        f"/tasks/{task_id}/status",
        content=f"status={status}",
        headers=FORM,
        follow_redirects=False,
    )


def fill_doing(client, count=3):
    return [add_with_status(client, f"Busy+{n}", "doing") for n in range(count)]


def test_t03_ac_1_starting_a_fourth_task_answers_409_with_the_limit_message(client):
    fill_doing(client)
    add(client, "Fourth")
    fourth = next(i["id"] for i in client.get("/v1/tasks").json()["items"] if i["status"] == "todo")

    response = set_status(client, fourth, "doing")

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("text/html")
    assert "limit of 3 tasks in Doing is reached" in response.text
    assert "doing_limit_reached" not in response.text


def test_t03_ac_2_refusal_page_links_back_to_the_board_and_task_keeps_its_status(client):
    fill_doing(client)
    add(client, "Fourth")
    fourth = next(i["id"] for i in client.get("/v1/tasks").json()["items"] if i["status"] == "todo")

    response = set_status(client, fourth, "doing")

    assert '<a href="/">Back to the board</a>' in response.text
    assert client.get(f"/v1/tasks/{fourth}").json()["status"] == "todo"
    assert "Fourth" in column(client.get("/").text, "todo")


def test_t03_ac_3_starting_works_again_after_a_task_leaves_doing(client):
    busy = fill_doing(client)
    add(client, "Fourth")
    fourth = next(i["id"] for i in client.get("/v1/tasks").json()["items"] if i["status"] == "todo")
    assert set_status(client, fourth, "doing").status_code == 409

    done = set_status(client, busy[0], "done")
    started = set_status(client, fourth, "doing")

    assert done.status_code == 303
    assert started.status_code == 303
    assert client.get(f"/v1/tasks/{fourth}").json()["status"] == "doing"


def test_t03_ac_4_moving_a_task_out_of_doing_is_possible_on_a_board_over_the_limit(
    client, session
):
    for n in range(5):
        session.add(
            Task(
                id=str(uuid4()),
                title=f"Over {n}",
                status="doing",
                created_at=datetime.now(UTC),
            )
        )
    session.commit()
    doing = [i["id"] for i in client.get("/v1/tasks").json()["items"]]

    for status, task_id in zip(("done", "blocked", "todo"), doing, strict=False):
        assert set_status(client, task_id, status).status_code == 303
        assert client.get(f"/v1/tasks/{task_id}").json()["status"] == status
    still_doing = [i for i in client.get("/v1/tasks").json()["items"] if i["status"] == "doing"]
    assert len(still_doing) == 2


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
