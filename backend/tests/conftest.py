import importlib
import os
import sys

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND)


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Point all storage at an empty temp folder."""
    monkeypatch.setenv("NEUROLOUS_DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture
def chars(data_dir):
    import characters
    return importlib.reload(characters)


@pytest.fixture
def app_module(chars, monkeypatch):
    """The server with the model and memory search replaced by fakes."""
    import main
    main = importlib.reload(main)
    main.calls = []

    def fake_llm(messages, image_path=None):
        main.calls.append({"messages": messages, "image_path": image_path})
        yield "Hello "
        yield "there."

    monkeypatch.setattr(main, "llm_stream", fake_llm)
    monkeypatch.setattr(main, "search_memories", lambda character, query, k=3: ["I kept the light for eleven years."])
    return main


@pytest.fixture
def client(app_module):
    from fastapi.testclient import TestClient
    return TestClient(app_module.app)
