"""Fixtures partagées : un petit modèle entraîné une seule fois par session de tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from velov.data import simulate
from velov.train import train


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory) -> Path:
    workdir = tmp_path_factory.mktemp("model")
    data_path = workdir / "history.csv"
    simulate(days=20, n_stations=3, seed=0).to_csv(data_path, index=False)
    out = workdir / "models"
    train(data_path, out, version="0.0.0-test", test_days=3)
    return out


# TP8 : une clé factice, réservée aux tests (jamais utilisée sur la VM ni dans le cloud).
TEST_API_KEY = "cle-de-test-" + "0" * 32


@pytest.fixture
def api_key() -> str:
    return TEST_API_KEY


@pytest.fixture
def api_env(model_dir, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(model_dir))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("API_KEY_FILE", raising=False)
    monkeypatch.setenv("API_KEY", TEST_API_KEY)
    return monkeypatch


@pytest.fixture
def client(api_env):
    """Un client qui présente la bonne clé : les tests fonctionnels ne changent pas."""
    from velov.api.main import app

    with TestClient(app, headers={"X-API-Key": TEST_API_KEY}) as c:  # "with" : lifespan
        yield c


@pytest.fixture
def anonymous_client(api_env):
    """Un client sans clé : ce que voit n'importe qui sur le réseau."""
    from velov.api.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def valid_payload() -> dict:
    return {
        "station_id": 2,
        "timestamp": "2026-10-06T08:00:00+02:00",  # 8 h à Lyon, soit 6 h UTC
        "capacity": 20,
        "bikes_available": 12,
        "temperature": 14.5,
        "is_raining": False,
    }
