import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

ASSETS = {
    "/static/swagger-ui/swagger-ui-bundle.js": "text/javascript",
    "/static/swagger-ui/swagger-ui.css": "text/css",
    "/static/swagger-ui/favicon-32x32.png": "image/png",
}


def asset_urls(html):
    return set(re.findall(r'(?:src|href)="([^"]+)"', html))


def test_docs_page_loads_swagger_ui_from_the_app():
    response = TestClient(app).get("/docs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert asset_urls(response.text) == set(ASSETS)
    assert "cdn.jsdelivr.net" not in response.text
    assert "https://" not in response.text
    assert "'/openapi.json'" in response.text


@pytest.mark.parametrize(("url", "content_type"), ASSETS.items())
def test_each_docs_asset_is_served(url, content_type):
    response = TestClient(app).get(url)

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == content_type
    assert response.content


def test_openapi_schema_is_served():
    response = TestClient(app).get("/openapi.json")

    assert response.status_code == 200
    assert "/v1/tasks" in response.json()["paths"]


def test_redoc_is_not_served():
    assert TestClient(app).get("/redoc").status_code == 404
