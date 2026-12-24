import pytest
from app.modules.experiments.schemas import ExperimentCreate
from app.modules.experiments.service import ExperimentService
from app.core.exceptions import ResourceNotFoundError, BusinessRuleError
from app.modules.experiments.models import Experiment

def test_create_experiment_persists_config(db_session):
    service=ExperimentService(db_session)
    item=service.create(ExperimentCreate(dataset_id="ds_1",n_clusters=2,parameters={"n_init":1,"max_iter":5}))
    assert item.id==1
    assert item.status==Experiment.STATUS_PENDING
    assert item.config.parameters["n_init"]==1

def test_unknown_dataset_rejected(db_session):
    with pytest.raises(ResourceNotFoundError):
        ExperimentService(db_session).create(ExperimentCreate(dataset_id="ds_999",n_clusters=2))

def test_invalid_public_id_rejected(db_session):
    with pytest.raises(ResourceNotFoundError):
        ExperimentService(db_session).get("invalid")
