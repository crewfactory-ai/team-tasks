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


def add_with_priority(client, title, priority):
    response = client.post(
        "/tasks",
        content=f"title={title}&notes=&priority={priority}",
        headers=FORM,
        follow_redirects=False,
    )
    assert response.status_code == 303
    return response


def task_id_by_title(client, title):
    items = client.get("/v1/tasks").json()["items"]
    return next(task["id"] for task in items if task["title"] == title)


def tasks_section(page):
    return page.split("<h1>Tasks")[1]


def test_t02_ac_1_us_1_add_form_stores_the_chosen_priority(client):
    page = client.get("/").text
    assert '<select name="priority">' in page
    for value, label in (
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("super_high", "Super high"),
    ):
        assert f'value="{value}"' in page
        assert f">{label}</option>" in page

    add_with_priority(client, "Urgent", "super_high")

    assert client.get("/v1/tasks").json()["items"][0]["priority"] == "super_high"


def test_t02_ac_1_us_2_add_form_preselects_medium(client):
    page = client.get("/").text

    assert '<option value="medium" selected>Medium</option>' in page
    assert page.count(" selected>") == 1

    add(client, "Quick")
    assert client.get("/v1/tasks").json()["items"][0]["priority"] == "medium"


def test_t02_ac_1_add_form_refuses_an_unknown_priority(client):
    response = client.post("/tasks", content="title=Odd&notes=&priority=urgent", headers=FORM)

    assert response.status_code == 400
    assert "Unknown priority" in response.text
    assert client.get("/v1/tasks").json()["total"] == 0


def test_t02_ac_2_us_3_board_shows_the_priority_label(client):
    add_with_priority(client, "Low+one", "low")
    add_with_priority(client, "Top+one", "super_high")
    add(client, "Plain")

    board = tasks_section(client.get("/").text)

    assert '<span class="priority">Low</span>' in board
    assert '<span class="priority">Super high</span>' in board
    assert '<span class="priority">Medium</span>' in board


def test_t02_ac_2_us_4_task_page_shows_the_priority_label(client):
    add_with_priority(client, "Big", "high")

    page = client.get(f"/tasks/{first_task_id(client)}").text

    assert '<span class="priority">High</span>' in page


def test_t02_ac_2_us_13_priority_adds_no_colour(client):
    add_with_priority(client, "Top", "super_high")
    task_id = first_task_id(client)

    board = client.get("/").text
    page = client.get(f"/tasks/{task_id}").text

    style = board.split("<style>")[1].split("</style>")[0]
    priority_rules = [line for line in style.splitlines() if ".priority" in line]
    assert all("#" not in rule for rule in priority_rules)
    assert '<li class="todo">' in board
    assert "priority-" not in board
    assert "task-blocked" not in page.split("</style>")[1]
    assert 'class="card"' in page


def test_t02_ac_3_us_5_task_page_changes_the_priority(client):
    add(client, "Shift")
    task_id = first_task_id(client)

    page = client.get(f"/tasks/{task_id}").text
    assert f'action="/tasks/{task_id}/priority"' in page
    assert '<option value="medium" selected>Medium</option>' in page.split("/priority")[1]

    response = client.post(
        f"/tasks/{task_id}/priority", content="priority=high", headers=FORM, follow_redirects=False
    )

    assert response.status_code == 303
    assert client.get(f"/v1/tasks/{task_id}").json()["priority"] == "high"


def test_t02_ac_3_us_6_priority_change_redirects_back_with_the_new_value(client):
    add(client, "Shift")
    task_id = first_task_id(client)

    response = client.post(
        f"/tasks/{task_id}/priority", content="priority=low", headers=FORM, follow_redirects=False
    )
    assert response.headers["location"] == f"/tasks/{task_id}"

    page = client.post(f"/tasks/{task_id}/priority", content="priority=low", headers=FORM).text
    assert '<span class="priority">Low</span>' in page
    assert '<option value="low" selected>Low</option>' in page


def test_t02_ac_3_unknown_priority_answers_400_with_a_short_message(client):
    add_with_priority(client, "Keep", "high")
    task_id = first_task_id(client)

    for content in ("priority=urgent", "priority=", ""):
        response = client.post(f"/tasks/{task_id}/priority", content=content, headers=FORM)
        assert response.status_code == 400
        assert "Unknown priority" in response.text

    assert client.get(f"/v1/tasks/{task_id}").json()["priority"] == "high"
    unknown = client.post(f"/tasks/{uuid4()}/priority", content="priority=low", headers=FORM)
    assert unknown.status_code == 404


