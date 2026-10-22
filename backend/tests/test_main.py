from fastapi.testclient import TestClient

from seatrush.core.config import Settings
from seatrush.main import create_app


def test_create_app_uses_given_settings() -> None:
    settings = Settings(app_name="Factory Test", environment="test")

    app = create_app(settings)

    assert app.title == "Factory Test"
    assert app.state.settings is settings


def test_app_serves_openapi_schema() -> None:
    client = TestClient(create_app(Settings(environment="test")))

    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "SeatRush API"
