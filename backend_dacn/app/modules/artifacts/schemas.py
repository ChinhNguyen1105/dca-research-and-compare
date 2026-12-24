from pydantic import BaseModel, Field
from typing import Literal

class ArtifactCreate(BaseModel):
    artifact_type: str = Field(min_length=1, max_length=50)
    owner_type: Literal["dataset", "preprocessing_run", "experiment", "comparison_run", "sensitivity_run"]
    owner_id: int = Field(gt=0)
    file_name: str = Field(min_length=1, max_length=255)
    file_format: str = Field(min_length=1, max_length=30)

class ArtifactListItem(BaseModel):
    id: int
    artifact_type: str
    file_name: str
    file_format: str
    file_size: int | None
    created_at: str
