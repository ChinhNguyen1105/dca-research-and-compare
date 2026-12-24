import pytest

from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.exceptions import (
    BusinessRuleError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.modules.datasets.models import (
    Dataset,
    DatasetColumn,
    DatasetValidationReport,
)
from app.modules.datasets.service import DatasetService
from app.storage.local_storage import LocalStorage


@compiles(BigInteger, "sqlite")
def compile_big_integer_for_sqlite(type_, compiler, **kwargs):
    return "INTEGER"


@pytest.fixture
def service_environment(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        expire_on_commit=False,
        autoflush=False,
    )

    session = TestingSession()
    storage = LocalStorage(root=tmp_path / "storage")
    service = DatasetService(session=session, storage=storage)

    try:
        yield service, session, storage
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def upload_sample(
    service,
    *,
    content=b"name,age\nAlice,20\nBob,25\n",
    filename="sample.csv",
    **kwargs,
):
    return service.upload_dataset(
        content=content,
        original_filename=filename,
        **kwargs,
    )


# =========================
# UPLOAD TESTS
# =========================

def test_upload_dataset_success(service_environment):
    service, session, storage = service_environment

    dataset = upload_sample(
        service,
        description="Sample dataset",
    )

    assert dataset.id is not None
    assert dataset.name == "sample"
    assert dataset.original_file_name == "sample.csv"
    assert dataset.file_format == "csv"
    assert dataset.file_size == len(b"name,age\nAlice,20\nBob,25\n")
    assert dataset.status == Dataset.STATUS_UPLOADED
    assert dataset.row_count is None
    assert dataset.column_count is None
    assert dataset.has_header is True
    assert dataset.has_target is False
    assert dataset.target_column is None
    assert dataset.description == "Sample dataset"

    assert storage.exists(dataset.file_path)
    assert session.get(Dataset, dataset.id) is not None


def test_upload_dataset_with_target_column(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        target_column="age",
    )

    assert dataset.has_target is True
    assert dataset.target_column == "age"


def test_upload_dataset_without_target_does_not_assign_default(
    service_environment,
):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    assert dataset.has_target is False
    assert dataset.target_column is None


def test_upload_rejects_non_csv_file(service_environment):
    service, _, storage = service_environment

    with pytest.raises(BusinessRuleError):
        upload_sample(
            service,
            filename="sample.xlsx",
        )

    assert list(storage.datasets_dir.iterdir()) == []


def test_upload_rejects_invalid_delimiter(service_environment):
    service, _, storage = service_environment

    with pytest.raises(BusinessRuleError):
        upload_sample(
            service,
            delimiter=":",
        )

    assert list(storage.datasets_dir.iterdir()) == []


def test_upload_rejects_invalid_encoding(service_environment):
    service, _, storage = service_environment

    with pytest.raises(BusinessRuleError):
        upload_sample(
            service,
            encoding="invalid-encoding-name",
        )

    assert list(storage.datasets_dir.iterdir()) == []


def test_upload_rejects_oversized_file(
    service_environment,
    monkeypatch,
):
    import app.modules.datasets.service as service_module

    service, _, storage = service_environment

    def reject_size(file_size):
        raise ValueError("File exceeds test size limit.")

    monkeypatch.setattr(
        service_module,
        "validate_file_size",
        reject_size,
    )

    with pytest.raises(BusinessRuleError):
        upload_sample(service)

    assert list(storage.datasets_dir.iterdir()) == []


def test_upload_rolls_back_and_removes_file_when_database_fails(
    service_environment,
    monkeypatch,
):
    service, session, storage = service_environment

    def fail_create(**values):
        raise RuntimeError("Simulated database failure.")

    monkeypatch.setattr(
        service.repository,
        "create",
        fail_create,
    )

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        upload_sample(service)

    assert list(storage.datasets_dir.iterdir()) == []
    assert session.query(Dataset).count() == 0


# =========================
# GET DATASET TESTS
# =========================

def test_get_dataset_by_public_id(service_environment):
    service, _, _ = service_environment

    created = upload_sample(service)

    dataset = service.get_dataset(f"ds_{created.id}")

    assert dataset.id == created.id


def test_get_dataset_by_integer_id(service_environment):
    service, _, _ = service_environment

    created = upload_sample(service)

    dataset = service.get_dataset(created.id)

    assert dataset.id == created.id


def test_get_dataset_rejects_invalid_id(service_environment):
    service, _, _ = service_environment

    with pytest.raises(ResourceNotFoundError):
        service.get_dataset("invalid-id")


def test_get_dataset_rejects_missing_id(service_environment):
    service, _, _ = service_environment

    with pytest.raises(ResourceNotFoundError):
        service.get_dataset("ds_999999")


# =========================
# PREVIEW TESTS
# =========================

def test_preview_dataset_with_header(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    preview = service.get_dataset_preview(
        f"ds_{dataset.id}",
    )

    assert preview["dataset_id"] == f"ds_{dataset.id}"
    assert preview["columns"] == ["name", "age"]
    assert preview["rows"] == [
        ["Alice", "20"],
        ["Bob", "25"],
    ]
    assert preview["total_rows"] == 2


def test_preview_dataset_without_header(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=b"Alice,20\nBob,25\n",
        has_header=False,
    )

    preview = service.get_dataset_preview(
        dataset.id,
    )

    assert preview["columns"] == ["column_0", "column_1"]
    assert preview["rows"] == [
        ["Alice", "20"],
        ["Bob", "25"],
    ]
    assert preview["total_rows"] == 2


def test_preview_respects_limit_and_offset(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=(
            b"name,age\n"
            b"Alice,20\n"
            b"Bob,25\n"
            b"Charlie,30\n"
            b"David,35\n"
        ),
    )

    preview = service.get_dataset_preview(
        dataset.id,
        limit=2,
        offset=1,
    )

    assert preview["rows"] == [
        ["Bob", "25"],
        ["Charlie", "30"],
    ]
    assert preview["total_rows"] == 4


def test_preview_selects_requested_columns(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    preview = service.get_dataset_preview(
        dataset.id,
        columns="age",
    )

    assert preview["columns"] == ["age"]
    assert preview["rows"] == [["20"], ["25"]]


def test_preview_rejects_unknown_column(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    with pytest.raises(BusinessRuleError):
        service.get_dataset_preview(
            dataset.id,
            columns="unknown",
        )


def test_preview_rejects_zero_limit(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    with pytest.raises(BusinessRuleError):
        service.get_dataset_preview(
            dataset.id,
            limit=0,
        )


def test_preview_rejects_negative_offset(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(service)

    with pytest.raises(BusinessRuleError):
        service.get_dataset_preview(
            dataset.id,
            offset=-1,
        )


def test_preview_rejects_missing_physical_file(service_environment):
    service, _, storage = service_environment

    dataset = upload_sample(service)

    storage.delete(dataset.file_path)

    with pytest.raises(ResourceNotFoundError):
        service.get_dataset_preview(dataset.id)


def test_preview_rejects_inconsistent_csv_rows(service_environment):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=b"name,age\nAlice,20\nBob\n",
    )

    with pytest.raises(BusinessRuleError):
        service.get_dataset_preview(dataset.id)

# =========================
# DATASET VALIDATION TESTS
# =========================

def test_validate_dataset_success(service_environment):
    service, session, _ = service_environment

    dataset = upload_sample(
        service,
        content=(
            b"name,age,city\n"
            b"Alice,20,Hanoi\n"
            b"Bob,25,Danang\n"
        ),
        target_column="age",
    )

    result = service.validate_dataset(dataset.id)

    assert result["dataset_id"] == f"ds_{dataset.id}"
    assert result["status"] == Dataset.STATUS_READY
    assert result["is_valid"] is True
    assert result["row_count"] == 2
    assert result["column_count"] == 3

    columns = service.repository.get_columns(dataset.id)

    assert len(columns) == 3
    assert columns[0].column_name == "name"
    assert columns[1].column_name == "age"
    assert columns[1].is_target is True
    assert columns[0].is_target is False

    assert dataset.status == Dataset.STATUS_READY
    assert dataset.has_target is True
    assert dataset.target_column == "age"

    report = service.repository.get_latest_validation_report(dataset.id)

    assert report is not None
    assert report.is_valid is True
    assert report.error_count == 0


def test_validate_dataset_missing_values_are_warnings(
    service_environment,
):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=(
            b"name,age\n"
            b"Alice,20\n"
            b"Bob,?\n"
        ),
    )

    result = service.validate_dataset(dataset.id)

    assert result["is_valid"] is True
    assert result["status"] == Dataset.STATUS_READY

    report = result["validation_report"]

    assert report["warning_count"] == 1
    assert report["missing_values"] == {"age": 1}

    columns = service.repository.get_columns(dataset.id)

    age_column = next(
        column for column in columns
        if column.column_name == "age"
    )

    assert age_column.missing_count == 1
    assert age_column.unique_count == 1


def test_validate_dataset_rejects_missing_target_column(
    service_environment,
):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=b"name,age\nAlice,20\nBob,25\n",
    )

    result = service.validate_dataset(
        dataset.id,
        target_column="unknown",
    )

    assert result["is_valid"] is False
    assert result["status"] == Dataset.STATUS_INVALID
    assert result["validation_report"]["error_count"] > 0

    assert dataset.target_column == "unknown"
    assert dataset.has_target is True


def test_validate_dataset_without_header_creates_synthetic_columns(
    service_environment,
):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=b"Alice,20\nBob,25\n",
        has_header=False,
    )

    result = service.validate_dataset(dataset.id)

    assert result["is_valid"] is True
    assert result["column_count"] == 2

    columns = service.repository.get_columns(dataset.id)

    assert [column.column_name for column in columns] == [
        "column_0",
        "column_1",
    ]


def test_validate_dataset_creates_new_report_on_every_run(
    service_environment,
):
    service, session, _ = service_environment

    dataset = upload_sample(service)

    first_result = service.validate_dataset(dataset.id)
    first_report_id = first_result["validation_report"]["id"]

    second_result = service.validate_dataset(dataset.id)
    second_report_id = second_result["validation_report"]["id"]

    assert second_report_id > first_report_id

    reports = (
        session.query(
            __import__(
                "app.modules.datasets.models",
                fromlist=["DatasetValidationReport"],
            ).DatasetValidationReport
        )
        .filter_by(dataset_id=dataset.id)
        .all()
    )

    assert len(reports) == 2

    # Column metadata is rebuilt, not duplicated.
    columns = service.repository.get_columns(dataset.id)

    assert len(columns) == 2
    assert len({column.column_name for column in columns}) == 2


def test_validate_dataset_rejects_missing_file(service_environment):
    service, _, storage = service_environment

    dataset = upload_sample(service)
    storage.delete(dataset.file_path)

    with pytest.raises(ResourceNotFoundError):
        service.validate_dataset(dataset.id)


def test_validate_dataset_duplicate_headers_do_not_break_validation(
    service_environment,
):
    service, _, _ = service_environment

    dataset = upload_sample(
        service,
        content=b"name,name\nAlice,Bob\n",
    )

    result = service.validate_dataset(dataset.id)

    assert result["is_valid"] is False
    assert result["status"] == Dataset.STATUS_INVALID
    assert result["validation_report"]["error_count"] > 0

    # Duplicate names violate the database unique constraint.
    # Invalid header metadata is therefore not inserted.
    assert service.repository.get_columns(dataset.id) == []


# =========================
# DELETE TESTS (UC06)
# =========================

def test_delete_dataset_success(service_environment):
    service, session, storage = service_environment

    dataset = upload_sample(service)
    dataset_id = dataset.id
    stored_path = dataset.file_path

    service.delete_dataset(dataset_id)

    session.refresh(dataset)

    assert dataset.status == Dataset.STATUS_DELETED
    assert dataset.deleted_at is not None
    assert not storage.exists(stored_path)

    with pytest.raises(ResourceNotFoundError):
        service.get_dataset(dataset_id)


def test_delete_dataset_not_found(service_environment):
    service, _, _ = service_environment

    with pytest.raises(ResourceNotFoundError):
        service.delete_dataset("ds_999999")


def test_delete_dataset_rejects_validating_status(service_environment):
    service, session, storage = service_environment

    dataset = upload_sample(service)
    dataset.status = Dataset.STATUS_VALIDATING
    session.commit()

    stored_path = dataset.file_path

    with pytest.raises(ResourceConflictError):
        service.delete_dataset(dataset.id)

    session.refresh(dataset)

    assert dataset.status == Dataset.STATUS_VALIDATING
    assert storage.exists(stored_path)


def test_delete_dataset_preserves_metadata_and_validation_reports(
    service_environment,
):
    service, session, _ = service_environment

    dataset = upload_sample(service)
    service.validate_dataset(dataset.id)

    columns_before = (
        session.query(DatasetColumn)
        .filter(DatasetColumn.dataset_id == dataset.id)
        .count()
    )
    reports_before = (
        session.query(DatasetValidationReport)
        .filter(DatasetValidationReport.dataset_id == dataset.id)
        .count()
    )

    assert columns_before > 0
    assert reports_before > 0

    service.delete_dataset(dataset.id)

    columns_after = (
        session.query(DatasetColumn)
        .filter(DatasetColumn.dataset_id == dataset.id)
        .count()
    )
    reports_after = (
        session.query(DatasetValidationReport)
        .filter(DatasetValidationReport.dataset_id == dataset.id)
        .count()
    )

    assert columns_after == columns_before
    assert reports_after == reports_before


def test_delete_dataset_file_deletion_failure_keeps_database_deleted(
    service_environment,
    monkeypatch,
):
    service, session, storage = service_environment

    dataset = upload_sample(service)
    stored_path = dataset.file_path

    def fail_delete(path):
        raise OSError("Simulated storage deletion failure")

    monkeypatch.setattr(storage, "delete", fail_delete)

    with pytest.raises(OSError):
        service.delete_dataset(dataset.id)

    session.refresh(dataset)

    assert dataset.status == Dataset.STATUS_DELETED
    assert storage.exists(stored_path)


def test_delete_dataset_allows_invalid_status(service_environment):
    service, session, storage = service_environment

    dataset = upload_sample(service)
    dataset.status = Dataset.STATUS_INVALID
    session.commit()

    stored_path = dataset.file_path

    service.delete_dataset(dataset.id)

    session.refresh(dataset)

    assert dataset.status == Dataset.STATUS_DELETED
    assert not storage.exists(stored_path)
