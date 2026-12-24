from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.modules.evaluation.schemas import EvaluationRequest
from app.modules.evaluation.service import EvaluationService
from app.shared.dependencies.common import get_database

router = APIRouter(prefix="/experiments/{experiment_id}/evaluations", tags=["Evaluation"])


def get_service(db: Session = Depends(get_database)):
    return EvaluationService(db)


ServiceDep = Annotated[EvaluationService, Depends(get_service)]


@router.post("")
def evaluate(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    return {"success": True, "data": service.evaluate(experiment_id, payload)}


@router.get("")
def get_report(experiment_id: str, service: ServiceDep):
    return {"success": True, "data": service.report(experiment_id)}


@router.post("/silhouette")
def silhouette(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    payload.metrics = ["SILHOUETTE"]
    return {"success": True, "data": service.evaluate(experiment_id, payload)}


@router.post("/ari")
def ari(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    payload.metrics = ["ARI"]
    return {"success": True, "data": service.evaluate(experiment_id, payload)}


@router.post("/mssc")
def mssc(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    payload.metrics = ["MSSC"]
    result = service.evaluate(experiment_id, payload)
    return {"success": True, "data": {"mssc": result["metrics"].get("mssc")}}


@router.post("/davies-bouldin")
def davies_bouldin(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    payload.metrics = ["DAVIES_BOULDIN"]
    result = service.evaluate(experiment_id, payload)
    return {"success": True, "data": {"davies_bouldin_index": result["metrics"].get("davies_bouldin_index")}}


@router.post("/supervised")
def supervised_metrics(experiment_id: str, payload: EvaluationRequest, service: ServiceDep):
    payload.metrics = ["ARI", "ACCURACY", "PRECISION", "RECALL", "F1"]
    return {"success": True, "data": service.evaluate(experiment_id, payload)}
