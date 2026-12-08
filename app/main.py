from fastapi import FastAPI

from app.api import errors, tasks
from app.middleware import RequestLogMiddleware
from app.web import pages

app = FastAPI(title="team-tasks", version="0.1.0")
app.add_middleware(RequestLogMiddleware)
errors.install(app)
app.include_router(tasks.router)
app.include_router(pages.router)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
