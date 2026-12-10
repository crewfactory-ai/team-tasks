# team-tasks

A small task board for a team. People add tasks on a web page, move each one through to do,
doing and done, mark a stuck task as blocked, and delete what is no longer needed. A REST API
offers the same actions to other tools.

This repository is the sample codebase of a Crew Factory demo: a feature request that someone
writes in Slack becomes a spec, a set of tickets and a reviewed pull request against this code.
The code is small on purpose, so that each change in the demo is easy to follow.

## Run

```sh
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m app.db.migrate
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/> for the board, and <http://127.0.0.1:8000/docs> for the API. The
database is `tasks.db` in the working directory. Set `DATABASE_URL` to use another one.

`/docs` is Swagger UI, served by the app itself from `app/static/swagger-ui/` with no CDN, so its
"Try it out" works in a browser that reaches only the app's host
([ADR 0007](docs/adr/0007-the-api-docs-are-served-by-the-app.md)). The schema is at
`/openapi.json`.

## Test and lint

```sh
python -m pytest -q
ruff check .
```

Both must pass before a pull request is merged.

## CI and previews

Each push runs `ruff`, `pytest` and a CDK synth (`.github/workflows/ci.yml`). Each pull request into
`master` from a branch of this repository is built from the `Dockerfile` and deployed to its own
Amazon Lightsail container service; the URL is posted on the pull request and recorded as the
GitHub deployment `preview-pr-<n>`. Closing the pull request removes it. Pull requests from forks
get CI but no preview. See [ADR 0006](docs/adr/0006-pull-request-previews.md) and
[`infra/`](infra/README.md).

To run the image locally:

```sh
docker build -t team-tasks .
docker run --rm -p 8000:8000 team-tasks
```

## Pages

| Path | Page |
| --- | --- |
| `/` | The board: add a task, the list of tasks, a filter by status. Blocked tasks are shown in red. |
| `/tasks/{task_id}` | One task: its notes, buttons to move its status or to mark it blocked, a button to delete it |

## Endpoints

| Method | Path | Answer |
| --- | --- | --- |
| `POST` | `/v1/tasks` | `201` with the created task |
| `GET` | `/v1/tasks` | One page of tasks, oldest first: `offset`, `limit` (default 20, at most 100) and `status` |
| `GET` | `/v1/tasks/{task_id}` | The task, or `404` with the code `task_not_found` |
| `PATCH` | `/v1/tasks/{task_id}` | The changed task: only the fields given change |
| `DELETE` | `/v1/tasks/{task_id}` | `204` |
| `GET` | `/healthz` | `{"status": "ok"}` |

A task has a `title` (1 to 200 characters), optional `notes` (at most 2000 characters) and a
`status`: `todo`, `doing`, `done` or `blocked`. A new task is `todo`.

## Layout

| Path | Content |
| --- | --- |
| `app/main.py` | The application: middleware, error handlers, routers |
| `app/api/` | The route handlers and the error responses |
| `app/web/` | The web pages and their HTML templates |
| `app/static/swagger-ui/` | Swagger UI for `/docs` (swagger-ui-dist 5.36.0, Apache-2.0, with its `LICENSE` and `NOTICE`) |
| `app/schemas.py` | The request and response models |
| `app/db/` | The models, the repository and the migration runner |
| `app/middleware.py` | Request logging |
| `migrations/` | The schema, one numbered SQL file for each change |
| `docs/adr/` | The decision records |
| `tests/` | The tests of the API, the pages and the migrations |
| `infra/` | AWS CDK for the pull request previews |
| `.github/workflows/` | CI, previews and their daily cleanup |

## Conventions

- Every error body has a `code` and a `message`. A request that fails validation answers `400`
  with the code `invalid_request`.
- A schema change is a new numbered file in `migrations/`. An applied file is never edited.
- Only `app/db/repository.py` queries the database.
- Pages are rendered on the server with `string.Template`. Every value is escaped, and there is
  no JavaScript. The API docs at `/docs` are the one exception: they are Swagger UI.
- Each change comes with tests. A new dependency needs a reason in its pull request.
- A decision that others must follow gets a short record in `docs/adr/`.

## License

MIT. See `LICENSE`.
