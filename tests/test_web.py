from datetime import date, timedelta
from uuid import uuid4

from app.web.pages import is_overdue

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


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


def make_task(client, title, due=None, status=None):
    body = {"title": title}
    if due is not None:
        body["due_date"] = due
    created = client.post("/v1/tasks", json=body)
    assert created.status_code == 201
    task_id = created.json()["id"]
    if status:
        assert client.patch(f"/v1/tasks/{task_id}", json={"status": status}).status_code == 200
    return task_id


def shown(html):
    return html.split("</style>")[1]


def test_t02_is_overdue_rule_directly():
    today = date(2026, 5, 10)
    yesterday, tomorrow = date(2026, 5, 9), date(2026, 5, 11)

    assert is_overdue(yesterday, "todo", today) is True
    assert is_overdue(yesterday, "doing", today) is True
    assert is_overdue(yesterday, "blocked", today) is True
    assert is_overdue(yesterday, "done", today) is False
    assert is_overdue(today, "todo", today) is False
    assert is_overdue(tomorrow, "todo", today) is False
    assert is_overdue(None, "todo", today) is False


def test_t02_ac_1_us_6_board_shows_overdue_task_in_orange(client):
    make_task(client, "Late", day(-1))

    page = shown(client.get("/").text)

    assert '<li class="todo overdue">' in page


def test_t02_ac_2_us_8_done_task_is_never_orange(client):
    task_id = make_task(client, "Finished", day(-1), status="done")

    board = shown(client.get("/").text)
    detail = shown(client.get(f"/tasks/{task_id}").text)

    assert "overdue" not in board
    assert "overdue" not in detail


def test_t02_ac_2_blocked_task_with_past_date_is_orange(client):
    task_id = make_task(client, "Stuck late", day(-1), status="blocked")

    board = shown(client.get("/").text)
    detail = shown(client.get(f"/tasks/{task_id}").text)

    assert '<li class="blocked overdue">' in board
    assert 'class="due overdue"' in detail


def test_t02_ac_3_task_without_date_or_with_future_date_is_not_orange(client):
    make_task(client, "Open ended")
    future_id = make_task(client, "Later", day(1))
    today_id = make_task(client, "Today", day(0))

    board = shown(client.get("/").text)

    assert "overdue" not in board
    assert "overdue" not in shown(client.get(f"/tasks/{future_id}").text)
    assert "overdue" not in shown(client.get(f"/tasks/{today_id}").text)


def test_t02_ac_4_us_7_task_page_shows_due_date(client):
    task_id = make_task(client, "Dated", "2031-04-05")

    page = client.get(f"/tasks/{task_id}").text

    assert "Due 2031-04-05" in page
    assert "No due date." not in page


def test_t02_ac_4_task_page_says_no_due_date_when_none(client):
    task_id = make_task(client, "Undated")

    page = client.get(f"/tasks/{task_id}").text

    assert "No due date." in page


def test_t02_ac_5_us_7_task_page_marks_due_date_orange_only_when_overdue(client):
    late_id = make_task(client, "Late", day(-1))
    soon_id = make_task(client, "Soon", day(1))

    late = shown(client.get(f"/tasks/{late_id}").text)
    soon = shown(client.get(f"/tasks/{soon_id}").text)

    assert f'<p class="due overdue">Due {day(-1)}</p>' in late
    assert f'<p class="due">Due {day(1)}</p>' in soon


def test_t02_ac_6_us_12_status_filter_and_counts_work_as_before(client):
    make_task(client, "Late open", day(-1))
    make_task(client, "Late done", day(-2), status="done")
    make_task(client, "Plain")

    board = client.get("/").text
    done = client.get("/", params={"status": "done"}).text

    assert "Tasks <span class=\"muted\">(3)</span>" in board
    assert "Tasks <span class=\"muted\">(1)</span>" in done
    assert "Late done" in done
    assert "Late open" not in done
    assert "Plain" not in done
    assert "overdue" not in shown(done)


def test_t02_ac_1_overdue_board_values_are_escaped(client):
    make_task(client, "<b>late</b>", day(-1))

    page = client.get("/").text

    assert "<b>late</b>" not in page
    assert "&lt;b&gt;late&lt;/b&gt;" in page


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
