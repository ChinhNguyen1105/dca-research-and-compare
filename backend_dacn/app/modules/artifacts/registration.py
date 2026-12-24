from pathlib import Path
from sqlalchemy import select
from app.modules.artifacts.models import Artifact
from app.modules.artifacts.service import OWNER_COLUMNS, OWNER_MODELS
from app.storage.local_storage import LocalStorage
from app.core.exceptions import BusinessRuleError, ResourceNotFoundError


def register_managed_artifact(db, owner_type: str, owner_id: int, source_path: str | Path, artifact_type: str):
    """Register an already-created file after validating its owner and managed path."""
    if owner_type not in OWNER_COLUMNS:
        raise BusinessRuleError(f"Unsupported artifact owner type: {owner_type}")
    if db.get(OWNER_MODELS[owner_type], owner_id) is None:
        raise ResourceNotFoundError(f"Artifact owner ({owner_type})", owner_id)
    path = Path(source_path).resolve()
    storage = LocalStorage()
    # Background workers and tests may provide temporary/non-managed outputs.
    # Such files are deliberately not registered as managed artifacts.
    if not storage.exists(path):
        return None
    existing = db.scalar(select(Artifact.id).where(
        getattr(Artifact, OWNER_COLUMNS[owner_type]) == owner_id,
        Artifact.file_path == str(path),
    ))
    if existing:
        return db.get(Artifact, existing)
    record = Artifact(
        **{OWNER_COLUMNS[owner_type]: owner_id},
        artifact_type=artifact_type.upper(),
        file_name=path.name,
        file_path=str(path),
        file_format=path.suffix.lstrip(".").lower() or "bin",
        file_size=path.stat().st_size,
    )
    db.add(record)
    db.flush()
    return record
