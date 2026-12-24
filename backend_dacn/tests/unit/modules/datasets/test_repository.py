import pytest

from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.modules.datasets.models import Dataset
from app.modules.datasets.repository import DatasetRepository
from app.shared.schemas.pagination import PaginationParams


# SQLite requires INTEGER for auto-incrementing primary keys.
# This affects only the SQLite test dialect, not MySQL.
@compiles(BigInteger, "sqlite")
def compile_big_integer_for_sqlite(type_, compiler, **kwargs):
    return "INTEGER"


@pytest.fixture
def repository():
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

    try:
        yield DatasetRepository(session)
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def create_dataset(
    repository,
    *,
    name="Sales Dataset",
    original_file_name="sales.csv",
    status=Dataset.STATUS_UPLOADED,
    file_size=1024,
):
    return repository.create(
        name=name,
        original_file_name=original_file_name,
        file_path=f"D:/storage/{original_file_name}",
        file_format="csv",
        file_size=file_size,
        has_header=True,
        has_target=False,
        target_column=None,
        status=status,
    )


def test_create_and_get_dataset(repository):
    dataset = create_dataset(repository)

    assert dataset.id is not None
    assert dataset.name == "Sales Dataset"
    assert dataset.status == Dataset.STATUS_UPLOADED

    retrieved = repository.get_by_id(dataset.id)

    assert retrieved is not None
    assert retrieved.id == dataset.id


def test_get_by_id_excludes_deleted_dataset(repository):
    dataset = create_dataset(repository)

    repository.soft_delete(dataset)

    assert repository.get_by_id(dataset.id) is None

    deleted_dataset = repository.get_by_id(
        dataset.id,
        include_deleted=True,
    )

    assert deleted_dataset is not None
    assert deleted_dataset.status == Dataset.STATUS_DELETED


def test_list_datasets_pagination(repository):
    create_dataset(repository, name="Alpha")
    create_dataset(repository, name="Beta")
    create_dataset(repository, name="Gamma")

    pagination = PaginationParams(
        page=2,
        page_size=1,
        sort_by="name",
        sort_order="asc",
    )

    datasets, total = repository.list_datasets(pagination)

    assert total == 3
    assert len(datasets) == 1
    assert datasets[0].name == "Beta"


def test_list_datasets_filters_by_status(repository):
    create_dataset(
        repository,
        name="Uploaded Dataset",
        status=Dataset.STATUS_UPLOADED,
    )
    create_dataset(
        repository,
        name="Ready Dataset",
        status=Dataset.STATUS_READY,
    )

    pagination = PaginationParams()

    datasets, total = repository.list_datasets(
        pagination,
        status=Dataset.STATUS_READY,
    )

    assert total == 1
    assert len(datasets) == 1
    assert datasets[0].name == "Ready Dataset"


def test_list_datasets_searches_name(repository):
    create_dataset(repository, name="Customer Data")
    create_dataset(repository, name="Product Data")

    pagination = PaginationParams(keyword="customer")

    datasets, total = repository.list_datasets(pagination)

    assert total == 1
    assert datasets[0].name == "Customer Data"


def test_list_datasets_searches_original_file_name(repository):
    create_dataset(
        repository,
        name="Dataset A",
        original_file_name="customer_records.csv",
    )
    create_dataset(
        repository,
        name="Dataset B",
        original_file_name="products.csv",
    )

    pagination = PaginationParams(keyword="customer_records")

    datasets, total = repository.list_datasets(pagination)

    assert total == 1
    assert datasets[0].original_file_name == "customer_records.csv"


def test_list_datasets_excludes_deleted_records(repository):
    create_dataset(repository, name="Active Dataset")

    deleted = create_dataset(repository, name="Deleted Dataset")
    repository.soft_delete(deleted)

    datasets, total = repository.list_datasets(PaginationParams())

    assert total == 1
    assert datasets[0].name == "Active Dataset"


def test_list_datasets_rejects_unsupported_sort_field(repository):
    pagination = PaginationParams(sort_by="file_path")

    with pytest.raises(ValueError, match="Unsupported dataset sort field"):
        repository.list_datasets(pagination)


def test_update_metadata(repository):
    dataset = create_dataset(repository)

    updated = repository.update_metadata(
        dataset,
        description="Updated description",
        target_column="category",
    )

    assert updated.description == "Updated description"
    assert updated.target_column == "category"


def test_update_metadata_rejects_unsupported_field(repository):
    dataset = create_dataset(repository)

    with pytest.raises(ValueError, match="Unsupported metadata fields"):
        repository.update_metadata(dataset, status=Dataset.STATUS_READY)


def test_soft_delete_updates_status_and_timestamp(repository):
    dataset = create_dataset(repository)

    deleted = repository.soft_delete(dataset)

    assert deleted.status == Dataset.STATUS_DELETED
    assert deleted.deleted_at is not None


def test_create_validation_report(repository):
    dataset = create_dataset(repository)

    report = repository.create_validation_report(
        dataset_id=dataset.id,
        is_valid=False,
        error_count=2,
        warning_count=1,
        validation_details={
            "errors": ["Missing target column", "Invalid row"],
            "warnings": ["Duplicate records"],
        },
    )

    assert report.id is not None
    assert report.dataset_id == dataset.id
    assert report.is_valid is False
    assert report.error_count == 2
    assert report.warning_count == 1
    assert len(report.validation_details["errors"]) == 2


def test_get_latest_validation_report(repository):
    dataset = create_dataset(repository)

    first = repository.create_validation_report(
        dataset_id=dataset.id,
        is_valid=False,
        error_count=1,
    )

    second = repository.create_validation_report(
        dataset_id=dataset.id,
        is_valid=True,
        error_count=0,
    )

    latest = repository.get_latest_validation_report(dataset.id)

    assert latest is not None
    assert latest.id == second.id
    assert latest.id > first.id


def test_get_latest_validation_report_returns_none(repository):
    dataset = create_dataset(repository)

    report = repository.get_latest_validation_report(dataset.id)

    assert report is None


def test_repository_does_not_commit_transaction(repository):
    dataset = create_dataset(repository)

    assert dataset.id is not None
    assert repository.session.in_transaction()


def test_create_columns(repository):
    dataset = create_dataset(repository)

    columns = repository.create_columns(
        dataset_id=dataset.id,
        columns=[
            {
                "column_name": "age",
                "original_data_type": "int",
                "detected_data_type": "numeric",
            },
            {
                "column_name": "gender",
                "original_data_type": "str",
                "detected_data_type": "categorical",
            },
        ],
    )

    assert len(columns) == 2
    assert columns[0].id is not None
    assert columns[0].column_name == "age"
    assert columns[1].column_name == "gender"


def test_create_columns_with_empty_list(repository):
    dataset = create_dataset(repository)

    columns = repository.create_columns(
        dataset_id=dataset.id,
        columns=[],
    )

    assert columns == []


def test_get_columns(repository):
    dataset = create_dataset(repository)

    repository.create_columns(
        dataset_id=dataset.id,
        columns=[
            {"column_name": "age"},
            {"column_name": "income"},
            {"column_name": "gender"},
        ],
    )

    columns = repository.get_columns(dataset.id)

    assert len(columns) == 3
    assert [column.column_name for column in columns] == [
        "age",
        "income",
        "gender",
    ]


def test_get_columns_returns_empty_list(repository):
    dataset = create_dataset(repository)

    assert repository.get_columns(dataset.id) == []
