import re
from uuid import uuid4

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


STRIP = re.compile(
    r'<li class="count count-(\w+)"><span class="count-label">([^<]*)</span>'
    r' <strong class="count-number">([^<]*)</strong></li>'
)


def strip(html):
    return [(key, label, number) for key, label, number in STRIP.findall(html)]


def counts(client):
    return {key: number for key, _, number in strip(client.get("/").text)}


def move(client, task_id, status):
    client.post(f"/tasks/{task_id}/status", content=f"status={status}", headers=FORM)


def test_t02_ac_1_board_shows_four_labels_with_counts(client):
    add(client, "One")
    add(client, "Two")
    add(client, "Three")
    ids = [item["id"] for item in client.get("/v1/tasks").json()["items"]]
    move(client, ids[0], "doing")
    move(client, ids[1], "done")

    found = strip(client.get("/").text)

    assert [(label, number) for _, label, number in found] == [
        ("To do", "1"),
        ("In progress", "1"),
        ("Done", "1"),
        ("Blocked", "0"),
    ]


def test_t02_ac_1_empty_board_shows_four_zeros(client):
    found = strip(client.get("/").text)

    assert [(label, number) for _, label, number in found] == [
        ("To do", "0"),
        ("In progress", "0"),
        ("Done", "0"),
        ("Blocked", "0"),
    ]


def test_t02_ac_1_strip_sits_above_the_task_list(client):
    add(client, "One")

    page = client.get("/").text

    assert page.index('class="counts"') < page.index('class="tasks"')


def test_t02_ac_2_filtering_does_not_change_the_counts(client):
    add(client, "One")
    add(client, "Two")
    add(client, "Three")
    ids = [item["id"] for item in client.get("/v1/tasks").json()["items"]]
    move(client, ids[0], "done")
    block(client, ids[1])
    whole = strip(client.get("/").text)

    for status in ("todo", "doing", "done", "blocked", "unknown"):
        assert strip(client.get("/", params={"status": status}).text) == whole
    assert [number for _, _, number in whole] == ["1", "0", "1", "1"]


def test_t02_ac_3_counts_update_after_add_move_block_unblock_delete(client):
    assert counts(client) == {"todo": "0", "doing": "0", "done": "0", "blocked": "0"}

    add(client, "Task")
    task_id = first_task_id(client)
    assert counts(client) == {"todo": "1", "doing": "0", "done": "0", "blocked": "0"}

    move(client, task_id, "doing")
    assert counts(client) == {"todo": "0", "doing": "1", "done": "0", "blocked": "0"}

    move(client, task_id, "blocked")
    assert counts(client) == {"todo": "0", "doing": "0", "done": "0", "blocked": "1"}

    move(client, task_id, "todo")
    assert counts(client) == {"todo": "1", "doing": "0", "done": "0", "blocked": "0"}

    client.post(f"/tasks/{task_id}/delete")
    assert counts(client) == {"todo": "0", "doing": "0", "done": "0", "blocked": "0"}


def test_t02_ac_4_strip_is_not_on_the_task_pages_and_no_script_tag(client):
    add(client, "%3Cscript%3Ex%3C%2Fscript%3E")
    task_id = first_task_id(client)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text
    missing = client.get(f"/tasks/{uuid4()}").text

    assert strip(board)
    for html in (page, missing):
        assert strip(html) == []
        assert 'class="counts"' not in html.split("</style>")[1]
    for html in (board, page, missing):
        assert "<script" not in html.lower()


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
