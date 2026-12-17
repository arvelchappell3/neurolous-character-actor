# CLAUDE.MD - Neurolous Character Actor

## Project Context
**Neurolous Character Actor** is a local-first, privacy-focused framework for realistic AI character performances. A character can be original, fictional, historical or a memorial of someone who has died (the project began as a griefbot; that use is now the `memorial` character kind). It runs offline using FastAPI, Ollama (Gemma 4), ChromaDB and Chatterbox.

## 1. Ethical Guidelines (CRITICAL)
- **Rights:** Only portray a real person, living or dead, with the legal rights (consent or inheritance) to their voice, writings and likeness.
- **Privacy:** This architecture is designed to run offline. Do not add cloud logging. Never commit `backend/characters/`, `backend/config/persona.json`, databases or voice samples.
- **Labeling:** A character is an AI performance, not a sentient being and not the real person. Keep the "AI character" label in the UI and the honesty exception in `acting.PERFORMANCE_RULES` (the actor steps out of character if someone sincerely needs to know they are talking to an AI, or is in crisis).

## 2. Code Map
- `backend/characters.py`: character sheet schema, storage (`backend/characters/<id>/`), settings, templates, migration from the old `persona.json`.
- `backend/acting.py`: prompt building. Pure functions, no model imports.
- `backend/knowledge.py`: the knowledge base. Five markdown documents per character (`timeline`, `stories`, `people`, `places`, `sayings`) in `characters/<id>/knowledge/`; each heading is one retrievable entry. The files are the source of truth; `main.ensure_knowledge_indexed()` syncs them into Chroma lazily.
- `backend/character_templates/walt.json` and `walt/`: the preloaded demo character (fictional), with portrait and full knowledge base. `main.STARTER_TEMPLATE` picks the character a fresh install starts with.
- `backend/main.py`: FastAPI routes. Ollama, Chroma and Chatterbox are imported lazily on first use.
- `backend/character_templates/*.json`: starter characters, one per kind.
- `backend/admin.html`, `chat.html`, `index.html`: web UI (plain HTML + fetch).
- `mobile/lib/main.dart`: Flutter client.

## 3. Conventions
- Each character has its own memory collection, voice sample and conversation history. Any new endpoint that reads or writes character data takes an optional `character_id` and falls back to the active character via `characters.resolve()`.
- Adding a character field: add it to `CHARACTER_FIELDS` in `characters.py`, to `_SHEET_SECTIONS` in `acting.py` if the actor should see it, and to the form in `admin.html`.
- The memory type for uploaded writings is still called `philosophy` in stored metadata and in `/stats`, so data from older installs keeps working.
- Build web UI with `textContent`, not string-built HTML, for anything that comes from a character sheet or a conversation.

## 4. Testing
```bash
cd backend && python -m pytest tests -q
```
Tests replace the model and memory search with fakes and use a temporary data folder (`NEUROLOUS_DATA_DIR`), so they need only `fastapi`, `httpx`, `python-multipart` and `pytest`.

For the Flutter app: `cd mobile && flutter analyze lib`.
