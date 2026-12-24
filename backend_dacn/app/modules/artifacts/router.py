from typing import Annotated
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.shared.dependencies.common import get_database
from app.modules.artifacts.service import ArtifactService

router = APIRouter(prefix="/artifacts", tags=["Artifacts"])

def service(db: Session = Depends(get_database)):
    return ArtifactService(db)

ServiceDep = Annotated[ArtifactService, Depends(service)]

@router.get("")
def list_artifacts(svc: ServiceDep, artifact_type: str | None = None,
                   owner_type: str | None = None, owner_id: int | None = None,
                   page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    return {"success": True, "data": svc.list_artifacts(artifact_type, owner_type, owner_id, page, page_size)}

@router.get("/{artifact_id}")
def get_artifact(artifact_id: int, svc: ServiceDep):
    return {"success": True, "data": svc._metadata(svc.get(artifact_id))}

@router.get("/{artifact_id}/download")
def download_artifact(artifact_id: int, svc: ServiceDep):
    item = svc.get_file(artifact_id)
    return FileResponse(item.file_path, filename=item.file_name, media_type=svc._metadata(item)["mime_type"])

@router.delete("/{artifact_id}")
def delete_artifact(artifact_id: int, svc: ServiceDep):
    return {"success": True, "data": svc.delete(artifact_id)}
