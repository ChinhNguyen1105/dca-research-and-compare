from __future__ import annotations

import time
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.algorithms.benchmark_data import expand_dataset_selection
from app.algorithms.evaluate_all_models import (
    evaluate_dataset as evaluate_all_models_dataset,
    save_combined_csv,
    save_combined_plot,
)
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import BusinessRuleError, ResourceConflictError, ResourceNotFoundError
from app.modules.artifacts.registration import register_managed_artifact
from app.modules.comparison.models import AlgorithmComparison, ComparisonRun
from app.modules.comparison.schemas import AlgorithmComparisonCreate, BenchmarkSuiteRequest
from app.modules.datasets.models import Dataset
from app.modules.evaluation.data import resolve_ground_truth_labels
from app.modules.preprocessing.models import PreprocessingConfig, PreprocessingRun
from app.shared.utils.clustering import (
    ALGORITHM_NAMES,
    DEFAULT_ALGORITHM_PARAMETERS,
    SUPPORTED_ALGORITHMS,
    compute_metrics,
    normalize_algorithm_code,
    run_algorithm,
    validate_algorithm_parameters,
)

ALGORITHM_CATALOG = [
    {"algorithm_code": code, "name": ALGORITHM_NAMES[code]}
    for code in SUPPORTED_ALGORITHMS
]


class _ComparisonCancelled(Exception):
    pass


