"""Neurolous Character Actor: a local-first server that performs characters.

Each character has its own sheet, memories, voice and conversation history.
Heavy dependencies (Ollama, Chroma, Chatterbox) are loaded on first use so the
server starts quickly and still runs when voice is unavailable.
"""
import csv
import hashlib
import io
import json
import os
import re
import socket
import sqlite3
import tempfile
import threading
from datetime import datetime
from typing import Iterator, List, Optional

from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import acting
import characters as chars
import knowledge

# --- PATHS ---
BASE_DIR = chars.BASE_DIR
DATA_DIR = chars.DATA_DIR
CHROMA_PATH = os.path.join(DATA_DIR, "chroma_db")
DB_PATH = os.path.join(DATA_DIR, "conversation_history.db")
VOICE_CACHE_PATH = os.path.join(DATA_DIR, "voice_cache")
STATIC_DIR = os.path.join(BASE_DIR, "static")
LEGACY_VOICE_DIR = os.path.join(BASE_DIR, "..", "VoiceCloning", "voice_samples")

MAX_VOICE_SAMPLE_BYTES = 20 * 1024 * 1024
MAX_AVATAR_BYTES = 5 * 1024 * 1024
STARTER_TEMPLATE = "walt"  # the character a fresh install starts with
MEMORIES_PER_TURN = 4

