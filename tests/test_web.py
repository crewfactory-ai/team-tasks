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


def add_with_status(client, title, status):
    add(client, title)
    task_id = max(client.get("/v1/tasks").json()["items"], key=lambda t: t["created_at"])["id"]
    if status != "todo":
        client.patch(f"/v1/tasks/{task_id}", json={"status": status})
    return task_id


def column(page, status):
    marker = f'<section class="column column-{status}">'
    assert marker in page, f"no {status} column"
    return page.split(marker)[1].split("</section>")[0]


def test_t02_ac_1_board_shows_four_columns_in_order_with_counts_and_tasks(client):
    add_with_status(client, "Alpha", "todo")
    add_with_status(client, "Beta", "todo")
    add_with_status(client, "Gamma", "doing")
    add_with_status(client, "Delta", "done")
    add_with_status(client, "Epsilon", "blocked")

    page = client.get("/").text

    positions = [page.index(f"column-{s}\"") for s in ("todo", "doing", "done", "blocked")]
    assert positions == sorted(positions)
    assert "<h2>To do <span class=\"muted\">(2)</span></h2>" in column(page, "todo")
    assert "<h2>Doing <span class=\"muted\">(1)</span></h2>" in column(page, "doing")
    assert "<h2>Done <span class=\"muted\">(1)</span></h2>" in column(page, "done")
    assert "<h2>Blocked <span class=\"muted\">(1)</span></h2>" in column(page, "blocked")
    todo = column(page, "todo")
    assert "Alpha" in todo and "Beta" in todo and "Gamma" not in todo
    assert "Gamma" in column(page, "doing")
    assert "Delta" in column(page, "done")
    assert "Epsilon" in column(page, "blocked")


def test_t02_ac_1_each_column_lists_its_tasks_oldest_first(client):
    add_with_status(client, "First", "todo")
    add_with_status(client, "Second", "todo")
    add_with_status(client, "Third", "todo")

    todo = column(client.get("/").text, "todo")

    assert todo.index("First") < todo.index("Second") < todo.index("Third")


def test_t02_ac_1_a_column_lists_at_most_100_tasks_and_counts_all(client):
    for number in range(101):
        add(client, f"Job{number:03d}")

    todo = column(client.get("/").text, "todo")

    assert "(101)" in todo
    assert todo.count("<li ") == 100


def test_t02_ac_2_blocked_tasks_keep_their_red_look_in_the_blocked_column(client):
    add_with_status(client, "Stuck", "blocked")

    blocked = column(client.get("/").text, "blocked")

    assert '<li class="blocked">' in blocked
    assert "status-blocked" in blocked
    assert "Stuck" in blocked


def test_t02_ac_3_an_empty_column_shows_a_no_tasks_message(client):
    add_with_status(client, "Only", "todo")

    page = client.get("/").text

    assert "No tasks" not in column(page, "todo")
    for status in ("doing", "done", "blocked"):
        assert "No tasks" in column(page, status)
        assert "<li" not in column(page, status)


def test_t02_ac_4_a_filter_shows_only_its_column(client):
    add_with_status(client, "Todo one", "todo")
    add_with_status(client, "Busy", "doing")

    page = client.get("/?status=doing").text

    assert "column-doing" in page
    assert "Busy" in page
    for status in ("todo", "done", "blocked"):
        assert f"column-{status}\"" not in page
    assert "Todo one" not in page
    assert '<a href="/?status=doing" class="current">Doing</a>' in page


def test_t02_ac_4_an_unknown_filter_shows_all_four_columns(client):
    add_with_status(client, "Todo one", "todo")

    page = client.get("/?status=nonsense").text

    for status in ("todo", "doing", "done", "blocked"):
        assert f'<section class="column column-{status}">' in page
    assert '<a href="/" class="current">All</a>' in page


def test_t02_ac_5_column_values_are_escaped_and_no_javascript_is_added(client):
    add_with_status(client, "%3Cscript%3Ex%3C%2Fscript%3E", "doing")

    page = client.get("/").text

    assert "<script" not in page
    assert "&lt;script&gt;" in column(page, "doing")


def full_doing_with_one_waiting(client):
    doing = [add_with_status(client, f"Busy{n}", "doing") for n in range(3)]
    waiting = add_with_status(client, "Waiting", "todo")
    return doing, waiting


def start(client, task_id, status="doing"):
    return client.post(
        f"/tasks/{task_id}/status",
        content=f"status={status}",
        headers=FORM,
        follow_redirects=False,
    )


def test_t03_ac_1_start_on_a_fourth_task_shows_the_refusal_and_a_link_to_the_board(client):
    _, waiting = full_doing_with_one_waiting(client)

    response = start(client, waiting)

    assert response.status_code == 409
    assert "three" in response.text
    assert '<a href="/">' in response.text


def test_t03_ac_2_the_task_keeps_its_status_after_the_refusal(client):
    _, waiting = full_doing_with_one_waiting(client)

    start(client, waiting)

    assert client.get(f"/v1/tasks/{waiting}").json()["status"] == "todo"
    assert "Waiting" in column(client.get("/").text, "todo")


def test_t03_ac_3_moving_a_task_out_of_doing_frees_a_slot_and_start_then_works(client):
    doing, waiting = full_doing_with_one_waiting(client)
    assert start(client, waiting).status_code == 409

    assert start(client, doing[0], "done").status_code == 303
    response = start(client, waiting)

    assert response.status_code == 303
    assert client.get(f"/v1/tasks/{waiting}").json()["status"] == "doing"


def test_t03_ac_4_a_status_change_of_a_task_already_in_doing_is_never_refused(client):
    doing, _ = full_doing_with_one_waiting(client)

    assert start(client, doing[0], "doing").status_code == 303
    assert client.get(f"/v1/tasks/{doing[0]}").json()["status"] == "doing"


def test_t03_ac_1_blocking_a_task_is_not_refused_when_doing_is_full(client):
    _, waiting = full_doing_with_one_waiting(client)

    assert start(client, waiting, "blocked").status_code == 303


def test_t03_ac_5_the_refusal_page_has_no_javascript(client):
    _, waiting = full_doing_with_one_waiting(client)

    assert "<script" not in start(client, waiting).text


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
