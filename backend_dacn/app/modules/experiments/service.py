from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.exceptions import BusinessRuleError, ResourceConflictError, ResourceNotFoundError
from app.modules.artifacts.models import Artifact
from app.modules.datasets.models import Dataset
from app.modules.datasets.repository import DatasetRepository
from app.modules.evaluation.data import resolve_ground_truth_labels
from app.modules.experiments.models import (
    ExecutionLog,
    Experiment,
    ExperimentConfig,
    ExperimentInitialization,
    ExperimentResult,
    ExperimentStatusLog,
)
from app.modules.experiments.repository import ExperimentRepository
from app.modules.experiments.schemas import ExperimentCreate
from app.modules.preprocessing.models import PreprocessingConfig, PreprocessingRun
from app.shared.utils.clustering import (
    compute_metrics,
    run_algorithm,
    sample_indices_preserving_clusters,
    validate_algorithm_parameters,
)
from app.storage.local_storage import LocalStorage

ACTIVE = (
    Experiment.STATUS_PENDING,
    Experiment.STATUS_QUEUED,
    Experiment.STATUS_RUNNING,
    Experiment.STATUS_CANCELLING,
)


class _Cancelled(Exception):
    pass


class ExperimentService:
    def __init__(self, session: Session):
        self.session = session
        self.repo = ExperimentRepository(session)
        self.datasets = DatasetRepository(session)
        self.storage = LocalStorage()

    @staticmethod
    def parse_id(value):
        raw = str(value).strip()
        if raw.startswith("exp_"):
            raw = raw[4:]
        if not raw.isdigit() or int(raw) <= 0:
            raise ResourceNotFoundError("Experiment", value)
        return int(raw)

    @staticmethod
    def public_id(value):
        return f"exp_{value}"

    @staticmethod
    def _parse_prefixed(value, prefix):
        raw = str(value).strip()
        if raw.startswith(prefix):
            raw = raw[len(prefix):]
        if not raw.isdigit() or int(raw) <= 0:
            raise ResourceNotFoundError(prefix.rstrip("_"), value)
        return int(raw)

    def _execution_log(self, experiment_id, message, level="INFO", details=None):
        self.session.add(ExecutionLog(experiment_id=experiment_id, level=level, message=message, details=details))

    def _transition(self, exp, new_status, message):
        old = exp.status
        if old == new_status:
            return
        exp.status = new_status
        self.session.add(ExperimentStatusLog(experiment_id=exp.id, old_status=old, new_status=new_status, message=message))
        self._execution_log(exp.id, message, details={"old_status": old, "new_status": new_status})

    def create(self, payload: ExperimentCreate):
        dsid = self._parse_prefixed(payload.dataset_id, "ds_")
        dataset = self.datasets.get_by_id(dsid)
        if dataset is None:
            raise ResourceNotFoundError("Dataset", payload.dataset_id)
        if dataset.status != Dataset.STATUS_READY:
            raise BusinessRuleError("Dataset must be READY before an experiment can run.", error_code="DATASET_INVALID")
        prep = None
        if payload.preprocessing_run_id:
            prid = self._parse_prefixed(payload.preprocessing_run_id, "pr_")
            prep = self.session.get(PreprocessingRun, prid)
            if prep is None or prep.dataset_id != dsid:
                raise ResourceNotFoundError("Preprocessing run", payload.preprocessing_run_id)
            if prep.status != PreprocessingRun.STATUS_COMPLETED:
                raise BusinessRuleError("Preprocessing run must be COMPLETED.", error_code="INVALID_PREPROCESSING_RUN")
            if not prep.output_file_path or not Path(prep.output_file_path).is_file():
                raise ResourceNotFoundError("Preprocessed data", payload.preprocessing_run_id)
        params = validate_algorithm_parameters(payload.algorithm_code, payload.parameters)
        exp = Experiment(
            name=payload.name,
            description=payload.description,
            dataset_id=dsid,
            preprocessing_run_id=prep.id if prep else None,
            algorithm_code=payload.algorithm_code,
            status=Experiment.STATUS_PENDING,
            progress_percentage=0,
        )
        cfg = ExperimentConfig(n_clusters=payload.n_clusters, parameters=params, random_state=payload.random_state)
        try:
            self.repo.create(exp, cfg)
            self.session.add(ExperimentStatusLog(experiment_id=exp.id, old_status=None, new_status=Experiment.STATUS_PENDING, message="Experiment created"))
            self._execution_log(exp.id, f"Experiment created for {payload.algorithm_code}.")
            self.session.commit()
            self.session.refresh(exp)
            return exp
        except Exception:
            self.session.rollback()
            raise

    def get(self, experiment_id):
        item = self.repo.get(self.parse_id(experiment_id))
        if item is None:
            raise ResourceNotFoundError("Experiment", experiment_id)
        return item

    def list(self, dataset_id=None, status=None, page=1, page_size=10, algorithm=None, keyword=None, created_from=None, created_to=None):
        did = self._parse_prefixed(dataset_id, "ds_") if dataset_id else None
        return self.repo.list(did, status, page, page_size, algorithm, keyword, created_from, created_to)

    def update(self, experiment_id, **values):
        item = self.get(experiment_id)
        if item.status not in (Experiment.STATUS_PENDING, Experiment.STATUS_QUEUED):
            raise ResourceConflictError("Only pending experiments can be updated.", error_code="EXPERIMENT_NOT_EDITABLE")
        for k, v in values.items():
            setattr(item, k, v)
        self._execution_log(item.id, "Experiment metadata updated.", details={"fields": list(values)})
        self.session.commit()
        self.session.refresh(item)
        return item

    def delete(self, experiment_id):
        item = self.get(experiment_id)
        if item.status in ACTIVE:
            raise ResourceConflictError("Cannot delete an active experiment.", error_code="EXPERIMENT_ACTIVE")
        artifacts = list(self.session.scalars(select(Artifact).where(Artifact.experiment_id == item.id)).all())
        for artifact in artifacts:
            if self.storage.exists(artifact.file_path):
                self.storage.delete(artifact.file_path)
        self.session.delete(item)
        self.session.commit()

    def cancel(self, experiment_id):
        item = self.get(experiment_id)
        if item.status not in (Experiment.STATUS_PENDING, Experiment.STATUS_QUEUED, Experiment.STATUS_RUNNING):
            raise ResourceConflictError("Experiment cannot be cancelled in its current state.", error_code="TASK_CANNOT_BE_CANCELLED")
        self._transition(item, Experiment.STATUS_CANCELLING, "Cancellation requested")
        self.session.commit()
        return item

    def progress(self, experiment_id):
        exp = self.get(experiment_id)
        latest = self.session.scalar(
            select(ExperimentStatusLog)
            .where(ExperimentStatusLog.experiment_id == exp.id)
            .order_by(ExperimentStatusLog.created_at.desc(), ExperimentStatusLog.id.desc())
            .limit(1)
        )
        cfg = exp.config.parameters if exp.config else {}
        return {
            "experiment_id": self.public_id(exp.id),
            "status": exp.status,
            "progress": exp.progress_percentage,
            "algorithm_code": exp.algorithm_code,
            "max_initializations": cfg.get("n_init", 10),
            "message": latest.message if latest else None,
            "started_at": exp.started_at,
            "completed_at": exp.completed_at,
            "runtime_seconds": exp.runtime_seconds,
        }

    def initializations(self, experiment_id):
        exp = self.get(experiment_id)
        rows = self.session.scalars(
            select(ExperimentInitialization)
            .where(ExperimentInitialization.experiment_id == exp.id)
            .order_by(ExperimentInitialization.initialization_index)
        ).all()
        return [
            {
                "initialization_index": r.initialization_index,
                "initialization_method": r.initialization_method,
                "objective_value": r.objective_value,
                "mssc": r.mssc,
                "iterations": r.iterations,
                "runtime_seconds": float(r.runtime_seconds) if r.runtime_seconds is not None else None,
                "is_selected": r.is_selected,
                "result_path": r.result_path,
                "created_at": r.created_at,
            }
            for r in rows
        ]

    def execution_logs(self, experiment_id, page=1, page_size=100):
        exp = self.get(experiment_id)
        rows = self.session.scalars(
            select(ExecutionLog)
            .where(ExecutionLog.experiment_id == exp.id)
            .order_by(ExecutionLog.created_at.desc(), ExecutionLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [
            {
                "log_id": r.id,
                "level": r.level,
                "message": r.message,
                "details": r.details,
                "created_at": r.created_at,
            }
            for r in rows
        ]

    @staticmethod
    def _load_matrix_and_labels(db, exp):
        dataset = db.get(Dataset, exp.dataset_id)
        prep = None
        if exp.preprocessing_run_id:
            prep = db.get(PreprocessingRun, exp.preprocessing_run_id)
            frame = pd.read_csv(prep.output_file_path)
            prep_config = db.get(PreprocessingConfig, prep.config_id)
            target = (prep_config.target_column if prep_config and prep_config.target_column else None) or (
                dataset.target_column if dataset else None
            )
            drop_target = prep_config.target_column if prep_config else None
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
        non_numeric = [c for c in features if not pd.api.types.is_numeric_dtype(frame[c])]
        if non_numeric:
            raise BusinessRuleError(f"Clustering input contains non-numeric features: {non_numeric}.")
        X = frame[features].to_numpy(dtype=float)
        if not np.isfinite(X).all():
            raise BusinessRuleError("Clustering input contains missing or non-finite values.")
        y_true, _ = resolve_ground_truth_labels(frame, dataset, prep, target)
        return X, features, y_true

    @staticmethod
    def _register_artifact(db, storage, experiment_id, path, artifact_type):
        path = Path(path).resolve()
        if not storage.exists(path):
            raise BusinessRuleError("Generated artifact is outside managed storage or missing.")
        exists = db.scalar(select(Artifact.id).where(Artifact.experiment_id == experiment_id, Artifact.file_path == str(path)))
        if exists:
            return
        db.add(
            Artifact(
                experiment_id=experiment_id,
                artifact_type=artifact_type,
                file_name=path.name,
                file_path=str(path),
                file_format=path.suffix.lstrip(".").lower() or "bin",
                file_size=path.stat().st_size,
            )
        )

    @staticmethod
    def run_background(experiment_id: int):
        with SessionLocal() as db:
            service = ExperimentService(db)
            exp = service.repo.get(experiment_id)
            if exp is None or exp.status not in (Experiment.STATUS_PENDING, Experiment.STATUS_QUEUED):
                return
            service._transition(exp, Experiment.STATUS_RUNNING, f"Execution started ({exp.algorithm_code})")
            exp.started_at = datetime.now(timezone.utc)
            exp.progress_percentage = 10
            db.commit()
            started = time.perf_counter()
            try:
                X, _, _ = service._load_matrix_and_labels(db, exp)
                cfg = exp.config
                if cfg.n_clusters > len(X):
                    raise ValueError("n_clusters cannot exceed number of samples.")
                output_dir = (settings.storage_path / "experiments" / f"experiment_{exp.id}").resolve()
                output_dir.mkdir(parents=True, exist_ok=True)
                db.refresh(exp)
                if exp.status == Experiment.STATUS_CANCELLING:
                    raise _Cancelled()

                result = run_algorithm(
                    exp.algorithm_code,
                    X,
                    n_clusters=cfg.n_clusters,
                    parameters=dict(cfg.parameters or {}),
                    random_state=int(cfg.random_state if cfg.random_state is not None else 42),
                )
                db.refresh(exp)
                if exp.status == Experiment.STATUS_CANCELLING:
                    raise _Cancelled()

                labels_path = output_dir / "labels.npy"
                centers_path = output_dir / "cluster_centers.json"
                np.save(labels_path, result["labels"])
                centers_path.write_text(json.dumps(result["centers"].tolist()), encoding="utf-8")
                service._register_artifact(db, service.storage, exp.id, labels_path, "LABELS")
                service._register_artifact(db, service.storage, exp.id, centers_path, "CLUSTER_CENTERS")

                memberships_path = None
                if result["memberships"] is not None:
                    memberships_path = output_dir / "memberships.npy"
                    np.save(memberships_path, result["memberships"])
                    service._register_artifact(db, service.storage, exp.id, memberships_path, "MEMBERSHIPS")

                history_path = None
                if result["objective_history"] is not None:
                    history_path = output_dir / "objective_history.json"
                    history_path.write_text(json.dumps(result["objective_history"]), encoding="utf-8")
                    service._register_artifact(db, service.storage, exp.id, history_path, "OBJECTIVE_HISTORY")

                db.add(
                    ExperimentResult(
                        experiment_id=exp.id,
                        actual_cluster_count=int(len(np.unique(result["labels"][result["labels"] >= 0]))) if np.any(result["labels"] >= 0) else 0,
                        iterations=result["iterations"],
                        mssc=result["mssc"],
                        inertia=result["inertia"],
                        penalty=result["penalty"],
                        penalized_objective=result["penalized_objective"],
                        objective_value=result["objective_value"],
                        rho=result["rho"],
                        radius=result["radius"],
                        converged=result["converged"],
                        empty_clusters=result["empty_clusters"],
                        noise_points=result["noise_points"],
                        feature_weights=result["feature_weights"],
                        solver_details=result["solver_details"],
                        objective_history_path=str(history_path) if history_path else None,
                        labels_path=str(labels_path),
                        memberships_path=str(memberships_path) if memberships_path else None,
                        centers_data=result["centers"].tolist(),
                    )
                )

                service._transition(exp, Experiment.STATUS_COMPLETED, "Execution completed")
                exp.progress_percentage = 100
                exp.completed_at = datetime.now(timezone.utc)
                exp.runtime_seconds = float(result["runtime_seconds"])
                service._execution_log(
                    exp.id,
                    f"{exp.algorithm_code} completed.",
                    details={
                        "iterations": result["iterations"],
                        "objective_value": result["objective_value"],
                        "noise_points": result["noise_points"],
                    },
                )
                db.commit()
            except _Cancelled:
                db.rollback()
                exp = db.get(Experiment, experiment_id)
                if exp:
                    service._transition(exp, Experiment.STATUS_CANCELLED, "Execution cancelled")
                    exp.completed_at = datetime.now(timezone.utc)
                    exp.runtime_seconds = time.perf_counter() - started
                    db.commit()
            except Exception as exc:
                db.rollback()
                exp = db.get(Experiment, experiment_id)
                if exp:
                    service._transition(exp, Experiment.STATUS_FAILED, "Execution failed")
                    exp.error_message = str(exc)
                    exp.completed_at = datetime.now(timezone.utc)
                    exp.runtime_seconds = time.perf_counter() - started
                    service._execution_log(exp.id, str(exc), level="ERROR")
                    db.commit()

    def _visualization_context(self, experiment_id):
        exp = self.get(experiment_id)
        if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
            raise ResourceConflictError("Visualization is only available for completed experiments.", error_code="EXPERIMENT_NOT_COMPLETED")
        result = exp.result
        labels_path = Path(result.labels_path) if result.labels_path else None
        if labels_path is None or not labels_path.is_file():
            raise ResourceNotFoundError("Experiment labels", self.public_id(exp.id))
        labels = np.load(labels_path, allow_pickle=False).reshape(-1)
        X, feature_names, _ = self._load_matrix_and_labels(self.session, exp)
        if len(labels) != len(X):
            raise BusinessRuleError("The number of cluster labels does not match the number of dataset records.")
        feature_space = "PREPROCESSED" if exp.preprocessing_run_id else "ORIGINAL"
        return {
            "experiment": exp,
            "X": X,
            "labels": labels.astype(int),
            "feature_names": [str(c) for c in feature_names],
            "feature_space": feature_space,
        }

    def convergence(self, experiment_id):
        exp = self.get(experiment_id)
        if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
            raise ResourceConflictError("Convergence history requires a completed experiment.", error_code="EXPERIMENT_NOT_COMPLETED")
        path = Path(exp.result.objective_history_path) if exp.result.objective_history_path else None
        if path is None or not path.is_file():
            return {
                "experiment_id": self.public_id(exp.id),
                "algorithm_code": exp.algorithm_code,
                "available": False,
                "history": [],
            }
        history = json.loads(path.read_text(encoding="utf-8"))
        return {
            "experiment_id": self.public_id(exp.id),
            "algorithm_code": exp.algorithm_code,
            "available": True,
            "history": [{"iteration": i + 1, "objective_value": float(v)} for i, v in enumerate(history)],
        }

    def feature_weights(self, experiment_id):
        exp = self.get(experiment_id)
        if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
            raise ResourceConflictError("Feature weights require a completed experiment.", error_code="EXPERIMENT_NOT_COMPLETED")
        weights = exp.result.feature_weights
        if not weights:
            return {
                "experiment_id": self.public_id(exp.id),
                "algorithm_code": exp.algorithm_code,
                "available": False,
                "weights": [],
            }
        _, feature_names, _ = self._load_matrix_and_labels(self.session, exp)
        items = [
            {"feature_name": str(name), "weight": float(w)}
            for name, w in zip(feature_names, weights)
        ]
        items.sort(key=lambda item: -item["weight"])
        return {
            "experiment_id": self.public_id(exp.id),
            "algorithm_code": exp.algorithm_code,
            "available": True,
            "weights": items,
        }

    def centroid_profile(self, experiment_id):
        context = self._visualization_context(experiment_id)
        X = context["X"]
        labels = context["labels"]
        feature_names = context["feature_names"]
        clusters = []
        for cluster_label in sorted(np.unique(labels).tolist()):
            mask = labels == cluster_label
            means = np.mean(X[mask], axis=0)
            clusters.append(
                {
                    "cluster_label": int(cluster_label),
                    "sample_count": int(np.sum(mask)),
                    "features": {feature_names[i]: float(means[i]) for i in range(len(feature_names))},
                }
            )
        return {
            "experiment_id": self.public_id(context["experiment"].id),
            "feature_space": context["feature_space"],
            "feature_names": feature_names,
            "clusters": clusters,
        }

    def cluster_sizes(self, experiment_id):
        context = self._visualization_context(experiment_id)
        labels = context["labels"]
        total = len(labels)
        clusters = []
        for cluster_label in sorted(np.unique(labels).tolist()):
            count = int(np.sum(labels == cluster_label))
            clusters.append(
                {
                    "cluster_label": int(cluster_label),
                    "sample_count": count,
                    "percentage": round(count * 100.0 / total, 2) if total else 0.0,
                }
            )
        return {
            "experiment_id": self.public_id(context["experiment"].id),
            "total_samples": total,
            "clusters": clusters,
        }

    def assignments(self, experiment_id, page=1, page_size=50, cluster_label=None):
        if page < 1:
            raise BusinessRuleError("page must be greater than or equal to 1.")
        if page_size < 1 or page_size > 500:
            raise BusinessRuleError("page_size must be between 1 and 500.")
        context = self._visualization_context(experiment_id)
        exp = context["experiment"]
        labels = context["labels"]
        result = exp.result
        memberships = None
        memberships_path = Path(result.memberships_path) if result.memberships_path else None
        if memberships_path and memberships_path.is_file():
            loaded = np.load(memberships_path, allow_pickle=False)
            if loaded.ndim == 2:
                if loaded.shape[1] == len(labels) and loaded.shape[0] != len(labels):
                    memberships = loaded.T
                elif loaded.shape[0] == len(labels) and loaded.shape[1] != len(labels):
                    memberships = loaded
                elif loaded.shape[1] == len(labels):
                    memberships = loaded.T
        indices = np.arange(len(labels))
        if cluster_label is not None:
            indices = indices[labels == int(cluster_label)]
        total_items = len(indices)
        start = (page - 1) * page_size
        selected_indices = indices[start:start + page_size]
        rows = []
        for index in selected_indices:
            row = {
                "record_number": int(index) + 1,
                "row_index": int(index),
                "cluster_label": int(labels[index]),
                "membership": None,
                "confidence": None,
            }
            if memberships is not None:
                m = memberships[index]
                row["membership"] = [float(v) for v in m]
                row["confidence"] = float(np.max(m))
            rows.append(row)
        return {
            "experiment_id": self.public_id(exp.id),
            "data": rows,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total_items": total_items,
                "total_pages": (total_items + page_size - 1) // page_size if total_items else 0,
            },
            "filters": {"cluster_label": cluster_label},
        }

    def result(self, experiment_id):
        exp = self.get(experiment_id)
        if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
            raise ResourceConflictError("Experiment result is not available.", error_code="RESULT_NOT_FOUND")
        r = exp.result
        cluster_sizes = None
        if r.labels_path and Path(r.labels_path).is_file():
            try:
                lbls = np.load(r.labels_path, allow_pickle=False).reshape(-1)
                uniq, cnts = np.unique(lbls, return_counts=True)
                cluster_sizes = {str(int(k)): int(v) for k, v in zip(uniq, cnts)}
            except Exception:
                cluster_sizes = None
        return {
            "experiment_id": self.public_id(exp.id),
            "algorithm_code": exp.algorithm_code,
            "actual_cluster_count": r.actual_cluster_count,
            "iterations": r.iterations,
            "mssc": r.mssc,
            "inertia": r.inertia,
            "penalty": r.penalty,
            "penalized_objective": r.penalized_objective,
            "objective_value": r.objective_value,
            "rho": r.rho,
            "radius": r.radius,
            "converged": r.converged,
            "empty_clusters": r.empty_clusters,
            "noise_points": r.noise_points,
            "feature_weights": r.feature_weights,
            "solver_details": r.solver_details,
            "has_convergence_history": bool(r.objective_history_path and Path(r.objective_history_path).is_file()),
            "centers": r.centers_data,
            "cluster_sizes": cluster_sizes,
            "runtime_seconds": exp.runtime_seconds,
        }

    def compare(self, experiment_ids, metrics):
        experiments = [self.get(eid) for eid in experiment_ids]
        rows = []
        dataset_ids = set()
        for exp in experiments:
            if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
                raise ResourceConflictError(f"Experiment {self.public_id(exp.id)} has no completed result.", error_code="EXPERIMENT_NOT_COMPLETED")
            dataset_ids.add(exp.dataset_id)
            result = exp.result
            values = {
                "MSSC": result.mssc,
                "RUNTIME": exp.runtime_seconds,
                "PENALIZED_OBJECTIVE": result.penalized_objective,
                "OBJECTIVE_VALUE": result.objective_value,
                "NOISE_POINTS": result.noise_points,
                "ITERATIONS": result.iterations,
            }
            unavailable = []
            labels = np.load(result.labels_path) if result.labels_path and Path(result.labels_path).is_file() else None
            if labels is not None:
                try:
                    X, _, y_true = self._load_matrix_and_labels(self.session, exp)
                    seed = int(exp.config.random_state if exp.config and exp.config.random_state is not None else 42)
                    computed = compute_metrics(
                        X,
                        labels,
                        y_true,
                        runtime_seconds=float(exp.runtime_seconds or 0.0),
                        iterations=int(result.iterations or 0),
                        mssc=result.mssc,
                        random_state=seed,
                    )
                    values.update(computed)
                except Exception:
                    unavailable.extend([m for m in metrics if m not in values or values[m] is None])
            for m in metrics:
                if values.get(m) is None and m not in unavailable:
                    unavailable.append(m)
            rows.append(
                {
                    "experiment_id": self.public_id(exp.id),
                    "name": exp.name,
                    "algorithm": exp.algorithm_code,
                    "dataset_id": f"ds_{exp.dataset_id}",
                    "n_clusters": result.actual_cluster_count,
                    "metrics": {m: values.get(m) for m in metrics},
                    "unavailable_metrics": sorted(set(unavailable)),
                }
            )
        return {
            "experiments": rows,
            "dataset_comparison": {
                "same_dataset": len(dataset_ids) == 1,
                "dataset_ids": [f"ds_{i}" for i in sorted(dataset_ids)],
                "warning": None if len(dataset_ids) == 1 else "Experiments use different datasets; metric comparisons may not be directly comparable.",
            },
        }

    @staticmethod
    def export_background(experiment_id: int, export_format: str, include: list[str]):
        with SessionLocal() as db:
            service = ExperimentService(db)
            exp = service.get(experiment_id)
            if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
                return
            result = exp.result
            output_dir = (settings.storage_path / "experiments" / f"experiment_{exp.id}" / "exports").resolve()
            output_dir.mkdir(parents=True, exist_ok=True)
            payload = {
                "experiment_id": service.public_id(exp.id),
                "dataset_id": f"ds_{exp.dataset_id}",
                "algorithm_code": exp.algorithm_code,
            }
            if "CONFIGURATION" in include:
                payload["configuration"] = {
                    "n_clusters": exp.config.n_clusters,
                    "parameters": exp.config.parameters,
                    "random_state": exp.config.random_state,
                }
            if "METRICS" in include:
                payload["metrics"] = {
                    "mssc": result.mssc,
                    "inertia": result.inertia,
                    "penalty": result.penalty,
                    "penalized_objective": result.penalized_objective,
                    "objective_value": result.objective_value,
                    "noise_points": result.noise_points,
                    "iterations": result.iterations,
                    "runtime_seconds": exp.runtime_seconds,
                }
            if "SOLVER_DETAILS" in include:
                payload["solver_details"] = result.solver_details
            if "CLUSTER_CENTERS" in include:
                payload["cluster_centers"] = result.centers_data
            if "CLUSTER_LABELS" in include and result.labels_path and Path(result.labels_path).is_file():
                payload["cluster_labels"] = np.load(result.labels_path).tolist()
            path = output_dir / f"experiment_{exp.id}_export.{export_format.lower()}"
            if export_format.upper() == "JSON":
                path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            elif export_format.upper() == "CSV":
                with path.open("w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(["section", "key", "value"])
                    for section, values in payload.items():
                        if isinstance(values, list):
                            for index, value in enumerate(values):
                                writer.writerow([section, index, json.dumps(value, ensure_ascii=False)])
                        elif isinstance(values, dict):
                            for key, value in values.items():
                                writer.writerow([section, key, json.dumps(value, ensure_ascii=False)])
                        else:
                            writer.writerow(["experiment", section, values])
            else:
                raise ValueError("Unsupported export format")
            service._register_artifact(db, service.storage, exp.id, path, "EXPORT_REPORT")
            service._execution_log(exp.id, "Experiment results exported.", details={"format": export_format, "file_name": path.name})
            db.commit()
