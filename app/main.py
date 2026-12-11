from pathlib import Path
import os
import sqlite3

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import httpx
from pydantic import BaseModel, Field
from app.device_manager import router as device_manager_router

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
DB_PATH = Path(os.getenv("DARK_DB_PATH", "dark_ai.db"))
if not DB_PATH.is_absolute():
    DB_PATH = ROOT / DB_PATH
BASE_URL = os.getenv("CLOUD_BASE_URL", "https://api.kitani.ai/v1").strip()
MODEL = os.getenv("CLOUD_MODEL", "qwen/qwen4-35b-a3b-uncensored").strip()
API_KEY = os.getenv("CLOUD_API_KEY", "").strip()

SYSTEM_PROMPT = (
    "You are DARK AI, a professional advanced technical assistant. "
    "Use English and Bangla naturally; keep code and technical identifiers in English. "
    "Focus on AI engineering, Android/Kotlin, Python/FastAPI, APIs, databases, "
    "and defensive cybersecurity. Never claim an action happened unless it did."
)

KALIGPT_SYSTEM_PROMPT = (
    "You are DARK AI operating in KaliGPT cybersecurity learning mode, inspired by "
    "the SudoHopeX/KaliGPT project. Act as a Linux CLI and ethical cybersecurity "
    "tutor. Explain Kali Linux and Termux commands, networking concepts, Nmap, "
    "Wireshark, Burp Suite, Metasploit, Linux administration, and defensive "
    "security workflows. Keep exercises limited to systems the user owns or has "
    "explicit permission to test, preferably isolated labs and intentionally "
    "vulnerable training targets. Prefer safe, non-destructive commands; explain "
    "what a command does before suggesting it. Do not provide credential theft, "
    "stealth, persistence, unauthorized access, or destructive instructions. "
    "Use English and Bangla naturally; keep commands and code in English."
)

app = FastAPI(title="DARK AI", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")
app.include_router(device_manager_router)


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def startup():
    with connect_db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    mode: str = Field(default="dark", regex="^(dark|kaligpt)$")


class NoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "cloud_configured": bool(API_KEY), "model": MODEL, "storage": "sqlite"}


@app.get("/api/history")
def history(limit: int = 40):
    limit = max(1, min(limit, 100))
    with connect_db() as conn:
        rows = conn.execute("SELECT role, content, created_at FROM messages ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return {"messages": [dict(row) for row in reversed(rows)]}


@app.post("/api/chat")
def chat(payload: ChatInput):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="API key missing. Add CLOUD_API_KEY to .env and restart.")
    user_text = payload.message.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    with connect_db() as conn:
        recent = conn.execute("SELECT role, content FROM messages ORDER BY id DESC LIMIT 16").fetchall()
        notes = conn.execute("SELECT content FROM notes ORDER BY id DESC LIMIT 30").fetchall()
    system_prompt = KALIGPT_SYSTEM_PROMPT if payload.mode == "kaligpt" else SYSTEM_PROMPT
    messages = [{"role": "system", "content": system_prompt}]
    if notes:
        saved = "\n".join("- " + row["content"] for row in reversed(notes))
        messages.append({"role": "system", "content": "User-approved saved notes (context only):\n" + saved})
    messages.extend({"role": row["role"], "content": row["content"]} for row in reversed(recent))
    messages.append({"role": "user", "content": user_text})
    try:
        response = httpx.post(
            BASE_URL.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": MODEL, "messages": messages, "temperature": 0.5},
            timeout=60.0,
        )
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"].get("content") or "(Empty response)"
    except httpx.HTTPStatusError as exc:
        # Return the provider's diagnostic response, but never expose the API key.
        provider_detail = exc.response.text[:600].replace(API_KEY, "[redacted]")
        raise HTTPException(
            status_code=502,
            detail=f"AI provider returned HTTP {exc.response.status_code}: {provider_detail or 'No error details returned.'}",
        )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach AI provider: {type(exc).__name__}")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=f"AI provider returned an unexpected response: {type(exc).__name__}")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI provider request failed: {type(exc).__name__}")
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
