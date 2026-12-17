"""A character's knowledge base: five plain-text documents, one topic per heading.

    <data dir>/characters/<id>/knowledge/timeline.md
    <data dir>/characters/<id>/knowledge/stories.md
    <data dir>/characters/<id>/knowledge/people.md
    <data dir>/characters/<id>/knowledge/places.md
    <data dir>/characters/<id>/knowledge/sayings.md

The files are the source of truth. Each heading (or, for the timeline, each dated
line) becomes one entry that can be retrieved on its own during conversation.
This module only reads, writes and parses the files; indexing lives in main.py.
"""
import hashlib
import os
import re
import shutil
from typing import List

import characters as chars

# Category id -> how it is presented and explained in the admin page.
CATEGORIES = {
    "timeline": {
        "label": "Life timeline",
        "hint": "One dated fact per line, for example: - 1971: Married Ruth at First Baptist in Macon.",
        "placeholder": "- 1948: Born in ...\n- 1966: ...",
    },
    "stories": {
        "label": "Stories",
        "hint": "Short first-person stories of 100 to 200 words, one per heading. Aim for 8 to 12.",
        "placeholder": "## The cookie tin\nIt was 1967, my first Christmas away from home...",
    },
    "people": {
        "label": "People",
        "hint": "One heading per person: who they are and how the character talks to them.",
        "placeholder": "## Maya\nMy granddaughter. She is nine. I call her sweet pea...",
    },
    "places": {
        "label": "Places and objects",
        "hint": "One heading per place or object that matters: what it is and what it means.",
        "placeholder": "## The wood shop\nRoom 114 at the high school...",
    },
    "sayings": {
        "label": "Sayings",
        "hint": "One heading per phrase: the words, and when and how the character uses them.",
        "placeholder": "## Measure twice, cut once\nI say it when someone is rushing...",
    },
}

WRITING_GUIDE = [
    "Write in the first person, in the character's own words. The model copies the voice of its sources.",
    "Use specific names, dates and details in place of adjectives.",
    "Keep one topic per heading, so the right passage is easy to retrieve.",
    "Leave out anything the character should never share.",
]

MAX_DOCUMENT_CHARS = 200_000
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*\S)\s*$")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")


def knowledge_dir(character_id: str) -> str:
    return os.path.join(chars.character_dir(character_id), "knowledge")


def _path(character_id: str, category: str) -> str:
    if category not in CATEGORIES:
        raise KeyError(category)
    return os.path.join(knowledge_dir(character_id), f"{category}.md")


def read_document(character_id: str, category: str) -> str:
    path = _path(character_id, category)
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_document(character_id: str, category: str, text: str):
    chars.get_character(character_id)  # raises if the character does not exist
    path = _path(character_id, category)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write((text or "")[:MAX_DOCUMENT_CHARS].strip() + "\n")


def parse_entries(category: str, text: str) -> List[dict]:
    """Split a document into retrievable entries: {'title', 'text', 'year'}."""
    if category == "timeline":
        return _parse_timeline(text)
    entries, title, body = [], "", []

    def flush():
        content = "\n".join(body).strip()
        if content:
            entries.append({"title": title, "text": f"{title}: {content}" if title else content, "year": ""})

    for line in (text or "").splitlines():
        heading = _HEADING.match(line)
        if heading:
            flush()
            title, body = heading.group(1).strip(), []
        else:
            body.append(line.rstrip())
    flush()
    return entries


def _parse_timeline(text: str) -> List[dict]:
    entries = []
    for line in (text or "").splitlines():
        if _HEADING.match(line):
            continue
        fact = _BULLET.sub("", line).strip()
        if not fact:
            continue
        year = _YEAR.search(fact)
        entries.append({"title": "", "text": fact, "year": year.group(1) if year else ""})
    return entries


def load(character_id: str) -> dict:
    """Every category with its text and parsed entry count, for the admin page."""
    out = {}
    for category, info in CATEGORIES.items():
        text = read_document(character_id, category)
        out[category] = {**info, "text": text, "entries": len(parse_entries(category, text))}
    return out


def all_entries(character_id: str) -> dict:
    return {c: parse_entries(c, read_document(character_id, c)) for c in CATEGORIES}


def fingerprint(character_id: str) -> str:
    """Changes whenever any knowledge document changes."""
    digest = hashlib.sha256()
    for category in CATEGORIES:
        digest.update(category.encode())
        digest.update(read_document(character_id, category).encode("utf-8"))
    return digest.hexdigest()


def _marker(character_id: str) -> str:
    return os.path.join(knowledge_dir(character_id), ".indexed")


def is_indexed(character_id: str) -> bool:
    try:
        with open(_marker(character_id), "r", encoding="utf-8") as f:
            return f.read().strip() == fingerprint(character_id)
    except OSError:
        return not any(read_document(character_id, c).strip() for c in CATEGORIES)


def mark_indexed(character_id: str):
    os.makedirs(knowledge_dir(character_id), exist_ok=True)
    with open(_marker(character_id), "w", encoding="utf-8") as f:
        f.write(fingerprint(character_id))


def copy_template_knowledge(template_id: str, character_id: str) -> bool:
    """Give a new character the knowledge documents that ship with its template."""
    if not re.fullmatch(r"[a-z0-9-]+", template_id or ""):
        return False
    source = os.path.join(chars.TEMPLATES_DIR, template_id, "knowledge")
    if not os.path.isdir(source):
        return False
    target = knowledge_dir(character_id)
    os.makedirs(target, exist_ok=True)
    for category in CATEGORIES:
        src = os.path.join(source, f"{category}.md")
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(target, f"{category}.md"))
    return True
