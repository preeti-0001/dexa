from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.db.database import connect_db, close_db
from app.api.routes.auth import router as auth_router
from app.api.routes.chat import router as chat_router
from app.api.routes.tasks import router as tasks_router
from app.api.routes.goals import router as goals_router
from app.api.routes.plans import router as plans_router
from app.api.routes.misc import schedule_router, persona_router, activity_router

from app.core.audio.audio import transcribe, speak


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
app.include_router(plans_router, prefix="/api")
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

import tempfile
import whisper
from TTS.api import TTS
  

whisper_model = whisper.load_model("tiny") #("base")
tts = TTS("tts_models/en/ljspeech/tacotron2-DDC")

BUFFER_SIZE = 5  # number of chunks before processing

@app.websocket("/ws/audio")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    buffer = []

    while True:
        audio_chunk = await ws.receive_bytes()
        buffer.append(audio_chunk)

        if len(buffer) >= BUFFER_SIZE:
            # 🔥 Combine chunks
            audio_data = b"".join(buffer)
            buffer = []

            # Save temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as f:
                f.write(audio_data)
                temp_path = f.name

            # 🧠 Transcribe
            segments, _ = whisper_model.transcribe(temp_path)
            text = " ".join([seg.text for seg in segments])

            print("User:", text)

            if text.strip() == "":
                continue

            # 🤖 Your logic (replace later with AI agent)
            response_text = f"You said: {text}"

            # 🔊 TTS
            tts_path = temp_path.replace(".webm", ".wav")
            tts.tts_to_file(text=response_text, file_path=tts_path)

            # Send audio back
            with open(tts_path, "rb") as f:
                await ws.send_bytes(f.read())