from __future__ import annotations

from datetime import datetime, timezone
from itertools import product
from pathlib import Path
import time

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session, selectinload

from app.core.database import SessionLocal
from app.core.exceptions import BusinessRuleError, ResourceConflictError, ResourceNotFoundError
from app.modules.datasets.models import Dataset
from app.modules.evaluation.data import resolve_ground_truth_labels
from app.modules.preprocessing.models import PreprocessingConfig, PreprocessingRun
from app.modules.sensitivity.models import SensitivityAnalysis, SensitivityRun
from app.modules.sensitivity.schemas import SensitivityAnalysisCreate
from app.shared.utils.clustering import (
    DEFAULT_ALGORITHM_PARAMETERS,
    SUPPORTED_SENSITIVITY_PARAMETERS,
    compute_metrics,
    normalize_algorithm_code,
    run_algorithm,
    validate_algorithm_parameters,
)


class SensitivityAnalysisService:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def public_id(value: int) -> str:
        return f"sa_{value}"

    @staticmethod
    def parse_id(value: str) -> int:
        raw = str(value).removeprefix("sa_")
        if not raw.isdigit() or int(raw) < 1:
            raise ResourceNotFoundError("Sensitivity analysis", value)
        return int(raw)

    @staticmethod
    def _parse_prefixed(value: str, prefix: str) -> int:
        raw = str(value).removeprefix(prefix)
        if not raw.isdigit() or int(raw) < 1:
            raise ResourceNotFoundError(prefix.rstrip("_"), value)
        return int(raw)

    @staticmethod
    def _validate_configuration(algorithm_code: str, base: dict, n_samples: int) -> dict:
        code = normalize_algorithm_code(algorithm_code)
        defaults = {
            "n_clusters": min(3, n_samples) if n_samples >= 2 else 2,
            "random_state": 42,
            **DEFAULT_ALGORITHM_PARAMETERS[code],
        }
        merged = {**defaults, **base}
        k = merged.pop("n_clusters")
        seed = merged.pop("random_state", 42)
        if isinstance(k, bool) or not isinstance(k, int) or not 2 <= k <= n_samples:
            raise BusinessRuleError("n_clusters must be an integer in [2, n_samples].", error_code="INVALID_CLUSTER_COUNT")
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise BusinessRuleError("random_state must be an integer.", error_code="INVALID_PARAMETER_VALUE")
        try:
            validated = validate_algorithm_parameters(code, merged)
        except ValueError as exc:
            raise BusinessRuleError(str(exc), error_code="INVALID_ALGORITHM_PARAMETERS") from exc
        return {"n_clusters": k, "random_state": seed, **validated}

    def _load_dataset(self, dataset_id: int, preprocessing_run_id: int | None):
        dataset = self.session.get(Dataset, dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset", dataset_id)
        if dataset.status != Dataset.STATUS_READY:
            raise BusinessRuleError("Dataset must be READY before sensitivity analysis.", error_code="DATASET_NOT_READY")
        prep = None
        if preprocessing_run_id is not None:
            prep = self.session.get(PreprocessingRun, preprocessing_run_id)
            if prep is None or prep.dataset_id != dataset_id:
                raise ResourceNotFoundError("Preprocessing run", preprocessing_run_id)
            if prep.status != PreprocessingRun.STATUS_COMPLETED or not prep.output_file_path or not Path(prep.output_file_path).is_file():
                raise BusinessRuleError("Preprocessing run must be COMPLETED and its output file must exist.", error_code="INVALID_PREPROCESSING_RUN")
            frame = pd.read_csv(prep.output_file_path)
            prep_config = self.session.get(PreprocessingConfig, prep.config_id)
            target = (prep_config.target_column if prep_config and prep_config.target_column else None) or dataset.target_column
            drop_target = prep_config.target_column if prep_config else None
            features = [c for c in frame.columns if c != drop_target]
        else:
            if not dataset.file_path or not Path(dataset.file_path).is_file():
                raise ResourceNotFoundError("Dataset file", dataset_id)
            frame = pd.read_csv(
                dataset.file_path,
                encoding=dataset.encoding,
                sep=dataset.delimiter,
                header=0 if dataset.has_header else None,
            )
            if not dataset.has_header:
                frame.columns = [f"feature_{i}" for i in range(frame.shape[1])]
            target = dataset.target_column
            features = [c for c in frame.columns if c != target]
        if not features:
            raise BusinessRuleError("No clustering features are available.", error_code="NO_FEATURES")
        try:
            X = frame[features].to_numpy(dtype=float)
        except (TypeError, ValueError) as exc:
            raise BusinessRuleError("Input features must be numeric. Run preprocessing with categorical encoding.", error_code="NON_NUMERIC_FEATURES") from exc
        if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] == 0 or not np.isfinite(X).all():
            raise BusinessRuleError("Input data contains empty or non-finite values.", error_code="INVALID_DATASET_VALUES")
        y_true, _ = resolve_ground_truth_labels(frame, dataset, prep, target)
        return X, y_true

    def create(self, payload: SensitivityAnalysisCreate):
        dataset_id = self._parse_prefixed(payload.dataset_id, "ds_")
        preprocessing_id = self._parse_prefixed(payload.preprocessing_run_id, "pr_") if payload.preprocessing_run_id else None
        X, _ = self._load_dataset(dataset_id, preprocessing_id)
        code = normalize_algorithm_code(payload.algorithm)
        base = self._validate_configuration(code, payload.base_configuration, len(X))
        supported_params = SUPPORTED_SENSITIVITY_PARAMETERS[code]

        if payload.analysis_type == "PARAMETER":
            variations = [item.model_dump() for item in payload.parameters]
            for variation in variations:
                name = variation["parameter_name"]
                if name not in supported_params:
                    raise BusinessRuleError(
                        f"Parameter '{name}' is not supported for {code}. Supported: {sorted(supported_params)}",
                        error_code="UNSUPPORTED_SENSITIVITY_PARAMETER",
                    )
                for value in variation["values"]:
                    trial = dict(base)
                    trial[name] = value
                    self._validate_configuration(code, trial, len(X))
            combinations = 1
            for item in variations:
                combinations *= len(item["values"])
            if combinations * payload.n_runs > 500:
                raise BusinessRuleError("The sensitivity design exceeds 500 runs.", error_code="TOO_MANY_SENSITIVITY_RUNS")
            parameter_config = {"base_configuration": base, "parameters": variations}
        else:
            if payload.n_runs > 500:
                raise BusinessRuleError("The stability design exceeds 500 runs.", error_code="TOO_MANY_SENSITIVITY_RUNS")
            parameter_config = {"base_configuration": base}

        analysis = SensitivityAnalysis(
            dataset_id=dataset_id,
            preprocessing_run_id=preprocessing_id,
            name=payload.name,
            analysis_type=payload.analysis_type,
            algorithm=code,
            n_clusters=base["n_clusters"],
            parameter_config=parameter_config,
            initialization_methods=["MULTI_SEED"] if payload.analysis_type == "STABILITY" else None,
            n_runs=payload.n_runs,
            metrics=list(payload.evaluation_metrics),
            random_state=int(base.get("random_state", 42)),
            status=SensitivityAnalysis.STATUS_PENDING,
            progress_percentage=0,
        )
        run_number = 0
        if payload.analysis_type == "PARAMETER":
            names = [item["parameter_name"] for item in variations]
            value_sets = [item["values"] for item in variations]
            for values in product(*value_sets):
                parameter_values = dict(zip(names, values))
                for repetition in range(payload.n_runs):
                    run_number += 1
                    analysis.runs.append(
                        SensitivityRun(
                            run_number=run_number,
                            parameter_values=parameter_values,
                            random_seed=analysis.random_state + repetition,
                            status=SensitivityRun.STATUS_PENDING,
                        )
                    )
        else:
            for repetition in range(payload.n_runs):
                run_number += 1
                analysis.runs.append(
                    SensitivityRun(
                        run_number=run_number,
                        parameter_values={},
                        initialization_method="MULTI_SEED",
                        random_seed=analysis.random_state + repetition,
                        status=SensitivityRun.STATUS_PENDING,
                    )
                )
        self.session.add(analysis)
        self.session.commit()
        self.session.refresh(analysis)
        return analysis

    def get(self, analysis_id: str):
        item = (
            self.session.query(SensitivityAnalysis)
            .options(selectinload(SensitivityAnalysis.runs))
            .filter(SensitivityAnalysis.id == self.parse_id(analysis_id))
            .one_or_none()
        )
        if item is None:
            raise ResourceNotFoundError("Sensitivity analysis", analysis_id)
        return item

    def list(self, page=1, page_size=10, status_filter=None, dataset_id=None):
        query = self.session.query(SensitivityAnalysis)
        if dataset_id:
            did = self._parse_prefixed(dataset_id, "ds_")
            query = query.filter(SensitivityAnalysis.dataset_id == did)
        if status_filter:
            query = query.filter(SensitivityAnalysis.status == status_filter.upper())
        total = query.count()
        rows = query.order_by(SensitivityAnalysis.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def cancel(self, analysis_id: str):
        item = self.get(analysis_id)
        if item.status not in (SensitivityAnalysis.STATUS_PENDING, SensitivityAnalysis.STATUS_RUNNING):
            raise ResourceConflictError("Sensitivity analysis cannot be cancelled in its current state.", error_code="TASK_CANNOT_BE_CANCELLED")
        item.status = SensitivityAnalysis.STATUS_CANCELLED
        for run in item.runs:
            if run.status == SensitivityRun.STATUS_PENDING:
                run.status = SensitivityRun.STATUS_CANCELLED
        self.session.commit()
        self.session.refresh(item)
        return item

    def serialize(self, item, include_runs=False):
        data = {
            "analysis_id": self.public_id(item.id),
            "name": item.name,
            "dataset_id": f"ds_{item.dataset_id}",
            "preprocessing_run_id": f"pr_{item.preprocessing_run_id}" if item.preprocessing_run_id else None,
            "analysis_type": item.analysis_type,
            "algorithm": item.algorithm,
            "base_configuration": item.parameter_config.get("base_configuration", {}),
            "parameter_variations": item.parameter_config.get("parameters", []),
            "n_runs": item.n_runs,
            "evaluation_metrics": item.metrics,
            "status": item.status,
            "progress": item.progress_percentage,
            "error_message": item.error_message,
            "created_at": item.created_at.isoformat() if item.created_at else None,
        }
        if include_runs:
            data["runs"] = [
                {
                    "run_number": run.run_number,
                    "parameter_values": run.parameter_values,
                    "random_seed": run.random_seed,
                    "metric_results": run.metric_results,
                    "runtime_seconds": run.runtime_seconds,
                    "status": run.status,
                    "error_message": run.error_message,
                }
                for run in item.runs
            ]
        return data

    @staticmethod
    def _load_input(db: Session, item: SensitivityAnalysis):
        dataset = db.get(Dataset, item.dataset_id)
        if dataset is None:
            raise RuntimeError("Dataset no longer exists")
        prep = None
        if item.preprocessing_run_id:
            prep = db.get(PreprocessingRun, item.preprocessing_run_id)
            if prep is None or not prep.output_file_path or not Path(prep.output_file_path).is_file():
                raise RuntimeError("Preprocessed data file is unavailable")
            frame = pd.read_csv(prep.output_file_path)
            config = db.get(PreprocessingConfig, prep.config_id)
            target = (config.target_column if config and config.target_column else None) or dataset.target_column
            drop_target = config.target_column if config else None
            features = [c for c in frame.columns if c != drop_target]
        else:
            if not dataset.file_path or not Path(dataset.file_path).is_file():
                raise RuntimeError("Dataset file is unavailable")
            frame = pd.read_csv(
                dataset.file_path,
                encoding=dataset.encoding,
                sep=dataset.delimiter,
                header=0 if dataset.has_header else None,
            )
            if not dataset.has_header:
                frame.columns = [f"feature_{i}" for i in range(frame.shape[1])]
            target = dataset.target_column
            features = [c for c in frame.columns if c != target]
        X = frame[features].to_numpy(dtype=float)
        if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] == 0 or not np.isfinite(X).all():
            raise RuntimeError("Sensitivity input contains empty or non-finite feature values")
        y_true, _ = resolve_ground_truth_labels(frame, dataset, prep, target)
        return X, y_true

    @staticmethod
    def run_background(analysis_id: int):
        with SessionLocal() as db:
            item = (
                db.query(SensitivityAnalysis)
                .options(selectinload(SensitivityAnalysis.runs))
                .filter_by(id=analysis_id)
                .one_or_none()
            )
            if item is None or item.status != SensitivityAnalysis.STATUS_PENDING:
                return
            item.status = SensitivityAnalysis.STATUS_RUNNING
            item.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.commit()
            started_all = time.perf_counter()
            try:
                X, y_true = SensitivityAnalysisService._load_input(db, item)
                base = dict(item.parameter_config["base_configuration"])
                total = len(item.runs)
                for index, run in enumerate(item.runs, start=1):
                    db.refresh(item)
                    if item.status == SensitivityAnalysis.STATUS_CANCELLED:
                        run.status = SensitivityRun.STATUS_CANCELLED
                        db.commit()
                        return
                    run.status = SensitivityRun.STATUS_RUNNING
                    db.commit()
                    started = time.perf_counter()
                    try:
                        config = dict(base)
                        config.update(run.parameter_values or {})
                        k = int(config.pop("n_clusters"))
                        config.pop("random_state", None)
                        seed = int(run.random_seed if run.random_seed is not None else item.random_state or 42)
                        result = run_algorithm(
                            item.algorithm,
                            X,
                            n_clusters=k,
                            parameters=config,
                            random_state=seed,
                        )
                        computed = compute_metrics(
                            X,
                            result["labels"],
                            y_true,
                            runtime_seconds=result["runtime_seconds"],
                            iterations=result["iterations"],
                            mssc=result["mssc"],
                            random_state=seed,
                        )
                        values = {m: computed.get(m) for m in item.metrics}
                        values["iterations"] = int(result["iterations"])
                        values["objective_value"] = result["objective_value"]
                        run.metric_results = values
                        run.runtime_seconds = float(result["runtime_seconds"])
                        run.status = SensitivityRun.STATUS_COMPLETED
                    except Exception as exc:
                        run.runtime_seconds = time.perf_counter() - started
                        run.status = SensitivityRun.STATUS_FAILED
                        run.error_message = str(exc)[:4000]
                    db.commit()
                    item.progress_percentage = round(index / total * 100, 2) if total else 100
                    db.commit()
                db.refresh(item)
                if item.status == SensitivityAnalysis.STATUS_CANCELLED:
                    return
                completed = sum(run.status == SensitivityRun.STATUS_COMPLETED for run in item.runs)
                failed = sum(run.status == SensitivityRun.STATUS_FAILED for run in item.runs)
                item.status = SensitivityAnalysis.STATUS_FAILED if not completed else SensitivityAnalysis.STATUS_COMPLETED
                item.progress_percentage = 100
                item.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                if failed:
                    item.error_message = f"{failed} of {total} runs failed. See individual run error messages."
                item.parameter_config = {**item.parameter_config, "total_runtime_seconds": time.perf_counter() - started_all}
                db.commit()
            except Exception as exc:
                db.rollback()
                item = db.get(SensitivityAnalysis, analysis_id)
                if item is not None and item.status != SensitivityAnalysis.STATUS_CANCELLED:
                    item.status = SensitivityAnalysis.STATUS_FAILED
                    item.error_message = str(exc)[:4000]
                    item.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    db.commit()

    def results(self, analysis_id: str):
        item = self.get(analysis_id)
        runs = [run for run in item.runs if run.status == SensitivityRun.STATUS_COMPLETED]
        if item.analysis_type == SensitivityAnalysis.TYPE_PARAMETER:
            groups: dict[tuple, list] = {}
            names = [entry["parameter_name"] for entry in item.parameter_config.get("parameters", [])]
            for run in runs:
                key = tuple((name, (run.parameter_values or {}).get(name)) for name in names)
                groups.setdefault(key, []).append(run)
            results = []
            for key, group in groups.items():
                metrics = {}
                for metric in item.metrics:
                    vals = [float(r.metric_results[metric]) for r in group if r.metric_results and r.metric_results.get(metric) is not None]
                    metrics[metric.lower()] = {
                        "mean": float(np.mean(vals)) if vals else None,
                        "standard_deviation": float(np.std(vals, ddof=1)) if len(vals) > 1 else (0.0 if vals else None),
                    }
                runtimes = [r.runtime_seconds for r in group if r.runtime_seconds is not None]
                results.append(
                    {
                        "parameter_values": dict(key),
                        "parameter_value": next(iter(dict(key).values())) if len(key) == 1 else None,
                        "metrics": metrics,
                        "runtime_seconds": float(np.mean(runtimes)) if runtimes else None,
                        "successful_runs": len(group),
                        "requested_runs": item.n_runs,
                    }
                )
            return {
                "analysis_id": self.public_id(item.id),
                "analysis_type": item.analysis_type,
                "algorithm": item.algorithm,
                "parameter_name": names[0] if len(names) == 1 else None,
                "status": item.status,
                "results": results,
            }

        metrics = {}
        for metric in item.metrics:
            vals = [float(r.metric_results[metric]) for r in runs if r.metric_results and r.metric_results.get(metric) is not None]
            metrics[metric.lower()] = {
                "mean": float(np.mean(vals)) if vals else None,
                "standard_deviation": float(np.std(vals, ddof=1)) if len(vals) > 1 else (0.0 if vals else None),
                "min": float(np.min(vals)) if vals else None,
                "max": float(np.max(vals)) if vals else None,
            }
        runtimes = [r.runtime_seconds for r in runs if r.runtime_seconds is not None]
        per_seed = [
            {
                "run_number": r.run_number,
                "random_seed": r.random_seed,
                "metrics": r.metric_results,
                "runtime_seconds": r.runtime_seconds,
            }
            for r in runs
        ]
        return {
            "analysis_id": self.public_id(item.id),
            "analysis_type": item.analysis_type,
            "algorithm": item.algorithm,
            "status": item.status,
            "summary": metrics,
            "mean_runtime_seconds": float(np.mean(runtimes)) if runtimes else None,
            "successful_runs": len(runs),
            "requested_runs": item.n_runs,
            "results": per_seed,
        }

    def chart(self, analysis_id: str, metric: str, group_by: str | None = None):
        item = self.get(analysis_id)
        metric = metric.upper()
        if metric not in item.metrics:
            raise BusinessRuleError(f"Metric '{metric}' was not requested for this analysis.", error_code="METRIC_NOT_AVAILABLE")
        data = self.results(analysis_id)
        points = []
        if item.analysis_type == SensitivityAnalysis.TYPE_PARAMETER:
            names = [entry["parameter_name"] for entry in item.parameter_config.get("parameters", [])]
            if len(names) > 1 and group_by not in names:
                raise BusinessRuleError("For multi-parameter analysis, group_by must identify one parameter.", error_code="INVALID_CHART_GROUP")
            selected = group_by or names[0]
            for row in data["results"]:
                value = row["parameter_values"].get(selected)
                metric_data = row["metrics"].get(metric.lower(), {})
                if value is not None and metric_data.get("mean") is not None:
                    points.append({"x": value, "y": metric_data["mean"], "standard_deviation": metric_data["standard_deviation"]})
            x_axis = selected
        else:
            for row in data["results"]:
                val = (row["metrics"] or {}).get(metric)
                if val is not None:
                    points.append({"x": row["random_seed"], "y": val, "standard_deviation": 0.0})
            x_axis = "random_seed"
        return {
            "analysis_id": self.public_id(item.id),
            "algorithm": item.algorithm,
            "x_axis": x_axis,
            "y_axis": metric.lower(),
            "points": points,
            "chart_artifact_id": None,
        }
