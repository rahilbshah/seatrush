import os

# Settings requires these, and seatrush.core.database builds the engine at import time.
# Dummy values: creating an engine doesn't connect, and no test here talks to a real DB.
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
