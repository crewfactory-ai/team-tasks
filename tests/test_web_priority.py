import re

FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def add(client, title, priority=None):
    content = f"title={title}&notes="
    if priority is not None:
        content += f"&priority={priority}"
    response = client.post("/tasks", content=content, headers=FORM, follow_redirects=False)
    assert response.status_code == 303
    return client.get("/v1/tasks").json()["items"][-1]["id"]


def board_titles(page):
    return re.findall(r'<li class="[a-z]+"><a href="/tasks/[^"]+">([^<]*)</a>', page)


def heading_count(page):
    return re.search(r"Tasks <span class=\"muted\">\((\d+)\)</span>", page).group(1)


def api_task(client, task_id):
    return client.get(f"/v1/tasks/{task_id}").json()


def test_t02_ac_1_add_form_has_priority_choice_with_high_selected(client):
    page = client.get("/").text

    assert '<select name="priority">' in page
    assert '<option value="high" selected>High</option>' in page
    for value, label in [("super_high", "Super High"), ("medium", "Medium"), ("low", "Low")]:
        assert f'<option value="{value}">{label}</option>' in page
    assert page.count("selected>") == 1


def test_t02_ac_1_task_made_with_the_form_has_the_chosen_priority(client):
    task_id = add(client, "Urgent", "super_high")

    assert api_task(client, task_id)["priority"] == "super_high"


def test_t02_ac_1_task_made_without_priority_field_is_high(client):
    task_id = add(client, "Plain")

    assert api_task(client, task_id)["priority"] == "high"


def test_t02_ac_1_unknown_priority_on_add_answers_400_with_a_page(client):
    response = client.post("/tasks", content="title=X&priority=bogus", headers=FORM)

    assert response.status_code == 400
    assert "Unknown priority" in response.text
    assert client.get("/v1/tasks").json()["total"] == 0


def test_t02_ac_2_board_shows_each_tasks_priority_label(client):
    add(client, "Alpha", "super_high")
    add(client, "Beta", "low")

    page = client.get("/").text

    assert '<span class="priority priority-super_high">Super High</span>' in page
    assert '<span class="priority priority-low">Low</span>' in page


def test_t02_ac_2_task_page_shows_the_priority_label(client):
    task_id = add(client, "Alpha", "medium")

    page = client.get(f"/tasks/{task_id}").text

    assert '<span class="priority priority-medium">Medium</span>' in page


def test_t02_ac_3_task_page_has_a_priority_form_with_current_selected(client):
    task_id = add(client, "Alpha", "low")

    page = client.get(f"/tasks/{task_id}").text

    assert f'action="/tasks/{task_id}/priority"' in page
    assert '<option value="low" selected>Low</option>' in page
    assert page.count("selected>") == 1


def test_t02_ac_3_priority_change_leaves_other_fields_untouched(client):
    client.post("/tasks", content="title=Keep&notes=Some+notes", headers=FORM)
    task_id = client.get("/v1/tasks").json()["items"][0]["id"]
    client.post(f"/tasks/{task_id}/status", content="status=doing", headers=FORM)
    before = api_task(client, task_id)

    response = client.post(
        f"/tasks/{task_id}/priority",
        content="priority=super_high",
        headers=FORM,
        follow_redirects=False,
    )
    after = api_task(client, task_id)

    assert response.status_code == 303
    assert response.headers["location"] == f"/tasks/{task_id}"
    assert after["priority"] == "super_high"
    for field in ("title", "notes", "status", "created_at"):
        assert after[field] == before[field]


def test_t02_ac_3_unknown_priority_value_answers_400_with_a_page(client):
    task_id = add(client, "Alpha", "low")

    response = client.post(f"/tasks/{task_id}/priority", content="priority=bogus", headers=FORM)
    missing = client.post(f"/tasks/{task_id}/priority", content="", headers=FORM)

    assert response.status_code == 400
    assert "Unknown priority" in response.text
    assert "<html" in response.text
    assert missing.status_code == 400
    assert api_task(client, task_id)["priority"] == "low"


