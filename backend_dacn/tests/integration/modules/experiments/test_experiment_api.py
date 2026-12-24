from fastapi.testclient import TestClient
from app.main import app
from app.shared.dependencies.common import get_database
from app.core.config import settings
from sqlalchemy.orm import sessionmaker
import app.modules.experiments.service as experiment_service_module

def test_create_monitor_and_fetch_result(db_session, monkeypatch, tmp_path):
    def override_db():
        yield db_session
    app.dependency_overrides[get_database]=override_db
    monkeypatch.setattr(settings,"STORAGE_ROOT",str(tmp_path/"artifacts"))
    monkeypatch.setattr(experiment_service_module,"SessionLocal",sessionmaker(bind=db_session.bind,expire_on_commit=False))
    try:
        with TestClient(app) as client:
            response=client.post("/api/ip-dca/experiments",json={
                "dataset_id":"ds_1","n_clusters":2,
                "parameters":{"n_init":1,"max_iter":5,"vns_init":False},
                "random_state":7
            })
            assert response.status_code==202, response.text
            exp_id=response.json()["data"]["experiment_id"]
            detail=client.get(f"/api/ip-dca/experiments/{exp_id}")
            assert detail.status_code==200
            assert detail.json()["data"]["status"]=="COMPLETED"
            result=client.get(f"/api/ip-dca/experiments/{exp_id}/results")
            assert result.status_code==200, result.text
            assert result.json()["data"]["actual_cluster_count"]==2
    finally:
        app.dependency_overrides.clear()

def test_rejects_invalid_cluster_count(db_session):
    def override_db():
        yield db_session
    app.dependency_overrides[get_database]=override_db
    try:
        with TestClient(app) as client:
            response=client.post("/api/ip-dca/experiments",json={"dataset_id":"ds_1","n_clusters":1})
            assert response.status_code==422
    finally:
        app.dependency_overrides.clear()
