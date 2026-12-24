from datetime import datetime, timezone
import numpy as np
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.modules.evaluation.data import load_experiment_data, load_labels
from app.modules.evaluation.models import ExperimentMetric
from app.modules.experiments.models import Experiment
from app.shared.utils.clustering import compute_metrics

METRIC_KEYS = {
    "SILHOUETTE": "silhouette_score",
    "DAVIES_BOULDIN": "davies_bouldin_index",
    "ARI": "ari_score",
    "ACCURACY": "accuracy_percent",
    "PRECISION": "precision_macro_percent",
    "RECALL": "recall_macro_percent",
    "F1": "f1_macro_percent",
    "MSSC": "mssc",
    "NOISE_POINTS": "noise_points",
}


class EvaluationService:
    def __init__(self, session: Session):
        self.session = session

    def _experiment(self, experiment_id):
        raw = str(experiment_id).removeprefix("exp_")
        if not raw.isdigit() or int(raw) < 1:
            raise ResourceNotFoundError("Experiment", experiment_id)
        exp = self.session.get(Experiment, int(raw))
        if exp is None:
            raise ResourceNotFoundError("Experiment", experiment_id)
        return exp

    def evaluate(self, experiment_id, request):
        exp = self._experiment(experiment_id)
        X, _, y_true, default_target = load_experiment_data(self.session, exp)
        labels = load_labels(exp)
        if len(labels) != len(X):
            raise ResourceConflictError(
                "Stored labels do not match the experiment input sample count.",
                error_code="RESULT_SHAPE_MISMATCH",
            )
        target = request.target_column or default_target
        if request.target_column and (y_true is None or target != default_target):
            raise ResourceConflictError(
                "The requested ground-truth target column is unavailable for this experiment.",
                error_code="TARGET_LABELS_NOT_FOUND",
            )
        computed = compute_metrics(
            X,
            labels,
            y_true,
            runtime_seconds=float(exp.runtime_seconds or 0.0),
            iterations=int(exp.result.iterations or 0),
            mssc=exp.result.mssc,
            sample_size=request.sample_size,
            random_state=request.random_state,
        )
        supervised = {"ARI", "ACCURACY", "PRECISION", "RECALL", "F1"}
        output = []
        for code in request.metrics:
            value = computed.get(code)
            status = "COMPLETED"
            warnings = []
            evaluated = len(X)
            if code == "SILHOUETTE" and request.sample_size is not None and len(X) > request.sample_size:
                evaluated = request.sample_size
            if value is None:
                if code in supervised and y_true is None:
                    status = "UNAVAILABLE"
                    warnings.append(f"Ground-truth labels are not available; {code} was not computed.")
                elif code in ("SILHOUETTE", "DAVIES_BOULDIN"):
                    status = "SKIPPED"
                    warnings.append("Metric requires 2 <= number of clusters < number of evaluated samples.")
                elif code == "MSSC":
                    status = "UNAVAILABLE"
                    warnings.append("MSSC is not defined for this algorithm result.")
                else:
                    status = "UNAVAILABLE"
                    warnings.append(f"{code} could not be computed.")
            elif isinstance(value, (int, float)) and not np.isfinite(value):
                value = None
                status = "UNAVAILABLE"
                warnings.append("Metric returned a non-finite value.")
            row = self.session.query(ExperimentMetric).filter_by(experiment_id=exp.id, metric_code=code).one_or_none()
            if row is None:
                row = ExperimentMetric(
                    experiment_id=exp.id,
                    metric_code=code,
                    metric_value=float(value) if value is not None else None,
                    status=status,
                    evaluated_samples=evaluated,
                    details={"warnings": warnings, "target_column": target if code in supervised else None},
                )
                self.session.add(row)
            else:
                row.metric_value = float(value) if value is not None else None
                row.status = status
                row.evaluated_samples = evaluated
                row.details = {"warnings": warnings, "target_column": target if code in supervised else None}
                row.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
            output.append(
                {
                    "metric_code": code,
                    "value": float(value) if value is not None else None,
                    "status": status,
                    "evaluated_samples": evaluated,
                    "warnings": warnings,
                }
            )
        self.session.commit()
        return self._report_data(exp, output)

    def report(self, experiment_id):
        exp = self._experiment(experiment_id)
        if exp.status != Experiment.STATUS_COMPLETED or exp.result is None:
            raise ResourceConflictError("Evaluation report requires a completed experiment.", error_code="RESULT_NOT_FOUND")
        rows = self.session.query(ExperimentMetric).filter_by(experiment_id=exp.id).order_by(ExperimentMetric.metric_code).all()
        if not rows:
            raise ResourceNotFoundError("Evaluation report", experiment_id)
        details = [
            {
                "metric_code": r.metric_code,
                "value": r.metric_value,
                "status": r.status,
                "evaluated_samples": r.evaluated_samples,
                "warnings": (r.details or {}).get("warnings", []),
            }
            for r in rows
        ]
        return self._report_data(exp, details)

    @staticmethod
    def _report_data(exp, details):
        metrics = {key: None for key in METRIC_KEYS.values()}
        metrics.update({METRIC_KEYS[d["metric_code"]]: d["value"] for d in details if d["metric_code"] in METRIC_KEYS})
        warnings = [w for d in details for w in d["warnings"]]
        return {
            "experiment_id": f"exp_{exp.id}",
            "algorithm_code": exp.algorithm_code,
            "metrics": metrics,
            "metric_details": details,
            "runtime_seconds": exp.runtime_seconds,
            "iterations": exp.result.iterations,
            "n_clusters": exp.result.actual_cluster_count,
            "evaluated_samples": max([d["evaluated_samples"] or 0 for d in details], default=0),
            "warnings": warnings,
        }
