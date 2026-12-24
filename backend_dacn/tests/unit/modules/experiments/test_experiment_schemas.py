import pytest
from pydantic import ValidationError
from app.modules.experiments.schemas import ExperimentCreate

def test_valid_experiment_config():
    payload=ExperimentCreate(dataset_id="ds_1",n_clusters=2,parameters={"n_init":1,"max_iter":5})
    assert payload.algorithm_code=="IP_DCA"
    assert payload.parameters["n_init"]==1

@pytest.mark.parametrize("params",[
    {"t":0},{"max_iter":0},{"tol":0},{"n_init":0},{"unexpected":1}
])
def test_rejects_invalid_parameters(params):
    with pytest.raises(ValidationError):
        ExperimentCreate(dataset_id="ds_1",n_clusters=2,parameters=params)

def test_rejects_unsupported_algorithm():
    with pytest.raises(ValidationError):
        ExperimentCreate(dataset_id="ds_1",algorithm_code="KMEANS",n_clusters=2)
