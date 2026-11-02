from contextlib import asynccontextmanager

from fastapi import FastAPI

from service.api.v1.statistics import router as statistics_router
from service.db.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="Device Testing Statistics API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(
    statistics_router,
    prefix="/api/v1",
)
