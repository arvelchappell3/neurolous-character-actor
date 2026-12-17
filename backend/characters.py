"""Character sheets: schema, on-disk storage, templates and legacy migration.

Every character lives in its own folder:

    <data dir>/characters/<id>/character.json
    <data dir>/characters/<id>/voice_sample.wav   (optional)

App-wide settings (active character, model) live in <data dir>/config/settings.json.
"""
import json
import os
import re
import shutil
from typing import Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("NEUROLOUS_DATA_DIR", BASE_DIR)

CHARACTERS_DIR = os.path.join(DATA_DIR, "characters")
CONFIG_DIR = os.path.join(DATA_DIR, "config")
SETTINGS_PATH = os.path.join(CONFIG_DIR, "settings.json")
LEGACY_PERSONA_PATH = os.path.join(CONFIG_DIR, "persona.json")
TEMPLATES_DIR = os.path.join(BASE_DIR, "character_templates")

VOICE_SAMPLE_NAME = "voice_sample.wav"
AVATAR_TYPES = {  # extension -> (media type, leading bytes)
    "png": ("image/png", b"\x89PNG"),
    "jpg": ("image/jpeg", b"\xff\xd8\xff"),
    "webp": ("image/webp", b"RIFF"),
}
LEGACY_MEMORY_COLLECTION = "langchain"  # Chroma's default name, used before multi-character support

KINDS = ("original", "fictional", "historical", "memorial")

# Field name -> default value. This is the whole character sheet.
CHARACTER_FIELDS = {
    "name": "New Character",
    "kind": "original",
    "role": "",             # One line: who this character is
    "backstory": "",        # Life history, key events, achievements
    "personality": "",      # Temperament, habits, quirks
    "speech_style": "",     # How they talk: vocabulary, rhythm, catchphrases
    "worldview": "",        # Beliefs, values, philosophy
    "motivations": "",      # What they want and what they fear
    "situation": "",        # Where and when they are right now
    "knowledge_limits": "", # What they know nothing about (era, world, expertise)
    "boundaries": "",       # Topics they will not discuss
    "user_name": "",        # Who the character is talking to
    "user_nickname": "",    # What the character calls them
    "relationship": "",     # Who the user is to the character
    "example_lines": [],    # Things the character would actually say
}

DEFAULT_SETTINGS = {
    "active_character": "",
    "model": "gemma4:e2b-it-qat",
    "embedding_model": "nomic-embed-text",
    "thinking": True,        # Let reasoning models think before speaking (hidden from the user)
    "history_turns": 8,      # How many past exchanges the character keeps in mind
    "context_length": 8192,  # Model context window in tokens; larger uses more memory
}

_INT_LIMITS = {"history_turns": (0, 50), "context_length": (2048, 131072)}


class CharacterNotFound(KeyError):
    pass


# --- helpers ---------------------------------------------------------------

def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug[:40].strip("-") or "character"


def _valid_id(character_id: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", character_id or ""))


def character_dir(character_id: str) -> str:
    if not _valid_id(character_id):
        raise CharacterNotFound(character_id)
    return os.path.join(CHARACTERS_DIR, character_id)


def _sheet_path(character_id: str) -> str:
    return os.path.join(character_dir(character_id), "character.json")


def normalize(data: dict) -> dict:
    """Return a clean sheet holding exactly the known fields, with defaults filled in."""
    sheet = {}
    for field, default in CHARACTER_FIELDS.items():
        value = data.get(field, default)
        if field == "example_lines":
            if isinstance(value, str):
                value = value.splitlines()
            value = [str(line).strip() for line in (value or []) if str(line).strip()]
        else:
            value = str(value if value is not None else "").strip()
        sheet[field] = value
    if not sheet["name"]:
        sheet["name"] = CHARACTER_FIELDS["name"]
    if sheet["kind"] not in KINDS:
        sheet["kind"] = "original"
    return sheet


def _read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: str, data: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    os.replace(tmp, path)


# --- settings --------------------------------------------------------------

def load_settings() -> dict:
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_PATH):
        try:
            settings.update({k: v for k, v in _read_json(SETTINGS_PATH).items() if k in DEFAULT_SETTINGS})
        except (OSError, ValueError):
            pass
    return settings


