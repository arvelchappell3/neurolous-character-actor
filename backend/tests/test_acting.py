import acting

CHARACTER = {
    "name": "Mara Voss", "kind": "original", "role": "Lighthouse keeper",
    "backstory": "Kept the light for eleven years.", "personality": "Dry.",
    "speech_style": "Short sentences.", "worldview": "", "motivations": "",
    "situation": "A storm is coming.", "knowledge_limits": "Knows nothing of pop culture.",
    "user_name": "Sam", "user_nickname": "stranger", "relationship": "A visitor",
    "example_lines": ["Kettle's on."],
}


def test_system_prompt_contains_the_sheet_and_skips_empty_sections():
    prompt = acting.build_system_prompt(CHARACTER)
    for expected in ["Mara Voss", "Lighthouse keeper", "Short sentences.", "A storm is coming.",
                     "Sam", "stranger", "A visitor", "Kettle's on.", "pop culture"]:
        assert expected in prompt
    assert "WHAT YOU BELIEVE" not in prompt
    assert "passed away" not in prompt.lower()


def test_memories_and_direction_are_included_only_when_given():
    plain = acting.build_system_prompt(CHARACTER)
    assert "WHAT COMES TO MIND" not in plain and "DIRECTOR" not in plain
    rich = acting.build_system_prompt(CHARACTER, memories=["The light went out twice."], direction="You are tired.")
    assert "The light went out twice." in rich and "You are tired." in rich


def test_memorial_and_historical_kinds_add_their_notes():
    assert "someone who has died" in acting.build_system_prompt({**CHARACTER, "kind": "memorial"})
    assert "after your own lifetime" in acting.build_system_prompt({**CHARACTER, "kind": "historical"})


def test_prompt_keeps_an_honesty_exception():
    assert "you are an AI playing Mara Voss" in acting.build_system_prompt(CHARACTER)


def test_messages_carry_recent_history_in_order():
    history = [{"user_msg": f"q{i}", "bot_res": f"a{i}"} for i in range(5)]
    messages = acting.build_messages(CHARACTER, history, "new line", max_turns=2)
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user", "assistant", "user"]
    assert [m["content"] for m in messages[1:]] == ["q3", "a3", "q4", "a4", "new line"]


def test_history_respects_size_budget_but_keeps_latest_turn():
    big = "x" * acting.MAX_HISTORY_CHARS
    history = [{"user_msg": "old", "bot_res": "old"}, {"user_msg": big, "bot_res": "latest"}]
    kept = acting.trim_history(history, 8)
    assert len(kept) == 1 and kept[0]["bot_res"] == "latest"
    assert acting.trim_history(history, 0) == []


def test_boundaries_are_given_to_the_actor():
    prompt = acting.build_system_prompt({**CHARACTER, "boundaries": "Money and health."})
    assert "WHAT YOU WILL NOT TALK ABOUT" in prompt and "Money and health." in prompt
    assert "WHAT YOU WILL NOT TALK ABOUT" not in acting.build_system_prompt(CHARACTER)
