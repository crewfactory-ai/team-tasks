from datetime import date
from uuid import uuid4

from app.main import app
from app.web.pages import today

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


TODAY = date(2026, 5, 10)


def fix_today(day=TODAY):
    app.dependency_overrides[today] = lambda: day


def task_with(client, title, due_date=None, status="todo"):
    body = {"title": title, "status": status}
    if due_date is not None:
        body["due_date"] = due_date
    response = client.post("/v1/tasks", json=body)
    assert response.status_code == 201
    return response.json()["id"]


def board_item(board, task_id):
    start = board.rindex("<li", 0, board.index(f'href="/tasks/{task_id}"'))
    return board[start : board.index("</li>", start)]


def page_body(html):
    return html.split("</style>")[1]


def test_t02_ac_1_us_10_board_shows_due_date_when_set(client):
    fix_today()
    dated = task_with(client, "Dated", "2026-06-01")
    undated = task_with(client, "Undated")

    board = client.get("/").text

    assert "2026-06-01" in board_item(board, dated)
    assert "Due" not in board_item(board, undated)


def test_t02_ac_2_us_11_us_12_task_page_shows_due_or_no_due_date(client):
    fix_today()
    dated = task_with(client, "Dated", "2026-06-01")
    undated = task_with(client, "Undated")

    dated_page = client.get(f"/tasks/{dated}").text
    undated_page = client.get(f"/tasks/{undated}").text

    assert "Due: 2026-06-01" in dated_page
    assert "No due date" not in dated_page
    assert "No due date" in undated_page
    assert "Due:" not in undated_page


def test_t02_ac_3_us_13_us_14_overdue_todo_and_doing_are_orange(client):
    fix_today()
    for status in ("todo", "doing"):
        task_id = task_with(client, f"Late {status}", "2026-05-09", status)

        board = client.get("/").text
        page = client.get(f"/tasks/{task_id}").text

        assert "overdue" in board_item(board, task_id).split(">")[0]
        assert "2026-05-09" in board_item(board, task_id)
        assert 'class="card overdue"' in page
        assert "Due: 2026-05-09" in page


def test_t02_ac_3_overdue_style_is_orange(client):
    layout = client.get("/").text.split("</style>")[0]

    assert ".overdue" in layout
    assert "orange" in layout.split(".overdue")[1].split("}")[0] or "#e8590c" in layout


def test_t02_ac_4_us_15_task_due_today_is_not_orange(client):
    fix_today()
    task_id = task_with(client, "Due today", "2026-05-10")

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    assert "overdue" not in board_item(board, task_id)
    assert "overdue" not in page_body(page)
    assert "Due: 2026-05-10" in page


def test_t02_ac_4_us_15_day_after_due_date_is_orange(client):
    task_id = task_with(client, "Due today", "2026-05-10")
    fix_today(date(2026, 5, 11))

    assert "overdue" in board_item(client.get("/").text, task_id)


def test_t02_ac_4_us_16_done_task_is_never_orange(client):
    fix_today()
    task_id = task_with(client, "Finished late", "2026-01-01", "done")

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    assert '<li class="done">' in board
    assert "overdue" not in page_body(board)
    assert "overdue" not in page_body(page)
    assert "Due: 2026-01-01" in page


def test_t02_ac_4_us_18_task_without_due_date_keeps_its_look(client):
    fix_today()
    task_id = task_with(client, "No deadline")

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    assert '<li class="todo">' in board
    assert "overdue" not in page_body(board)
    assert '<section class="card">' in page
    assert "overdue" not in page_body(page)


def test_t02_ac_5_us_17_blocked_overdue_task_stays_red_with_date(client):
    fix_today()
    task_id = task_with(client, "Stuck and late", "2026-05-01", "blocked")

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    item_html = board_item(board, task_id)
    assert item_html.startswith('<li class="blocked">')
    assert "status-blocked" in item_html
    assert "2026-05-01" in item_html
    assert "overdue" not in page_body(board)
    assert 'class="card task-blocked"' in page
    assert "overdue" not in page_body(page)
    assert "Due: 2026-05-01" in page


def test_t02_ac_6_us_19_values_escaped_no_script_forms_unchanged(client):
    fix_today()
    task_id = task_with(client, "<script>alert(1)</script>", "2026-05-01")

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    for html in (board, page):
        assert "<script" not in html
        assert "&lt;script&gt;" in html
    add_form = page_body(board).split("</form>")[0]
    assert 'name="title"' in add_form
    assert 'name="notes"' in add_form
    assert "due" not in add_form.lower()
    assert 'name="due_date"' not in page
    assert 'type="date"' not in board + page


def test_t02_today_defaults_to_the_server_date():
    assert today() == date.today()


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
