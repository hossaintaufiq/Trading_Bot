"""The shipped .env.example must load, otherwise a fresh install crashes on startup."""
from pathlib import Path

from app.config.settings import Settings

EXAMPLE = Path(__file__).resolve().parents[3] / ".env.example"


def test_env_example_loads():
    s = Settings(_env_file=EXAMPLE)
    assert s.cors_origins == ["http://localhost:3000"]
    assert s.exchange_api_key == ""


def test_cors_origins_comma_separated_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    assert Settings(_env_file=None).cors_origins == ["http://a.test", "http://b.test"]


def test_cors_origins_json_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", '["http://a.test"]')
    assert Settings(_env_file=None).cors_origins == ["http://a.test"]
