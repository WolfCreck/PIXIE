"""PIXIE FastAPI server: chat, voice, persona, memory."""
import logging
import os
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, llm, memory, persona, stt, tts

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("pixie")

app = FastAPI(title="PIXIE")


class ChatRequest(BaseModel):
    text: str


class PersonaRequest(BaseModel):
    persona: dict


@app.get("/")
def index() -> FileResponse:
    return FileResponse(os.path.join(config.BASE_DIR, "pixie", "static", "index.html"))


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "llm_configured": bool(config.LLM_API_KEY),
        "stt": stt.available(),
        "tts": tts.available(),
    }


@app.get("/api/persona")
def get_persona() -> dict:
    return persona.load()


@app.put("/api/persona")
def put_persona(req: PersonaRequest) -> dict:
    persona.save(req.persona)
    return persona.load()


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text is required")
    result = llm.chat(req.text.strip())
    audio = tts.synthesize(result["reply"])
    if audio:
        result["audio"] = "/audio/" + os.path.basename(audio)
    return result


@app.post("/api/listen")
async def listen(file: UploadFile = File(...)) -> dict:
    ext = os.path.splitext(file.filename or "input.webm")[1] or ".webm"
    raw_path = os.path.join(config.AUDIO_DIR, f"input-{uuid.uuid4().hex}{ext}")
    with open(raw_path, "wb") as f:
        f.write(await file.read())
    try:
        text = stt.transcribe(raw_path)
    finally:
        os.unlink(raw_path)
    if not text:
        raise HTTPException(status_code=400, detail="no speech detected")
    return {"text": text}


@app.get("/audio/{name}")
def audio(name: str) -> FileResponse:
    if "/" in name or ".." in name:
        raise HTTPException(status_code=400, detail="bad name")
    path = os.path.join(config.AUDIO_DIR, name)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="not found")
    return FileResponse(path, media_type="audio/wav")


app.mount(
    "/static",
    StaticFiles(directory=os.path.join(config.BASE_DIR, "pixie", "static")),
    name="static",
)
