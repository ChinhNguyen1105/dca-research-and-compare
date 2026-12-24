from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator, model_validator

from app.shared.utils.clustering import normalize_algorithm_code

ComparisonMetric = Literal[
    "SILHOUETTE",
    "DAVIES_BOULDIN",
    "ARI",
    "ACCURACY",
    "PRECISION",
    "RECALL",
    "F1",
    "MSSC",
    "NOISE_POINTS",
]


class AlgorithmConfiguration(BaseModel):
    algorithm_code: str = Field(min_length=2, max_length=50)
    parameters: dict[str, Any] = Field(default_factory=dict)


class AlgorithmComparisonCreate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    dataset_id: str
    preprocessing_run_id: str | None = None
    algorithms: list[AlgorithmConfiguration] = Field(min_length=2, max_length=4)
    evaluation_metrics: list[ComparisonMetric] = Field(
        default_factory=lambda: [
            "SILHOUETTE",
            "DAVIES_BOULDIN",
            "ARI",
            "ACCURACY",
            "PRECISION",
            "RECALL",
            "F1",
            "MSSC",
            "NOISE_POINTS",
        ],
        min_length=1,
    )

    @field_validator("algorithms")
    @classmethod
    def unique_algorithms(cls, value):
        codes = [normalize_algorithm_code(item.algorithm_code) for item in value]
        if len(codes) != len(set(codes)):
            raise ValueError("Each algorithm may appear only once in a comparison")
        return value

    @field_validator("evaluation_metrics")
    @classmethod
    def unique_metrics(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("evaluation_metrics must not contain duplicates")
        return value

    @model_validator(mode="after")
    def same_cluster_count(self):
        counts = [cfg.parameters.get("n_clusters") for cfg in self.algorithms]
        if any(value is None for value in counts):
            raise ValueError("Each algorithm configuration must include n_clusters")
        if len(set(counts)) != 1:
            raise ValueError("All algorithms must use the same n_clusters for a fair comparison")
        return self


class BenchmarkSuiteRequest(BaseModel):
    dataset: Literal["iris", "wine", "cancer", "yeast", "all"] = "all"
    n_clusters: int | None = Field(default=None, ge=2)
    beta: float = Field(default=0.05, gt=0, lt=1)
    theta: float = Field(default=0.5, gt=0)
    n_init: int = Field(default=5, ge=1, le=50)
    max_iter: int = Field(default=300, ge=1, le=10000)
    dca_t: float = Field(default=10.0, gt=0)
    gk_sigma: float = Field(default=1.0, gt=0)
    gk_tau: float = Field(default=0.1, gt=0)
    tol: float = Field(default=1e-6, ge=0)
    random_state: int = 42
