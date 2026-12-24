from typing import Annotated
from fastapi import APIRouter, Depends
from app.modules.algorithm_documentation.service import AlgorithmDocumentationService

router = APIRouter(prefix="/algorithms", tags=["Algorithm Documentation"])

def get_service(): return AlgorithmDocumentationService()
ServiceDep = Annotated[AlgorithmDocumentationService, Depends(get_service)]

@router.get("")
def list_algorithms(service: ServiceDep):
    return {"success": True, "data": service.list_algorithms()}

@router.get("/{algorithm_code}/documentation")
def get_documentation(algorithm_code: str, service: ServiceDep):
    return {"success": True, "data": service.documentation(algorithm_code)}

@router.get("/{algorithm_code}/objective-function")
def get_objective_function(algorithm_code: str, service: ServiceDep):
    return {"success": True, "data": service.objective_function(algorithm_code)}

@router.get("/{algorithm_code}/update-process")
def get_update_process(algorithm_code: str, service: ServiceDep):
    return {"success": True, "data": service.update_process(algorithm_code)}

@router.get("/{algorithm_code}/parameters")
def get_parameters(algorithm_code: str, service: ServiceDep):
    return {"success": True, "data": service.parameters(algorithm_code)}
