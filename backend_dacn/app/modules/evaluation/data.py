import json
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.algorithms.benchmark_data import _is_missing
from app.core.exceptions import ResourceNotFoundError, ResourceConflictError
from app.modules.datasets.models import Dataset
from app.modules.experiments.models import Experiment
from app.modules.preprocessing.models import PreprocessingRun, PreprocessingConfig


def resolve_ground_truth_labels(
    frame: pd.DataFrame,
    dataset: Dataset | None,
    prep_run: PreprocessingRun | None,
    target_column: str | None,
) -> tuple[np.ndarray | None, str | None]:
    """Resolve optional ground-truth labels without leaking them into features."""
    target = target_column or (dataset.target_column if dataset else None)
    if not target:
        return None, None

    if target in frame.columns:
        series = frame[target]
        if series.isna().any() or any(_is_missing(str(v)) for v in series.tolist()):
            return None, None
        return series.to_numpy(), target

    if dataset is None or not dataset.file_path or not Path(dataset.file_path).is_file():
        return None, None

    try:
        raw_frame = pd.read_csv(
            dataset.file_path,
            encoding=dataset.encoding,
            sep=dataset.delimiter,
            header=0 if dataset.has_header else None,
        )
        if not dataset.has_header:
            raw_frame.columns = [f"column_{i}" for i in range(raw_frame.shape[1])]
        raw_frame.columns = [str(c).strip() for c in raw_frame.columns]
        if target not in raw_frame.columns:
            return None, None
        target_series = raw_frame[target]
        if prep_run is not None and prep_run.output_file_path:
            mapping_path = Path(prep_run.output_file_path).parent / "row_mapping.json"
            if mapping_path.is_file():
                row_indices = json.loads(mapping_path.read_text(encoding="utf-8"))
                target_series = target_series.iloc[row_indices]
        if len(target_series) != len(frame):
            return None, None
        if target_series.isna().any() or any(
            _is_missing(str(v)) for v in target_series.tolist()
        ):
            return None, None
        return target_series.to_numpy(), target
    except Exception:
        return None, None


def load_experiment_data(session: Session, experiment: Experiment):
    """Load the exact feature matrix used by the experiment and optional true labels."""
    dataset = session.get(Dataset, experiment.dataset_id)
    run = None
    if experiment.preprocessing_run_id:
        run = session.get(PreprocessingRun, experiment.preprocessing_run_id)
        if run is None or not run.output_file_path or not Path(run.output_file_path).is_file():
            raise ResourceNotFoundError("Preprocessed data", experiment.preprocessing_run_id)
        frame = pd.read_csv(run.output_file_path)
        config = session.get(PreprocessingConfig, run.config_id)
        target = (config.target_column if config and config.target_column else None) or (
            dataset.target_column if dataset else None
        )
        # ExperimentService.run_background feeds every output column except
        # the configured target into IP-DCA. Reuse that exact feature order.
        drop_target = config.target_column if config else None
        feature_names = [c for c in frame.columns if c != drop_target]
    else:
        if dataset is None or not Path(dataset.file_path).is_file():
            raise ResourceNotFoundError("Dataset file", experiment.dataset_id)
        frame = pd.read_csv(dataset.file_path, encoding=dataset.encoding, sep=dataset.delimiter,
                            header=0 if dataset.has_header else None)
        if not dataset.has_header:
            frame.columns = [f"feature_{i}" for i in range(frame.shape[1])]
        target = dataset.target_column
        feature_names = [c for c in frame.columns if c != target]
    X_frame = frame[feature_names].copy()
    try:
        X = X_frame.to_numpy(dtype=float)
    except (TypeError, ValueError) as exc:
        raise ResourceConflictError("Experiment input features are not numeric. Run preprocessing with categorical encoding.", error_code="NON_NUMERIC_FEATURES") from exc
    if X.ndim != 2 or X.shape[0] == 0 or X.shape[1] == 0 or not np.isfinite(X).all():
        raise ResourceConflictError("Experiment input contains empty or non-finite feature values.", error_code="INVALID_EXPERIMENT_DATA")
    y_true, resolved_target = resolve_ground_truth_labels(frame, dataset, run, target)
    return X, feature_names, y_true, resolved_target


def load_labels(experiment: Experiment):
    result = experiment.result
    if experiment.status != Experiment.STATUS_COMPLETED or result is None:
        raise ResourceConflictError("Evaluation and visualization require a completed experiment.", error_code="RESULT_NOT_FOUND")
    if not result.labels_path or not Path(result.labels_path).is_file():
        raise ResourceNotFoundError("Experiment labels", experiment.id)
    labels = np.load(result.labels_path, allow_pickle=False)
    if labels.ndim != 1:
        raise ResourceConflictError("Stored cluster labels have an invalid shape.", error_code="INVALID_EXPERIMENT_RESULT")
    return labels
