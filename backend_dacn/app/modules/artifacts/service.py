from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.exceptions import ResourceNotFoundError, BusinessRuleError
from app.modules.artifacts.models import Artifact
from app.modules.datasets.models import Dataset
from app.modules.preprocessing.models import PreprocessingRun
from app.modules.experiments.models import Experiment
from app.modules.comparison.models import ComparisonRun
from app.modules.sensitivity.models import SensitivityRun
from app.storage.local_storage import LocalStorage

OWNER_COLUMNS = {
    "dataset": "dataset_id",
    "preprocessing_run": "preprocessing_run_id",
    "experiment": "experiment_id",
    "comparison_run": "comparison_run_id",
    "sensitivity_run": "sensitivity_run_id",
}
OWNER_MODELS = {
    "dataset": Dataset, "preprocessing_run": PreprocessingRun,
    "experiment": Experiment,
    "comparison_run": ComparisonRun, "sensitivity_run": SensitivityRun,
}

class ArtifactService:
    def __init__(self, db: Session):
        self.db = db
        self.storage = LocalStorage()

    def list_artifacts(self, artifact_type=None, owner_type=None, owner_id=None, page=1, page_size=20):
        stmt = select(Artifact)
        if artifact_type:
            stmt = stmt.where(Artifact.artifact_type == artifact_type.upper())
        if owner_type:
            if owner_type not in OWNER_COLUMNS:
                raise BusinessRuleError("Unsupported artifact owner type.")
            if owner_id is None:
                raise BusinessRuleError("owner_id is required when owner_type is supplied.")
            stmt = stmt.where(getattr(Artifact, OWNER_COLUMNS[owner_type]) == owner_id)
        elif owner_id is not None:
            raise BusinessRuleError("owner_type is required when owner_id is supplied.")
        stmt = stmt.order_by(Artifact.created_at.desc(), Artifact.id.desc()).offset((page-1)*page_size).limit(page_size)
        rows = self.db.scalars(stmt).all()
        return [self._metadata(row) for row in rows]

    def get(self, artifact_id: int):
        item = self.db.get(Artifact, artifact_id)
        if not item:
            raise ResourceNotFoundError(message="Artifact not found.")
        owner = next(((kind, getattr(item, col)) for kind, col in OWNER_COLUMNS.items() if getattr(item, col) is not None), None)
        if owner is None or self.db.get(OWNER_MODELS[owner[0]], owner[1]) is None:
            raise ResourceNotFoundError(message="Artifact owner no longer exists.")
        return item

    def get_file(self, artifact_id: int):
        item = self.get(artifact_id)
        if not self.storage.exists(item.file_path):
            raise ResourceNotFoundError(message="Artifact file is missing from managed storage.")
        return item

    def register(self, payload, source_path: str):
        if payload.owner_type not in OWNER_MODELS:
            raise BusinessRuleError("Unsupported artifact owner type.")
        owner = self.db.get(OWNER_MODELS[payload.owner_type], payload.owner_id)
        if not owner:
            raise ResourceNotFoundError(message="Artifact owner not found.")
        path = Path(source_path).resolve()
        if not self.storage.exists(path):
            raise BusinessRuleError("Artifact file must exist inside configured storage.")
        record = Artifact(
            **{OWNER_COLUMNS[payload.owner_type]: payload.owner_id},
            artifact_type=payload.artifact_type.upper(),
            file_name=payload.file_name,
            file_path=str(path),
            file_format=payload.file_format.lower(),
            file_size=path.stat().st_size,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self._metadata(record)

    def delete(self, artifact_id: int):
        item = self.get(artifact_id)
        if item.experiment_id is not None:
            active = self.db.scalar(select(Experiment.id).where(
                Experiment.id == item.experiment_id,
                Experiment.status.in_(["PENDING", "QUEUED", "RUNNING", "CANCELLING"])
            ).limit(1))
            if active:
                raise BusinessRuleError("Artifacts belonging to an active experiment cannot be deleted.")
        if item.preprocessing_run_id is not None:
            run = self.db.get(PreprocessingRun, item.preprocessing_run_id)
            if run and run.status in {"PENDING", "RUNNING"}:
                raise BusinessRuleError("Artifacts belonging to an active preprocessing run cannot be deleted.")
        if item.comparison_run_id is not None:
            run = self.db.get(ComparisonRun, item.comparison_run_id)
            if run and run.status in {"PENDING", "RUNNING"}:
                raise BusinessRuleError("Artifacts belonging to an active comparison run cannot be deleted.")
        if item.sensitivity_run_id is not None:
            run = self.db.get(SensitivityRun, item.sensitivity_run_id)
            if run and run.status in {"PENDING", "RUNNING"}:
                raise BusinessRuleError("Artifacts belonging to an active sensitivity run cannot be deleted.")
        artifact_id = item.id
        try:
            if self.storage.exists(item.file_path):
                self.storage.delete(item.file_path)
            self.db.delete(item)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return {"artifact_id": artifact_id, "deleted": True}

    @staticmethod
    def _metadata(item):
        import mimetypes
        return {
            "artifact_id": item.id, "artifact_type": item.artifact_type,
            "file_name": item.file_name, "file_format": item.file_format,
            "mime_type": mimetypes.guess_type(item.file_name)[0] or "application/octet-stream",
            "size_bytes": item.file_size, "created_at": item.created_at.isoformat() if item.created_at else None,
            "owner": next(({"type": kind, "id": getattr(item, col)} for kind, col in OWNER_COLUMNS.items() if getattr(item, col) is not None), None),
        }
