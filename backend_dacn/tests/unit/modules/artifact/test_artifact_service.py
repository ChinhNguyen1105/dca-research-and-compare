from pathlib import Path
from types import SimpleNamespace

import pytest
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.modules.artifacts.models import Artifact
from app.modules.artifacts.service import ArtifactService
from app.modules.datasets.models import Dataset
from app.modules.artifacts.schemas import ArtifactCreate
from app.storage.local_storage import LocalStorage


def seed_dataset(db, path):
    """Reuse the sample Dataset(id=1) created by the shared db_session fixture."""
    row = db.get(Dataset, 1)

    if row is None:
        row = Dataset(
            id=1,
            name="sample",
            original_file_name=path.name,
            file_path=str(path),
            file_format="csv",
            file_size=path.stat().st_size,
            has_header=True,
            has_target=False,
            status=Dataset.STATUS_READY,
            delimiter=",",
            encoding="utf-8",
        )
        db.add(row)
    else:
        row.name = "sample"
        row.original_file_name = path.name
        row.file_path = str(path)
        row.file_format = "csv"
        row.file_size = path.stat().st_size
        row.has_header = True
        row.has_target = False
        row.status = Dataset.STATUS_READY
        row.delimiter = ","
        row.encoding = "utf-8"

    db.commit()
    return row


def test_register_and_delete_artifact(db_session, tmp_path):
    source = tmp_path / "result.csv"; source.write_text("x\n1\n")
    seed_dataset(db_session, source)
    service = ArtifactService(db_session); service.storage = LocalStorage(tmp_path)
    payload = ArtifactCreate(artifact_type="export_report", owner_type="dataset", owner_id=1,
                             file_name="result.csv", file_format="CSV")
    result = service.register(payload, str(source))
    assert result["artifact_type"] == "EXPORT_REPORT"
    assert result["size_bytes"] == source.stat().st_size
    deleted = service.delete(result["artifact_id"])
    assert deleted["deleted"] is True
    assert not source.exists()
    assert db_session.get(Artifact, result["artifact_id"]) is None


def test_register_rejects_file_outside_storage(db_session, tmp_path):
    source = tmp_path / "outside.csv"; source.write_text("x\n1\n")
    seed_dataset(db_session, source)
    service = ArtifactService(db_session); service.storage = LocalStorage(tmp_path / "managed")
    payload = ArtifactCreate(artifact_type="LABELS", owner_type="dataset", owner_id=1,
                             file_name="outside.csv", file_format="csv")
    with pytest.raises(BusinessRuleError):
        service.register(payload, str(source))


def test_get_missing_artifact_raises(db_session):
    with pytest.raises(ResourceNotFoundError):
        ArtifactService(db_session).get(999)


def test_owner_id_requires_owner_type(db_session):
    with pytest.raises(BusinessRuleError):
        ArtifactService(db_session).list_artifacts(owner_id=1)


def test_delete_blocks_artifact_inside_retention_period(db_session, tmp_path):
    from app.modules.privacy.models import DataRetentionPolicy
    from datetime import datetime
    source = tmp_path / "protected.txt"; source.write_text("protected")
    seed_dataset(db_session, source)
    service = ArtifactService(db_session); service.storage = LocalStorage(tmp_path)
    payload = ArtifactCreate(artifact_type="EXPORT_REPORT", owner_type="dataset", owner_id=1,
                             file_name="protected.txt", file_format="txt")
    item = service.register(payload, str(source))
    db_session.add(DataRetentionPolicy(name="Keep", retention_period_days=365,
        auto_delete=False, apply_to_datasets=True, apply_to_experiments=True, is_active=True))
    db_session.commit()
    with pytest.raises(BusinessRuleError, match="retention"):
        service.delete(item["artifact_id"])
    assert source.exists()
