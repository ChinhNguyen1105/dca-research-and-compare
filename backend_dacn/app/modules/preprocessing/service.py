from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.algorithms.benchmark_data import _is_identifier_column
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import (
    BusinessRuleError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.modules.datasets.models import Dataset
from app.modules.datasets.repository import DatasetRepository
from app.modules.preprocessing.models import (
    PreprocessingConfig,
    PreprocessingRun,
)
from app.modules.preprocessing.processor import DatasetProcessor
from app.modules.preprocessing.repository import PreprocessingRepository
from app.modules.preprocessing.schemas import PreprocessingConfigCreate
from app.modules.artifacts.registration import register_managed_artifact


class PreprocessingService:
    """Business logic for dataset preprocessing."""

    def __init__(self, session: Session):
        self.session = session
        self.datasets = DatasetRepository(session)
        self.repository = PreprocessingRepository(session)
        self.processor = DatasetProcessor()

    # --------------------------------------------------------
    # Public ID helpers
    # --------------------------------------------------------
    @staticmethod
    def parse_id(value: str | int, prefix: str) -> int:
        raw = str(value).strip()

        if raw.startswith(prefix):
            raw = raw[len(prefix):]

        if not raw.isdigit() or int(raw) <= 0:
            raise ResourceNotFoundError(
                resource=prefix.rstrip("_"),
                resource_id=value,
            )

        return int(raw)

    @staticmethod
    def dataset_public_id(value: int) -> str:
        return f"ds_{value}"

    @staticmethod
    def config_public_id(value: int) -> str:
        return f"pc_{value}"

    @staticmethod
    def run_public_id(value: int) -> str:
        return f"pr_{value}"

    # --------------------------------------------------------
    # Dataset
    # --------------------------------------------------------
    def _dataset(self, dataset_id: str | int) -> Dataset:
        parsed_id = self.parse_id(dataset_id, "ds_")
        dataset = self.datasets.get_by_id(parsed_id)

        if dataset is None:
            raise ResourceNotFoundError("Dataset", dataset_id)

        if dataset.status != Dataset.STATUS_READY:
            raise BusinessRuleError(
                "Dataset must be READY before preprocessing.",
                error_code="DATASET_INVALID",
            )

        if not Path(dataset.file_path).is_file():
            raise ResourceNotFoundError(
                "Dataset file",
                dataset_id,
                message="Original dataset file is missing.",
            )

        return dataset

    def get_features(self, dataset_id: str | int) -> list[dict]:
        dataset = self._dataset(dataset_id)

        frame = self.processor.load_frame(
            dataset.file_path,
            encoding=dataset.encoding,
            delimiter=dataset.delimiter,
            has_header=dataset.has_header,
        )

        metadata = self.processor.feature_metadata(frame)

        dataset_columns = {
            column.column_name: column
            for column in self.datasets.get_columns(dataset.id)
        }

        for item in metadata:
            column = dataset_columns.get(item["name"])

            item["is_target"] = (
                bool(column.is_target)
                if column
                else item["name"] == dataset.target_column
            )

            item["is_identifier"] = (
                bool(column.is_identifier)
                if column and column.is_identifier is not None
                else (not item["is_target"] and _is_identifier_column(item["name"]))
            )
            if not item["is_target"] and _is_identifier_column(item["name"]):
                item["is_identifier"] = True

        return metadata

    # --------------------------------------------------------
    # Configuration validation
    # --------------------------------------------------------
    def _validate_config(
        self,
        dataset: Dataset,
        payload: PreprocessingConfigCreate,
    ) -> dict:
        frame = self.processor.load_frame(
            dataset.file_path,
            encoding=dataset.encoding,
            delimiter=dataset.delimiter,
            has_header=dataset.has_header,
        )

        available = set(frame.columns)
        selected = list(payload.selected_features)
        excluded = list(payload.excluded_features)

        unknown = sorted(
            (set(selected) | set(excluded)) - available
        )

        if unknown:
            raise BusinessRuleError(
                f"Unknown feature(s): {unknown}",
                error_code="INVALID_PREPROCESSING_CONFIG",
            )

        overlap = set(selected) & set(excluded)

        if overlap:
            raise BusinessRuleError(
                f"Selected and excluded features overlap: {sorted(overlap)}",
                error_code="INVALID_PREPROCESSING_CONFIG",
            )

        target = payload.target_column or dataset.target_column

        if target and target not in available:
            raise BusinessRuleError(
                "Target column does not exist in the dataset.",
                error_code="INVALID_PREPROCESSING_CONFIG",
            )

        if target and target in selected and not payload.include_target:
            raise BusinessRuleError(
                "Target column cannot be selected as a clustering feature "
                "when include_target is false.",
                error_code="INVALID_PREPROCESSING_CONFIG",
            )

        if payload.include_target:
            if not target:
                raise BusinessRuleError(
                    "target_column is required when include_target is true.",
                    error_code="INVALID_PREPROCESSING_CONFIG",
                )

            if target not in selected:
                raise BusinessRuleError(
                    "The target column must be included in selected_features "
                    "when include_target is true.",
                    error_code="INVALID_PREPROCESSING_CONFIG",
                )

        return {
            "selected_features": selected,
            "excluded_features": excluded,
            "missing_value_strategy": (
                payload.missing_value_strategy.model_dump()
            ),
            "outlier_strategy": payload.outlier_strategy.model_dump(),
            "categorical_encoding": (
                payload.categorical_encoding.method
            ),
            "normalization_method": payload.scaling.method,
            "normalization_parameters": {
                "feature_range": list(payload.scaling.feature_range)
            },
            "include_target": payload.include_target,
            "target_column": target,
        }

    # --------------------------------------------------------
    # Configuration CRUD
    # --------------------------------------------------------
    def create_config(
        self,
        dataset_id: str | int,
        payload: PreprocessingConfigCreate,
    ) -> PreprocessingConfig:
        dataset = self._dataset(dataset_id)
        values = self._validate_config(dataset, payload)

        try:
            item = self.repository.create_config(
                dataset_id=dataset.id,
                name=payload.name,
                **values,
            )

            self.session.commit()
            self.session.refresh(item)

            return item

        except Exception:
            self.session.rollback()
            raise

    def list_configs(
        self,
        dataset_id: str | int,
    ) -> list[PreprocessingConfig]:
        dataset = self._dataset(dataset_id)

        return self.repository.list_configs(dataset.id)

    def get_config(
        self,
        config_id: str | int,
    ) -> PreprocessingConfig:
        parsed_id = self.parse_id(config_id, "pc_")
        item = self.repository.get_config(parsed_id)

        if item is None:
            raise ResourceNotFoundError(
                "Preprocessing configuration",
                config_id,
            )

        return item

    def update_config(
        self,
        config_id: str | int,
        payload: PreprocessingConfigCreate,
    ) -> PreprocessingConfig:
        item = self.get_config(config_id)

        if self.repository.has_runs(item.id):
            raise ResourceConflictError(
                "A configuration used by a preprocessing run is immutable. "
                "Create a new configuration instead.",
                error_code="PREPROCESSING_CONFIG_IMMUTABLE",
            )

        dataset = self._dataset(item.dataset_id)
        values = self._validate_config(dataset, payload)

        try:
            for key, value in {
                "name": payload.name,
                **values,
            }.items():
                setattr(item, key, value)

            self.session.commit()
            self.session.refresh(item)

            return item

        except Exception:
            self.session.rollback()
            raise

    def delete_config(self, config_id: str | int) -> None:
        item = self.get_config(config_id)

        if self.repository.has_active_runs(item.id):
            raise ResourceConflictError(
                "Configuration is referenced by an active preprocessing run.",
                error_code="PREPROCESSING_CONFIG_IN_USE",
            )

        if self.repository.has_runs(item.id):
            raise ResourceConflictError(
                "Configuration has run history and cannot be deleted.",
                error_code="PREPROCESSING_CONFIG_HAS_HISTORY",
            )

        try:
            self.session.delete(item)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    # --------------------------------------------------------
    # Run creation and monitoring
    # --------------------------------------------------------
    def create_run(
        self,
        dataset_id: str | int,
        config_id: str | int,
    ) -> PreprocessingRun:
        dataset = self._dataset(dataset_id)
        config = self.get_config(config_id)

        if config.dataset_id != dataset.id:
            raise BusinessRuleError(
                "Preprocessing configuration belongs to another dataset.",
                error_code="INVALID_PREPROCESSING_CONFIG",
            )

        try:
            run = self.repository.create_run(
                config_id=config.id,
                dataset_id=dataset.id,
                status=PreprocessingRun.STATUS_PENDING,
                input_file_path=dataset.file_path,
            )

            self.session.commit()
            self.session.refresh(run)

            return run

        except Exception:
            self.session.rollback()
            raise

    def get_run(
        self,
        run_id: str | int,
    ) -> PreprocessingRun:
        parsed_id = self.parse_id(run_id, "pr_")
        run = self.repository.get_run(parsed_id)

        if run is None:
            raise ResourceNotFoundError(
                "Preprocessing run",
                run_id,
            )

        return run

    def list_runs(
        self,
        dataset_id: str | int,
    ) -> list[PreprocessingRun]:
        dataset = self._dataset(dataset_id)
        return self.repository.list_runs(dataset.id)

    # --------------------------------------------------------
    # Background execution
    # --------------------------------------------------------
    @staticmethod
    def run_background(run_id: int) -> None:
        """
        BackgroundTasks entrypoint.

        This method owns a separate database session because the
        request-scoped session is closed after the HTTP request.
        """
        db = SessionLocal()
        run_directory: Path | None = None

        try:
            repository = PreprocessingRepository(db)
            run = repository.get_run(run_id)

            if (
                run is None
                or run.status != PreprocessingRun.STATUS_PENDING
            ):
                return

            config = repository.get_config(run.config_id)
            dataset = DatasetRepository(db).get_by_id(run.dataset_id)

            if config is None or dataset is None:
                raise RuntimeError(
                    "Dataset or preprocessing configuration no longer exists."
                )

            if dataset.status != Dataset.STATUS_READY:
                raise RuntimeError(
                    "Dataset is no longer in READY status."
                )

            if not Path(dataset.file_path).is_file():
                raise FileNotFoundError(
                    "Original dataset file is missing."
                )

            run.status = PreprocessingRun.STATUS_RUNNING
            run.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()

            run_directory = (
                settings.storage_path
                / "preprocessing"
                / f"run_{run.id}"
            ).resolve()

            run_directory.mkdir(
                parents=True,
                exist_ok=True,
            )

            output_path = run_directory / "processed.csv"
            pipeline_path = run_directory / "pipeline.joblib"
            mapping_path = run_directory / "row_mapping.json"

            frame = DatasetProcessor.load_frame(
                dataset.file_path,
                encoding=dataset.encoding,
                delimiter=dataset.delimiter,
                has_header=dataset.has_header,
            )

            config_data = {
                "selected_features": config.selected_features,
                "excluded_features": config.excluded_features or [],
                "missing_value_strategy": (
                    config.missing_value_strategy or {}
                ),
                "outlier_strategy": config.outlier_strategy or {
                    "method": "NONE"
                },
                "categorical_encoding": config.categorical_encoding,
                "normalization_method": config.normalization_method,
                "scaling": {
                    "method": config.normalization_method,
                    **(
                        config.normalization_parameters
                        or {"feature_range": [0, 1]}
                    ),
                },
            }

            processed, summary = DatasetProcessor().fit_transform(
                frame,
                config_data,
                output_path,
                pipeline_path,
            )

            row_indices = summary.pop("row_indices", [])

            mapping_path.write_text(
                json.dumps(row_indices, ensure_ascii=False),
                encoding="utf-8",
            )

            run.output_file_path = str(output_path)
            run.pipeline_file_path = str(pipeline_path)
            run.rows_processed = int(len(processed))
            run.features_processed = int(processed.shape[1])
            run.processing_summary = summary
            run.status = PreprocessingRun.STATUS_COMPLETED
            run.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
            register_managed_artifact(db, "preprocessing_run", run.id, output_path, "PROCESSED_DATASET")
            register_managed_artifact(db, "preprocessing_run", run.id, pipeline_path, "PREPROCESSING_PIPELINE")

            db.commit()

        except Exception as exc:
            db.rollback()

            failed_run = PreprocessingRepository(db).get_run(run_id)

            if failed_run is not None:
                failed_run.status = PreprocessingRun.STATUS_FAILED
                failed_run.error_message = str(exc)[:4000]
                failed_run.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

                db.commit()

            if run_directory and run_directory.exists():
                shutil.rmtree(
                    run_directory,
                    ignore_errors=True,
                )

        finally:
            db.close()

    # --------------------------------------------------------
    # Preview
    # --------------------------------------------------------
    def preview_run(
        self,
        run_id: str | int,
        *,
        limit: int = 10,
        offset: int = 0,
    ) -> dict:
        if limit < 1 or limit > 500:
            raise BusinessRuleError(
                "Preview limit must be between 1 and 500.",
                error_code="INVALID_PREVIEW_LIMIT",
            )

        if offset < 0:
            raise BusinessRuleError(
                "Preview offset cannot be negative.",
                error_code="INVALID_PREVIEW_OFFSET",
            )

        run = self.get_run(run_id)

        if (
            run.status != PreprocessingRun.STATUS_COMPLETED
            or not run.output_file_path
        ):
            raise ResourceConflictError(
                "Preprocessed data is available only after a successful run.",
                error_code="PREPROCESSING_RUN_NOT_COMPLETED",
            )

        path = Path(run.output_file_path)

        if not path.is_file():
            raise ResourceNotFoundError(
                "Processed dataset file",
                run_id,
            )

        frame = pd.read_csv(path)
        preview = frame.iloc[offset:offset + limit].astype(object)
        preview = preview.where(pd.notna(preview), None)

        return {
            "columns": frame.columns.tolist(),
            "rows": preview.values.tolist(),
            "total_rows": int(len(frame)),
            "limit": limit,
            "offset": offset,
        }