class AlgorithmComparisonService:
    def __init__(self, session: Session):
        self.session = session

    @staticmethod
    def public_id(value: int) -> str:
        return f"cmp_{value}"

    @staticmethod
    def parse_id(value: str) -> int:
        raw = str(value).removeprefix("cmp_")
        if not raw.isdigit() or int(raw) < 1:
            raise ResourceNotFoundError("Algorithm comparison", value)
        return int(raw)

    @staticmethod
    def normalize_code(value: str) -> str:
        return normalize_algorithm_code(value)

    def algorithms(self):
        return [
            {
                **item,
                "supported": True,
                "default_parameters": {
                    **DEFAULT_ALGORITHM_PARAMETERS[item["algorithm_code"]],
                    "random_state": 42,
                },
            }
            for item in ALGORITHM_CATALOG
        ]

    @staticmethod
    def run_benchmark_suite(payload: BenchmarkSuiteRequest) -> dict:
        dataset_names = expand_dataset_selection(payload.dataset)
        results = []
        for dataset_name in dataset_names:
            dataset_results = evaluate_all_models_dataset(
                dataset_name,
                n_clusters=payload.n_clusters,
                beta=payload.beta,
                theta=payload.theta,
                n_init=payload.n_init,
                max_iter=payload.max_iter,
                dca_t=payload.dca_t,
                gk_sigma=payload.gk_sigma,
                gk_tau=payload.gk_tau,
                tol=payload.tol,
                random_state=payload.random_state,
            )
            results.extend(dataset_results)
        suite_id = f"bench_{uuid4().hex[:10]}"
        out_dir = (settings.storage_path / "comparisons" / suite_id).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        csv_path = out_dir / f"{suite_id}.csv"
        plot_path = out_dir / f"{suite_id}.png"
        save_combined_csv(results, csv_path)
        save_combined_plot(results, plot_path)
        return {
            "benchmark_id": suite_id,
            "datasets": list(dataset_names),
            "results": results,
            "csv_file": csv_path.name,
            "chart_file": plot_path.name,
        }

    def create(self, payload: AlgorithmComparisonCreate):
        dataset_id = self._parse_prefixed(payload.dataset_id, "ds_")
        dataset = self.session.get(Dataset, dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset", payload.dataset_id)
        if dataset.status != Dataset.STATUS_READY:
            raise BusinessRuleError("Dataset must be READY before comparison.", error_code="DATASET_NOT_READY")
        prep = None
        if payload.preprocessing_run_id:
            prep_id = self._parse_prefixed(payload.preprocessing_run_id, "pr_")
            prep = self.session.get(PreprocessingRun, prep_id)
            if prep is None or prep.dataset_id != dataset_id:
                raise ResourceNotFoundError("Preprocessing run", payload.preprocessing_run_id)
            if prep.status != PreprocessingRun.STATUS_COMPLETED or not prep.output_file_path or not Path(prep.output_file_path).is_file():
                raise BusinessRuleError("Preprocessing run must be COMPLETED and its output file must exist.", error_code="INVALID_PREPROCESSING_RUN")
        configs = []
        cluster_counts = set()
        for item in payload.algorithms:
            code = self.normalize_code(item.algorithm_code)
            if code not in SUPPORTED_ALGORITHMS:
                raise BusinessRuleError(f"Algorithm {code} is not supported.", error_code="UNSUPPORTED_ALGORITHM")
            params = dict(item.parameters)
            k = params.pop("n_clusters", None)
            if isinstance(k, bool) or not isinstance(k, int) or k < 2:
                raise BusinessRuleError("n_clusters must be an integer >= 2.", error_code="INVALID_CLUSTER_COUNT")
            seed = params.pop("random_state", 42)
            if isinstance(seed, bool) or not isinstance(seed, int):
                raise BusinessRuleError("random_state must be an integer.", error_code="INVALID_ALGORITHM_PARAMETERS")
            try:
                validated = validate_algorithm_parameters(code, params)
            except ValueError as exc:
                raise BusinessRuleError(str(exc), error_code="INVALID_ALGORITHM_PARAMETERS") from exc
            validated["n_clusters"] = k
            validated["random_state"] = seed
            cluster_counts.add(k)
            configs.append((code, validated))
        if len(cluster_counts) != 1:
            raise BusinessRuleError("All algorithms must use the same n_clusters.", error_code="INCOMPARABLE_CLUSTER_COUNTS")
        n_clusters = cluster_counts.pop()
        if dataset.row_count is not None and n_clusters > dataset.row_count:
            raise BusinessRuleError("n_clusters cannot exceed the dataset sample count.", error_code="INVALID_CLUSTER_COUNT")
        item = AlgorithmComparison(
            dataset_id=dataset_id,
            preprocessing_run_id=prep.id if prep else None,
            name=payload.name,
            n_clusters=n_clusters,
            metrics=list(payload.evaluation_metrics),
            random_state=configs[0][1].get("random_state", 42),
            status=AlgorithmComparison.STATUS_PENDING,
            progress_percentage=0,
        )
        for code, params in configs:
            item.runs.append(ComparisonRun(algorithm_code=code, parameters=params, status="PENDING"))
        self.session.add(item)
        self.session.commit()
        self.session.refresh(item)
        return item

    @staticmethod
    def _parse_prefixed(value, prefix):
        raw = str(value).removeprefix(prefix)
        if not raw.isdigit() or int(raw) < 1:
            raise ResourceNotFoundError(prefix.rstrip("_"), value)
        return int(raw)

    def get(self, comparison_id):
        item = self.session.get(AlgorithmComparison, self.parse_id(comparison_id))
        if item is None:
            raise ResourceNotFoundError("Algorithm comparison", comparison_id)
        return item

    def list(self, page=1, page_size=10, status_filter=None, dataset_id=None):
        q = self.session.query(AlgorithmComparison)
        if dataset_id:
            did = self._parse_prefixed(dataset_id, "ds_")
            q = q.filter(AlgorithmComparison.dataset_id == did)
        if status_filter:
            q = q.filter(AlgorithmComparison.status == status_filter.upper())
        total = q.count()
        rows = q.order_by(AlgorithmComparison.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def cancel(self, comparison_id):
        item = self.get(comparison_id)
        if item.status not in (AlgorithmComparison.STATUS_PENDING, AlgorithmComparison.STATUS_RUNNING):
            raise ResourceConflictError("Comparison cannot be cancelled in its current state.", error_code="TASK_CANNOT_BE_CANCELLED")
        item.status = AlgorithmComparison.STATUS_CANCELLED
        self.session.commit()
        self.session.refresh(item)
        return item

    def serialize(self, item, include_runs=True):
        data = {
            "comparison_id": self.public_id(item.id),
            "name": item.name,
            "dataset_id": f"ds_{item.dataset_id}",
            "preprocessing_run_id": f"pr_{item.preprocessing_run_id}" if item.preprocessing_run_id else None,
            "n_clusters": item.n_clusters,
            "evaluation_metrics": item.metrics,
            "status": item.status,
            "progress": item.progress_percentage,
            "error_message": item.error_message,
            "created_at": item.created_at.isoformat() if item.created_at else None,
        }
        if include_runs:
            data["algorithms"] = [
                {
                    "algorithm_code": r.algorithm_code,
                    "parameters": r.parameters,
                    "status": r.status,
                    "runtime_seconds": r.runtime_seconds,
                    "metrics": r.metrics,
                    "error_message": r.error_message,
                }
                for r in item.runs
            ]
        return data

    @staticmethod
    def _load_input(db, item):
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
            drop_target = config.target_column if config else None
            target = (config.target_column if config and config.target_column else None) or dataset.target_column
            features = [c for c in frame.columns if c != drop_target]
        else:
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
            raise RuntimeError("No clustering features are available")
        try:
            X = frame[features].to_numpy(dtype=float)
        except (TypeError, ValueError) as exc:
            raise RuntimeError("Comparison input contains non-numeric features. Run preprocessing with categorical encoding.") from exc
        if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] == 0 or not np.isfinite(X).all():
            raise RuntimeError("Comparison input contains empty or non-finite values")
        true_labels, _ = resolve_ground_truth_labels(frame, dataset, prep, target)
        return X, true_labels, dataset.name

    @staticmethod
    def run_background(comparison_id: int):
        with SessionLocal() as db:
            item = db.get(AlgorithmComparison, comparison_id)
            if item is None or item.status != AlgorithmComparison.STATUS_PENDING:
                return
            item.status = AlgorithmComparison.STATUS_RUNNING
            db.commit()
            try:
                X, true_labels, dataset_name = AlgorithmComparisonService._load_input(db, item)
                if item.n_clusters > len(X):
                    raise ValueError("n_clusters cannot exceed number of samples")
                out_dir = (settings.storage_path / "comparisons" / f"comparison_{item.id}").resolve()
                out_dir.mkdir(parents=True, exist_ok=True)
                total = len(item.runs)
                combined_rows = []
                for index, run in enumerate(item.runs):
                    db.refresh(item)
                    if item.status == AlgorithmComparison.STATUS_CANCELLED:
                        return
                    run.status = "RUNNING"
                    db.commit()
                    started = time.perf_counter()
                    try:
                        p = dict(run.parameters or {})
                        code = AlgorithmComparisonService.normalize_code(run.algorithm_code)
                        k = item.n_clusters
                        seed = int(p.pop("random_state", item.random_state or 42))
                        p.pop("n_clusters", None)

                        result = run_algorithm(code, X, n_clusters=k, parameters=p, random_state=seed)
                        labels = result["labels"]
                        centers = result["centers"]
                        computed = compute_metrics(
                            X,
                            labels,
                            true_labels,
                            dataset_name=dataset_name,
                            runtime_seconds=result["runtime_seconds"],
                            iterations=result["iterations"],
                            mssc=result["mssc"],
                            random_state=seed,
                        )
                        metric_values = {metric: computed.get(metric) for metric in item.metrics}
                        for key in ("ITERATIONS", "CLUSTERS_FOUND", "NOISE_POINTS", "ACCURACY", "PRECISION", "RECALL", "F1", "ARI"):
                            if key not in metric_values and computed.get(key) is not None:
                                metric_values[key] = computed[key]
                        if result["solver_details"]:
                            metric_values["SOLVER_DETAILS"] = result["solver_details"]
                        if result["objective_value"] is not None:
                            metric_values["OBJECTIVE_VALUE"] = result["objective_value"]

                        label_path = out_dir / f"{code.lower()}_labels.npy"
                        np.save(label_path, labels)
                        run.labels_path = str(label_path)
                        run.centers_data = centers.tolist()
                        run.metrics = metric_values
                        run.runtime_seconds = result["runtime_seconds"]
                        run.status = "COMPLETED"
                        register_managed_artifact(db, "comparison_run", run.id, label_path, "LABELS")

                        combined_rows.append(
                            {
                                "model": ALGORITHM_NAMES.get(code, code),
                                "dataset": dataset_name,
                                "samples": int(X.shape[0]),
                                "features": int(X.shape[1]),
                                "clusters": int(computed["CLUSTERS_FOUND"]),
                                "silhouette_score": computed["SILHOUETTE"],
                                "accuracy_percent": computed["ACCURACY"],
                                "precision_macro_percent": computed["PRECISION"],
                                "recall_macro_percent": computed["RECALL"],
                                "f1_macro_percent": computed["F1"],
                                "noise_points": int(computed["NOISE_POINTS"]),
                                "runtime_seconds": float(result["runtime_seconds"]),
                                "iterations": int(result["iterations"]),
                            }
                        )
                    except _ComparisonCancelled:
                        run.runtime_seconds = time.perf_counter() - started
                        run.status = "CANCELLED"
                        db.commit()
                        return
                    except Exception as exc:
                        run.runtime_seconds = time.perf_counter() - started
                        run.status = "FAILED"
                        run.error_message = str(exc)
                    db.commit()
                    db.refresh(item)
                    if item.status == AlgorithmComparison.STATUS_CANCELLED:
                        return
                    item.progress_percentage = round((index + 1) * 100 / total, 2)
                    db.commit()

                if combined_rows:
                    csv_path = out_dir / f"comparison_{item.id}_results.csv"
                    plot_path = out_dir / f"comparison_{item.id}_chart.png"
                    save_combined_csv(combined_rows, csv_path)
                    save_combined_plot(combined_rows, plot_path)
                    completed_runs = [r for r in item.runs if r.status == "COMPLETED"]
                    if completed_runs:
                        register_managed_artifact(db, "comparison_run", completed_runs[0].id, csv_path, "COMPARISON_CSV")
                        register_managed_artifact(db, "comparison_run", completed_runs[0].id, plot_path, "COMPARISON_CHART")

                db.refresh(item)
                item.status = (
                    AlgorithmComparison.STATUS_FAILED
                    if all(r.status == "FAILED" for r in item.runs)
                    else AlgorithmComparison.STATUS_COMPLETED
                )
                item.progress_percentage = 100
                db.commit()
            except Exception as exc:
                db.rollback()
                item = db.get(AlgorithmComparison, comparison_id)
                if item and item.status != AlgorithmComparison.STATUS_CANCELLED:
                    item.status = AlgorithmComparison.STATUS_FAILED
                    item.error_message = str(exc)
                    item.progress_percentage = 100
                    db.commit()
