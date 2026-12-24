from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Query,
    status,
)
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.modules.preprocessing.models import (
    PreprocessingConfig,
    PreprocessingRun,
)
from app.modules.preprocessing.schemas import (
    PreprocessingConfigCreate,
    PreprocessingRunRequest,
)
from app.modules.preprocessing.service import PreprocessingService
from app.shared.dependencies.common import get_database


router = APIRouter(tags=["Preprocessing"])


def get_service(
    db: Session = Depends(get_database),
) -> PreprocessingService:
    return PreprocessingService(db)


ServiceDep = Annotated[
    PreprocessingService,
    Depends(get_service),
]


def _config_data(item: PreprocessingConfig) -> dict:
    scaling_params = item.normalization_parameters or {"feature_range": [0.0, 1.0]}
    return {
        "preprocessing_config_id": f"pc_{item.id}",
        "dataset_id": f"ds_{item.dataset_id}",
        "name": item.name,
        "selected_features": item.selected_features,
        "excluded_features": item.excluded_features,
        "missing_value_strategy": item.missing_value_strategy,
        "outlier_strategy": item.outlier_strategy,
        "categorical_encoding": {"method": item.categorical_encoding},
        "categorical_encoding_method": item.categorical_encoding,
        "normalization_method": item.normalization_method,
        "normalization_parameters": item.normalization_parameters,
        "scaling": {
            "method": item.normalization_method,
            **scaling_params,
        },
        "include_target": item.include_target,
        "target_column": item.target_column,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def _run_data(run: PreprocessingRun) -> dict:
    summary = run.processing_summary or {}

    return {
        "preprocessing_run_id": f"pr_{run.id}",
        "run_id": f"pr_{run.id}",
        "dataset_id": f"ds_{run.dataset_id}",
        "preprocessing_config_id": f"pc_{run.config_id}",
        "status": run.status,
        "input_rows": summary.get("input_rows"),
        "output_rows": run.rows_processed,
        "input_features": summary.get("input_features"),
        "output_features": run.features_processed,
        "feature_names": summary.get("feature_names", []),
        "processing_summary": summary,
        "error_message": run.error_message,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
    }


# ------------------------------------------------------------
# Features
# ------------------------------------------------------------
@router.get("/datasets/{dataset_id}/features")
def get_features(
    dataset_id: str,
    service: ServiceDep,
):
    return {
        "success": True,
        "data": service.get_features(dataset_id),
    }


# ------------------------------------------------------------
# Configuration CRUD
# ------------------------------------------------------------
@router.post(
    "/datasets/{dataset_id}/preprocessing-configs",
    status_code=status.HTTP_201_CREATED,
)
def create_config(
    dataset_id: str,
    payload: PreprocessingConfigCreate,
    service: ServiceDep,
):
    item = service.create_config(
        dataset_id,
        payload,
    )

    return {
        "success": True,
        "data": {
            "preprocessing_config_id": f"pc_{item.id}",
            "dataset_id": f"ds_{item.dataset_id}",
            "name": item.name,
        },
    }


@router.get("/datasets/{dataset_id}/preprocessing-configs")
def list_configs(
    dataset_id: str,
    service: ServiceDep,
):
    items = service.list_configs(dataset_id)

    return {
        "success": True,
        "data": [
            _config_data(item)
            for item in items
        ],
    }


@router.get("/preprocessing-configs/{config_id}")
def get_config(
    config_id: str,
    service: ServiceDep,
):
    item = service.get_config(config_id)

    return {
        "success": True,
        "data": _config_data(item),
    }


@router.put("/preprocessing-configs/{config_id}")
def update_config(
    config_id: str,
    payload: PreprocessingConfigCreate,
    service: ServiceDep,
):
    item = service.update_config(
        config_id,
        payload,
    )

    return {
        "success": True,
        "data": _config_data(item),
    }


@router.delete(
    "/preprocessing-configs/{config_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_config(
    config_id: str,
    service: ServiceDep,
):
    service.delete_config(config_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )


# ------------------------------------------------------------
# Preprocessing execution
# ------------------------------------------------------------
@router.get("/datasets/{dataset_id}/preprocessing-runs")
def list_preprocessing_runs(
    dataset_id: str,
    service: ServiceDep,
):
    runs = service.list_runs(dataset_id)

    return {
        "success": True,
        "data": [_run_data(run) for run in runs],
    }


@router.post(
    "/datasets/{dataset_id}/preprocessing-runs",
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_preprocessing(
    dataset_id: str,
    payload: PreprocessingRunRequest,
    background_tasks: BackgroundTasks,
    service: ServiceDep,
):
    run = service.create_run(
        dataset_id,
        payload.preprocessing_config_id,
    )

    background_tasks.add_task(
        PreprocessingService.run_background,
        run.id,
    )

    return {
        "success": True,
        "data": {
            "preprocessing_run_id": f"pr_{run.id}",
            "status": run.status,
        },
    }


# ------------------------------------------------------------
# Run monitoring
# ------------------------------------------------------------
@router.get("/preprocessing-runs/{run_id}")
def get_run(
    run_id: str,
    service: ServiceDep,
):
    run = service.get_run(run_id)

    return {
        "success": True,
        "data": _run_data(run),
    }


# ------------------------------------------------------------
# Preview processed dataset
# ------------------------------------------------------------
@router.get("/preprocessing-runs/{run_id}/preview")
def preview_run(
    run_id: str,
    service: ServiceDep,
    limit: Annotated[int, Query(ge=1, le=500)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    data = service.preview_run(
        run_id,
        limit=limit,
        offset=offset,
    )

    return {
        "success": True,
        "data": data,
    }