def save_settings(updates: dict) -> dict:
    settings = load_settings()
    for key, value in updates.items():
        if key not in DEFAULT_SETTINGS or value is None:
            continue
        default = DEFAULT_SETTINGS[key]
        if isinstance(default, bool):
            value = bool(value)
        elif isinstance(default, int):
            low, high = _INT_LIMITS[key]
            value = max(low, min(int(value), high))
        else:
            value = str(value).strip() or default
        settings[key] = value
    _write_json(SETTINGS_PATH, settings)
    return settings


# --- characters ------------------------------------------------------------

def list_ids() -> list:
    if not os.path.isdir(CHARACTERS_DIR):
        return []
    return sorted(
        d for d in os.listdir(CHARACTERS_DIR)
        if _valid_id(d) and os.path.exists(os.path.join(CHARACTERS_DIR, d, "character.json"))
    )


def get_character(character_id: str) -> dict:
    path = _sheet_path(character_id)
    if not os.path.exists(path):
        raise CharacterNotFound(character_id)
    raw = _read_json(path)
    sheet = normalize(raw)
    sheet["id"] = character_id
    sheet["memory_collection"] = raw.get("memory_collection") or f"char-{character_id}"
    sheet["has_voice"] = voice_sample_path(character_id) is not None
    sheet["has_avatar"] = avatar_path(character_id) is not None
    return sheet


def list_characters() -> list:
    active = active_id()
    out = []
    for cid in list_ids():
        c = get_character(cid)
        out.append({
            "id": cid, "name": c["name"], "kind": c["kind"], "role": c["role"],
            "has_voice": c["has_voice"], "has_avatar": c["has_avatar"], "active": cid == active,
        })
    return out


def create_character(data: dict, memory_collection: Optional[str] = None) -> dict:
    sheet = normalize(data)
    base = slugify(sheet["name"])
    cid, n = base, 2
    while os.path.exists(os.path.join(CHARACTERS_DIR, cid)):
        cid, n = f"{base[:36]}-{n}", n + 1
    stored = dict(sheet)
    if memory_collection:
        stored["memory_collection"] = memory_collection
    _write_json(_sheet_path(cid), stored)
    if load_settings()["active_character"] not in list_ids():
        set_active(cid)  # first character, or the stored choice no longer exists
    return get_character(cid)


def update_character(character_id: str, data: dict) -> dict:
    path = _sheet_path(character_id)
    if not os.path.exists(path):
        raise CharacterNotFound(character_id)
    raw = _read_json(path)
    merged = normalize({**raw, **{k: v for k, v in data.items() if k in CHARACTER_FIELDS}})
    if raw.get("memory_collection"):
        merged["memory_collection"] = raw["memory_collection"]
    _write_json(path, merged)
    return get_character(character_id)


def delete_character(character_id: str):
    folder = character_dir(character_id)
    if not os.path.exists(os.path.join(folder, "character.json")):
        raise CharacterNotFound(character_id)
    shutil.rmtree(folder)
    if load_settings()["active_character"] == character_id:
        remaining = list_ids()
        _write_json(SETTINGS_PATH, {**load_settings(), "active_character": remaining[0] if remaining else ""})


def active_id() -> str:
    """The active character's id, or '' if there are no characters."""
    current = load_settings()["active_character"]
    ids = list_ids()
    if current in ids:
        return current
    return ids[0] if ids else ""


def set_active(character_id: str):
    if character_id not in list_ids():
        raise CharacterNotFound(character_id)
    _write_json(SETTINGS_PATH, {**load_settings(), "active_character": character_id})


def resolve(character_id: Optional[str] = None) -> dict:
    """The requested character, or the active one when no id is given."""
    cid = character_id or active_id()
    if not cid:
        raise CharacterNotFound("no characters exist yet")
    return get_character(cid)


# --- voice -----------------------------------------------------------------

