import hashlib
from datetime import datetime, timedelta

import pandas as pd
import pytest

from app.core.exceptions import BusinessRuleError, ResourceNotFoundError
from app.modules.datasets.models import Dataset, DatasetColumn
from app.modules.experiments.models import Experiment
from app.modules.privacy.models import (
    AnonymizationRun,
    DataRetentionPolicy,
    PrivacyAssessment,
    PrivacyAudit,
)
from app.modules.privacy.service import PrivacyService
from app.storage.local_storage import LocalStorage


def seed_dataset(db, path, created_at=None):
    """Reuse the Dataset(id=1) supplied by db_session and seed its columns."""
    row = db.get(Dataset, 1)

    if row is None:
        row = Dataset(
            id=1,
            name="bank",
            original_file_name=path.name,
            file_path=str(path),
            file_format="csv",
            file_size=path.stat().st_size,
            has_header=True,
            has_target=False,
            status=Dataset.STATUS_READY,
            delimiter=",",
            encoding="utf-8",
            row_count=2,
            column_count=3,
        )
        db.add(row)
    else:
        row.name = "bank"
        row.original_file_name = path.name
        row.file_path = str(path)
        row.file_format = "csv"
        row.file_size = path.stat().st_size
        row.has_header = True
        row.has_target = False
        row.status = Dataset.STATUS_READY
        row.delimiter = ","
        row.encoding = "utf-8"
        row.row_count = 2
        row.column_count = 3

    if created_at is not None:
        row.created_at = created_at

    existing_columns = {
        column.column_name
        for column in db.query(DatasetColumn)
        .filter(DatasetColumn.dataset_id == 1)
        .all()
    }

    for name, is_identifier in [
        ("customer_id", True),
        ("age", False),
        ("balance", False),
    ]:
        if name not in existing_columns:
            db.add(
                DatasetColumn(
                    dataset_id=1,
                    column_name=name,
                    original_data_type="object",
                    detected_data_type="object",
                    is_identifier=is_identifier,
                    is_target=False,
                    is_selected=True,
                    missing_count=0,
                    unique_count=2,
                )
            )

    db.commit()
    return row


def test_validate_sensitive_features_persists_assessment_and_audit(
    db_session, tmp_path
):
    source = tmp_path / "bank.csv"
    source.write_text(
        "customer_id,age,balance\nA1,30,100\nA2,40,200\n",
        encoding="utf-8",
    )
    seed_dataset(db_session, source)

    result = PrivacyService(db_session).validate_features(
        1, ["customer_id", "age"], {}
    )

    assert result["validation_status"] == "WARNING"
    assert result["results"][0]["classification"] == "DIRECT_IDENTIFIER"
    assert db_session.query(PrivacyAssessment).count() == 1
    assert db_session.query(PrivacyAudit).count() == 1


def test_validate_rejects_unknown_feature(db_session, tmp_path):
    source = tmp_path / "bank.csv"
    source.write_text("age\n20\n", encoding="utf-8")
    seed_dataset(db_session, source)

    with pytest.raises(BusinessRuleError):
        PrivacyService(db_session).validate_features(1, ["unknown"], {})


def test_anonymize_hash_creates_derived_dataset_and_preserves_source(
    db_session, tmp_path
):
    source = tmp_path / "bank.csv"
    source.write_text(
        "customer_id,age,balance\nA1,30,100\nA2,40,200\n",
        encoding="utf-8",
    )
    seed_dataset(db_session, source)

    service = PrivacyService(db_session)
    service.storage = LocalStorage(tmp_path)
    result = service.anonymize(1, ["customer_id"], "HASH", {})

    output = pd.read_csv(tmp_path / "anonymized" / result["output_file"])
    assert output.loc[0, "customer_id"] == hashlib.sha256(b"A1").hexdigest()
    assert source.exists()
    assert result["derived_dataset_id"] != 1
    assert db_session.query(AnonymizationRun).one().status == "COMPLETED"

    derived_columns = (
        db_session.query(DatasetColumn)
        .filter(DatasetColumn.dataset_id == result["derived_dataset_id"])
        .all()
    )
    assert len(derived_columns) == 3
    assert len({column.id for column in derived_columns}) == 3


