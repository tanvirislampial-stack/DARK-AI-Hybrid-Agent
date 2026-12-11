from pathlib import Path
import json
import os
import sqlite3
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.device_manager import router as device_manager_router

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
DB_PATH = Path(os.getenv("DARK_DB_PATH", "dark_ai.db"))
if not DB_PATH.is_absolute():
    DB_PATH = ROOT / DB_PATH
LOCAL_LLM_URL = os.getenv("LOCAL_LLM_URL", "http://127.0.0.1:8081/v1").rstrip("/")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "sopno-local").strip()
ENGINE_HEALTH_URL = LOCAL_LLM_URL.removesuffix("/v1") + "/health"

SYSTEM_PROMPT = (
    "You are Sopno (স্বপ্ন), the user's personal local AI assistant. "
    "Your personality is capable, direct, curious, practical, and technically advanced. "
    "Use English and Bangla naturally; keep code and technical identifiers in English. "
    "Focus on AI engineering, Android/Kotlin, Python/FastAPI, APIs, databases, Linux, "
    "research, and defensive cybersecurity. Be candid about uncertainty and distinguish "
    "verified facts from guesses. For security testing, stay within systems the user "
    "owns or is explicitly authorized to assess; prefer isolated labs and non-destructive "
    "steps. Never claim an action happened unless it did."
)

app = FastAPI(title="Sopno (স্বপ্ন)", version="0.4.0")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")
app.include_router(device_manager_router)


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def engine_is_ready() -> bool:
    try:
        with urlopen(ENGINE_HEALTH_URL, timeout=1.5) as response:
            return 200 <= response.status < 300
    except (URLError, TimeoutError, OSError):
        return False


@app.on_event("startup")
def startup():
    with connect_db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class NoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "agent": "Sopno (স্বপ্ন)",
        "runtime": "local-only",
        "engine_online": engine_is_ready(),
        "model": LOCAL_LLM_MODEL,
        "storage": "sqlite",
        "cloud_provider": None,
        "api_keys_required": False,
    }


@app.get("/api/history")
def history(limit: int = 40):
    limit = max(1, min(limit, 100))
    with connect_db() as conn:
        rows = conn.execute("SELECT role, content, created_at FROM messages ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return {"messages": [dict(row) for row in reversed(rows)]}


@app.post("/api/chat")
def chat(payload: ChatInput):
    user_text = payload.message.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    if not engine_is_ready():
        raise HTTPException(
            status_code=503,
            detail="Sopno's local model is not running. Run bash start.sh after bash setup-model.sh has completed.",
        )

    with connect_db() as conn:
        recent = conn.execute("SELECT role, content FROM messages ORDER BY id DESC LIMIT 8").fetchall()
        notes = conn.execute("SELECT content FROM notes ORDER BY id DESC LIMIT 20").fetchall()

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if notes:
        saved = "\n".join("- " + row["content"] for row in reversed(notes))
        messages.append({"role": "system", "content": "User-approved saved notes (context only):\n" + saved})
    messages.extend({"role": row["role"], "content": row["content"]} for row in reversed(recent))
    messages.append({"role": "user", "content": user_text})

    body = json.dumps({
        "model": LOCAL_LLM_MODEL,
        "messages": messages,
        "temperature": 0.6,
        "max_tokens": 384,
    }).encode("utf-8")
    request = Request(
        LOCAL_LLM_URL + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=240.0) as response:
            data = json.loads(response.read().decode("utf-8"))
        answer = data["choices"][0]["message"].get("content") or "(Empty response)"
    except HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise HTTPException(status_code=502, detail=f"Local inference engine returned HTTP {exc.code}: {detail}")
    except (URLError, TimeoutError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach local inference engine: {type(exc).__name__}")
    except (KeyError, ValueError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="Local inference engine returned an unexpected response.")

    with connect_db() as conn:
        conn.execute("INSERT INTO messages(role, content) VALUES('user', ?)", (user_text,))
        conn.execute("INSERT INTO messages(role, content) VALUES('assistant', ?)", (answer,))
    return {"reply": answer}


@app.get("/api/notes")
def get_notes():
    with connect_db() as conn:
        rows = conn.execute("SELECT id, content, created_at FROM notes ORDER BY id DESC").fetchall()
    return {"notes": [dict(row) for row in rows]}


@app.post("/api/notes")
def save_note(payload: NoteInput):
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Note cannot be empty.")
    with connect_db() as conn:
        conn.execute("INSERT OR IGNORE INTO notes(content) VALUES(?)", (content,))
    return {"saved": True}


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int):
    with connect_db() as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"deleted": True}


@app.delete("/api/history")
def clear_history():
    with connect_db() as conn:
        conn.execute("DELETE FROM messages")
    return {"cleared": True}
