# 0005. Server-rendered web pages

- Status: accepted
- Date: 2026-12-08

## Context

The team wants a simple board in the browser without a frontend build or a template dependency.

## Decision

- The pages live in `app/web/pages.py`, their HTML in `app/web/templates/`, and their tests in
  `tests/test_web.py`.
- A page is rendered with `string.Template`. Every value is escaped with `html.escape`.
- Pages read and write data only through `app/db/repository.py`.
- Forms post `application/x-www-form-urlencoded` and answer with a `303` redirect.
- There is no JavaScript.

## Consequences

The pages work in any browser and are tested with `TestClient`. A richer interface would need a new
decision.
