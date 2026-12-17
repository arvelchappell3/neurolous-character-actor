import io


def test_fresh_install_has_a_starter_character(client):
    cast = client.get("/api/characters").json()
    assert len(cast) == 1 and cast[0]["active"]


def test_pages_are_served(client):
    for path in ["/", "/chat", "/admin", "/dashboard"]:
        assert client.get(path).status_code == 200


def test_create_from_template_edit_activate_delete(client):
    created = client.post("/api/characters", json={"template": "historical", "name": "Old Tutor"}).json()
    assert created["name"] == "Old Tutor" and created["kind"] == "historical" and created["example_lines"]

    edited = client.put(f"/api/characters/{created['id']}", json={"role": "<b>Teacher</b>"}).json()
    assert edited["role"] == "<b>Teacher</b>"

    assert client.post(f"/api/characters/{created['id']}/activate").status_code == 200
    assert client.get("/api/character").json()["id"] == created["id"]
    assert client.get("/api/persona").json()["id"] == created["id"]

    assert client.delete(f"/api/characters/{created['id']}").status_code == 200
    assert client.get(f"/api/characters/{created['id']}").status_code == 404
    assert client.get("/api/character").json()["id"] != created["id"]


def test_unknown_character_is_404(client):
    assert client.get("/api/characters/nobody").status_code == 404
    assert client.post("/chat/text", data={"message": "hi", "character_id": "nobody"}).status_code == 404


def test_chat_streams_saves_and_remembers_previous_turns(client, app_module):
    first = client.post("/chat/text", data={"message": "Who are you?", "direction": "Be curt."})
    assert first.status_code == 200 and first.text == "Hello there."

    client.post("/chat/text", data={"message": "And the storm?"})
    messages = app_module.calls[-1]["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert messages[1]["content"] == "Who are you?" and messages[2]["content"] == "Hello there."
    assert "I kept the light for eleven years." in messages[0]["content"]
    assert "Be curt." in app_module.calls[0]["messages"][0]["content"]
    assert "Be curt." not in messages[0]["content"]

    history = client.get("/api/history").json()
    assert [t["user_msg"] for t in history] == ["Who are you?", "And the storm?"]


def test_each_character_has_its_own_history(client, app_module):
    other = client.post("/api/characters", json={"template": "fictional"}).json()
    client.post("/chat/text", data={"message": "to the starter"})
    client.post("/chat/text", data={"message": "to the captain", "character_id": other["id"]})

    assert len(app_module.calls[-1]["messages"]) == 2  # system + new line: no bleed from the other character
    assert [t["user_msg"] for t in client.get(f"/api/history?character_id={other['id']}").json()] == ["to the captain"]
    assert client.get(f"/stats?character_id={other['id']}").json()["conversations"] == 1

    client.delete(f"/api/characters/{other['id']}")
    recreated = client.post("/api/characters", json={"template": "fictional"}).json()
    assert recreated["id"] == other["id"]
    assert client.get(f"/api/history?character_id={recreated['id']}").json() == []


def test_image_chat_passes_the_image_and_cleans_up(client, app_module):
    import os
    r = client.post("/chat/image", data={"message": "What is this?"},
                    files={"file": ("../../evil.png", io.BytesIO(b"png"), "image/png")})
    assert r.json() == {"response": "Hello there."}
    path = app_module.calls[-1]["image_path"]
    assert path.endswith(".png") and "evil" not in path and not os.path.exists(path)
    assert client.get("/api/history").json()[-1]["user_msg"] == "[Image] What is this?"


def test_voice_sample_upload_requires_wav(client):
    cid = client.get("/api/characters").json()[0]["id"]
    bad = client.post(f"/api/characters/{cid}/voice", files={"file": ("a.wav", io.BytesIO(b"not audio"), "audio/wav")})
    assert bad.status_code == 400
    wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32
    assert client.post(f"/api/characters/{cid}/voice", files={"file": ("a.wav", io.BytesIO(wav), "audio/wav")}).status_code == 200
    assert client.get(f"/api/characters/{cid}").json()["has_voice"] is True


def test_settings_round_trip_and_cannot_set_active_directly(client):
    r = client.put("/api/settings", json={"model": "gemma3:1b", "active_character": "nobody"}).json()
    assert r["model"] == "gemma3:1b" and r["active_character"] != "nobody"


def test_eval_export_is_per_character(client):
    client.post("/chat/text", data={"message": "hello"})
    data = client.get("/history/export/evals").json()
    assert len(data) == 1 and data[0]["messages"][1]["content"] == "hello"
    assert data[0]["messages"][0]["content"].startswith("You are ")
