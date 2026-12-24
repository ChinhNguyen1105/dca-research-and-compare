from datetime import datetime
from math import ceil
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceConflictError
from app.modules.experiments.models import Experiment
from app.modules.experiments.schemas import (
    ExperimentCompareRequest,
    ExperimentCreate,
    ExperimentExportRequest,
    ExperimentUpdate,
)
from app.modules.experiments.service import ExperimentService
from app.shared.dependencies.common import get_database

router = APIRouter(prefix="/experiments", tags=["Experiments"])


def get_service(db: Session = Depends(get_database)):
    return ExperimentService(db)


ServiceDep = Annotated[ExperimentService, Depends(get_service)]


def data(item: Experiment):
    cfg = item.config
    return {
        "experiment_id": f"exp_{item.id}",
        "name": item.name,
        "description": item.description,
        "dataset_id": f"ds_{item.dataset_id}",
        "preprocessing_run_id": f"pr_{item.preprocessing_run_id}" if item.preprocessing_run_id else None,
        "algorithm": item.algorithm_code,
        "algorithm_code": item.algorithm_code,
        "status": item.status,
        "progress": item.progress_percentage,
        "started_at": item.started_at,
        "completed_at": item.completed_at,
        "runtime_seconds": item.runtime_seconds,
        "error_message": item.error_message,
        "configuration": (
            {"n_clusters": cfg.n_clusters, **(cfg.parameters or {}), "random_state": cfg.random_state}
            if cfg
            else None
        ),
        "config": (
            {"n_clusters": cfg.n_clusters, "parameters": cfg.parameters, "random_state": cfg.random_state}
            if cfg
            else None
        ),
        "created_at": item.created_at,
    }


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def create_experiment(payload: ExperimentCreate, background_tasks: BackgroundTasks, service: ServiceDep):
    item = service.create(payload)
    background_tasks.add_task(ExperimentService.run_background, item.id)
    return {"success": True, "message": "Experiment accepted for execution.", "data": data(item)}


@router.get("")
def list_experiments(
    service: ServiceDep,
    dataset_id: str | None = None,
    experiment_status: str | None = Query(default=None, alias="status"),
    algorithm: str | None = None,
    keyword: str | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    items, total = service.list(dataset_id, experiment_status, page, page_size, algorithm, keyword, created_from, created_to)
    return {
        "success": True,
        "data": [data(item) for item in items],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": ceil(total / page_size) if total else 0,
        },
    }


@router.post("/compare")
def compare_experiments(payload: ExperimentCompareRequest, service: ServiceDep):
    return {"success": True, "data": service.compare(payload.experiment_ids, [m.upper() for m in payload.metrics])}


@router.get("/{experiment_id}")
def get_experiment(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": data(service.get(experiment_id))}


@router.get("/{experiment_id}/progress")
def get_progress(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.progress(experiment_id)}


@router.get("/{experiment_id}/initializations")
def get_initializations(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.initializations(experiment_id)}


@router.get("/{experiment_id}/execution-logs")
def get_execution_logs(
    experiment_id: str,
    service: ServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
):
    return {"success": True, "data": service.execution_logs(experiment_id, page, page_size)}


@router.get("/{experiment_id}/convergence")
def get_convergence_history(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.convergence(experiment_id)}


@router.get("/{experiment_id}/feature-weights")
def get_feature_weights(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.feature_weights(experiment_id)}


@router.get("/{experiment_id}/visualizations/centroid-profile")
def get_centroid_profile(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.centroid_profile(experiment_id)}


@router.get("/{experiment_id}/visualizations/cluster-sizes")
def get_cluster_sizes(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.cluster_sizes(experiment_id)}


@router.get("/{experiment_id}/assignments")
def get_experiment_assignments(
    experiment_id: str,
    service: ServiceDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    cluster_label: int | None = Query(default=None),
):
    return {
        "success": True,
        **service.assignments(
            experiment_id=experiment_id,
            page=page,
            page_size=page_size,
            cluster_label=cluster_label,
        ),
    }


@router.get("/{experiment_id}/results")
def get_results(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.result(experiment_id)}


@router.post("/{experiment_id}/exports", status_code=status.HTTP_202_ACCEPTED)
def export_results(
    experiment_id: str,
    payload: ExperimentExportRequest,
    background_tasks: BackgroundTasks,
    service: ServiceDep,
):
    item = service.get(experiment_id)
    if item.status != Experiment.STATUS_COMPLETED or item.result is None:
        raise ResourceConflictError("Only completed experiments can be exported.", error_code="EXPERIMENT_NOT_COMPLETED")
    export_id = f"art_export_{item.id}_{uuid4().hex[:12]}"
    background_tasks.add_task(ExperimentService.export_background, item.id, payload.format, payload.include)
    return {
        "success": True,
        "data": {"export_id": export_id, "status": "PENDING", "supported_formats": ["CSV", "JSON"]},
    }


@router.post("/{experiment_id}/cancel")
def cancel_experiment(experiment_id: str, service: ServiceDep):
    item = service.cancel(experiment_id)
    return {"success": True, "message": "Cancellation request accepted", "data": data(item)}


@router.patch("/{experiment_id}")
def update_experiment(experiment_id: str, payload: ExperimentUpdate, service: ServiceDep):
    item = service.update(experiment_id, **payload.model_dump(exclude_unset=True))
    return {"success": True, "data": data(item)}


@router.delete("/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_experiment(experiment_id: str, service: ServiceDep):
    service.delete(experiment_id)
    return Response(status_code=204)
