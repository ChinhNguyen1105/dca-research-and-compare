from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DatasetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    name: str
    file_size: int
    row_count: int | None = None
    column_count: int | None = None
    status: str
    created_at: datetime


class DatasetDetailSchema(DatasetSchema):
    has_header: bool
    delimiter: str
    encoding: str
    target_column: str | None = None
    description: str | None = None


class DatasetUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = None
    target_column: str | None = None


class DatasetValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_column: str | None = None
    check_duplicates: bool = True
    check_missing_values: bool = True
    check_invalid_values: bool = True


class DatasetValidationReportSchema(BaseModel):
    id: int
    error_count: int
    warning_count: int
    errors: list[Any] = Field(default_factory=list)
    warnings: list[Any] = Field(default_factory=list)
    missing_values: Any = None
    duplicate_rows: int | None = None


class DatasetColumnSchema(BaseModel):
    column_name: str
    is_target: bool
    missing_count: int
    unique_count: int


class DatasetValidationResponse(BaseModel):
    dataset_id: str
    status: str
    is_valid: bool
    row_count: int | None = None
    column_count: int | None = None
    validation_report: DatasetValidationReportSchema
    columns: list[DatasetColumnSchema]


class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    columns: list[str]
    rows: list[list[Any]]
    total_rows: int
    limit: int
    offset: int


class DatasetPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=10, ge=1)
    offset: int = Field(default=0, ge=0)
    columns: str = "All"


class DatasetFromUrlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=8)
    name: str | None = Field(default=None, max_length=255)
    has_header: bool | None = True
    delimiter: str = ","
    encoding: str = "utf-8"
    target_column: str | None = None
    description: str | None = None
