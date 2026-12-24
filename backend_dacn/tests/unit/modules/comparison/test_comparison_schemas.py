import pytest
from pydantic import ValidationError
from app.modules.comparison.schemas import AlgorithmComparisonCreate
from app.modules.comparison.service import AlgorithmComparisonService


def _payload():
    return {
        "dataset_id": "ds_1",
        "algorithms": [
            {"algorithm_code": "IP_DCA", "parameters": {"n_clusters": 3}},
            {"algorithm_code": "KMEANS", "parameters": {"n_clusters": 3}},
        ],
        "evaluation_metrics": ["SILHOUETTE", "MSSC"],
    }


def test_comparison_requires_same_cluster_count():
    payload = _payload()
    payload["algorithms"][1]["parameters"]["n_clusters"] = 4
    with pytest.raises(ValidationError):
        AlgorithmComparisonCreate.model_validate(payload)


def test_comparison_requires_unique_algorithms():
    payload = _payload()
    payload["algorithms"][1]["algorithm_code"] = "IP_DCA"
    with pytest.raises(ValidationError):
        AlgorithmComparisonCreate.model_validate(payload)


def test_registry_marks_only_implemented_algorithms_supported():
    rows = AlgorithmComparisonService(None).algorithms()
    supported = {row["algorithm_code"] for row in rows if row["supported"]}
    assert supported == {"IP_DCA", "KMEANS", "MW_KMEANS", "GK_RDCA"}
