from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from seatrush.core.config import get_settings
from seatrush.core.database import engine
from seatrush.core.errors import register_error_handlers
from seatrush.core.redis import get_redis_client
from seatrush.routers import auth, events, health, orders, venues

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Lifespan context manager for FastAPI app."""
    # Startup code here (if needed)
    yield
    await engine.dispose()  # Dispose of the engine on shutdown
    await get_redis_client().aclose()  # Close the Redis client on shutdown

    # Shutdown code here (if needed)


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_error_handlers(app)
app.include_router(health.router)
app.include_router(auth.router, prefix="/auth")
app.include_router(venues.router, prefix="/venues")
app.include_router(events.router, prefix="/events")
app.include_router(orders.router, prefix="/orders")
if __name__ == "__main__":
    uvicorn.run(
        "seatrush.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "local",
    )
