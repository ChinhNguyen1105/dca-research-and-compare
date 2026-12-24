from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.shared.dependencies.common import get_database
from app.modules.artifacts.router import router as artifacts_router
from app.modules.privacy.router import router as privacy_router
from app.modules.datasets.models import Dataset
from app.modules.datasets.models import DatasetColumn
from app.storage.local_storage import LocalStorage


def test_stage10_routes_and_validation_api(db_engine, tmp_path, monkeypatch):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(artifacts_router, prefix="/api/ip-dca")
    app.include_router(privacy_router, prefix="/api/ip-dca")
    def override_db():
        session = factory()
        try: yield session
        finally: session.close()
    app.dependency_overrides[get_database] = override_db
    source = tmp_path / "customers.csv"; source.write_text("customer_id,age\nA1,30\nA2,40\n")
    with factory() as db:
        db.add(Dataset(id=1, name="customers", original_file_name=source.name,
            file_path=str(source), file_format="csv", file_size=source.stat().st_size,
            has_header=True, has_target=False, status="READY", delimiter=",", encoding="utf-8"))
        db.add(DatasetColumn(id=1, dataset_id=1, column_name="customer_id",
            original_data_type="object", detected_data_type="object", is_identifier=True,
            is_target=False, is_selected=True, missing_count=0, unique_count=2))
        db.add(DatasetColumn(id=2, dataset_id=1, column_name="age",
            original_data_type="int", detected_data_type="int", is_identifier=False,
            is_target=False, is_selected=True, missing_count=0, unique_count=2))
        db.commit()
    # Route services use configured storage; point it at this test's isolated directory.
    monkeypatch.setattr("app.modules.artifacts.service.LocalStorage", lambda: LocalStorage(tmp_path))
    monkeypatch.setattr("app.modules.privacy.service.LocalStorage", lambda: LocalStorage(tmp_path))
    monkeypatch.setattr("app.modules.privacy.tasks.SessionLocal", factory)
    client = TestClient(app)
    response = client.post("/api/ip-dca/datasets/1/privacy/validate-features",
        json={"features": ["customer_id", "age"], "rules": {}})
    assert response.status_code == 200
    assert response.json()["data"]["results"][0]["is_allowed"] is False
    accepted = client.post("/api/ip-dca/datasets/1/privacy/anonymize", json={
        "columns": ["customer_id"], "method": "HASH", "options": {"preserve_original": True}
    })
    assert accepted.status_code == 202
    assert accepted.json()["data"]["status"] == "PENDING"
    # TestClient waits for FastAPI background tasks; the persisted run is completed.
    from app.modules.privacy.models import AnonymizationRun
    with factory() as check_db:
        assert check_db.query(AnonymizationRun).one().status == "COMPLETED"
    response = client.get("/api/ip-dca/privacy/retention-policy")
    assert response.status_code == 200
    assert response.json()["data"]["configured"] is False
    response = client.put("/api/ip-dca/privacy/retention-policy",
        json={"retention_days": 90, "auto_delete": False, "anonymize_on_export": True})
    assert response.status_code == 200
    assert response.json()["data"]["retention_days"] == 90
    response = client.get("/api/ip-dca/privacy/audits")
    assert response.status_code == 200