def test_t02_ac_4_us_7_board_has_priority_filter_links(client):
    add_with_priority(client, "Low+one", "low")
    add_with_priority(client, "High+one", "high")

    page = client.get("/").text
    filtered = tasks_section(client.get("/", params={"priority": "high"}).text)

    assert '<p class="filters">' in page
    for href, label in (
        ("/?priority=low", "Low"),
        ("/?priority=medium", "Medium"),
        ("/?priority=high", "High"),
        ("/?priority=super_high", "Super high"),
    ):
        assert f'<a href="{href}" class="">{label}</a>' in page
    assert "High one" in filtered
    assert "Low one" not in filtered
    assert '<a href="/?priority=high" class="current">High</a>' in filtered


def test_t02_ac_4_us_8_priority_and_status_filters_work_together(client):
    add_with_priority(client, "High+doing", "high")
    client.patch(f"/v1/tasks/{task_id_by_title(client, 'High doing')}", json={"status": "doing"})
    add_with_priority(client, "High+todo", "high")
    add_with_priority(client, "Low+doing", "low")
    client.patch(f"/v1/tasks/{task_id_by_title(client, 'Low doing')}", json={"status": "doing"})

    board = tasks_section(client.get("/", params={"status": "doing", "priority": "high"}).text)

    assert "High doing" in board
    assert "High todo" not in board
    assert "Low doing" not in board


def test_t02_ac_4_us_9_filter_links_keep_the_other_choice(client):
    page = client.get("/", params={"status": "doing", "priority": "high"}).text

    assert '<a href="/?status=doing&amp;priority=low" class="">Low</a>' in page
    assert '<a href="/?status=doing" class="">All</a>' in page
    assert '<a href="/?status=blocked&amp;priority=high" class="">Blocked</a>' in page
    assert '<a href="/?priority=high" class="">All</a>' in page
    assert '<a href="/?status=doing&amp;priority=high" class="current">High</a>' in page
    assert '<a href="/?status=doing&amp;priority=high" class="current">In progress</a>' in page


def test_t02_ac_4_us_10_heading_count_matches_the_filtered_list(client):
    add_with_priority(client, "One", "high")
    add_with_priority(client, "Two", "high")
    add_with_priority(client, "Three", "low")
    client.patch(f"/v1/tasks/{task_id_by_title(client, 'Two')}", json={"status": "done"})

    assert '<span class="muted">(2)</span>' in client.get("/", params={"priority": "high"}).text
    both = client.get("/", params={"priority": "high", "status": "done"}).text
    assert '<span class="muted">(1)</span>' in both
    assert tasks_section(both).count("<li ") == 1


def test_t02_ac_5_us_11_unknown_priority_in_the_address_is_ignored(client):
    add_with_priority(client, "Low+one", "low")
    add_with_priority(client, "High+one", "high")

    response = client.get("/", params={"priority": "urgent"})

    assert response.status_code == 200
    assert "Low one" in response.text
    assert "High one" in response.text
    assert '<span class="muted">(2)</span>' in response.text
    assert '<a href="/" class="current">All</a>' in response.text
    assert "urgent" not in response.text


def test_t02_us_12_board_keeps_oldest_first_with_priorities(client):
    add_with_priority(client, "First", "low")
    add_with_priority(client, "Second", "super_high")
    add_with_priority(client, "Third", "medium")

    board = tasks_section(client.get("/").text)

    assert board.index("First") < board.index("Second") < board.index("Third")


def test_t02_ac_5_us_21_priority_values_are_escaped_and_no_javascript(client):
    add_with_priority(client, "%3Cscript%3Ex%3C%2Fscript%3E", "high")
    task_id = first_task_id(client)

    board = client.get("/", params={"priority": "high", "status": "<script>"}).text
    page = client.get(f"/tasks/{task_id}").text
    bad = client.post(f"/tasks/{task_id}/priority", content="priority=%3Cscript%3E", headers=FORM)

    for html in (board, page, bad.text):
        assert "<script" not in html
    assert "&lt;script&gt;" in board
    assert "&lt;script&gt;" in page


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
