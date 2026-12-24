from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.modules.preprocessing.models import PreprocessingConfig, PreprocessingRun


class PreprocessingRepository:
    def __init__(self, session: Session):
        self.session = session

    def create_config(self, **values) -> PreprocessingConfig:
        item = PreprocessingConfig(**values)
        self.session.add(item)
        self.session.flush()
        self.session.refresh(item)
        return item

    def get_config(self, config_id: int) -> PreprocessingConfig | None:
        return self.session.scalar(select(PreprocessingConfig).where(PreprocessingConfig.id == config_id))

    def list_configs(self, dataset_id: int) -> list[PreprocessingConfig]:
        stmt = select(PreprocessingConfig).where(PreprocessingConfig.dataset_id == dataset_id).order_by(PreprocessingConfig.created_at.desc(), PreprocessingConfig.id.desc())
        return list(self.session.scalars(stmt).all())

    def create_run(self, **values) -> PreprocessingRun:
        item = PreprocessingRun(**values)
        self.session.add(item)
        self.session.flush()
        self.session.refresh(item)
        return item

    def get_run(self, run_id: int) -> PreprocessingRun | None:
        return self.session.scalar(select(PreprocessingRun).where(PreprocessingRun.id == run_id))

    def list_runs(self, dataset_id: int) -> list[PreprocessingRun]:
        stmt = (
            select(PreprocessingRun)
            .where(PreprocessingRun.dataset_id == dataset_id)
            .order_by(PreprocessingRun.id.desc())
        )
        return list(self.session.scalars(stmt).all())

    def has_active_runs(self, config_id: int) -> bool:
        stmt = select(func.count()).select_from(PreprocessingRun).where(
            PreprocessingRun.config_id == config_id,
            PreprocessingRun.status.in_([PreprocessingRun.STATUS_PENDING, PreprocessingRun.STATUS_RUNNING]),
        )
        return bool(self.session.scalar(stmt))

    def has_runs(self, config_id: int) -> bool:
        stmt = select(func.count()).select_from(PreprocessingRun).where(PreprocessingRun.config_id == config_id)
        return bool(self.session.scalar(stmt))