def test_anonymize_rejects_all_columns_drop(db_session, tmp_path):
    source = tmp_path / "bank.csv"
    source.write_text("customer_id\nA1\n", encoding="utf-8")
    seed_dataset(db_session, source)

    service = PrivacyService(db_session)
    service.storage = LocalStorage(tmp_path)

    with pytest.raises(BusinessRuleError):
        service.anonymize(1, ["customer_id"], "DROP", {})


def test_retention_policy_requires_positive_days(db_session):
    from types import SimpleNamespace

    with pytest.raises(BusinessRuleError):
        PrivacyService(db_session).update_policy(
            SimpleNamespace(retention_days=0, auto_delete=False)
        )


def test_get_policy_default(db_session):
    result = PrivacyService(db_session).get_policy()
    assert result["configured"] is False
    assert result["retention_days"] == 365


def test_anonymize_mask_and_drop_preserve_original(db_session, tmp_path):
    source = tmp_path / "bank.csv"
    source.write_text(
        "customer_id,age,balance\nA1,30,100\nA2,40,200\n",
        encoding="utf-8",
    )
    seed_dataset(db_session, source)

    service = PrivacyService(db_session)
    service.storage = LocalStorage(tmp_path)

    masked = service.anonymize(1, ["customer_id"], "MASK", {})
    masked_frame = pd.read_csv(tmp_path / "anonymized" / masked["output_file"])
    assert masked_frame.loc[0, "customer_id"] == "**"

    dropped = service.anonymize(1, ["customer_id"], "DROP", {})
    dropped_frame = pd.read_csv(tmp_path / "anonymized" / dropped["output_file"])
    assert "customer_id" not in dropped_frame.columns
    assert source.exists()


def test_anonymize_unknown_method_is_rejected(db_session, tmp_path):
    source = tmp_path / "bank.csv"
    source.write_text("customer_id,age\nA1,30\n", encoding="utf-8")
    seed_dataset(db_session, source)

    service = PrivacyService(db_session)
    service.storage = LocalStorage(tmp_path)

    with pytest.raises(BusinessRuleError, match="Unsupported"):
        service.anonymize(1, ["customer_id"], "ROT13", {})


def test_anonymize_missing_dataset_is_not_found(db_session):
    with pytest.raises(ResourceNotFoundError):
        PrivacyService(db_session).anonymize(404, ["id"], "MASK", {})


def test_retention_skips_active_experiment_and_soft_deletes_unused_dataset(
    db_session, tmp_path
):
    active_file = tmp_path / "active.csv"
    active_file.write_text("x\n1\n", encoding="utf-8")
    old_file = tmp_path / "old.csv"
    old_file.write_text("x\n2\n", encoding="utf-8")

    # Reuse Dataset(id=1) supplied by the db_session fixture.
    active_ds = db_session.get(Dataset, 1)
    assert active_ds is not None
    active_ds.name = "active"
    active_ds.original_file_name = active_file.name
    active_ds.file_path = str(active_file)
    active_ds.file_format = "csv"
    active_ds.file_size = active_file.stat().st_size
    active_ds.has_header = True
    active_ds.has_target = False
    active_ds.status = Dataset.STATUS_READY
    active_ds.created_at = datetime.now() - timedelta(days=100)

    old_ds = Dataset(
        id=2,
        name="old",
        original_file_name=old_file.name,
        file_path=str(old_file),
        file_format="csv",
        file_size=old_file.stat().st_size,
        has_header=True,
        has_target=False,
        status=Dataset.STATUS_READY,
        created_at=datetime.now() - timedelta(days=100),
    )
    db_session.add(old_ds)
    db_session.add(
        Experiment(
            id=1,
            dataset_id=1,
            algorithm_code="IP_DCA",
            status="RUNNING",
        )
    )
    db_session.add(
        DataRetentionPolicy(
            name="90 day",
            retention_period_days=30,
            auto_delete=True,
            apply_to_datasets=True,
            apply_to_experiments=True,
            is_active=True,
        )
    )
    db_session.commit()

    service = PrivacyService(db_session)
    service.storage = LocalStorage(tmp_path)
    result = service.apply_retention()

    assert result["deleted"] == 1
    assert result["skipped"] == 1
    assert active_file.exists()
    assert not old_file.exists()
    assert db_session.get(Dataset, 1).status == Dataset.STATUS_READY
    assert db_session.get(Dataset, 2).status == Dataset.STATUS_DELETED
