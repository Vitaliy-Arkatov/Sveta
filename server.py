import os

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_KEY = os.getenv("OPENROUTER_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemma-3-27b-it:free")
HA_URL = os.getenv("HA_URL", "").rstrip("/")
HA_TOKEN = os.getenv("HA_TOKEN", "").strip()

app = FastAPI(title="Sveta")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    text: str
    image: str | None = None


@app.get("/api/health")
async def health():
    return {
        "ok": True,
        "openrouter_configured": bool(OPENROUTER_KEY),
        "home_assistant_configured": bool(HA_URL and HA_TOKEN),
    }


@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not OPENROUTER_KEY:
        raise HTTPException(500, "OPENROUTER_KEY не настроен")

    user_content = [{"type": "text", "text": request.text}]
    if request.image:
        user_content.append({
            "type": "image_url",
            "image_url": {"url": request.image},
        })

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Ты — Светлана, милая, живая и остроумная девушка-робот. "
                    "Планшет — это твоё лицо, ты видишь собеседника через "
                    "фронтальную камеру. Отвечай коротко, естественно, на ты."
                ),
            },
            {"role": "user", "content": user_content},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": "Bearer " + OPENROUTER_KEY,
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://vitaliy-arkatov.github.io/Sveta/",
                    "X-Title": "Sveta Robot",
                },
                json=payload,
            )
    except httpx.TimeoutException:
        raise HTTPException(504, "Провайдер OpenRouter не ответил вовремя")
    except httpx.RequestError as exc:
        raise HTTPException(502, "Не удалось связаться с OpenRouter: " + str(exc))

    try:
        data = response.json()
    except ValueError:
        raise HTTPException(
            response.status_code,
            "OpenRouter ответил некорректным JSON: " + response.text[:500],
        )

    if not response.is_success:
        error = data.get("error", data)
        message = error.get("message") if isinstance(error, dict) else str(error)
        raise HTTPException(
            response.status_code,
            "Провайдер OpenRouter: " + (message or response.text[:500]),
        )

    try:
        reply = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise HTTPException(502, "OpenRouter вернул ответ без текста")

    return {"reply": reply}


app.mount("/", StaticFiles(directory=".", html=True), name="static")
