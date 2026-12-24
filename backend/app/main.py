from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, closing

from fastapi import FastAPI

from app.api import health
from app.db.database import connect, migrate
from app.settings import database_path


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    with closing(connect(database_path())) as connection:
        migrate(connection)
    yield


app = FastAPI(title="Sample Library", lifespan=lifespan)
app.include_router(health.router, prefix="/api")
