import json
import os

import pytest


def test_create_fills_defaults_and_becomes_active(chars):
    c = chars.create_character({"name": "Mara Voss", "example_lines": "One.\n\nTwo."})
    assert c["id"] == "mara-voss"
    assert c["kind"] == "original"
    assert c["example_lines"] == ["One.", "Two."]
    assert c["memory_collection"] == "char-mara-voss"
    assert chars.active_id() == "mara-voss"


def test_duplicate_names_get_distinct_ids(chars):
    a = chars.create_character({"name": "Twin"})
    b = chars.create_character({"name": "Twin"})
    assert a["id"] != b["id"]


def test_update_ignores_unknown_fields_and_bad_kind(chars):
    c = chars.create_character({"name": "A"})
    updated = chars.update_character(c["id"], {"role": "Pilot", "kind": "robot", "id": "hacked", "junk": 1})
    assert updated["role"] == "Pilot"
    assert updated["kind"] == "original"
    assert updated["id"] == c["id"]
    assert "junk" not in updated


def test_delete_moves_active_to_remaining_character(chars):
    a = chars.create_character({"name": "A"})
    b = chars.create_character({"name": "B"})
    chars.delete_character(a["id"])
    assert chars.active_id() == b["id"]
    with pytest.raises(chars.CharacterNotFound):
        chars.get_character(a["id"])


@pytest.mark.parametrize("bad_id", ["../etc", "a/b", "", "UPPER", ".."])
def test_unsafe_ids_are_rejected(chars, bad_id):
    with pytest.raises(chars.CharacterNotFound):
        chars.get_character(bad_id)


def test_legacy_persona_is_migrated_once(chars, data_dir):
    os.makedirs(data_dir / "config")
    legacy = data_dir / "config" / "persona.json"
    legacy.write_text(json.dumps({
        "deceased_name": "John Smith", "user_name": "Jane Smith", "user_nickname": "Janie",
        "relationship": "Father", "date_of_death": "January 15, 2024",
        "personality_traits": "Warm.", "philosophy": "Be kind.",
        "achievements": "Teacher.", "dimension": "heaven",
    }))
    c = chars.migrate_legacy_persona()
    assert c["name"] == "John Smith"
    assert c["kind"] == "memorial"
    assert c["personality"] == "Warm."
    assert c["worldview"] == "Be kind."
    assert "January 15, 2024" in c["situation"] and "heaven" in c["situation"]
    assert c["memory_collection"] == chars.LEGACY_MEMORY_COLLECTION
    assert not legacy.exists() and (data_dir / "config" / "persona.json.migrated").exists()
    assert chars.migrate_legacy_persona() is None


def test_templates_load_and_cover_every_kind(chars):
    templates = chars.list_templates()
    assert {t["character"]["kind"] for t in templates} == set(chars.KINDS)
    assert all(t["label"] and t["character"]["example_lines"] for t in templates)


def test_settings_are_validated(chars):
    s = chars.save_settings({"model": "  ", "history_turns": 999, "thinking": 0, "bogus": "x", "context_length": 5})
    assert s["context_length"] == 2048
    assert s["model"] == chars.DEFAULT_SETTINGS["model"] == "gemma4:e2b-it-qat"
    assert s["history_turns"] == 50
    assert s["thinking"] is False
    assert "bogus" not in s


def test_first_character_stays_active_when_others_are_added(chars):
    first = chars.create_character({"name": "Zed"})
    chars.create_character({"name": "Abe"})  # sorts before the first one
    assert chars.active_id() == first["id"]
