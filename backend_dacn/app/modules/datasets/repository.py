from __future__ import annotations

from typing import Any

from sqlalchemy import asc, delete, desc, func, or_, select
from sqlalchemy.orm import Session

from app.modules.datasets.models import (
    Dataset,
    DatasetColumn,
    DatasetValidationReport,
)
from app.shared.schemas.pagination import PaginationParams


class DatasetRepository:
    """Handle database operations for datasets."""

    SORTABLE_FIELDS = {
        "created_at": Dataset.created_at,
        "name": Dataset.name,
        "file_size": Dataset.file_size,
        "row_count": Dataset.row_count,
        "status": Dataset.status,
    }

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, **values: Any) -> Dataset:
        """Create a dataset record without committing the transaction."""
        dataset = Dataset(**values)
        self.session.add(dataset)
        self.session.flush()
        self.session.refresh(dataset)
        return dataset

    def get_by_id(
        self,
        dataset_id: int,
        *,
        include_deleted: bool = False,
    ) -> Dataset | None:
        """Retrieve a dataset by its database ID."""
        statement = select(Dataset).where(Dataset.id == dataset_id)

        if not include_deleted:
            statement = statement.where(
                Dataset.status != Dataset.STATUS_DELETED
            )

        return self.session.scalar(statement)

    def list_datasets(
        self,
        pagination: PaginationParams,
        *,
        status: str | None = None,
    ) -> tuple[list[Dataset], int]:
        """Retrieve a filtered and paginated dataset list."""
        conditions = [Dataset.status != Dataset.STATUS_DELETED]

        if status is not None:
            conditions.append(Dataset.status == status)

        if pagination.keyword:
            keyword = f"%{pagination.keyword.strip()}%"
            conditions.append(
                or_(
                    Dataset.name.ilike(keyword),
                    Dataset.original_file_name.ilike(keyword),
                )
            )

        total_statement = (
            select(func.count())
            .select_from(Dataset)
            .where(*conditions)
        )
        total_items = self.session.scalar(total_statement) or 0

        sort_column = self.SORTABLE_FIELDS.get(pagination.sort_by)
        if sort_column is None:
            raise ValueError(
                f"Unsupported dataset sort field: {pagination.sort_by}"
            )

        order = (
            asc(sort_column)
            if pagination.sort_order == "asc"
            else desc(sort_column)
        )

        statement = (
            select(Dataset)
            .where(*conditions)
            .order_by(order, Dataset.id.desc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )

        datasets = list(self.session.scalars(statement).all())
        return datasets, total_items

    def update_metadata(
        self,
        dataset: Dataset,
        **values: Any,
    ) -> Dataset:
        """Update permitted dataset metadata fields."""
        allowed_fields = {"description", "target_column"}

        unsupported_fields = set(values) - allowed_fields
        if unsupported_fields:
            raise ValueError(
                "Unsupported metadata fields: "
                f"{sorted(unsupported_fields)}"
            )

        for field, value in values.items():
            setattr(dataset, field, value)

        self.session.flush()
        self.session.refresh(dataset)
        return dataset

    def soft_delete(self, dataset: Dataset) -> Dataset:
        """Mark a dataset as deleted without removing its database record."""
        dataset.status = Dataset.STATUS_DELETED
        dataset.deleted_at = func.now()

        self.session.flush()
        self.session.refresh(dataset)
        return dataset

    def create_columns(
        self,
        *,
        dataset_id: int,
        columns: list[dict[str, Any]],
    ) -> list[DatasetColumn]:
        """Create metadata records for dataset columns."""
        if not columns:
            return []

        records = [
            DatasetColumn(dataset_id=dataset_id, **column)
            for column in columns
        ]

        self.session.add_all(records)
        self.session.flush()

        return records

    def get_columns(self, dataset_id: int) -> list[DatasetColumn]:
        """Retrieve dataset columns in their insertion order."""
        statement = (
            select(DatasetColumn)
            .where(DatasetColumn.dataset_id == dataset_id)
            .order_by(DatasetColumn.id.asc())
        )

        return list(self.session.scalars(statement).all())

    def delete_columns(self, dataset_id: int) -> None:
        """Remove previous column metadata before rebuilding it."""
        statement = delete(DatasetColumn).where(
            DatasetColumn.dataset_id == dataset_id
        )
        self.session.execute(statement)
        self.session.flush()
    def create_validation_report(
        self,
        *,
        dataset_id: int,
        is_valid: bool,
        error_count: int = 0,
        warning_count: int = 0,
        validation_details: dict[str, Any] | None = None,
    ) -> DatasetValidationReport:
        """Persist one validation report for a dataset."""
        report = DatasetValidationReport(
            dataset_id=dataset_id,
            is_valid=is_valid,
            error_count=error_count,
            warning_count=warning_count,
            validation_details=validation_details,
        )

        self.session.add(report)
        self.session.flush()
        self.session.refresh(report)
        return report

    def get_latest_validation_report(
        self,
        dataset_id: int,
    ) -> DatasetValidationReport | None:
        """Retrieve the most recent validation report."""
        statement = (
            select(DatasetValidationReport)
            .where(DatasetValidationReport.dataset_id == dataset_id)
            .order_by(
                DatasetValidationReport.created_at.desc(),
                DatasetValidationReport.id.desc(),
            )
            .limit(1)
        )

        return self.session.scalar(statement)