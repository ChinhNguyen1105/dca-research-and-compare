from typing import Any
from pydantic import BaseModel, Field, field_validator, model_validator

from app.shared.utils.clustering import (
    SUPPORTED_ALGORITHMS,
    normalize_algorithm_code,
    validate_algorithm_parameters,
)


class ExperimentCreate(BaseModel):
    dataset_id: str
    preprocessing_run_id: str | None = None
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None
    algorithm_code: str = "IP_DCA"
    n_clusters: int = Field(ge=2)
    parameters: dict[str, Any] = Field(default_factory=dict)
    random_state: int = 42

    @field_validator("algorithm_code")
    @classmethod
    def supported_algorithm(cls, value: str) -> str:
        code = normalize_algorithm_code(value)
        if code not in SUPPORTED_ALGORITHMS:
            raise ValueError(f"Unsupported algorithm '{value}'. Choose from {list(SUPPORTED_ALGORITHMS)}.")
        return code

    @model_validator(mode="after")
    def validate_parameters(self):
        self.parameters = validate_algorithm_parameters(self.algorithm_code, self.parameters)
        return self


class ExperimentUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None


class ExperimentCompareRequest(BaseModel):
    experiment_ids: list[str] = Field(min_length=2, max_length=20)
    metrics: list[str] = Field(
        default_factory=lambda: [
            "SILHOUETTE",
            "DAVIES_BOULDIN",
            "ARI",
            "ACCURACY",
            "F1",
            "MSSC",
            "RUNTIME",
        ]
    )


class ExperimentExportRequest(BaseModel):
    format: str = Field(pattern=r"^(CSV|JSON)$")
    include: list[str] = Field(
        default_factory=lambda: [
            "CLUSTER_LABELS",
            "CLUSTER_CENTERS",
            "METRICS",
            "CONFIGURATION",
            "SOLVER_DETAILS",
        ]
    )

    @field_validator("format", mode="before")
    @classmethod
    def normalize_format(cls, value):
        return str(value).upper()
