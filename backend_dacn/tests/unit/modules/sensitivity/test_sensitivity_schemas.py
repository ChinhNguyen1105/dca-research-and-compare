import pytest
from pydantic import ValidationError

from app.modules.sensitivity.schemas import SensitivityAnalysisCreate


def _base(**overrides):
    data = {
        "dataset_id": "ds_1",
        "analysis_type": "PARAMETER",
        "base_configuration": {"n_clusters": 3, "t": 10, "max_iter": 100, "tol": 1e-6, "n_init": 2},
        "parameter_name": "t",
        "parameter_values": [1, 5, 10],
        "n_runs": 3,
        "evaluation_metrics": ["MSSC", "SILHOUETTE"],
    }
    data.update(overrides)
    return data


def test_parameter_sensitivity_contract_accepts_api_shape():
    payload = SensitivityAnalysisCreate(**_base())
    assert payload.analysis_type == "PARAMETER"
    assert payload.parameters[0].parameter_name == "t"
    assert payload.parameters[0].values == [1, 5, 10]


def test_parameter_sensitivity_accepts_service_contract_multiple_parameters():
    payload = SensitivityAnalysisCreate(
        dataset_id="ds_1",
        analysis_type="PARAMETER",
        base_configuration={"n_clusters": 3},
        parameters=[
            {"parameter_name": "t", "values": [1, 2]},
            {"parameter_name": "max_iter", "values": [100, 200]},
        ],
        n_runs=2,
        evaluation_metrics=["MSSC"],
    )
    assert len(payload.parameters) == 2


def test_initialization_analysis_accepts_supported_methods():
    payload = SensitivityAnalysisCreate(
        dataset_id="ds_1",
        analysis_type="INITIALIZATION",
        base_configuration={"n_clusters": 3},
        initialization_methods=["KMEANS_PLUS_PLUS", "VNS"],
        n_runs=4,
        evaluation_metrics=["MSSC", "SILHOUETTE"],
    )
    assert payload.initialization_methods == ["KMEANS_PLUS_PLUS", "VNS"]


def test_parameter_analysis_requires_parameter_values():
    with pytest.raises(ValidationError):
        SensitivityAnalysisCreate(
            dataset_id="ds_1", analysis_type="PARAMETER", evaluation_metrics=["MSSC"]
        )


def test_initialization_analysis_rejects_unsupported_method():
    with pytest.raises(ValidationError):
        SensitivityAnalysisCreate(
            dataset_id="ds_1",
            analysis_type="INITIALIZATION",
            initialization_methods=["RANDOM"],
            evaluation_metrics=["MSSC"],
        )


def test_duplicate_metrics_are_rejected():
    with pytest.raises(ValidationError):
        SensitivityAnalysisCreate(**_base(evaluation_metrics=["MSSC", "MSSC"]))
