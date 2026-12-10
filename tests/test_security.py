"""TP8 : la clé d'API protège les routes /v1, et seulement elles."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

PROTECTED = [
    ("post", "/v1/predict"),
    ("post", "/v1/predict/batch"),
    ("get", "/v1/model"),
]


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_routes_v1_refusent_sans_cle(anonymous_client, valid_payload, method, path):
    body = {"items": [valid_payload]} if path.endswith("batch") else valid_payload
    kwargs = {"json": body} if method == "post" else {}
    r = getattr(anonymous_client, method)(path, **kwargs)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "ApiKey"


def test_mauvaise_cle_refusee(anonymous_client, valid_payload):
    r = anonymous_client.post("/v1/predict", json=valid_payload, headers={"X-API-Key": "devinette"})
    assert r.status_code == 401


def test_bonne_cle_acceptee(client, valid_payload):
    assert client.post("/v1/predict", json=valid_payload).status_code == 200


def test_sondes_ouvertes_sans_cle(anonymous_client):
    # Docker, Fargate et la CI sondent /health et /ready sans clé.
    assert anonymous_client.get("/health").status_code == 200
    assert anonymous_client.get("/ready").status_code == 200


def test_la_cle_ne_fuit_pas_dans_les_reponses(anonymous_client, valid_payload, api_key):
    r = anonymous_client.post("/v1/predict", json=valid_payload, headers={"X-API-Key": "devinette"})
    assert api_key not in r.text


def test_sans_cle_configuree_tout_est_ferme(api_env, valid_payload, api_key):
    api_env.delenv("API_KEY")
    from velov.api.main import app

    with TestClient(app, headers={"X-API-Key": api_key}) as c:
        assert c.post("/v1/predict", json=valid_payload).status_code == 503
        assert c.get("/health").status_code == 200


def test_cle_lue_depuis_un_fichier(api_env, tmp_path, valid_payload, api_key):
    # Sur la VM : secret Docker monté dans /run/secrets/api_key, désigné par API_KEY_FILE.
    secret = tmp_path / "api_key"
    secret.write_text("cle-fichier-" + "1" * 32 + "\n")
    api_env.delenv("API_KEY")
    api_env.setenv("API_KEY_FILE", str(secret))
    from velov.api.main import app

    with TestClient(app) as c:
        ok = c.post("/v1/predict", json=valid_payload, headers={"X-API-Key": "cle-fichier-" + "1" * 32})
        assert ok.status_code == 200
        assert c.post("/v1/predict", json=valid_payload, headers={"X-API-Key": api_key}).status_code == 401
