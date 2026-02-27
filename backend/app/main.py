from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.db.database import connect_db, close_db
from app.api.routes.auth import router as auth_router
from app.api.routes.chat import router as chat_router
from app.api.routes.tasks import router as tasks_router
from app.api.routes.goals import router as goals_router
from app.api.routes.misc import schedule_router, persona_router, activity_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()


app = FastAPI(
    title="Dexa API",
    description="Digital Executive Assistant — Understand → Organize → Decide → Remember → Improve",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(tasks_router, prefix="/api")
app.include_router(goals_router, prefix="/api")
app.include_router(schedule_router, prefix="/api")
app.include_router(persona_router, prefix="/api")
app.include_router(activity_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "app": "Dexa",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
