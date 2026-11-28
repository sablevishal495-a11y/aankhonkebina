"""API tests. Needs httpx (installed via requirements-dev.txt)."""

import io

import pytest

pytest.importorskip("httpx")
from starlette.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_runs_without_keys(monkeypatch):
    for k in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["mode"] == "demo"


def test_index_page():
    r = client.get("/")
    assert r.status_code == 200 and "AankhonKeBina" in r.text


def test_sample_and_ask(monkeypatch):
    for k in ("SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    doc = client.get("/api/samples/bank?lang=hinglish").json()
    assert doc["type"] == "bank"
    r = client.post("/api/ask", json={"text": doc["text"], "question": "Account number kya hai?"})
    assert "32450067891234" in r.json()["answer"]


def test_dark_photo_gets_guidance():
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (400, 300), (5, 5, 5)).save(buf, format="PNG")
    r = client.post("/api/document?lang=hinglish", files={"file": ("dark.png", buf.getvalue(), "image/png")})
    assert r.status_code == 422 and r.json()["problem"] == "dark"


def test_env_file_is_read_without_docker(tmp_path, monkeypatch):
    from app.main import load_env

    env = tmp_path / ".env"
    env.write_text('# comment\nSARVAM_API_KEY="sk_from_file"\nGEMINI_API_KEY=\nAKB_ALREADY_SET=from_file\n', encoding="utf-8")
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("AKB_ALREADY_SET", "from_shell")
    load_env(env)
    import os
    assert os.environ["SARVAM_API_KEY"] == "sk_from_file"
    assert "GEMINI_API_KEY" not in os.environ          # empty values are skipped
    assert os.environ["AKB_ALREADY_SET"] == "from_shell"
    load_env(tmp_path / "missing.env")                   # no .env: nothing happens
    os.environ.pop("SARVAM_API_KEY", None)               # don't leak the fake key into other tests
