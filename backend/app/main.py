"""
FastAPI application entrypoint.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.routers import jobs, screening, reports
from app.routers.interview_ws import router as ws_router

app = FastAPI(
    title="Kaliber API",
    description="AI-powered hiring pipeline",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
app.include_router(screening.router, prefix="/jobs", tags=["Screening"])
app.include_router(reports.router, prefix="/candidates", tags=["Reports"])
app.include_router(ws_router, tags=["Interview WebSocket"])
