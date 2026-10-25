from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness: the process is up. Never checks dependencies, so a DB outage
    doesn't make the orchestrator restart every container."""
    return {"status": "ok"}
