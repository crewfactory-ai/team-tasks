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


COLUMNS = ["todo", "doing", "done", "blocked"]


def set_status(client, task_id, status):
    client.patch(f"/v1/tasks/{task_id}", json={"status": status})


def task_id_of(client, title):
    items = client.get("/v1/tasks").json()["items"]
    return next(task["id"] for task in items if task["title"] == title)


def column(page, key):
    start = page.index(f'data-status="{key}"')
    return page[start : page.index("</section>", start)]


def board_with_one_task_each(client):
    ids = {}
    for key in COLUMNS:
        add(client, f"Task+{key}")
        ids[key] = task_id_of(client, f"Task {key}")
        set_status(client, ids[key], key)
    return ids


def test_t02_ac_1_board_has_four_columns_in_a_fixed_order(client):
    page = client.get("/").text

    positions = [page.index(f'data-status="{key}"') for key in COLUMNS]

    assert positions == sorted(positions)
    assert page.count('<section class="column column-') == 4
    for label in ("To do", "In progress", "Done", "Blocked"):
        assert f"<h2>{label} " in page


def test_t02_ac_1_each_task_is_in_the_column_of_its_status(client):
    board_with_one_task_each(client)

    page = client.get("/").text

    for key in COLUMNS:
        for other in COLUMNS:
            assert (f"Task {other}" in column(page, key)) == (key == other)


def test_t02_ac_2_each_column_shows_its_count(client):
    add(client, "One")
    add(client, "Two")
    add(client, "Three")
    set_status(client, task_id_of(client, "Three"), "done")

    page = client.get("/").text

    assert '<span class="count">2</span>' in column(page, "todo")
    assert '<span class="count">1</span>' in column(page, "done")
    assert '<span class="count">0</span>' in column(page, "doing")


def test_t02_ac_2_an_empty_column_shows_an_empty_message(client):
    add(client, "Only")

    page = client.get("/").text

    assert "No tasks yet." not in column(page, "todo")
    for key in ("doing", "done", "blocked"):
        assert 'class="empty">No tasks yet.</p>' in column(page, key)


def test_t02_ac_3_blocked_task_is_in_the_blocked_column_in_red(client):
    add(client, "Stuck")
    set_status(client, first_task_id(client), "blocked")

    page = client.get("/").text

    assert '<li class="blocked">' in column(page, "blocked")
    assert "Stuck" not in column(page, "todo")
    assert "li.blocked a { color: #c92a2a; }" in page
    assert ".column-blocked" in page.split("</style>")[0]


def test_t02_ac_4_task_title_links_to_its_page(client):
    ids = board_with_one_task_each(client)

    page = client.get("/").text

    for key in COLUMNS:
        link = f'<a href="/tasks/{ids[key]}">Task {key}</a>'
        assert link in column(page, key)
    assert client.get(f"/tasks/{ids['todo']}").status_code == 200


def test_t02_ac_4_board_buttons_are_offered_for_each_status(client):
    ids = board_with_one_task_each(client)

    page = client.get("/").text

    for key, label in [
        ("todo", "Start"),
        ("doing", "Mark done"),
        ("done", "Reopen"),
        ("blocked", "Unblock"),
    ]:
        assert f'action="/tasks/{ids[key]}/status"' in column(page, key)
        assert f"{label}</button>" in column(page, key)
    assert page.count("Mark blocked</button>") == 3
    assert "Mark blocked</button>" not in column(page, "blocked")


def test_t02_ac_4_board_buttons_move_the_task(client):
    add(client, "Ship")
    task_id = first_task_id(client)
    assert f'action="/tasks/{task_id}/status"' in client.get("/").text

    client.post(f"/tasks/{task_id}/status", content="status=doing", headers=FORM)

    page = client.get("/").text
    assert "Ship" in column(page, "doing")
    assert "Ship" not in column(page, "todo")


def test_t02_ac_5_board_values_are_escaped_and_no_javascript(client):
    add(client, "%3Cscript%3Ex%3C%2Fscript%3E")
    set_status(client, first_task_id(client), "doing")

    page = client.get("/").text

    assert "<script" not in page
    assert "&lt;script&gt;" in column(page, "doing")


def post_status(client, task_id, status):
    return client.post(f"/tasks/{task_id}/status", content=f"status={status}", headers=FORM)


def fill_doing(client):
    ids = []
    for number in range(3):
        add(client, f"Busy+{number}")
        ids.append(task_id_of(client, f"Busy {number}"))
        set_status(client, ids[-1], "doing")
    return ids


def stored_status(client, task_id):
    return client.get(f"/v1/tasks/{task_id}").json()["status"]


def test_t03_ac_1_refused_start_answers_409_with_the_limit_and_a_link(client):
    fill_doing(client)
    add(client, "Fourth")
    task_id = task_id_of(client, "Fourth")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 409
    assert "limit of three tasks in Doing" in response.text
    assert "must leave Doing first" in response.text
    assert '<a href="/">Back to the board</a>' in response.text
    assert "Traceback" not in response.text


def test_t03_ac_1_refused_reopen_answers_409(client):
    fill_doing(client)
    add(client, "Finished")
    task_id = task_id_of(client, "Finished")
    set_status(client, task_id, "done")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 409
    assert "limit of three tasks in Doing" in response.text


def test_t03_ac_1_refused_unblock_answers_409(client):
    fill_doing(client)
    add(client, "Stuck")
    task_id = task_id_of(client, "Stuck")
    set_status(client, task_id, "blocked")

    response = post_status(client, task_id, "doing")

    assert response.status_code == 409
    assert "limit of three tasks in Doing" in response.text


def test_t03_ac_2_refused_task_stays_in_its_column_and_nothing_is_stored(client):
    fill_doing(client)
    add(client, "Fourth")
    task_id = task_id_of(client, "Fourth")

    post_status(client, task_id, "doing")

    assert stored_status(client, task_id) == "todo"
    board = client.get("/").text
    assert "Fourth" in column(board, "todo")
    assert "Fourth" not in column(board, "doing")
    assert '<span class="count">3</span>' in column(board, "doing")


def test_t03_ac_3_the_same_move_works_after_a_task_leaves_doing(client):
    ids = fill_doing(client)
    add(client, "Fourth")
    task_id = task_id_of(client, "Fourth")
    assert post_status(client, task_id, "doing").status_code == 409

    done = post_status(client, ids[0], "done")
    retry = post_status(client, task_id, "doing")

    assert done.status_code == 200
    assert retry.status_code == 200
    assert stored_status(client, task_id) == "doing"


def test_t03_ac_4_a_task_already_in_doing_set_to_doing_shows_no_refusal(client):
    ids = fill_doing(client)

    response = post_status(client, ids[0], "doing")

    assert response.status_code == 200
    assert "limit of three" not in response.text
    assert stored_status(client, ids[0]) == "doing"


def test_t03_ac_5_refusal_page_is_html_without_javascript(client):
    fill_doing(client)
    add(client, "Fourth")

    response = post_status(client, task_id_of(client, "Fourth"), "doing")

    assert "<script" not in response.text
    assert "text/html" in response.headers["content-type"]


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
