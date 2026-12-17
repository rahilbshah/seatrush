import time

import anyio
import pytest

from seatrush.core.security import hash_password, verify_password

pytestmark = pytest.mark.anyio


async def test_hash_is_argon2id_and_never_the_plain_password() -> None:
    hashed = await hash_password("correct horse")

    assert hashed.startswith("$argon2id$")
    assert "correct horse" not in hashed


async def test_same_password_gets_a_different_hash_each_time() -> None:
    assert await hash_password("same") != await hash_password("same")


async def test_verify_accepts_the_right_password() -> None:
    hashed = await hash_password("correct horse")

    assert await verify_password("correct horse", hashed) is True


async def test_verify_rejects_a_wrong_password() -> None:
    hashed = await hash_password("correct horse")

    assert await verify_password("wrong horse", hashed) is False


async def test_hashing_does_not_block_the_event_loop() -> None:
    # A ticker that should keep running while argon2 works. If hashing ran on the event
    # loop, the ticker would be frozen for the whole hash (~18 ms each on Rahil's Mac).
    ticks: list[float] = []

    async def ticker() -> None:
        while True:
            ticks.append(time.perf_counter())
            await anyio.sleep(0.001)

    async with anyio.create_task_group() as tg:
        tg.start_soon(ticker)
        start = time.perf_counter()
        for _ in range(3):
            await hash_password("pw")
        elapsed = time.perf_counter() - start
        tg.cancel_scope.cancel()

    # A blocked loop barely ticks at all, so check the count before the gaps.
    assert len(ticks) >= 5, f"ticker ran only {len(ticks)} times: the event loop was blocked"
    biggest_gap = max(b - a for a, b in zip(ticks, ticks[1:], strict=False))
    assert biggest_gap < elapsed / 3  # never frozen for a whole hash
