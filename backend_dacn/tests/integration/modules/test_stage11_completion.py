from pathlib import Path
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import Base
from app.core.config import settings
from app.shared.dependencies.common import get_database
from app.modules.datasets.models import Dataset


def test_preprocessing_and_algorithm_documentation_routes_are_registered(db_engine, tmp_path):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    csv_path = tmp_path / "features.csv"
    csv_path.write_text("x,y\n0,0\n1,1\n", encoding="utf-8")
    with factory() as db:
        db.add(Dataset(id=1, name="features", original_file_name="features.csv", file_path=str(csv_path),
            file_format="csv", file_size=csv_path.stat().st_size, delimiter=",", encoding="utf-8",
            has_header=True, has_target=False, status="READY", row_count=2, column_count=2))
        db.commit()

    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_database] = override_db
    try:
        client = TestClient(app)
        features = client.get("/api/ip-dca/datasets/ds_1/features")
        assert features.status_code == 200, features.text
        assert len(features.json()["data"]) == 2
        algorithms = client.get("/api/ip-dca/algorithms")
        assert algorithms.status_code == 200
        assert algorithms.json()["data"][0]["algorithm_code"] == "IP_DCA"
        for suffix in ("documentation", "objective-function", "update-process", "parameters"):
            response = client.get(f"/api/ip-dca/algorithms/IP_DCA/{suffix}")
            assert response.status_code == 200, response.text
            assert response.json()["success"] is True
    finally:
        app.dependency_overrides.clear()


def test_experiment_logs_compare_and_export(db_engine, tmp_path, monkeypatch):
    from app.modules.experiments import service as experiment_service_module
    from app.modules.experiments.models import ExperimentStatusLog, ExecutionLog
    from app.modules.artifacts.models import Artifact

    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    csv_path = tmp_path / "cluster_data.csv"
    csv_path.write_text("x,y\n0,0\n0.1,0\n0,0.1\n10,10\n10.1,10\n10,10.1\n", encoding="utf-8")
    with factory() as db:
        db.add(Dataset(id=1, name="clusters", original_file_name="cluster_data.csv", file_path=str(csv_path),
            file_format="csv", file_size=csv_path.stat().st_size, delimiter=",", encoding="utf-8",
            has_header=True, has_target=False, status="READY", row_count=6, column_count=2))
        db.commit()

    monkeypatch.setattr(experiment_service_module, "SessionLocal", factory)
    monkeypatch.setattr(settings, "STORAGE_ROOT", str(tmp_path / "managed_storage"))
    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_database] = override_db
    try:
        client = TestClient(app)
        created = client.post("/api/ip-dca/experiments", json={
            "dataset_id": "ds_1", "n_clusters": 2, "random_state": 4,
            "parameters": {"n_init": 2, "max_iter": 10}
        })
        assert created.status_code == 202, created.text
        experiment_id = created.json()["data"]["experiment_id"]
        progress = client.get(f"/api/ip-dca/experiments/{experiment_id}/progress")
        assert progress.status_code == 200
        assert progress.json()["data"]["status"] == "COMPLETED"
        assert client.get(f"/api/ip-dca/experiments/{experiment_id}/execution-logs").status_code == 200
        assert client.post("/api/ip-dca/experiments/compare", json={
            "experiment_ids": [experiment_id, experiment_id], "metrics": ["MSSC", "RUNTIME"]
        }).status_code == 200
        exported = client.post(f"/api/ip-dca/experiments/{experiment_id}/exports", json={"format": "JSON"})
        assert exported.status_code == 202, exported.text
        with factory() as db:
            assert len(db.query(ExperimentStatusLog).all()) >= 3
            assert len(db.query(ExecutionLog).all()) >= 3
            export_artifact = next(a for a in db.query(Artifact).all() if a.artifact_type == "EXPORT_REPORT")
            artifact_id = export_artifact.id
        downloaded = client.get(f"/api/ip-dca/artifacts/{artifact_id}/download")
        assert downloaded.status_code == 200
        assert b"experiment_id" in downloaded.content
        deleted = client.delete(f"/api/ip-dca/artifacts/{artifact_id}")
        assert deleted.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_preprocessing_execute_preview_and_register_artifacts(db_engine, tmp_path, monkeypatch):
    from app.modules.preprocessing import service as preprocessing_service_module
    from app.modules.artifacts.models import Artifact

    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    csv_path = tmp_path / "raw.csv"
    csv_path.write_text("x,y\n0,10\n1,20\n2,30\n", encoding="utf-8")
    with factory() as db:
        db.add(Dataset(id=1, name="raw", original_file_name="raw.csv", file_path=str(csv_path),
            file_format="csv", file_size=csv_path.stat().st_size, delimiter=",", encoding="utf-8",
            has_header=True, has_target=False, status="READY", row_count=3, column_count=2))
        db.commit()
    monkeypatch.setattr(preprocessing_service_module, "SessionLocal", factory)
    monkeypatch.setattr(settings, "STORAGE_ROOT", str(tmp_path / "preprocessing_storage"))

    def override_db():
        with factory() as db:
            yield db
    app.dependency_overrides[get_database] = override_db
    try:
        client = TestClient(app)
        config = client.post("/api/ip-dca/datasets/ds_1/preprocessing-configs", json={
            "name": "normalize", "selected_features": ["x", "y"],
            "scaling": {"method": "MIN_MAX", "feature_range": [0, 1]}
        })
        assert config.status_code == 201, config.text
        config_id = config.json()["data"]["preprocessing_config_id"]
        run = client.post("/api/ip-dca/datasets/ds_1/preprocessing-runs", json={"preprocessing_config_id": config_id})
        assert run.status_code == 202, run.text
        run_id = run.json()["data"]["preprocessing_run_id"]
        status_response = client.get(f"/api/ip-dca/preprocessing-runs/{run_id}")
        assert status_response.status_code == 200, status_response.text
        assert status_response.json()["data"]["status"] == "COMPLETED"
        preview = client.get(f"/api/ip-dca/preprocessing-runs/{run_id}/preview")
        assert preview.status_code == 200, preview.text
        with factory() as db:
            artifacts = db.query(Artifact).filter(Artifact.preprocessing_run_id == int(run_id.removeprefix("pr_"))).all()
            assert {a.artifact_type for a in artifacts} == {"PROCESSED_DATASET", "PREPROCESSING_PIPELINE"}
    finally:
        app.dependency_overrides.clear()


def test_algorithm_catalog_only_lists_executable_algorithms():
    client = TestClient(app)
    response = client.get("/api/ip-dca/algorithms")
    assert response.status_code == 200
    codes = {item["algorithm_code"] for item in response.json()["data"]}
    assert codes == {"IP_DCA", "KMEANS", "MW_KMEANS", "GK_RDCA"}
    assert client.get("/api/ip-dca/algorithms/KMEANS/objective-function").status_code == 200
    assert client.get("/api/ip-dca/algorithms/GK_RDCA/documentation").status_code == 200
    assert client.get("/api/ip-dca/algorithms/NOT_SUPPORTED/documentation").status_code == 404
