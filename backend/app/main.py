from fastapi import FastAPI

from app.api import health

app = FastAPI(title="Sample Library")
app.include_router(health.router, prefix="/api")
