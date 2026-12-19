import anyio.to_thread
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()


DUMMY_HASH = _hasher.hash("seatrush-dummy-password")


async def hash_password(plain: str) -> str:
    return await anyio.to_thread.run_sync(_hasher.hash, plain)


async def verify_password(plain: str, hashed: str) -> bool:
    return await anyio.to_thread.run_sync(_hasher.verify, plain, hashed)
