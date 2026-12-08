"""Exporte une version du registre MLflow (par défaut @champion) vers un dossier (TP7, étape 2).

Le registre décide QUEL modèle part en production (un alias) ; l'export en fait un dossier figé,
model.joblib + metadata.json, exactement ce que l'API sait charger. Ce dossier est ensuite déposé
sur S3 sous models/v<N> : le cloud lit le modèle sans jamais parler au serveur MLflow de la VM.

Le paquet est celui que velov.tracking.log_run a journalisé dans le run (dossier `package`).
Son empreinte SHA-256 est vérifiée, puis la référence au registre est ajoutée à metadata.json :
elle est visible dans GET /v1/model.

Usage (depuis le poste, le serveur MLflow de la VM sert les artefacts) :
    export MLFLOW_TRACKING_URI=http://192.168.1.232:5000
    python -m velov.export --alias champion --out export/champion

Adapté du dépôt du cours (velov.export) à notre registre : modèle velov-availability, paquet
dans l'artefact `package`. Rédigé avec l'aide d'une IA (Claude, Anthropic).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from velov.tracking import REGISTERED_MODEL_NAME
from velov.train import METADATA_FILENAME, sha256_of


def export(alias: str, out_dir: Path) -> dict:
    import mlflow  # import local : seul l'export en a besoin, pas l'API
    from mlflow.exceptions import MlflowException

    client = mlflow.MlflowClient()
    try:
        version = client.get_model_version_by_alias(REGISTERED_MODEL_NAME, alias)
    except MlflowException as exc:
        raise LookupError(f"Aucune version de {REGISTERED_MODEL_NAME} ne porte l'alias @{alias}") from exc

    with tempfile.TemporaryDirectory() as tmp:
        local = Path(mlflow.artifacts.download_artifacts(run_id=version.run_id, artifact_path="package", dst_path=tmp))
        metadata = json.loads((local / METADATA_FILENAME).read_text(encoding="utf-8"))
        model_file = local / metadata["artifact"]["file"]
        if sha256_of(model_file) != metadata["artifact"]["sha256"]:
            raise RuntimeError(f"Empreinte invalide pour la version {version.version} : export refusé")

        metadata["registry"] = {
            "name": REGISTERED_MODEL_NAME,
            "version": str(version.version),
            "alias": alias,
            "run_id": version.run_id,
            "exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(model_file, out_dir / model_file.name)
        (out_dir / METADATA_FILENAME).write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporte une version du registre vers un dossier.")
    parser.add_argument("--alias", default="champion")
    parser.add_argument("--out", type=Path, default=Path("export/champion"))
    args = parser.parse_args()
    try:
        metadata = export(args.alias, args.out)
    except (LookupError, RuntimeError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    r = metadata["registry"]
    print(f"{r['name']} v{r['version']} (@{r['alias']}, run {r['run_id'][:8]}) exporté dans {args.out}")
    print(f"export MODEL_VERSION={r['version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
