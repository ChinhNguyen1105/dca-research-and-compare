from math import ceil
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.shared.dependencies.common import get_database
from app.modules.sensitivity.schemas import SensitivityAnalysisCreate
from app.modules.sensitivity.service import SensitivityAnalysisService

router = APIRouter(tags=["Sensitivity Analysis"])


def get_service(db: Session = Depends(get_database)):
    return SensitivityAnalysisService(db)


ServiceDep = Annotated[SensitivityAnalysisService, Depends(get_service)]


@router.post("/sensitivity-analyses", status_code=status.HTTP_202_ACCEPTED)
def create_sensitivity_analysis(
    payload: SensitivityAnalysisCreate,
    background_tasks: BackgroundTasks,
    service: ServiceDep,
):
    item = service.create(payload)
    background_tasks.add_task(SensitivityAnalysisService.run_background, item.id)
    return {"success": True, "data": {"analysis_id": service.public_id(item.id), "status": item.status}}


@router.get("/sensitivity-analyses")
def list_sensitivity_analyses(
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    analysis_status: str | None = Query(None, alias="status"),
    dataset_id: str | None = Query(None),
):
    rows, total = service.list(page, page_size, analysis_status, dataset_id)
    return {
        "success": True,
        "data": [service.serialize(row) for row in rows],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": ceil(total / page_size) if total else 0,
        },
    }


@router.get("/sensitivity-analyses/{analysis_id}")
def get_sensitivity_analysis(analysis_id: str, service: ServiceDep):
    return {"success": True, "data": service.serialize(service.get(analysis_id), include_runs=True)}


@router.get("/sensitivity-analyses/{analysis_id}/progress")
def get_sensitivity_analysis_progress(analysis_id: str, service: ServiceDep):
    item = service.get(analysis_id)
    return {
        "success": True,
        "data": {
            "analysis_id": service.public_id(item.id),
            "status": item.status,
            "progress": item.progress_percentage,
            "completed_runs": sum(run.status in ("COMPLETED", "FAILED", "CANCELLED") for run in item.runs),
            "total_runs": len(item.runs),
            "error_message": item.error_message,
        },
    }


@router.post("/sensitivity-analyses/{analysis_id}/cancel")
def cancel_sensitivity_analysis(analysis_id: str, service: ServiceDep):
    return {"success": True, "data": service.serialize(service.cancel(analysis_id), include_runs=True)}


@router.get("/sensitivity-analyses/{analysis_id}/results")
def get_sensitivity_analysis_results(analysis_id: str, service: ServiceDep):
    return {"success": True, "data": service.results(analysis_id)}


@router.get("/sensitivity-analyses/{analysis_id}/chart")
def get_sensitivity_analysis_chart(
    analysis_id: str,
    service: ServiceDep,
    metric: str = Query(..., min_length=1),
    group_by: str | None = Query(None),
):
    return {"success": True, "data": service.chart(analysis_id, metric, group_by)}