def test_t02_ac_3_priority_change_of_unknown_task_answers_404(client):
    response = client.post(
        "/tasks/not-an-id/priority", content="priority=low", headers=FORM
    )

    assert response.status_code == 404


def test_t02_ac_4_priority_row_has_all_and_the_four_levels(client):
    page = client.get("/").text

    assert '<a href="/" class="current">All</a>' in page
    assert '<a href="/?priority=super_high" class="">Super High</a>' in page
    assert '<a href="/?priority=high" class="">High</a>' in page
    assert '<a href="/?priority=medium" class="">Medium</a>' in page
    assert '<a href="/?priority=low" class="">Low</a>' in page


def test_t02_ac_4_priority_filter_shows_only_that_priority(client):
    add(client, "Top", "super_high")
    add(client, "Bottom", "low")

    page = client.get("/", params={"priority": "super_high"}).text

    assert board_titles(page) == ["Top"]
    assert '<a href="/?priority=super_high" class="current">Super High</a>' in page


def test_t02_ac_4_priority_filter_works_with_status_and_rows_keep_each_other(client):
    keep = add(client, "HighDoing", "high")
    add(client, "HighTodo", "high")
    other = add(client, "LowDoing", "low")
    for task_id in (keep, other):
        client.post(f"/tasks/{task_id}/status", content="status=doing", headers=FORM)

    page = client.get("/", params={"priority": "high", "status": "doing"}).text

    assert board_titles(page) == ["HighDoing"]
    assert '<a href="/?status=doing&amp;priority=high" class="current">In progress</a>' in page
    assert '<a href="/?priority=high&amp;status=doing" class="current">High</a>' in page
    assert '<a href="/?priority=high" class="">All</a>' in page
    assert '<a href="/?status=doing" class="">All</a>' in page
    assert '<a href="/?status=done&amp;priority=high" class="">Done</a>' in page
    assert '<a href="/?priority=low&amp;status=doing" class="">Low</a>' in page


def test_t02_ac_4_only_the_chosen_links_are_marked_current(client):
    page = client.get("/", params={"priority": "low"}).text

    assert '<a href="/" class="">All</a>' in page
    assert '<a href="/?priority=low" class="current">All</a>' in page
    assert '<a href="/?priority=low" class="current">Low</a>' in page
    assert page.count('class="current"') == 2


def test_t02_ac_5_heading_count_matches_the_filters(client):
    add(client, "A", "high")
    add(client, "B", "high")
    task_id = add(client, "C", "low")
    client.post(f"/tasks/{task_id}/status", content="status=doing", headers=FORM)

    assert heading_count(client.get("/").text) == "3"
    assert heading_count(client.get("/", params={"priority": "high"}).text) == "2"
    assert heading_count(client.get("/", params={"priority": "low", "status": "doing"}).text) == "1"
    assert heading_count(client.get("/", params={"priority": "low", "status": "done"}).text) == "0"


def test_t02_ac_5_order_stays_oldest_first(client):
    for title in ("First", "Second", "Third"):
        add(client, title, "medium")

    page = client.get("/", params={"priority": "medium"}).text

    assert board_titles(page) == ["First", "Second", "Third"]


def test_t02_ac_6_unknown_priority_in_the_address_shows_the_board(client):
    add(client, "Visible", "low")

    response = client.get("/", params={"priority": "bogus"})

    assert response.status_code == 200
    assert board_titles(response.text) == ["Visible"]
    assert heading_count(response.text) == "1"
    assert '<a href="/" class="current">All</a>' in response.text


def test_t02_ac_7_priority_values_are_escaped_and_there_is_no_javascript(client):
    task_id = add(client, "%3Cscript%3Ex%3C%2Fscript%3E", "super_high")

    board = client.get("/", params={"priority": "<script>"}).text
    page = client.get(f"/tasks/{task_id}").text

    for html in (board, page):
        assert "<script" not in html
        assert "&lt;script&gt;" in html
