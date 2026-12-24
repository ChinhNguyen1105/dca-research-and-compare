from math import ceil
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.modules.comparison.schemas import AlgorithmComparisonCreate, BenchmarkSuiteRequest
from app.modules.comparison.service import AlgorithmComparisonService
from app.shared.dependencies.common import get_database

router = APIRouter(tags=["Algorithm Comparison"])


def get_service(db: Session = Depends(get_database)):
    return AlgorithmComparisonService(db)


ServiceDep = Annotated[AlgorithmComparisonService, Depends(get_service)]


@router.get("/comparison-algorithms")
def list_comparison_algorithms(service: ServiceDep):
    return {"success": True, "data": service.algorithms()}


@router.post("/algorithm-comparisons/benchmark-suite")
def run_benchmark_suite(payload: BenchmarkSuiteRequest, service: ServiceDep):
    return {"success": True, "data": service.run_benchmark_suite(payload)}


@router.get("/algorithm-comparisons/benchmark-suite/{benchmark_id}/{filename}")
def download_benchmark_artifact(benchmark_id: str, filename: str):
    if not benchmark_id.startswith("bench_") or "/" in filename or "\\" in filename or ".." in filename:
        raise ResourceNotFoundError("Benchmark artifact", filename)
    path = (settings.storage_path / "comparisons" / benchmark_id / filename).resolve()
    if not path.is_file():
        raise ResourceNotFoundError("Benchmark artifact", filename)
    return FileResponse(path, filename=path.name)


@router.post("/algorithm-comparisons", status_code=status.HTTP_202_ACCEPTED)
def create_algorithm_comparison(
    payload: AlgorithmComparisonCreate,
    background_tasks: BackgroundTasks,
    service: ServiceDep,
):
    item = service.create(payload)
    background_tasks.add_task(AlgorithmComparisonService.run_background, item.id)
    return {
        "success": True,
        "message": "Algorithm comparison accepted for execution.",
        "data": {"comparison_id": service.public_id(item.id), "status": item.status},
    }


@router.get("/algorithm-comparisons")
def list_algorithm_comparisons(
    service: ServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    comparison_status: str | None = Query(None, alias="status"),
    dataset_id: str | None = Query(None),
):
    rows, total = service.list(page, page_size, comparison_status, dataset_id)
    return {
        "success": True,
        "data": [service.serialize(x, include_runs=False) for x in rows],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": ceil(total / page_size) if total else 0,
        },
    }


@router.get("/algorithm-comparisons/{comparison_id}")
def get_algorithm_comparison(comparison_id: str, service: ServiceDep):
    return {"success": True, "data": service.serialize(service.get(comparison_id))}


@router.get("/algorithm-comparisons/{comparison_id}/progress")
def get_algorithm_comparison_progress(comparison_id: str, service: ServiceDep):
    item = service.get(comparison_id)
    return {
        "success": True,
        "data": {
            "comparison_id": service.public_id(item.id),
            "status": item.status,
            "progress": item.progress_percentage,
            "completed_runs": sum(r.status in ("COMPLETED", "FAILED") for r in item.runs),
            "total_runs": len(item.runs),
            "error_message": item.error_message,
        },
    }


@router.post("/algorithm-comparisons/{comparison_id}/cancel")
def cancel_algorithm_comparison(comparison_id: str, service: ServiceDep):
    return {"success": True, "data": service.serialize(service.cancel(comparison_id))}


@router.get("/algorithm-comparisons/{comparison_id}/results")
def get_algorithm_comparison_results(comparison_id: str, service: ServiceDep):
    item = service.get(comparison_id)
    if item.status not in ("COMPLETED", "FAILED", "CANCELLED"):
        return {
            "success": True,
            "data": {"comparison_id": service.public_id(item.id), "status": item.status, "results": []},
        }
    return {
        "success": True,
        "data": {
            "comparison_id": service.public_id(item.id),
            "status": item.status,
            "results": [
                {
                    "algorithm_code": r.algorithm_code,
                    "n_clusters": item.n_clusters,
                    "clusters_found": (r.metrics or {}).get("CLUSTERS_FOUND"),
                    "status": r.status,
                    "silhouette_score": (r.metrics or {}).get("SILHOUETTE"),
                    "davies_bouldin_index": (r.metrics or {}).get("DAVIES_BOULDIN"),
                    "mssc": (r.metrics or {}).get("MSSC"),
                    "objective_value": (r.metrics or {}).get("OBJECTIVE_VALUE"),
                    "ari": (r.metrics or {}).get("ARI"),
                    "ari_score": (r.metrics or {}).get("ARI"),
                    "accuracy_percent": (r.metrics or {}).get("ACCURACY"),
                    "precision_macro_percent": (r.metrics or {}).get("PRECISION"),
                    "recall_macro_percent": (r.metrics or {}).get("RECALL"),
                    "f1_macro_percent": (r.metrics or {}).get("F1"),
                    "noise_points": (r.metrics or {}).get("NOISE_POINTS", 0),
                    "iterations": (r.metrics or {}).get("ITERATIONS"),
                    "runtime_seconds": r.runtime_seconds,
                    "solver_details": (r.metrics or {}).get("SOLVER_DETAILS"),
                    "metrics": r.metrics,
                    "error_message": r.error_message,
                }
                for r in item.runs
            ],
        },
    }
