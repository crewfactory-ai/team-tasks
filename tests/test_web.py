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
    assert "No tasks in this column." in response.text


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


def test_t01_ac_6_blocked_values_are_escaped_and_no_javascript(client):
    add(client, "%3Cscript%3Ex%3C%2Fscript%3E")
    task_id = first_task_id(client)
    block(client, task_id)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    for html in (board, page):
        assert "<script" not in html
        assert "&lt;script&gt;" in html


def column(page, key):
    start = page.index(f'<section class="column" id="column-{key}">')
    return page[start : page.index("</section>", start)]


def set_status(client, task_id, status):
    client.patch(f"/v1/tasks/{task_id}", json={"status": status})


def task_ids(client):
    return [t["id"] for t in client.get("/v1/tasks").json()["items"]]


def test_t02_ac_1_board_shows_four_columns_in_order_with_the_right_tasks(client):
    for title in ("Alpha", "Beta", "Gamma", "Delta", "Epsilon"):
        add(client, title)
    alpha, beta, gamma, delta, epsilon = task_ids(client)
    set_status(client, beta, "doing")
    set_status(client, gamma, "done")
    set_status(client, delta, "blocked")
    set_status(client, epsilon, "doing")

    page = client.get("/").text

    keys = ["todo", "doing", "done", "blocked"]
    positions = [page.index(f'id="column-{key}"') for key in keys]
    assert positions == sorted(positions)
    headings = [column(page, key).split("</h2>")[0] for key in keys]
    labels = ["To do", "In progress", "Done", "Blocked"]
    for heading, label in zip(headings, labels, strict=True):
        assert label in heading
    todo, doing = column(page, "todo"), column(page, "doing")
    assert f'<a href="/tasks/{alpha}">Alpha</a>' in todo
    assert "Beta" not in todo
    assert f'<a href="/tasks/{beta}">Beta</a>' in doing
    assert f'<a href="/tasks/{epsilon}">Epsilon</a>' in doing
    assert doing.index("Beta") < doing.index("Epsilon")
    assert f'<a href="/tasks/{gamma}">Gamma</a>' in column(page, "done")
    assert f'<a href="/tasks/{delta}">Delta</a>' in column(page, "blocked")


def test_t02_ac_1_each_column_lists_its_tasks_oldest_first(client):
    for title in ("First", "Second", "Third"):
        add(client, title)

    todo = column(client.get("/").text, "todo")

    assert todo.index("First") < todo.index("Second") < todo.index("Third")


def test_t02_ac_1_each_column_shows_at_most_the_first_100_tasks(client):
    for number in range(101):
        add(client, f"Task{number:03d}x")

    todo = column(client.get("/").text, "todo")

    assert "Task099x" in todo
    assert "Task100x" not in todo
    assert "(101)" in todo


def test_t02_ac_2_each_column_heading_shows_its_count(client):
    for title in ("One", "Two", "Three"):
        add(client, title)
    one, two, _ = task_ids(client)
    set_status(client, one, "doing")
    set_status(client, two, "doing")

    page = client.get("/").text

    assert "(1)" in column(page, "todo").split("</h2>")[0]
    assert "(2)" in column(page, "doing").split("</h2>")[0]
    assert "(0)" in column(page, "done").split("</h2>")[0]
    assert "(0)" in column(page, "blocked").split("</h2>")[0]


def test_t02_ac_3_blocked_tasks_stay_red_in_the_blocked_column(client):
    add(client, "Stuck")
    block(client, first_task_id(client))

    blocked = column(client.get("/").text, "blocked")

    assert '<li class="blocked">' in blocked
    assert "status-blocked" in blocked
    assert "Stuck" in blocked


def test_t02_ac_4_an_empty_column_says_it_has_no_tasks(client):
    add(client, "Only")

    page = client.get("/").text

    assert "No tasks in this column." in column(page, "doing")
    assert "No tasks in this column." in column(page, "done")
    assert "No tasks in this column." not in column(page, "todo")


def test_t02_ac_5_the_add_task_form_is_still_on_the_board(client):
    page = client.get("/").text

    assert '<form method="post" action="/tasks">' in page
    assert 'name="title"' in page
    assert "Add task</button>" in page


def test_t02_ac_6_the_filter_links_are_gone(client):
    add(client, "Open")
    client.patch(f"/v1/tasks/{first_task_id(client)}", json={"status": "done"})
    add(client, "Still+open")

    page = client.get("/").text
    filtered = client.get("/", params={"status": "done"}).text

    assert "/?status=" not in page
    assert 'class="filters"' not in page
    assert filtered == page


def test_t02_ac_7_board_is_escaped_and_has_no_javascript(client):
    add(client, "%3Cscript%3Ealert(1)%3C%2Fscript%3E")

    page = client.get("/").text

    assert "<script" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "javascript:" not in page


def post_status(client, task_id, status):
    return client.post(
        f"/tasks/{task_id}/status",
        content=f"status={status}",
        headers=FORM,
        follow_redirects=False,
    )


def fill_doing(client):
    """Three tasks in Doing, plus a fourth task still in To do. Returns (doing ids, fourth id)."""
    for title in ("One", "Two", "Three", "Four"):
        add(client, title)
    one, two, three, four = task_ids(client)
    for task_id in (one, two, three):
        assert post_status(client, task_id, "doing").status_code == 303
    return [one, two, three], four


def test_t03_ac_1_start_on_a_fourth_task_shows_the_refusal_with_409_and_a_link_back(client):
    _, four = fill_doing(client)

    response = post_status(client, four, "doing")

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("text/html")
    assert "Doing holds three tasks. Move one out of Doing first." in response.text
    assert f'<a href="/tasks/{four}">' in response.text


def test_t03_ac_2_the_task_keeps_its_old_status_after_a_refusal(client):
    _, four = fill_doing(client)

    post_status(client, four, "doing")

    assert client.get(f"/v1/tasks/{four}").json()["status"] == "todo"
    assert "In progress" not in client.get(f"/tasks/{four}").text.split("<h1")[1].split("</h1>")[0]
    assert client.get("/v1/tasks?status=doing").json()["total"] == 3


def test_t03_ac_3_moving_out_of_doing_and_then_another_in_works(client):
    doing, four = fill_doing(client)

    out = post_status(client, doing[0], "done")
    into = post_status(client, four, "doing")

    assert out.status_code == 303
    assert into.status_code == 303
    assert client.get(f"/v1/tasks/{four}").json()["status"] == "doing"
    assert client.get(f"/v1/tasks/{doing[0]}").json()["status"] == "done"


def test_t03_ac_4_adding_a_task_as_to_do_is_never_limited(client):
    fill_doing(client)

    response = add(client, "Fifth")

    assert response.status_code == 303
    assert "Fifth" in column(client.get("/").text, "todo")


def test_t03_ac_5_the_refusal_page_has_no_javascript_and_escapes_the_message(client):
    _, four = fill_doing(client)

    response = post_status(client, four, "doing")

    assert response.status_code == 409
    assert "<script" not in response.text
    assert "javascript:" not in response.text


def test_t03_ac_5_the_refusal_page_escapes_the_task_link(client, monkeypatch):
    from app.web import pages

    monkeypatch.setattr(pages, "DOING_FULL_MESSAGE", "<b>full</b> & done")
    _, four = fill_doing(client)

    response = post_status(client, four, "doing")

    assert "&lt;b&gt;full&lt;/b&gt; &amp; done" in response.text
    assert "<b>full</b>" not in response.text


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
