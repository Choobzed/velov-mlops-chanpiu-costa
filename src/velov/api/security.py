"""Clé d'API (TP8) : seuls les clients qui présentent la bonne clé obtiennent une prédiction.

La clé n'est jamais dans le code, ni dans git, ni dans l'image. Elle arrive au démarrage par :
    API_KEY_FILE  chemin d'un fichier qui la contient (secret Docker, sur la VM)
    API_KEY       la valeur elle-même (Fargate : injectée depuis Secrets Manager)

Le client l'envoie dans l'en-tête X-API-Key. Sans clé configurée, l'API refuse les routes
protégées (503) au lieu de les ouvrir à tous : en cas d'oubli, on ferme plutôt qu'on n'ouvre.
"""

from __future__ import annotations

import hmac
import logging
import os
from pathlib import Path

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

logger = logging.getLogger("velov.api")

API_KEY_HEADER = "X-API-Key"
MIN_LENGTH = 32  # openssl rand -hex 32 donne 64 caractères

_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)
_configured: dict[str, str | None] = {"key": None}


def load_api_key() -> str | None:
    """Lit la clé au démarrage. Ne l'écrit jamais dans les journaux, seulement d'où elle vient."""
    path = os.getenv("API_KEY_FILE")
    key = Path(path).read_text().strip() if path else os.getenv("API_KEY", "").strip()
    if not key:
        logger.error("Aucune clé d'API configurée (API_KEY_FILE ou API_KEY) : routes /v1 fermées")
        _configured["key"] = None
        return None
    if len(key) < MIN_LENGTH:
        logger.warning("Clé d'API courte (%d caractères, %d recommandés)", len(key), MIN_LENGTH)
    logger.info("Clé d'API chargée depuis %s", "API_KEY_FILE" if path else "API_KEY")
    _configured["key"] = key
    return key


def require_api_key(provided: str | None = Security(_header)) -> None:
    """Dépendance FastAPI posée sur chaque route /v1."""
    expected = _configured["key"]
    if expected is None:
        raise HTTPException(status_code=503, detail="Clé d'API non configurée côté serveur")
    # compare_digest : temps de comparaison constant, la durée ne révèle pas la clé caractère
    # par caractère (attaque temporelle).
    if provided is None or not hmac.compare_digest(provided.encode(), expected.encode()):
        raise HTTPException(
            status_code=401,
            detail="Clé d'API absente ou invalide",
            headers={"WWW-Authenticate": "ApiKey"},
        )
