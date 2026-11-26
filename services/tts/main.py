from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="TTS Stub")


class TTSRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "tts-stub"}


@app.post("/synthesize")
def synthesize(body: TTSRequest):
    return {"status": "synthesized", "chars": len(body.text), "audio_format": "wav"}
