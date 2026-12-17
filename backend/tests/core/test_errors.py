from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from seatrush.core.errors import AppError, register_error_handlers


class SeatTaken(AppError):
    status_code = 409
    code = "SEAT_UNAVAILABLE"


class Body(BaseModel):
    quantity: int


def make_app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/boom")
    async def boom() -> None:
        raise SeatTaken("Seat A1 is already taken.")

    @app.post("/items")
    async def items(body: Body) -> Body:
        return body

    return app


def test_domain_error_uses_the_standard_shape() -> None:
    response = TestClient(make_app()).get("/boom", headers={"x-request-id": "req-123"})

    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "SEAT_UNAVAILABLE",
            "message": "Seat A1 is already taken.",
            "request_id": "req-123",
        }
    }
    assert response.headers["x-request-id"] == "req-123"


def test_request_id_is_generated_when_the_caller_sends_none() -> None:
    response = TestClient(make_app()).get("/boom")

    assert len(response.json()["error"]["request_id"]) == 32


def test_validation_error_uses_the_standard_shape() -> None:
    response = TestClient(make_app()).post("/items", json={"quantity": "lots"})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"].startswith("body.quantity:")
