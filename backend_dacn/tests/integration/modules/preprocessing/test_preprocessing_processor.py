import pandas as pd
from app.modules.preprocessing.processor import DatasetProcessor


def test_fit_transform_imputes_encodes_and_scales(tmp_path):
    frame = pd.DataFrame({
        "age": [20, 30, 40],
        "balance": [100, None, 300],
        "job": ["admin", "tech", "admin"],
    })
    config = {
        "selected_features": ["age", "balance", "job"],
        "excluded_features": [],
        "missing_value_strategy": {"numeric": "median", "categorical": "most_frequent"},
        "outlier_strategy": {"method": "NONE"},
        "scaling": {"method": "MIN_MAX", "feature_range": [0, 1]},
    }
    output = tmp_path / "processed.csv"
    pipeline = tmp_path / "pipeline.joblib"
    result, summary = DatasetProcessor().fit_transform(frame, config, output, pipeline)
    assert result.shape == (3, 4)
    assert result.isna().sum().sum() == 0
    assert "job_admin" in result.columns
    assert output.is_file() and pipeline.is_file()
    assert summary["missing_values_handled"] == 1


def test_iqr_remove_tracks_filtered_rows(tmp_path):
    frame = pd.DataFrame({"amount": [1, 2, 3, 4, 1000]})
    config = {
        "selected_features": ["amount"],
        "excluded_features": [],
        "missing_value_strategy": {"numeric": "median", "categorical": "most_frequent"},
        "outlier_strategy": {"method": "IQR", "action": "remove", "parameters": {"factor": 1.5}},
        "scaling": {"method": "NONE"},
    }
    result, summary = DatasetProcessor().fit_transform(
        frame, config, tmp_path / "processed.csv", tmp_path / "pipeline.joblib"
    )
    assert len(result) == 4
    assert summary["outliers_handled"] == 1
    assert summary["row_indices"] == [0, 1, 2, 3]


def test_unknown_selected_feature_is_rejected(tmp_path):
    frame = pd.DataFrame({"age": [20, 30]})
    config = {"selected_features": ["missing"], "excluded_features": []}
    try:
        DatasetProcessor().fit_transform(frame, config, tmp_path / "out.csv", tmp_path / "pipe.joblib")
    except ValueError as exc:
        assert "no longer exist" in str(exc)
    else:
        raise AssertionError("Expected unknown feature validation")
