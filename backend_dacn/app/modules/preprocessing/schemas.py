from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MissingValueStrategy(BaseModel):
    numeric: Literal[
        "mean", "median", "most_frequent", "drop", "constant"
    ] = "median"

    categorical: Literal[
        "most_frequent", "constant", "drop"
    ] = "most_frequent"

    fill_value: Any = None


class OutlierStrategy(BaseModel):
    method: Literal["NONE", "IQR"] = "NONE"
    action: Literal["clip", "remove"] = "clip"
    parameters: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_parameters(self):
        if "action" in self.parameters and self.parameters["action"] in {"clip", "remove"}:
            self.action = self.parameters["action"]
        if self.method == "IQR":
            factor = self.parameters.get(
                "factor",
                self.parameters.get(
                    "threshold",
                    self.parameters.get("multiplier", 1.5),
                ),
            )

            if (
                isinstance(factor, bool)
                or not isinstance(factor, (int, float))
                or factor <= 0
            ):
                raise ValueError(
                    "outlier_strategy.parameters.factor must be greater than 0"
                )
            self.parameters = {**self.parameters, "factor": float(factor)}

        return self


class EncodingConfig(BaseModel):
    method: Literal["ONE_HOT"] = "ONE_HOT"


class ScalingConfig(BaseModel):
    method: Literal["NONE", "MIN_MAX"] = "MIN_MAX"
    feature_range: tuple[float, float] = (0.0, 1.0)

    @model_validator(mode="after")
    def validate_range(self):
        minimum, maximum = self.feature_range

        if minimum >= maximum:
            raise ValueError(
                "feature_range minimum must be less than maximum"
            )

        return self


class PreprocessingConfigCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    selected_features: list[str] = Field(min_length=1)
    excluded_features: list[str] = Field(default_factory=list)

    missing_value_strategy: MissingValueStrategy = Field(
        default_factory=MissingValueStrategy
    )
    outlier_strategy: OutlierStrategy = Field(
        default_factory=OutlierStrategy
    )
    categorical_encoding: EncodingConfig = Field(
        default_factory=EncodingConfig
    )
    scaling: ScalingConfig = Field(default_factory=ScalingConfig)

    include_target: bool = False
    target_column: str | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("name must not be blank")

        return value

    @field_validator("selected_features", "excluded_features")
    @classmethod
    def clean_features(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values]

        if any(not value for value in cleaned):
            raise ValueError("Feature names must not be blank")

        if len(cleaned) != len(set(cleaned)):
            raise ValueError("Feature names must be unique")

        return cleaned

    @field_validator("target_column")
    @classmethod
    def clean_target_column(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None


class PreprocessingRunRequest(BaseModel):
    preprocessing_config_id: str = Field(min_length=1)


class PreprocessingConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    preprocessing_config_id: str
    dataset_id: str
    name: str
    selected_features: list[str]
    excluded_features: list[str] | None
    missing_value_strategy: dict | None
    outlier_strategy: dict | None
    categorical_encoding: str
    normalization_method: str
    normalization_parameters: dict | None = None
    include_target: bool = False
    target_column: str | None = None
