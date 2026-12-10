# 0007. The API docs are served by the app

- Status: accepted
- Date: 2026-12-10

## Context

FastAPI's default `/docs` page loads Swagger UI's script and style sheet from `cdn.jsdelivr.net`,
and `/redoc` loads ReDoc and its fonts from other hosts. A pull request preview (ADR 0006) is
tested in a browser that may reach only the preview's own host. There, `/docs` stays blank and its
"Try it out" cannot be used.

## Decision

- Swagger UI's files are kept in the repository under `app/static/swagger-ui/`:
  `swagger-ui-bundle.js`, `swagger-ui.css` and `favicon-32x32.png` from the npm package
  `swagger-ui-dist` 5.36.0, unchanged, with its `LICENSE`, `NOTICE` and
  `swagger-ui-bundle.js.LICENSE.txt` (Apache-2.0).
- The app serves `app/static/` at `/static` with Starlette's `StaticFiles`. No dependency is added.
  The `Dockerfile` copies `app/`, so the preview image carries the files.
- The app turns off FastAPI's own docs (`docs_url=None`) and serves `/docs` with
  `get_swagger_ui_html`, pointing at the files under `/static/swagger-ui/`. `/openapi.json` stays.
- `/redoc` is turned off (`redoc_url=None`), since it would load from other hosts too.
- `tests/test_docs.py` checks that `/docs` names only local asset URLs and that each one is served
  with the right content type.
- To update Swagger UI, replace the files with those of a newer `swagger-ui-dist` release, and
  name the version here and in the README.

## Consequences

`/docs` works wherever the app is reachable, with no outside host. The repository carries about
2 MB of vendored files, and their updates are a manual step. `/redoc` answers `404`.
