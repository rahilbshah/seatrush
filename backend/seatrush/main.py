import uvicorn
from fastapi import FastAPI

from seatrush.core.config import get_settings
from seatrush.routers import health

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(health.router)

if __name__ == "__main__":
    uvicorn.run(
        "seatrush.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "local",
    )