def voice_sample_path(character_id: str) -> Optional[str]:
    path = os.path.join(character_dir(character_id), VOICE_SAMPLE_NAME)
    return path if os.path.exists(path) else None


def save_voice_sample(character_id: str, wav_bytes: bytes) -> str:
    get_character(character_id)  # raises if missing
    path = os.path.join(character_dir(character_id), VOICE_SAMPLE_NAME)
    with open(path, "wb") as f:
        f.write(wav_bytes)
    return path


def avatar_path(character_id: str) -> Optional[str]:
    for ext in AVATAR_TYPES:
        path = os.path.join(character_dir(character_id), f"avatar.{ext}")
        if os.path.exists(path):
            return path
    return None


def save_avatar(character_id: str, data: bytes) -> str:
    """Store a portrait image. Raises ValueError if it is not a PNG, JPEG or WebP."""
    get_character(character_id)  # raises if missing
    for ext, (_, magic) in AVATAR_TYPES.items():
        if data.startswith(magic) and (ext != "webp" or data[8:12] == b"WEBP"):
            old = avatar_path(character_id)
            if old:
                os.remove(old)
            path = os.path.join(character_dir(character_id), f"avatar.{ext}")
            with open(path, "wb") as f:
                f.write(data)
            return path
    raise ValueError("Portrait must be a PNG, JPEG or WebP image.")


def copy_template_avatar(template_id: str, character_id: str):
    """Give a new character the portrait that ships with its template, if any."""
    if not re.fullmatch(r"[a-z0-9-]+", template_id or ""):
        return
    for ext in AVATAR_TYPES:
        source = os.path.join(TEMPLATES_DIR, template_id, f"avatar.{ext}")
        if os.path.exists(source):
            shutil.copyfile(source, os.path.join(character_dir(character_id), f"avatar.{ext}"))
            return


# --- templates -------------------------------------------------------------

def list_templates() -> list:
    out = []
    if os.path.isdir(TEMPLATES_DIR):
        for name in sorted(os.listdir(TEMPLATES_DIR)):
            if name.endswith(".json"):
                data = _read_json(os.path.join(TEMPLATES_DIR, name))
                out.append({
                    "id": name[:-5],
                    "label": data.get("template_label", name[:-5]),
                    "description": data.get("template_description", ""),
                    "character": normalize(data),
                })
    return out


def get_template(template_id: str) -> Optional[dict]:
    for t in list_templates():
        if t["id"] == template_id:
            return t["character"]
    return None


# --- legacy migration ------------------------------------------------------

def persona_to_character(persona: dict) -> dict:
    """Convert a pre-actor griefbot persona.json into a memorial character sheet."""
    died = str(persona.get("date_of_death", "")).strip()
    place = str(persona.get("dimension", "")).strip()
    situation = ""
    if died:
        situation = f"You passed away on {died}."
    if place:
        situation = f"{situation} You are now speaking from {place}.".strip()
    return normalize({
        "name": persona.get("deceased_name", ""),
        "kind": "memorial",
        "role": "",
        "backstory": persona.get("achievements", ""),
        "personality": persona.get("personality_traits", ""),
        "worldview": persona.get("philosophy", ""),
        "situation": situation,
        "user_name": persona.get("user_name", ""),
        "user_nickname": persona.get("user_nickname", ""),
        "relationship": persona.get("relationship", ""),
    })


def migrate_legacy_persona() -> Optional[dict]:
    """One-time upgrade: turn an existing config/persona.json into the first character.

    The migrated character keeps using the original (default) memory collection, so
    previously ingested facts and writings stay attached to it. The old file is renamed,
    not deleted. Returns the new character, or None if there was nothing to migrate.
    """
    if list_ids() or not os.path.exists(LEGACY_PERSONA_PATH):
        return None
    try:
        persona = _read_json(LEGACY_PERSONA_PATH)
    except (OSError, ValueError):
        return None
    character = create_character(persona_to_character(persona), memory_collection=LEGACY_MEMORY_COLLECTION)
    os.replace(LEGACY_PERSONA_PATH, LEGACY_PERSONA_PATH + ".migrated")
    return character
