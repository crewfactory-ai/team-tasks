from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api import errors, tasks
from app.middleware import RequestLogMiddleware
from app.web import pages

STATIC_DIR = Path(__file__).parent / "static"

# The API docs load Swagger UI from app/static/, not from a CDN (ADR 0007).
app = FastAPI(title="team-tasks", version="0.1.0", docs_url=None, redoc_url=None)
app.add_middleware(RequestLogMiddleware)
errors.install(app)
app.include_router(tasks.router)
app.include_router(pages.router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/docs", include_in_schema=False)
def docs() -> HTMLResponse:
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - API docs",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
        swagger_favicon_url="/static/swagger-ui/favicon-32x32.png",
    )


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}
