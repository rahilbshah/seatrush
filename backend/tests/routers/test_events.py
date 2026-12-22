import uuid
from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from seatrush.core.database import get_db
from seatrush.main import app
from seatrush.models.event import Event
from seatrush.models.event_seat import EventSeat
from seatrush.models.event_section import EventSection
from seatrush.models.seat import Seat
from seatrush.models.section import Section
from seatrush.models.user import User
from seatrush.routers.auth import current_user
from seatrush.schemas.events import EventCreate
from seatrush.schemas.venues import SectionCreate, VenueCreate, VenueResponse
from seatrush.services import events as events_service
from seatrush.services.venues import create_venue

pytestmark = pytest.mark.anyio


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


async def make_venue(db: AsyncSession, city: str) -> VenueResponse:
    """Ten seats: Balcony A1 to A3 and B1 to B3, Stalls A1 to A4."""
    sections = [
        SectionCreate(name="Balcony", rows=2, seats_per_row=3),
        SectionCreate(name="Stalls", rows=1, seats_per_row=4),
    ]
    return await create_venue(db, VenueCreate(name="Town Hall", city=city, sections=sections))


@pytest.fixture
async def venue(db_session: AsyncSession) -> VenueResponse:
    return await make_venue(db_session, "Mumbai")


def event(venue: VenueResponse, **changes: Any) -> dict[str, Any]:
    return {
        "title": "Live in Mumbai",
        "venue_id": str(venue.id),
        "starts_at": "2027-03-05T20:00:00+05:30",
        "sales_open_at": "2027-02-01T10:00:00+05:30",
        "prices": [{"section_id": str(s.id), "price_paise": 150_000} for s in venue.sections],
        **changes,
    }


async def count(db: AsyncSession, model: type[Event] | type[EventSection] | type[EventSeat]) -> int:
    return await db.scalar(select(func.count()).select_from(model)) or 0


@pytest.mark.usefixtures("logged_in")
async def test_create_event_puts_every_seat_of_its_venue_on_sale(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    await make_venue(db_session, "Pune")  # its seats must not be listed

    async with client() as c:
        response = await c.post("/events", json=event(venue))

    assert response.status_code == 201
    created = response.json()
    assert created["seat_count"] == 10
    assert created["starts_at"] == "2027-03-05T14:30:00Z"
    assert [p["price_paise"] for p in created["prices"]] == [150_000, 150_000]

    listed = await db_session.execute(select(EventSeat.seat_id, EventSeat.status))
    rows = listed.all()
    venue_seats = await db_session.scalars(
        select(Seat.id).join(Section).where(Section.venue_id == venue.id)
    )
    assert {row.seat_id for row in rows} == set(venue_seats)
    assert {row.status for row in rows} == {"available"}


@pytest.mark.usefixtures("logged_in")
async def test_two_events_at_one_venue_each_get_their_own_seats(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    async with client() as c:
        friday = await c.post("/events", json=event(venue))
        saturday = await c.post("/events", json=event(venue, starts_at="2027-03-06T14:30:00Z"))

    assert (friday.json()["seat_count"], saturday.json()["seat_count"]) == (10, 10)
    assert await count(db_session, EventSeat) == 20


async def test_create_event_needs_a_login(db_session: AsyncSession, venue: VenueResponse) -> None:
    async with client() as c:
        response = await c.post("/events", json=event(venue))

    assert response.status_code == 401
    assert await count(db_session, Event) == 0


@pytest.mark.usefixtures("logged_in")
async def test_unknown_venue_is_a_404(venue: VenueResponse) -> None:
    async with client() as c:
        response = await c.post("/events", json=event(venue, venue_id=str(uuid.uuid4())))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VENUE_NOT_FOUND"


@pytest.mark.usefixtures("logged_in")
async def test_every_section_of_the_venue_needs_exactly_one_price(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    pune = await make_venue(db_session, "Pune")
    prices = event(venue)["prices"]
    foreign = {"section_id": str(pune.sections[0].id), "price_paise": 100}

    async with client() as c:
        missing = await c.post("/events", json=event(venue, prices=prices[:1]))
        extra = await c.post("/events", json=event(venue, prices=[*prices, foreign]))

    for response in (missing, extra):
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "PRICES_DO_NOT_MATCH_SECTIONS"
    assert await count(db_session, Event) == 0


@pytest.mark.usefixtures("logged_in")
@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"title": "  "}, id="blank title"),
        pytest.param({"starts_at": "2027-03-05T20:00:00"}, id="time without an offset"),
        pytest.param({"sales_open_at": "2027-03-05T14:30:00Z"}, id="sales open at the start"),
        pytest.param({"prices": []}, id="no prices"),
        pytest.param(
            {"prices": [{"section_id": str(uuid.UUID(int=1)), "price_paise": -1}]}, id="negative"
        ),
        pytest.param(
            {"prices": [{"section_id": str(uuid.UUID(int=1)), "price_paise": 1}] * 2},
            id="section priced twice",
        ),
    ],
)
async def test_invalid_events_are_refused(venue: VenueResponse, changes: dict[str, Any]) -> None:
    async with client() as c:
        response = await c.post("/events", json=event(venue, **changes))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.usefixtures("logged_in")
