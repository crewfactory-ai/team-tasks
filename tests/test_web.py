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


def test_delete_button_removes_the_task(client):
    add(client, "Temporary")
    task_id = first_task_id(client)

    client.post(f"/tasks/{task_id}/delete")

    assert client.get(f"/v1/tasks/{task_id}").status_code == 404
