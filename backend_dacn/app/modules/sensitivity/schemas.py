from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator, model_validator

from app.shared.utils.clustering import SUPPORTED_ALGORITHMS, normalize_algorithm_code

SensitivityMetric = Literal[
    "SILHOUETTE",
    "DAVIES_BOULDIN",
    "MSSC",
    "ARI",
    "ACCURACY",
    "PRECISION",
    "RECALL",
    "F1",
    "NOISE_POINTS",
]
AnalysisType = Literal["PARAMETER", "STABILITY"]


class ParameterVariation(BaseModel):
    parameter_name: str = Field(min_length=1, max_length=50)
    values: list[int | float] = Field(min_length=1, max_length=100)

    @field_validator("parameter_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return value.strip().lower()


class SensitivityAnalysisCreate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    dataset_id: str = Field(min_length=1)
    preprocessing_run_id: str | None = None
    analysis_type: AnalysisType = "PARAMETER"
    algorithm: str = "IP_DCA"
    base_configuration: dict[str, Any] = Field(default_factory=dict)
    parameter_name: str | None = None
    parameter_values: list[int | float] | None = Field(default=None, min_length=1, max_length=100)
    parameters: list[ParameterVariation] = Field(default_factory=list, max_length=10)
    n_runs: int = Field(default=1, ge=1, le=100)
    evaluation_metrics: list[SensitivityMetric] = Field(
        default_factory=lambda: ["SILHOUETTE", "DAVIES_BOULDIN", "MSSC"],
        min_length=1,
    )

    @field_validator("algorithm")
    @classmethod
    def validate_algorithm(cls, value: str) -> str:
        code = normalize_algorithm_code(value)
        if code not in SUPPORTED_ALGORITHMS:
            raise ValueError(f"Unsupported algorithm '{value}'. Choose from {list(SUPPORTED_ALGORITHMS)}.")
        return code

    @field_validator("evaluation_metrics")
    @classmethod
    def unique_metrics(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("evaluation_metrics must not contain duplicates")
        return value

    @model_validator(mode="after")
    def validate_design(self):
        if self.analysis_type == "PARAMETER":
            variations = list(self.parameters)
            if self.parameter_name or self.parameter_values is not None:
                if not self.parameter_name or not self.parameter_values:
                    raise ValueError("parameter_name and parameter_values must be supplied together")
                variations.append(
                    ParameterVariation(
                        parameter_name=self.parameter_name,
                        values=self.parameter_values,
                    )
                )
            if not variations:
                raise ValueError("PARAMETER analysis requires parameter_name/parameter_values or parameters")
            names = [item.parameter_name for item in variations]
            if len(names) != len(set(names)):
                raise ValueError("Each parameter may be varied only once")
            self.parameters = variations
        else:
            if self.parameters or self.parameter_name or self.parameter_values is not None:
                raise ValueError("STABILITY analysis cannot include parameter variations")
            if self.n_runs < 2:
                raise ValueError("STABILITY analysis requires n_runs >= 2")
        return self