async def test_nothing_is_saved_when_copying_the_seats_fails(
    db_session: AsyncSession, venue: VenueResponse, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken_copy(*args: object) -> None:
        raise RuntimeError("database went away")

    monkeypatch.setattr(events_service, "copy_venue_seats", broken_copy)
    async with client() as c:
        with pytest.raises(RuntimeError, match="database went away"):
            await c.post("/events", json=event(venue))
    await db_session.rollback()  # what closing the request's session does

    assert await count(db_session, Event) == 0
    assert await count(db_session, EventSection) == 0


async def add_show(db: AsyncSession, venue: VenueResponse, title: str, days: int) -> uuid.UUID:
    """An event `days` from now (negative: in the past), with its prices and seats."""
    starts_at = datetime.now(UTC) + timedelta(days=days)
    data = event(
        venue, title=title, starts_at=starts_at, sales_open_at=starts_at - timedelta(days=30)
    )
    return (await events_service.create_event(db, EventCreate.model_validate(data))).id


async def test_list_shows_upcoming_events_soonest_first_in_pages(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    for title, days in (("Third", 30), ("First", 10), ("Over", -1), ("Second", 20)):
        await add_show(db_session, venue, title, days)

    async with client() as c:
        first = (await c.get("/events", params={"page_size": 2})).json()
        second = (await c.get("/events", params={"page_size": 2, "page": 2})).json()

    assert [e["title"] for e in first["items"]] == ["First", "Second"]
    assert [e["title"] for e in second["items"]] == ["Third"]
    assert (first["total"], second["page"], second["page_size"]) == (3, 2, 2)
    assert first["items"][0]["venue"]["city"] == "Mumbai"


@pytest.mark.parametrize("params", [{"page_size": 101}, {"page_size": 0}, {"page": 0}])
async def test_page_limits_are_enforced(params: dict[str, int]) -> None:
    async with client() as c:
        assert (await c.get("/events", params=params)).status_code == 422


async def test_event_page_shows_the_venue_and_the_price_of_each_section(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    event_id = await add_show(db_session, venue, "Live", 10)

    async with client() as c:
        response = await c.get(f"/events/{event_id}")

    assert response.status_code == 200
    page = response.json()
    assert (page["title"], page["venue"]["name"]) == ("Live", "Town Hall")
    prices = [(s["name"], s["price_paise"]) for s in page["sections"]]
    assert prices == [("Balcony", 150_000), ("Stalls", 150_000)]


async def test_unknown_event_or_section_is_a_404(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    pune = await make_venue(db_session, "Pune")
    event_id = await add_show(db_session, venue, "Live", 10)

    async with client() as c:
        no_event = await c.get(f"/events/{uuid.uuid4()}")
        other_venue = await c.get(f"/events/{event_id}/sections/{pune.sections[0].id}/seats")

    assert (no_event.status_code, other_venue.status_code) == (404, 404)
    assert no_event.json()["error"]["code"] == "EVENT_NOT_FOUND"
    assert other_venue.json()["error"]["code"] == "SECTION_NOT_FOUND"


async def test_seat_map_shows_one_section_in_order(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    event_id = await add_show(db_session, venue, "Live", 10)
    balcony = venue.sections[0].id

    async with client() as c:
        response = await c.get(f"/events/{event_id}/sections/{balcony}/seats")

    assert response.status_code == 200
    seats = response.json()["seats"]
    expected = [("A", 1), ("A", 2), ("A", 3), ("B", 1), ("B", 2), ("B", 3)]
    assert [(s["row"], s["number"]) for s in seats] == expected
    in_section = await db_session.scalars(select(Seat.id).where(Seat.section_id == balcony))
    assert {s["seat_id"] for s in seats} == {str(seat_id) for seat_id in in_section}


async def test_a_seat_sold_for_one_event_is_still_available_for_another(
    db_session: AsyncSession, venue: VenueResponse
) -> None:
    friday = await add_show(db_session, venue, "Friday", 10)
    saturday = await add_show(db_session, venue, "Saturday", 11)
    balcony = venue.sections[0].id
    a1 = select(Seat.id).where(Seat.section_id == balcony, Seat.row == "A", Seat.number == 1)
    await db_session.execute(
        update(EventSeat)
        .where(EventSeat.event_id == friday, EventSeat.seat_id == a1.scalar_subquery())
        .values(status="sold")
    )

    async with client() as c:
        maps = [
            (await c.get(f"/events/{event_id}/sections/{balcony}/seats")).json()["seats"]
            for event_id in (friday, saturday)
        ]

    assert [s["status"] for s in maps[0]] == ["sold"] + ["available"] * 5
    assert [s["status"] for s in maps[1]] == ["available"] * 6
