# team-tasks

A small task board for a team: a web page to add tasks, move them from to do to done, and delete
them, plus a REST API.

## Run

```sh
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m app.db.migrate
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/> for the board, and <http://127.0.0.1:8000/docs> for the API. The
database is `tasks.db` in the working directory. Set `DATABASE_URL` to use another one.

## Test and lint

```sh
python -m pytest -q
ruff check .
```

## Pages

| Path | Page |
| --- | --- |
| `/` | The board: add a task, the list of tasks, a filter by status |
| `/tasks/{task_id}` | One task: its notes, a button to move its status, a button to delete it |

## Endpoints

| Method | Path | Answer |
| --- | --- | --- |
| `POST` | `/v1/tasks` | `201` with the created task |
| `GET` | `/v1/tasks` | One page of tasks: `offset`, `limit` (default 20, at most 100) and `status` |
| `GET` | `/v1/tasks/{task_id}` | The task, or `404` with the code `task_not_found` |
| `PATCH` | `/v1/tasks/{task_id}` | The changed task: only the fields given change |
| `DELETE` | `/v1/tasks/{task_id}` | `204` |
| `GET` | `/healthz` | `{"status": "ok"}` |

Decisions are recorded in `docs/adr/`.
