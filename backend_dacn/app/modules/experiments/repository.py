from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.modules.experiments.models import Experiment

class ExperimentRepository:
    def __init__(self, session: Session): self.session=session
    def create(self, experiment, config):
        self.session.add(experiment); self.session.flush()
        config.experiment_id=experiment.id
        self.session.add(config); self.session.flush()
        return experiment
    def get(self, experiment_id): return self.session.scalar(select(Experiment).where(Experiment.id==experiment_id))
    def list(self, dataset_id=None, status=None, page=1, page_size=10, algorithm=None, keyword=None, created_from=None, created_to=None):
        stmt=select(Experiment); count=select(func.count()).select_from(Experiment)
        filters=[]
        if dataset_id is not None: filters.append(Experiment.dataset_id==dataset_id)
        if status: filters.append(Experiment.status==status.upper())
        if algorithm: filters.append(Experiment.algorithm_code==algorithm.upper())
        if keyword: filters.append(Experiment.name.ilike(f"%{keyword}%"))
        if created_from: filters.append(Experiment.created_at>=created_from)
        if created_to: filters.append(Experiment.created_at<=created_to)
        if filters: stmt=stmt.where(*filters); count=count.where(*filters)
        total=self.session.scalar(count) or 0
        items=list(self.session.scalars(stmt.order_by(Experiment.created_at.desc(),Experiment.id.desc()).offset((page-1)*page_size).limit(page_size)).all())
        return items,total
