"""Tests de velov.export (TP7, étape 2) sur un registre MLflow temporaire (fichier SQLite)."""

from __future__ import annotations

import json

import pytest

from velov.train import METADATA_FILENAME, sha256_of


@pytest.fixture
def champion(tmp_path, monkeypatch):
    """Un modèle entraîné, inscrit au registre, puis promu @champion à la main."""
    mlflow = pytest.importorskip("mlflow")
    from velov.data import simulate
    from velov.tracking import REGISTERED_MODEL_NAME, log_run
    from velov.train import train

    monkeypatch.chdir(tmp_path)  # les artefacts MLflow (./mlruns) restent dans le dossier temporaire
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{tmp_path / 'mlflow.db'}")
    data = tmp_path / "history.csv"
    simulate(days=20, n_stations=3, seed=0).to_csv(data, index=False)
    metadata = train(data, tmp_path / "models", version="0.0.0-test", test_days=3)
    _, version = log_run(metadata, tmp_path / "models", register=True)
    mlflow.MlflowClient().set_registered_model_alias(REGISTERED_MODEL_NAME, "champion", version)
    return version


def test_export_writes_a_package_the_api_can_load(champion, tmp_path):
    from velov.api.main import load_model
    from velov.export import export

    out = tmp_path / "export" / "champion"
    metadata = export("champion", out)

    assert sorted(p.name for p in out.iterdir()) == ["metadata.json", "model.joblib"]
    on_disk = json.loads((out / METADATA_FILENAME).read_text())
    assert on_disk["registry"]["version"] == str(champion)
    assert on_disk["registry"]["alias"] == "champion"
    assert sha256_of(out / "model.joblib") == metadata["artifact"]["sha256"]
    _, loaded = load_model(out)  # le contrôle d'empreinte de l'API passe
    assert loaded["model_version"] == "0.0.0-test"


def test_export_refuses_an_unknown_alias(champion, tmp_path):
    from velov.export import export

    with pytest.raises(LookupError):
        export("inexistant", tmp_path / "out")