app = FastAPI(
    title="Neurolous: Character Actor",
    description="Local-first framework for realistic AI character performances",
)

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(VOICE_CACHE_PATH, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(chars.CharacterNotFound)
async def character_not_found(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Character not found."})


# --- CONVERSATION HISTORY (SQLite) ---
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_sqlite():
    conn = db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            user_msg TEXT,
            bot_res TEXT,
            lat REAL,
            lon REAL,
            type TEXT,
            character_id TEXT
        )
    ''')
    columns = [row["name"] for row in conn.execute("PRAGMA table_info(turns)")]
    if "character_id" not in columns:  # database from before multi-character support
        conn.execute("ALTER TABLE turns ADD COLUMN character_id TEXT")
    conn.commit()
    conn.close()


def save_turn(character_id: str, user_msg: str, bot_res: str, turn_type: str,
              lat: float = 0.0, lon: float = 0.0):
    conn = db()
    conn.execute(
        "INSERT INTO turns (timestamp, user_msg, bot_res, lat, lon, type, character_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (datetime.now().isoformat(), user_msg, bot_res, lat, lon, turn_type, character_id),
    )
    conn.commit()
    conn.close()


def recent_turns(character_id: str, limit: int) -> List[dict]:
    """Most recent turns for a character, oldest first."""
    if limit <= 0:
        return []
    conn = db()
    rows = conn.execute(
        "SELECT id, timestamp, user_msg, bot_res FROM turns WHERE character_id = ? ORDER BY id DESC LIMIT ?",
        (character_id, limit),
    ).fetchall()
    conn.close()
    return [dict(row) for row in reversed(rows)]


def bootstrap():
    """Prepare storage, upgrade a pre-actor install, and make sure a character exists."""
    init_sqlite()
    migrated = chars.migrate_legacy_persona()
    if migrated:
        conn = db()
        conn.execute("UPDATE turns SET character_id = ? WHERE character_id IS NULL", (migrated["id"],))
        conn.commit()
        conn.close()
        print(f"Backend: Migrated legacy persona to character '{migrated['id']}'.")
    if not chars.list_ids():
        create_from_template(STARTER_TEMPLATE, {})


def create_from_template(template_id: str, overrides: dict) -> dict:
    """Create a character from a template, with any portrait and knowledge it ships with."""
    template = chars.get_template(template_id) or {}
    data = {**template, **{k: v for k, v in overrides.items() if v not in ("", None, [])}}
    character = chars.create_character(data)
    if template:
        chars.copy_template_avatar(template_id, character["id"])
        knowledge.copy_template_knowledge(template_id, character["id"])
    return chars.get_character(character["id"])


bootstrap()


# --- MEMORY (ChromaDB, one collection per character) ---
_stores = {}
_stores_lock = threading.Lock()


def get_store(character: dict):
    """The character's vector store, opened on first use."""
    name = character["memory_collection"]
    with _stores_lock:
        if name not in _stores:
            from langchain_chroma import Chroma
            from langchain_ollama import OllamaEmbeddings
            embeddings = OllamaEmbeddings(model=chars.load_settings()["embedding_model"])
            _stores[name] = Chroma(
                collection_name=name, persist_directory=CHROMA_PATH, embedding_function=embeddings
            )
        return _stores[name]


def _clean(doc: str) -> str:
    return doc[len("passage: "):] if doc.startswith("passage: ") else doc


def ensure_knowledge_indexed(character: dict, force: bool = False) -> bool:
    """Bring the search index in line with the character's knowledge documents.

    Runs on first use and after any edit, so documents that ship with a template or
    were saved while Ollama was offline still get indexed. Returns True if up to date.
    """
    cid = character["id"]
    if not force and knowledge.is_indexed(cid):
        return True
    store = get_store(character)
    for category, entries in knowledge.all_entries(cid).items():
        existing = store._collection.get(where={"type": category})
        if existing["ids"]:
            store._collection.delete(ids=existing["ids"])
        if entries:
            store.add_texts(
                texts=[f"passage: {e['text']}" for e in entries],
                metadatas=[{"source": "knowledge", "type": category, "title": e["title"],
                            "year": e["year"] or "Unknown", "raw_text": e["text"]} for e in entries],
            )
    knowledge.mark_indexed(cid)
    return True


def search_memories(character: dict, query: str, k: int = MEMORIES_PER_TURN) -> List[str]:
    """Memories relevant to what was just said. Never fails the conversation."""
    try:
        ensure_knowledge_indexed(character)
        results = get_store(character).similarity_search(query, k=k)
        return [_clean(r.page_content) for r in results]
    except Exception as e:
        print(f"Memory search unavailable: {e}")
        return []


def _replace_memories(character: dict, memory_type: str, texts: List[str], metadatas: List[dict]):
    store = get_store(character)
    try:
        existing = store._collection.get(where={"type": memory_type})
        if existing["ids"]:
            store._collection.delete(ids=existing["ids"])
    except Exception:
        pass
    store.add_texts(texts=[f"passage: {t}" for t in texts], metadatas=metadatas)


def process_csv_ingestion(character: dict, file_path: str) -> int:
    """Load facts from a CSV, replacing the character's existing facts."""
    texts, metadatas = [], []
    with open(file_path, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            text = row.get("text_chunk") or row.get("text") or row.get("fact")
            if text:
                texts.append(text)
                metadatas.append({
                    "source": "upload", "type": "fact",
                    "year": row.get("year") or "Unknown", "raw_text": text,
                })
    if texts:
        _replace_memories(character, "fact", texts, metadatas)
    return len(texts)


def process_document_ingestion(character: dict, file_path: str, is_pdf: bool) -> int:
    """Load a PDF or text document (writings, scripts, journals), replacing earlier ones."""
    if is_pdf:
        import fitz  # PyMuPDF
        with fitz.open(file_path) as doc:
            full_text = "".join(page.get_text() for page in doc)
    else:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            full_text = f.read()
    if not full_text.strip():
        return 0
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    chunks = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100).split_text(full_text)
    if chunks:
        # "philosophy" is the historical name for this memory type; kept so old data still matches.
        _replace_memories(character, "philosophy", chunks,
                          [{"source": "upload", "type": "philosophy"} for _ in chunks])
    return len(chunks)


# --- LANGUAGE MODEL (Ollama) ---
def llm_stream(messages: List[dict], image_path: Optional[str] = None) -> Iterator[str]:
    """Stream the character's spoken reply. Hidden reasoning is never yielded."""
    import ollama
    settings = chars.load_settings()
    if image_path:
        messages = messages[:-1] + [{**messages[-1], "images": [image_path]}]

    attempts = [{"think": True}, {}] if settings["thinking"] else [{"think": False}, {}]
    last_error = None
    for extra in attempts:
        yielded = False
        try:
            for chunk in ollama.chat(model=settings["model"], messages=messages, stream=True,
                                     options={"num_ctx": settings["context_length"]}, **extra):
                token = chunk["message"].get("content") or ""
                if token:
                    yielded = True
                    yield token
            return
        except Exception as e:  # older client or a model without a thinking mode
            if yielded:
                raise
            last_error = e
    raise last_error


# --- VOICE (Chatterbox, loaded on first use) ---
_voice_engine = None
_voice_failed = False
_voice_lock = threading.Lock()


def get_voice_engine():
    global _voice_engine, _voice_failed
    with _voice_lock:
        if _voice_engine is None and not _voice_failed:
            try:
                import torch
                from chatterbox import ChatterboxTTS
                if torch.backends.mps.is_available():
                    devices = ["mps", "cpu"]
                elif torch.cuda.is_available():
                    devices = ["cuda", "cpu"]
                else:
                    devices = ["cpu"]
                for device in devices:
                    try:
                        print(f"Backend: Loading voice engine on {device.upper()}...")
                        _voice_engine = ChatterboxTTS.from_pretrained(device=device)
                        break
                    except Exception as e:
                        print(f"Voice engine failed on {device}: {e}")
            except Exception as e:
                print(f"Voice engine unavailable: {e}")
            _voice_failed = _voice_engine is None
        return _voice_engine


def voice_sample_for(character: dict) -> Optional[str]:
    """The character's own voice sample, or for a migrated install the original shared one."""
    own = chars.voice_sample_path(character["id"])
    if own:
        return own
    if character["memory_collection"] == chars.LEGACY_MEMORY_COLLECTION and os.path.isdir(LEGACY_VOICE_DIR):
        wavs = sorted(f for f in os.listdir(LEGACY_VOICE_DIR) if f.lower().endswith(".wav"))
        if wavs:
            return os.path.join(LEGACY_VOICE_DIR, wavs[0])
    return None


def synthesize_voice(text: str, sample: Optional[str], out_path: str):
    import numpy as np
    import torch
    from scipy.io import wavfile as scipy_wavfile
    engine = get_voice_engine()
    with torch.no_grad():
        wav = engine.generate(text=text, audio_prompt_path=sample) if sample else engine.generate(text=text)
    wav = wav.cpu()
    while wav.ndim > 1:
        wav = wav.squeeze(0)
    scipy_wavfile.write(out_path, engine.sr, (wav.numpy() * 32767).astype(np.int16))


# --- PAGES ---
def _page(name: str) -> FileResponse:
    return FileResponse(os.path.join(BASE_DIR, name))


@app.get("/", response_class=FileResponse)
async def serve_index():
    return _page("index.html")


@app.get("/dashboard", response_class=FileResponse)
async def serve_dashboard():
    return _page("neurolous_implementation_guide.html")


@app.get("/chat", response_class=FileResponse)
async def serve_chat():
    return _page("chat.html")


@app.get("/admin", response_class=FileResponse)
async def serve_admin():
    return _page("admin.html")


# --- CHARACTER API ---
@app.get("/api/characters")
def api_list_characters():
    return chars.list_characters()


@app.get("/api/templates")
def api_list_templates():
    return chars.list_templates()


@app.post("/api/characters")
def api_create_character(payload: dict = Body(...)):
    data = dict(payload)
    return create_from_template(str(data.pop("template", "") or ""), data)


@app.get("/api/characters/{character_id}")
def api_get_character(character_id: str):
    return chars.get_character(character_id)


@app.put("/api/characters/{character_id}")
def api_update_character(character_id: str, payload: dict = Body(...)):
    return chars.update_character(character_id, payload)


@app.delete("/api/characters/{character_id}")
def api_delete_character(character_id: str):
    """Remove a character with its memories, voice sample and conversation history."""
    character = chars.get_character(character_id)
    try:
        get_store(character)._client.delete_collection(character["memory_collection"])
    except Exception:
        pass
    _stores.pop(character["memory_collection"], None)
    conn = db()
    conn.execute("DELETE FROM turns WHERE character_id = ?", (character_id,))
    conn.commit()
    conn.close()
    chars.delete_character(character_id)
    return {"deleted": character_id, "active": chars.active_id()}


@app.post("/api/characters/{character_id}/activate")
def api_activate_character(character_id: str):
    chars.set_active(character_id)
    return {"active": character_id}


@app.post("/api/characters/{character_id}/voice")
async def api_upload_voice(character_id: str, file: UploadFile = File(...)):
    data = await file.read(MAX_VOICE_SAMPLE_BYTES + 1)
    if len(data) > MAX_VOICE_SAMPLE_BYTES:
        raise HTTPException(status_code=413, detail="Voice sample is too large (20 MB max).")
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise HTTPException(status_code=400, detail="Voice sample must be a WAV file.")
    chars.save_voice_sample(character_id, data)
    return {"has_voice": True}


@app.post("/api/characters/{character_id}/avatar")
async def api_upload_avatar(character_id: str, file: UploadFile = File(...)):
    data = await file.read(MAX_AVATAR_BYTES + 1)
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="Portrait is too large (5 MB max).")
    try:
        chars.save_avatar(character_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"has_avatar": True}


@app.get("/api/characters/{character_id}/avatar")
def api_get_avatar(character_id: str):
    path = chars.avatar_path(character_id)
    if not path:
        raise HTTPException(status_code=404, detail="No portrait set.")
    media_type = chars.AVATAR_TYPES[path.rsplit(".", 1)[1]][0]
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "no-cache"})


@app.get("/api/characters/{character_id}/knowledge")
def api_get_knowledge(character_id: str):
    """The character's knowledge base documents, with writing guidance for the editor."""
    chars.get_character(character_id)
    return {
        "guide": knowledge.WRITING_GUIDE,
        "indexed": knowledge.is_indexed(character_id),
        "categories": knowledge.load(character_id),
    }


@app.put("/api/characters/{character_id}/knowledge/{category}")
def api_save_knowledge(character_id: str, category: str, payload: dict = Body(...)):
    """Save one knowledge document and re-index it for retrieval."""
    character = chars.get_character(character_id)
    if category not in knowledge.CATEGORIES:
        raise HTTPException(status_code=404, detail="Unknown knowledge category.")
    knowledge.write_document(character_id, category, str(payload.get("text", "")))
    try:
        indexed = ensure_knowledge_indexed(character)
    except Exception as e:  # saved to disk; indexing is retried on the next conversation
        print(f"Knowledge indexing deferred: {e}")
        indexed = False
    entries = len(knowledge.parse_entries(category, knowledge.read_document(character_id, category)))
    return {"entries": entries, "indexed": indexed}


@app.get("/api/character")
@app.get("/api/persona")  # old name, kept for existing clients
def api_active_character(character_id: Optional[str] = None):
    return chars.resolve(character_id)


@app.get("/api/settings")
def api_get_settings():
    return chars.load_settings()


@app.put("/api/settings")
def api_update_settings(payload: dict = Body(...)):
    allowed = {k: v for k, v in payload.items() if k != "active_character"}
    return chars.save_settings(allowed)


@app.get("/api/history")
def get_chat_history(limit: int = 50, character_id: Optional[str] = None):
    character = chars.resolve(character_id)
    return recent_turns(character["id"], max(1, min(limit, 500)))


# --- CHAT ---
def _perform(character: dict, message: str, direction: str, image_path: Optional[str] = None) -> Iterator[str]:
    settings = chars.load_settings()
    history = recent_turns(character["id"], settings["history_turns"])
    memories = search_memories(character, message)
    messages = acting.build_messages(
        character, history, message, memories=memories,
        direction=direction, max_turns=settings["history_turns"],
    )
    return llm_stream(messages, image_path=image_path)


@app.post("/chat/text")
def chat_text(
    message: str = Form(...),
    character_id: Optional[str] = Form(None),
    direction: Optional[str] = Form(""),
    lat: Optional[float] = Form(0.0),
    lon: Optional[float] = Form(0.0),
):
    character = chars.resolve(character_id)

    def generate_stream():
        full_response = ""
        try:
            for token in _perform(character, message, direction or ""):
                full_response += token
                yield token
        finally:
            if full_response.strip():
                save_turn(character["id"], message, full_response, "text", lat or 0.0, lon or 0.0)

    return StreamingResponse(generate_stream(), media_type="text/plain")


@app.post("/chat/image")
async def chat_image(
    message: str = Form(...),
    file: UploadFile = File(...),
    character_id: Optional[str] = Form(None),
    direction: Optional[str] = Form(""),
):
    character = chars.resolve(character_id)
    suffix = os.path.splitext(file.filename or "")[1][:10]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        temp_path = tmp.name
    try:
        bot_res = "".join(_perform(character, message, direction or "", image_path=temp_path))
        save_turn(character["id"], f"[Image] {message}", bot_res, "image")
        return {"response": bot_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.remove(temp_path)


# --- VOICE ---
@app.get("/voice/generate")
def generate_voice(text: str = "", character_id: Optional[str] = None):
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text parameter cannot be empty.")
    character = chars.resolve(character_id)
    sample = voice_sample_for(character)

    # Cache per character and per voice sample, so each character keeps its own voice.
    sample_stamp = str(os.path.getmtime(sample)) if sample else "default"
    key = hashlib.md5(f"{character['id']}|{sample_stamp}|{text}".encode("utf-8")).hexdigest()
    cache_path = os.path.join(VOICE_CACHE_PATH, f"{key}.wav")
    if os.path.exists(cache_path):
        return FileResponse(cache_path, media_type="audio/wav")

    if not get_voice_engine():
        raise HTTPException(status_code=503, detail="Voice engine not available.")
    try:
        synthesize_voice(text, sample, cache_path)
        return FileResponse(cache_path, media_type="audio/wav")
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# --- DATA & STATISTICS ---
@app.get("/stats")
def get_stats(character_id: Optional[str] = None):
    """Memory and conversation counts for one character."""
    character = chars.resolve(character_id)
    kb = {c: len(entries) for c, entries in knowledge.all_entries(character["id"]).items()}
    try:
        collection = get_store(character)._collection
        facts_count = len(collection.get(where={"type": "fact"})["ids"])
        phi_count = len(collection.get(where={"type": "philosophy"})["ids"])
    except Exception:
        facts_count = phi_count = 0
    # Dashboard totals: dated facts on one side, everything narrative on the other.
    facts_count += kb["timeline"]
    phi_count += sum(n for c, n in kb.items() if c != "timeline")

    try:
        conn = db()
        counts = {
            row["type"]: row["n"] for row in conn.execute(
                "SELECT type, COUNT(*) AS n FROM turns WHERE character_id = ? GROUP BY type", (character["id"],)
            )
        }
        conn.close()
    except Exception:
        counts = {}

    return {
        "character_id": character["id"],
        "character_name": character["name"],
        "knowledge": kb,
        "facts": facts_count,
        "philosophy": phi_count,
        "voice": 1 if voice_sample_for(character) else 0,
        "conversations": sum(counts.values()),
        "text_conversations": counts.get("text", 0),
        "image_conversations": counts.get("image", 0),
    }


@app.get("/server/ip")
async def get_server_ip():
    """Returns the server's local network IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # UDP: picks the outbound interface, sends nothing
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = "127.0.0.1"
    return {"ip": local_ip, "url": f"http://{local_ip}:8000"}


@app.get("/knowledge/facts")
def get_timeline_data(character_id: Optional[str] = None):
    """Sorted timeline of a character's facts."""
    character = chars.resolve(character_id)
    entries = knowledge.parse_entries("timeline", knowledge.read_document(character["id"], "timeline"))
    timeline = [{"year": e["year"] or "Memory", "text": e["text"]} for e in entries]
    try:
        results = get_store(character)._collection.get(where={"type": "fact"}, limit=100)
        for i, meta in enumerate(results["metadatas"] or []):
            raw_text = meta.get("raw_text") or _clean(results["documents"][i])
            year = meta.get("year")
            if not year or year == "Unknown":
                match = re.search(r"\b(1[0-9]|20)\d{2}\b", raw_text)
                year = match.group(0) if match else "Memory"
            timeline.append({"year": year, "text": raw_text})
    except Exception as e:
        print(f"Timeline fetch error: {e}")
    timeline.sort(key=lambda x: str(x["year"]))
    return timeline


@app.get("/knowledge/export/csv")
def export_knowledge_csv(character_id: Optional[str] = None):
    """Exports a character's memories to a CSV file."""
    character = chars.resolve(character_id)
    try:
        data = get_store(character)._collection.get()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["ID", "Type", "Content", "Metadata"])
    for i, doc_id in enumerate(data["ids"] or []):
        meta = (data["metadatas"][i] if data["metadatas"] else None) or {}
        writer.writerow([doc_id, meta.get("type", "unknown"), _clean(data["documents"][i]), json.dumps(meta)])
    return StreamingResponse(
        iter([stream.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=neurolous_{character['id']}_knowledge.csv"},
    )


@app.get("/history/export/evals")
def export_research_json(character_id: Optional[str] = None):
    """Exports a character's chat history in OpenAI-compatible JSON for fine-tuning or evals."""
    character = chars.resolve(character_id)
    conn = db()
    rows = conn.execute(
        "SELECT * FROM turns WHERE character_id = ? ORDER BY id ASC", (character["id"],)
    ).fetchall()
    conn.close()
    system_prompt = acting.export_system_prompt(character)
    dataset = [{
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": row["user_msg"]},
            {"role": "assistant", "content": row["bot_res"]},
        ],
        "metadata": {
            "turn_id": row["id"],
            "character_id": character["id"],
            "character_kind": character["kind"],
            "timestamp": row["timestamp"],
            "location": {"lat": row["lat"], "lon": row["lon"]},
        },
    } for row in rows]
    return JSONResponse(
        content=dataset,
        headers={"Content-Disposition": "attachment; filename=neurolous_research_data.json"},
    )


# --- KNOWLEDGE UPLOADS ---
async def _save_upload(file: UploadFile) -> str:
    suffix = os.path.splitext(file.filename or "")[1][:10]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        return tmp.name


@app.post("/admin/upload_csv")
async def upload_csv_endpoint(file: UploadFile = File(...), character_id: Optional[str] = Form(None)):
    character = chars.resolve(character_id)
    path = await _save_upload(file)
    try:
        return {"count": process_csv_ingestion(character, path), "type": "fact"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not ingest CSV: {e}")
    finally:
        os.remove(path)


@app.post("/admin/upload_philosophy")  # old name, kept for existing clients
@app.post("/admin/upload_document")
async def upload_document_endpoint(file: UploadFile = File(...), character_id: Optional[str] = Form(None)):
    character = chars.resolve(character_id)
    path = await _save_upload(file)
    try:
        is_pdf = (file.filename or "").lower().endswith(".pdf")
        return {"count": process_document_ingestion(character, path, is_pdf), "type": "document"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not ingest document: {e}")
    finally:
        os.remove(path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
