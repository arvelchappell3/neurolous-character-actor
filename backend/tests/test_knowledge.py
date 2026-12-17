import io

import pytest


class FakeCollection:
    def __init__(self):
        self.rows = {}
        self.n = 0

    def get(self, where=None, limit=None):
        ids = [i for i, (t, m) in self.rows.items() if not where or m.get("type") == where.get("type")]
        return {"ids": ids, "documents": [self.rows[i][0] for i in ids], "metadatas": [self.rows[i][1] for i in ids]}

    def delete(self, ids):
        for i in ids:
            self.rows.pop(i, None)


class FakeStore:
    def __init__(self):
        self._collection = FakeCollection()

    def add_texts(self, texts, metadatas):
        for t, m in zip(texts, metadatas):
            self._collection.n += 1
            self._collection.rows[str(self._collection.n)] = (t, m)

    def similarity_search(self, query, k=4):
        return []


@pytest.fixture
def kb(chars):
    import importlib
    import knowledge
    return importlib.reload(knowledge)


def test_headings_become_entries_and_empty_sections_are_skipped(kb):
    text = "# Stories\n\n## The tin\nIt was 1967.\nI shared it.\n\n## Empty\n\n## Bench\nMaple."
    entries = kb.parse_entries("stories", text)
    assert [e["title"] for e in entries] == ["The tin", "Bench"]
    assert entries[0]["text"] == "The tin: It was 1967.\nI shared it."


def test_timeline_is_one_entry_per_dated_line(kb):
    entries = kb.parse_entries("timeline", "# Life\n- 1948: Born in Macon.\n\n* 1971: Married Ruth.\nNo year here.")
    assert [e["year"] for e in entries] == ["1948", "1971", ""]
    assert entries[0]["text"] == "1948: Born in Macon."


def test_fresh_install_starts_with_walt_and_his_knowledge(client):
    cast = client.get("/api/characters").json()
    assert [c["name"] for c in cast] == ["Walt Brooks"] and cast[0]["has_avatar"]
    walt = client.get("/api/character").json()
    assert walt["user_nickname"] == "sweet pea" and "Money" in walt["boundaries"]

    data = client.get(f"/api/characters/{walt['id']}/knowledge").json()
    counts = {c: v["entries"] for c, v in data["categories"].items()}
    assert counts == {"timeline": 15, "stories": 12, "people": 7, "places": 9, "sayings": 8}
    assert data["indexed"] is False and len(data["guide"]) == 4
    assert data["categories"]["stories"]["text"].split("## ")[1].startswith("The cookie tin")

    assert client.get(f"/api/characters/{walt['id']}/avatar").headers["content-type"] == "image/jpeg"
    timeline = client.get("/knowledge/facts").json()
    assert timeline[0] == {"year": "1948", "text": timeline[0]["text"]} and len(timeline) == 15
    assert client.get("/stats").json()["knowledge"]["stories"] == 12


def test_walt_stories_are_100_to_200_words(client, kb):
    cid = client.get("/api/character").json()["id"]
    stories = kb.parse_entries("stories", kb.read_document(cid, "stories"))
    assert 8 <= len(stories) <= 12
    assert all(100 <= len(s["text"].split()) <= 200 for s in stories)


def test_saving_knowledge_indexes_it_and_replaces_old_entries(client, app_module, monkeypatch):
    store = FakeStore()
    monkeypatch.setattr(app_module, "get_store", lambda character: store)
    cid = client.post("/api/characters", json={"name": "Blank"}).json()["id"]

    r = client.put(f"/api/characters/{cid}/knowledge/sayings", json={"text": "## One\nFirst.\n## Two\nSecond."}).json()
    assert r == {"entries": 2, "indexed": True}
    r = client.put(f"/api/characters/{cid}/knowledge/sayings", json={"text": "## Only\nJust this."}).json()
    assert r == {"entries": 1, "indexed": True}
    rows = store._collection.get(where={"type": "sayings"})
    assert rows["documents"] == ["passage: Only: Just this."]
    assert rows["metadatas"][0]["title"] == "Only"
    assert client.get(f"/api/characters/{cid}/knowledge").json()["indexed"] is True
    assert client.put(f"/api/characters/{cid}/knowledge/bogus", json={"text": "x"}).status_code == 404


def test_knowledge_is_saved_when_the_index_is_offline_then_indexed_on_first_search(client, app_module, monkeypatch, chars):
    def offline(character):
        raise RuntimeError("Ollama is not running")
    monkeypatch.setattr(app_module, "get_store", offline)
    cid = client.get("/api/character").json()["id"]
    r = client.put(f"/api/characters/{cid}/knowledge/people", json={"text": "## Maya\nMy granddaughter."}).json()
    assert r == {"entries": 1, "indexed": False}

    store = FakeStore()
    monkeypatch.setattr(app_module, "get_store", lambda character: store)
    app_module.ensure_knowledge_indexed(chars.get_character(cid))
    types = {m["type"] for _, m in store._collection.rows.values()}
    assert types == {"timeline", "stories", "people", "places", "sayings"}
    assert len(store._collection.get(where={"type": "people"})["ids"]) == 1
    assert client.get(f"/api/characters/{cid}/knowledge").json()["indexed"] is True


def test_portrait_upload_checks_the_image_type(client):
    cid = client.post("/api/characters", json={"name": "Blank"}).json()["id"]
    assert client.get(f"/api/characters/{cid}/avatar").status_code == 404
    bad = client.post(f"/api/characters/{cid}/avatar", files={"file": ("a.png", io.BytesIO(b"<svg onload=x>"), "image/png")})
    assert bad.status_code == 400
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
    assert client.post(f"/api/characters/{cid}/avatar", files={"file": ("a.png", io.BytesIO(png), "image/png")}).status_code == 200
    assert client.get(f"/api/characters/{cid}/avatar").headers["content-type"] == "image/png"
