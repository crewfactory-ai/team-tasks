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


FULL = "In progress is full: at most 3 tasks. Finish or block one first."


def make(client, title, status="todo"):
    response = client.post("/v1/tasks", json={"title": title, "status": status})
    assert response.status_code in (200, 201)
    return response.json()["id"]


def column(page, key):
    return page.split(f'<section class="column column-{key}">')[1].split("</section>")[0]


def move(client, task_id, status):
    return client.post(
        f"/tasks/{task_id}/status",
        content=f"status={status}",
        headers=FORM,
        follow_redirects=False,
    )


def status_of(client, task_id):
    return client.get(f"/v1/tasks/{task_id}").json()["status"]


def three_doing(client):
    return [make(client, f"Busy {n}", "doing") for n in range(3)]


def test_t02_ac_1_board_has_four_columns_in_order_with_counts(client):
    make(client, "Plan")
    make(client, "Code A", "doing")
    make(client, "Code B", "doing")
    make(client, "Shipped", "done")
    make(client, "Stuck", "blocked")

    page = client.get("/").text

    keys = ["todo", "doing", "done", "blocked"]
    positions = [page.index(f'class="column column-{key}"') for key in keys]
    assert positions == sorted(positions)
    assert "<h2>To do <span" in page
    assert '<h2>To do <span class="muted">(1)</span></h2>' in page
    assert '<h2>In progress <span class="muted">(2)</span></h2>' in page
    assert '<h2>Done <span class="muted">(1)</span></h2>' in page
    assert '<h2>Blocked <span class="muted">(1)</span></h2>' in page


def test_t02_ac_1_each_task_is_in_the_column_of_its_status(client):
    todo = make(client, "Plan")
    doing = make(client, "Code", "doing")
    done = make(client, "Shipped", "done")
    blocked = make(client, "Stuck", "blocked")

    page = client.get("/").text

    for key, task_id, title in [
        ("todo", todo, "Plan"),
        ("doing", doing, "Code"),
        ("done", done, "Shipped"),
        ("blocked", blocked, "Stuck"),
    ]:
        assert f'<a href="/tasks/{task_id}">{title}</a>' in column(page, key)
        others = [k for k in ("todo", "doing", "done", "blocked") if k != key]
        for other in others:
            assert title not in column(page, other)


def test_t02_ac_2_blocked_card_is_red(client):
    make(client, "Stuck", "blocked")
    make(client, "Fine")

    page = client.get("/").text

    assert '<li class="blocked">' in column(page, "blocked")
    assert "status-blocked" in column(page, "blocked")
    assert "status-blocked" not in column(page, "todo")


def test_t02_ac_3_card_button_moves_the_task_to_its_next_column(client):
    expected = [
        ("todo", "doing", "Start"),
        ("doing", "done", "Mark done"),
        ("done", "todo", "Reopen"),
        ("blocked", "todo", "Unblock"),
    ]
    for current, following, label in expected:
        task_id = make(client, f"Card {current}", current)
        card = column(client.get("/").text, current)
        assert f'action="/tasks/{task_id}/status"' in card
        assert f'name="status" value="{following}"' in card
        assert f"{label}</button>" in card

        response = move(client, task_id, following)

        assert response.status_code == 303
        assert status_of(client, task_id) == following
        client.post(f"/tasks/{task_id}/delete")


def test_t02_ac_4_fourth_move_into_progress_answers_409_with_a_link_back(client):
    three_doing(client)
    fourth = make(client, "Fourth")

    response = move(client, fourth, "doing")

    assert response.status_code == 409
    assert FULL in response.text
    assert '<a href="/">' in response.text
    assert status_of(client, fourth) == "todo"
    assert "Fourth" in column(client.get("/").text, "todo")


def test_t02_ac_4_third_move_into_progress_is_accepted(client):
    make(client, "Busy 1", "doing")
    make(client, "Busy 2", "doing")
    third = make(client, "Third")

    assert move(client, third, "doing").status_code == 303
    assert status_of(client, third) == "doing"


def test_t02_ac_5_moves_out_of_progress_and_to_other_statuses_are_never_refused(client):
    doing = three_doing(client)
    todo = make(client, "Plan")
    blocked = make(client, "Stuck", "blocked")
    other = make(client, "Other")

    assert move(client, doing[0], "done").status_code == 303
    assert move(client, doing[1], "blocked").status_code == 303
    assert move(client, doing[2], "todo").status_code == 303
    for task_id in doing:
        assert move(client, task_id, "doing").status_code in (303, 409)
    doing_now = [t for t in doing if status_of(client, t) == "doing"]
    assert len(doing_now) == 3
    assert move(client, todo, "done").status_code == 303
    assert move(client, blocked, "todo").status_code == 303
    assert move(client, other, "blocked").status_code == 303
    assert move(client, doing_now[0], "done").status_code == 303


def test_t02_ac_5_a_free_slot_is_usable_again(client):
    doing = three_doing(client)
    fourth = make(client, "Fourth")
    assert move(client, fourth, "doing").status_code == 409

    move(client, doing[0], "done")

    assert move(client, fourth, "doing").status_code == 303
    assert status_of(client, fourth) == "doing"


def test_t02_ac_6_filter_shows_one_column(client):
    make(client, "Plan")
    make(client, "Code", "doing")

    page = client.get("/", params={"status": "doing"}).text

    assert 'class="column column-doing"' in page
    assert 'class="column column-todo"' not in page
    assert 'class="column column-done"' not in page
    assert 'class="column column-blocked"' not in page
    assert "Code" in page
    assert "Plan" not in page
    assert '<a href="/?status=doing" class="current">In progress</a>' in page


def test_t02_ac_6_limit_counts_all_tasks_when_a_filter_is_chosen(client):
    three_doing(client)
    fourth = make(client, "Fourth")

    filtered = client.get("/", params={"status": "todo"}).text
    assert "Fourth" in filtered
    assert 'class="column column-doing"' not in filtered

    assert move(client, fourth, "doing").status_code == 409
    assert status_of(client, fourth) == "todo"


def test_t02_ac_7_task_page_buttons_follow_the_same_rule(client):
    three_doing(client)
    fourth = make(client, "Fourth")
    page = client.get(f"/tasks/{fourth}").text
    assert "Start</button>" in page

    response = move(client, fourth, "doing")

    assert response.status_code == 409
    assert FULL in response.text
    assert status_of(client, fourth) == "todo"
    assert "Start</button>" in client.get(f"/tasks/{fourth}").text


def test_t02_ac_7_task_page_mark_blocked_and_unblock_stay_allowed(client):
    doing = three_doing(client)

    assert move(client, doing[0], "blocked").status_code == 303
    assert move(client, doing[0], "todo").status_code == 303
    assert status_of(client, doing[0]) == "todo"


def test_t02_ac_3_new_task_from_the_form_starts_in_to_do(client):
    add(client, "Fresh")

    page = client.get("/").text

    assert "Fresh" in column(page, "todo")
    assert "Fresh" not in column(page, "doing")


def test_t02_ac_3_new_task_form_is_not_blocked_by_a_full_progress_column(client):
    three_doing(client)

    add(client, "Fresh")

    assert "Fresh" in column(client.get("/").text, "todo")


def test_t02_ac_1_board_escapes_titles_in_cards(client):
    make(client, "<b>x</b>", "doing")

    page = client.get("/").text

    assert "<b>x</b>" not in page
    assert "&lt;b&gt;x&lt;/b&gt;" in column(page, "doing")


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
