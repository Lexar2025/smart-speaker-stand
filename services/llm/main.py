import os
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="LLM Stub")
DELAY_MS = int(os.getenv("REPLY_DELAY_MS", "200"))


class Prompt(BaseModel):
    prompt: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "llm-stub"}


@app.post("/generate")
def generate(body: Prompt):
    return {"text": f"ИИ-агент (модель Ollama-stub): получено «{body.prompt}». Всё работает штатно!"}
