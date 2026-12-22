import uuid

from seatrush.services.venues import build_seats


def test_build_seats_labels_rows_with_letters_and_numbers_from_one() -> None:
    section_id = uuid.uuid4()

    seats = build_seats(section_id, rows=2, seats_per_row=3)

    assert [(s["row"], s["number"]) for s in seats] == [
        ("A", 1),
        ("A", 2),
        ("A", 3),
        ("B", 1),
        ("B", 2),
        ("B", 3),
    ]
    assert {s["section_id"] for s in seats} == {section_id}


def test_build_seats_reaches_row_z() -> None:
    seats = build_seats(uuid.uuid4(), rows=26, seats_per_row=100)

    assert len(seats) == 2600
    assert (seats[-1]["row"], seats[-1]["number"]) == ("Z", 100)
