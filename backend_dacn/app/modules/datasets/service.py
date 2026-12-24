from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from urllib.parse import urlparse
from urllib.request import urlopen

from sqlalchemy.orm import Session

from app.algorithms.benchmark_data import (
    DATASET_NAMES,
    _as_float,
    _is_identifier_column,
    _normalize_github_url,
    load_benchmark_data,
)
from app.core.exceptions import (
    BusinessRuleError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.modules.datasets.models import Dataset
from app.modules.datasets.repository import DatasetRepository
from app.modules.artifacts.registration import register_managed_artifact
from app.shared.schemas.pagination import PaginationParams
from app.shared.utils.file_utils import (
    validate_file_extension,
    validate_file_size,
)
from app.shared.utils.validation import (
    is_missing_value,
    validate_csv_content,
    validate_delimiter,
    validate_encoding,
)
from app.storage.local_storage import LocalStorage


class DatasetService:
    """Handle dataset business operations."""

    def __init__(
        self,
        session: Session,
        storage: LocalStorage | None = None,
    ) -> None:
        self.session = session
        self.repository = DatasetRepository(session)
        self.storage = storage or LocalStorage()

    @staticmethod
    def _parse_dataset_id(dataset_id: str | int) -> int:
        """Convert API dataset ID into its database integer ID."""
        if isinstance(dataset_id, int):
            if dataset_id <= 0:
                raise ResourceNotFoundError(
                    resource="Dataset",
                    resource_id=dataset_id,
                )
            return dataset_id

        value = str(dataset_id).strip()

        if value.startswith("ds_"):
            value = value[3:]

        if not value.isdigit() or int(value) <= 0:
            raise ResourceNotFoundError(
                resource="Dataset",
                resource_id=dataset_id,
            )

        return int(value)

    @staticmethod
    def _format_dataset_id(dataset_id: int) -> str:
        """Convert database ID into the public API ID format."""
        return f"ds_{dataset_id}"

    def upload_dataset(
        self,
        *,
        content: bytes,
        original_filename: str,
        has_header: bool = True,
        delimiter: str = ",",
        encoding: str = "utf-8",
        target_column: str | None = None,
        description: str | None = None,
    ) -> Dataset:
        """
        Store a CSV file and create its database metadata.

        The dataset remains UPLOADED until a validation operation is run.
        """
        if not content:
            raise BusinessRuleError(
                "Uploaded file is empty.",
                error_code="INVALID_FILE",
            )

        filename = Path(
            original_filename.replace("\\", "/")
        ).name.strip()

        try:
            validate_file_extension(filename)
            validate_file_size(len(content))
            validate_delimiter(delimiter)
            validate_encoding(encoding)
        except ValueError as exc:
            raise BusinessRuleError(
                str(exc),
                error_code="INVALID_UPLOAD",
            ) from exc

        if target_column is not None:
            target_column = target_column.strip()

            if not target_column:
                target_column = None

        if description is not None:
            description = description.strip() or None

        stored_path: Path | None = None

        try:
            stored_path = self.storage.save(
                content=content,
                original_filename=filename,
            )

            dataset = self.repository.create(
                name=Path(filename).stem,
                original_file_name=filename,
                file_path=str(stored_path),
                file_format="csv",
                file_size=len(content),
                description=description,
                delimiter=delimiter,
                encoding=encoding,
                row_count=None,
                column_count=None,
                has_header=has_header,
                has_target=target_column is not None,
                target_column=target_column,
                status=Dataset.STATUS_UPLOADED,
            )

            self.session.commit()
            self.session.refresh(dataset)
            register_managed_artifact(self.session, "dataset", dataset.id, stored_path, "DATASET")
            self.session.commit()
            self.session.refresh(dataset)

            return dataset

        except Exception:
            self.session.rollback()

            if stored_path is not None:
                try:
                    self.storage.delete(stored_path)
                except Exception:
                    # Preserve the original database/storage exception.
                    pass

            raise

    def delete_dataset(
        self,
        dataset_id: str | int,
    ) -> None:
        """
        Soft-delete a dataset and remove its physical file.

        Validation reports and column metadata are preserved.
        The database transaction is committed before file deletion.
        """
        dataset = self.get_dataset(dataset_id)

        if dataset.status == Dataset.STATUS_VALIDATING:
            raise ResourceConflictError(
                "Cannot delete a dataset while it is being validated.",
                error_code="DATASET_VALIDATION_IN_PROGRESS",
                details={
                    "dataset_id": self._format_dataset_id(dataset.id),
                    "status": dataset.status,
                },
            )

        stored_path = dataset.file_path

        try:
            self.repository.soft_delete(dataset)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

        # The dataset remains DELETED if physical file deletion fails.
        # A later cleanup process can remove the orphaned file.
        self.storage.delete(stored_path)
    def get_dataset(
        self,
        dataset_id: str | int,
    ) -> Dataset:
        """Retrieve a dataset that has not been deleted."""
        database_id = self._parse_dataset_id(dataset_id)

        dataset = self.repository.get_by_id(database_id)

        if dataset is None:
            raise ResourceNotFoundError(
                resource="Dataset",
                resource_id=self._format_dataset_id(database_id),
            )

        return dataset

    def update_dataset(
        self,
        dataset_id: str | int,
        **values: Any,
    ) -> Dataset:
        """Update permitted dataset metadata fields."""
        allowed_fields = {"description", "target_column"}
        unsupported = set(values) - allowed_fields

        if unsupported:
            raise BusinessRuleError(
                f"Unsupported metadata fields: {sorted(unsupported)}",
                error_code="INVALID_DATASET_METADATA",
            )

        if not values:
            raise BusinessRuleError(
                "At least one metadata field must be provided.",
                error_code="EMPTY_DATASET_UPDATE",
            )

        dataset = self.get_dataset(dataset_id)

        if "description" in values:
            description = values["description"]
            values["description"] = (
                description.strip() or None
                if description is not None
                else None
            )

        if "target_column" in values:
            target_column = values["target_column"]
            values["target_column"] = (
                target_column.strip() or None
                if target_column is not None
                else None
            )
            dataset.has_target = values["target_column"] is not None

        try:
            self.repository.update_metadata(dataset, **values)
            self.session.commit()
            self.session.refresh(dataset)
        except Exception:
            self.session.rollback()
            raise

        return dataset
    def list_datasets(
        self,
        pagination: PaginationParams,
        *,
        status: str | None = None,
    ) -> tuple[list[Dataset], int]:
        """Return a paginated dataset list."""
        if status is not None:
            allowed_statuses = {
                Dataset.STATUS_UPLOADED,
                Dataset.STATUS_VALIDATING,
                Dataset.STATUS_READY,
                Dataset.STATUS_INVALID,
            }

            if status not in allowed_statuses:
                raise BusinessRuleError(
                    f"Unsupported dataset status: {status}.",
                    error_code="INVALID_DATASET_STATUS",
                )

        return self.repository.list_datasets(
            pagination,
            status=status,
        )

    def validate_dataset(
        self,
        dataset_id: str | int,
        *,
        target_column: str | None = None,
        check_duplicates: bool = True,
        check_missing_values: bool = True,
        check_invalid_values: bool = True,
    ) -> dict[str, Any]:
        """
        Validate the original CSV and persist a new validation report.

        Every validation run creates a new report. Existing reports are kept.
        Column metadata is rebuilt from the current CSV content.
        """
        dataset = self.get_dataset(dataset_id)

        if dataset.status == Dataset.STATUS_VALIDATING:
            raise BusinessRuleError(
                "Dataset is currently being validated.",
                error_code="DATASET_VALIDATION_IN_PROGRESS",
            )

        file_path = Path(dataset.file_path)

        if not self.storage.exists(file_path):
            raise ResourceNotFoundError(
                resource="Dataset file",
                resource_id=self._format_dataset_id(dataset.id),
                message="The original dataset file could not be found.",
            )

        effective_target = dataset.target_column

        if target_column is not None:
            effective_target = target_column.strip() or None

        try:
            content = file_path.read_bytes()

            result = validate_csv_content(
                content,
                encoding=dataset.encoding,
                delimiter=dataset.delimiter,
                has_header=dataset.has_header,
                target_column=effective_target,
                check_duplicates=check_duplicates,
                check_missing_values=check_missing_values,
                check_invalid_values=check_invalid_values,
            )

            column_metadata: list[dict[str, Any]] = []

            # Extract column metadata without modifying the source CSV.
            try:
                decoded_content = content.decode(dataset.encoding)

                reader = csv.reader(
                    io.StringIO(decoded_content, newline=""),
                    delimiter=dataset.delimiter,
                    strict=True,
                )

                rows = [
                    [value.strip() for value in row]
                    for row in reader
                    if any(value.strip() for value in row)
                ]

                if rows:
                    if dataset.has_header:
                        headers = rows[0]
                        data_rows = rows[1:]
                    else:
                        headers = [
                            f"column_{index}"
                            for index in range(len(rows[0]))
                        ]
                        data_rows = rows

                    # The database has a unique constraint on
                    # (dataset_id, column_name). Do not insert duplicate
                    # or empty column names from an invalid header.
                    valid_headers = (
                        bool(headers)
                        and all(bool(name) for name in headers)
                        and len(headers) == len(set(headers))
                    )

                    if valid_headers:
                        valid_rows = [
                            row
                            for row in data_rows
                            if len(row) == len(headers)
                        ]

                        for index, column_name in enumerate(headers):
                            values = [
                                row[index]
                                for row in valid_rows
                            ]

                            non_missing_values = [
                                value
                                for value in values
                                if not is_missing_value(value)
                            ]

                            missing_count = sum(
                                is_missing_value(value)
                                for value in values
                            )

                            is_target_col = column_name == effective_target
                            is_numeric_col = bool(non_missing_values) and all(
                                _as_float(val) is not None
                                for val in non_missing_values
                            )
                            detected_type = (
                                "numeric"
                                if is_numeric_col
                                else "categorical"
                            )
                            is_id_col = (
                                not is_target_col
                                and _is_identifier_column(column_name)
                            )

                            column_metadata.append(
                                {
                                    "column_name": column_name,
                                    "original_data_type": detected_type,
                                    "detected_data_type": detected_type,
                                    "is_identifier": is_id_col,
                                    "is_target": is_target_col,
                                    "is_selected": not (is_id_col or is_target_col),
                                    "missing_count": missing_count,
                                    "unique_count": len(
                                        set(non_missing_values)
                                    ),
                                }
                            )

            except (UnicodeDecodeError, csv.Error):
                # The validation result already contains the relevant
                # parsing/encoding errors. No column metadata is created.
                column_metadata = []

            errors = result["errors"]
            warnings = result["warnings"]
            is_valid = result["is_valid"]

            # Rebuild column metadata in the same transaction.
            self.repository.delete_columns(dataset.id)

            self.repository.create_columns(
                dataset_id=dataset.id,
                columns=column_metadata,
            )

            report = self.repository.create_validation_report(
                dataset_id=dataset.id,
                is_valid=is_valid,
                error_count=len(errors),
                warning_count=len(warnings),
                validation_details={
                    "errors": errors,
                    "warnings": warnings,
                    "missing_values": result["missing_values"],
                    "duplicate_rows": result["duplicate_rows"],
                    "check_duplicates": check_duplicates,
                    "check_missing_values": check_missing_values,
                    "check_invalid_values": check_invalid_values,
                },
            )

            dataset.row_count = result["row_count"]
            dataset.column_count = result["column_count"]
            dataset.target_column = effective_target
            dataset.has_target = effective_target is not None
            dataset.status = (
                Dataset.STATUS_READY
                if is_valid
                else Dataset.STATUS_INVALID
            )

            self.session.commit()
            self.session.refresh(dataset)

            return {
                "dataset_id": self._format_dataset_id(dataset.id),
                "status": dataset.status,
                "is_valid": is_valid,
                "row_count": dataset.row_count,
                "column_count": dataset.column_count,
                "validation_report": {
                    "id": report.id,
                    "error_count": report.error_count,
                    "warning_count": report.warning_count,
                    "errors": errors,
                    "warnings": warnings,
                    "missing_values": result["missing_values"],
                    "duplicate_rows": result["duplicate_rows"],
                },
                "columns": [
                    {
                        "column_name": column["column_name"],
                        "is_target": column["is_target"],
                        "missing_count": column["missing_count"],
                        "unique_count": column["unique_count"],
                    }
                    for column in column_metadata
                ],
            }

        except Exception:
            self.session.rollback()
            raise
    def get_dataset_preview(
        self,
        dataset_id: str | int,
        *,
        limit: int = 10,
        offset: int = 0,
        columns: str = "All",
    ) -> dict[str, Any]:
        """
        Read a preview from the original CSV without preprocessing it.

        Rows are returned as lists, preserving the CSV column order.
        """
        if limit < 1:
            raise BusinessRuleError(
                "Preview limit must be greater than zero.",
                error_code="INVALID_PREVIEW_LIMIT",
            )

        if offset < 0:
            raise BusinessRuleError(
                "Preview offset cannot be negative.",
                error_code="INVALID_PREVIEW_OFFSET",
            )

        dataset = self.get_dataset(dataset_id)
        file_path = Path(dataset.file_path)

        if not self.storage.exists(file_path):
            raise ResourceNotFoundError(
                resource="Dataset file",
                resource_id=self._format_dataset_id(dataset.id),
                message="The original dataset file could not be found.",
            )

        try:
            with file_path.open(
                "r",
                encoding=dataset.encoding,
                newline="",
            ) as file:
                reader = csv.reader(
                    file,
                    delimiter=dataset.delimiter,
                    strict=True,
                )

                first_row = next(reader, None)

                if first_row is None:
                    raise BusinessRuleError(
                        "CSV file is empty.",
                        error_code="INVALID_CSV",
                    )

                if dataset.has_header:
                    headers = [value.strip() for value in first_row]
                    first_data_row = None
                else:
                    headers = [
                        f"column_{index}"
                        for index in range(len(first_row))
                    ]
                    first_data_row = first_row

                if not headers:
                    raise BusinessRuleError(
                        "CSV must contain at least one column.",
                        error_code="INVALID_CSV",
                    )

                if columns.strip().casefold() == "all":
                    selected_indexes = list(range(len(headers)))
                    selected_columns = headers
                else:
                    requested_columns = [
                        name.strip()
                        for name in columns.split(",")
                        if name.strip()
                    ]

                    if not requested_columns:
                        raise BusinessRuleError(
                            "At least one preview column is required.",
                            error_code="INVALID_PREVIEW_COLUMNS",
                        )

                    missing_columns = [
                        name
                        for name in requested_columns
                        if name not in headers
                    ]

                    if missing_columns:
                        raise BusinessRuleError(
                            "Requested preview columns do not exist.",
                            error_code="INVALID_PREVIEW_COLUMNS",
                            details=[
                                {
                                    "field": "columns",
                                    "message": (
                                        f"Unknown columns: {missing_columns}"
                                    ),
                                }
                            ],
                        )

                    selected_indexes = [
                        headers.index(name)
                        for name in requested_columns
                    ]
                    selected_columns = requested_columns

                preview_rows: list[list[str]] = []
                total_rows = 0

                def process_row(row: list[str]) -> None:
                    nonlocal total_rows

                    if not any(value.strip() for value in row):
                        return

                    if len(row) != len(headers):
                        raise BusinessRuleError(
                            "CSV contains rows with inconsistent column counts.",
                            error_code="INVALID_CSV_STRUCTURE",
                        )

                    current_index = total_rows
                    total_rows += 1

                    if offset <= current_index < offset + limit:
                        preview_rows.append(
                            [row[index] for index in selected_indexes]
                        )

                if first_data_row is not None:
                    process_row(first_data_row)

                for row in reader:
                    process_row(row)

        except UnicodeDecodeError as exc:
            raise BusinessRuleError(
                "CSV cannot be decoded using the configured encoding.",
                error_code="INVALID_CSV_ENCODING",
            ) from exc
        except csv.Error as exc:
            raise BusinessRuleError(
                f"Invalid CSV structure: {exc}",
                error_code="INVALID_CSV_STRUCTURE",
            ) from exc

        return {
            "dataset_id": self._format_dataset_id(dataset.id),
            "columns": selected_columns,
            "rows": preview_rows,
            "total_rows": total_rows,
            "limit": limit,
            "offset": offset,
        }

    @staticmethod
    def list_benchmarks() -> list[dict[str, Any]]:
        catalog = {
            "iris": {"name": "iris", "display_name": "Iris", "source": "scikit-learn", "has_target": True},
            "wine": {"name": "wine", "display_name": "Wine", "source": "scikit-learn", "has_target": True},
            "cancer": {"name": "cancer", "display_name": "Breast Cancer Wisconsin", "source": "scikit-learn", "has_target": True},
            "yeast": {"name": "yeast", "display_name": "Yeast (OpenML 181)", "source": "OpenML", "has_target": True},
        }
        return [catalog[name] for name in DATASET_NAMES if name in catalog]

    def import_benchmark(self, benchmark_name: str) -> Dataset:
        key = benchmark_name.strip().casefold()
        if key not in DATASET_NAMES:
            raise BusinessRuleError(
                f"Unknown benchmark dataset '{benchmark_name}'. Choose from {list(DATASET_NAMES)}.",
                error_code="INVALID_BENCHMARK",
            )
        features, labels = load_benchmark_data(key)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        feature_headers = [f"feature_{i}" for i in range(features.shape[1])]
        headers = [*feature_headers, "target"] if labels is not None else feature_headers
        writer.writerow(headers)
        for row_idx in range(features.shape[0]):
            values = [f"{float(v):.10g}" for v in features[row_idx]]
            if labels is not None:
                values.append(str(labels[row_idx]))
            writer.writerow(values)
        content = buffer.getvalue().encode("utf-8")
        dataset = self.upload_dataset(
            content=content,
            original_filename=f"{key}.csv",
            has_header=True,
            delimiter=",",
            encoding="utf-8",
            target_column="target" if labels is not None else None,
            description=f"Built-in benchmark dataset: {key} (Min-Max normalized).",
        )
        self.validate_dataset(dataset.id)
        self.session.refresh(dataset)
        return dataset

    def import_from_url(
        self,
        *,
        url: str,
        name: str | None = None,
        has_header: bool | None = True,
        delimiter: str = ",",
        encoding: str = "utf-8",
        target_column: str | None = None,
        description: str | None = None,
    ) -> Dataset:
        normalized = _normalize_github_url(url.strip())
        parsed = urlparse(normalized)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise BusinessRuleError(
                "Dataset URL must be an absolute HTTP or HTTPS URL.",
                error_code="INVALID_DATASET_URL",
            )
        try:
            with urlopen(normalized, timeout=30) as response:
                content = response.read()
        except Exception as exc:
            raise BusinessRuleError(
                f"Failed to download dataset from URL: {exc}",
                error_code="DATASET_DOWNLOAD_FAILED",
            ) from exc
        raw_name = (name or Path(parsed.path).name or "remote_dataset.csv").strip()
        if not raw_name.lower().endswith(".csv"):
            raw_name = f"{raw_name}.csv"
        dataset = self.upload_dataset(
            content=content,
            original_filename=raw_name,
            has_header=bool(True if has_header is None else has_header),
            delimiter=delimiter,
            encoding=encoding,
            target_column=target_column,
            description=description or f"Imported from URL: {normalized}",
        )
        return dataset


