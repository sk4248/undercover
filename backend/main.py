"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import db, records, work


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Seed a new database when the backend starts."""
    db.prepare()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)
app.include_router(records.router)
app.include_router(work.router)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}
