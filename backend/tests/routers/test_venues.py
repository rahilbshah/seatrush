from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx2
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.main import app
from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.user import User
from seatrush.models.venue import Venue
from seatrush.routers.auth import current_user
from seatrush.services import venues as venues_service

pytestmark = pytest.mark.anyio


def section(name: str = "Balcony", rows: int = 2, seats_per_row: int = 3) -> dict[str, Any]:
    return {"name": name, "rows": rows, "seats_per_row": seats_per_row}


def venue(**changes: Any) -> dict[str, Any]:
    return {"name": "Town Hall", "city": "Mumbai", "sections": [section()], **changes}


def client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), base_url="http://test")


@pytest.fixture(autouse=True)
def use_test_session(db_session: AsyncSession) -> Iterator[None]:
    """Requests use the test's session, so everything they write is rolled back after."""

    async def override() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def logged_in() -> None:
    app.dependency_overrides[current_user] = lambda: User(username="fan", email="fan@example.com")


async def count(db: AsyncSession, model: type[Venue] | type[Section] | type[Seat]) -> int | None:
    return await db.scalar(select(func.count()).select_from(model))


@pytest.mark.usefixtures("logged_in")
async def test_create_venue_saves_every_seat(db_session: AsyncSession) -> None:
    body = venue(name="  Town Hall ", sections=[section(), section("Stalls", 1, 4)])

    async with client() as c:
        response = await c.post("/venues", json=body)

    assert response.status_code == 201
    created = response.json()
    assert (created["name"], created["city"]) == ("Town Hall", "Mumbai")
    assert [(s["name"], s["seat_count"]) for s in created["sections"]] == [
        ("Balcony", 6),
        ("Stalls", 4),
    ]

    stalls_id = created["sections"][1]["id"]
    seats = await db_session.execute(
        select(Seat.row, Seat.number).where(Seat.section_id == stalls_id).order_by(Seat.number)
    )
    assert [tuple(seat) for seat in seats] == [("A", 1), ("A", 2), ("A", 3), ("A", 4)]
    assert await count(db_session, Seat) == 10


async def test_create_venue_needs_a_login(db_session: AsyncSession) -> None:
    async with client() as c:
        response = await c.post("/venues", json=venue())

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"
    assert await count(db_session, Venue) == 0


@pytest.mark.usefixtures("logged_in")
@pytest.mark.parametrize(
    "body",
    [
        pytest.param(venue(name="   "), id="blank name"),
        pytest.param(venue(sections=[]), id="no sections"),
        pytest.param(venue(sections=[section(rows=0)]), id="no rows"),
        pytest.param(venue(sections=[section(rows=27)]), id="more rows than letters"),
        pytest.param(venue(sections=[section(seats_per_row=101)]), id="row too long"),
        pytest.param(venue(sections=[section(), section()]), id="same section twice"),
        pytest.param(
            venue(sections=[section(f"S{i}", 26, 100) for i in range(20)]), id="over 50,000 seats"
        ),
    ],
)
async def test_invalid_venues_are_refused(db_session: AsyncSession, body: dict[str, Any]) -> None:
    async with client() as c:
        response = await c.post("/venues", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert await count(db_session, Venue) == 0


@pytest.mark.usefixtures("logged_in")
async def test_nothing_is_saved_when_the_seats_fail(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken_insert(*args: object) -> None:
        raise RuntimeError("database went away")

    monkeypatch.setattr(venues_service, "insert_seats", broken_insert)
    async with client() as c:
        with pytest.raises(RuntimeError, match="database went away"):
            await c.post("/venues", json=venue())
    await db_session.rollback()  # what closing the request's session does

    assert await count(db_session, Venue) == 0
    assert await count(db_session, Section) == 0
