from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.shared.dependencies.common import get_database
from app.modules.artifacts.router import router as artifacts_router
from app.modules.datasets.models import Dataset
from app.storage.local_storage import LocalStorage


def test_artifact_api_list_get_download_delete(db_engine, tmp_path, monkeypatch):
    factory = sessionmaker(bind=db_engine, expire_on_commit=False)
    app = FastAPI(); app.include_router(artifacts_router, prefix="/api/ip-dca")
    def override_db():
        session = factory()
        try: yield session
        finally: session.close()
    app.dependency_overrides[get_database] = override_db
    source = tmp_path / "output.txt"; source.write_text("stage10 artifact")
    with factory() as db:
        db.add(Dataset(id=1, name="d", original_file_name="d.csv", file_path=str(source),
            file_format="csv", file_size=1, has_header=True, has_target=False, status="READY"))
        db.commit()
    monkeypatch.setattr("app.modules.artifacts.service.LocalStorage", lambda: LocalStorage(tmp_path))
    client = TestClient(app)
    from app.modules.artifacts.service import ArtifactService
    from app.modules.artifacts.schemas import ArtifactCreate
    with factory() as db:
        svc = ArtifactService(db); svc.storage = LocalStorage(tmp_path)
        item = svc.register(ArtifactCreate(artifact_type="EXPORT_REPORT", owner_type="dataset",
            owner_id=1, file_name="output.txt", file_format="txt"), str(source))
    artifact_id = item["artifact_id"]
    assert client.get(f"/api/ip-dca/artifacts/{artifact_id}").status_code == 200
    assert client.get(f"/api/ip-dca/artifacts/{artifact_id}/download").content == b"stage10 artifact"
    assert client.get("/api/ip-dca/artifacts").status_code == 200
    assert client.delete(f"/api/ip-dca/artifacts/{artifact_id}").status_code == 200
    assert not source.exists()
