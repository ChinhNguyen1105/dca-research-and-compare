from app.modules.datasets.models import Dataset
from app.modules.sensitivity.schemas import SensitivityAnalysisCreate
from app.modules.sensitivity.service import SensitivityAnalysisService
from app.modules.sensitivity.models import SensitivityRun


def test_create_parameter_sweep_persists_one_run_per_value_and_repetition(db_session):
    dataset = db_session.get(Dataset, 1)
    service = SensitivityAnalysisService(db_session)
    payload = SensitivityAnalysisCreate(
        name="t sensitivity",
        dataset_id="ds_1",
        analysis_type="PARAMETER",
        base_configuration={"n_clusters": 2, "n_init": 1},
        parameter_name="t",
        parameter_values=[1, 5, 10],
        n_runs=2,
        evaluation_metrics=["MSSC", "SILHOUETTE"],
    )

    analysis = service.create(payload)

    assert analysis.dataset_id == dataset.id
    assert analysis.status == "PENDING"
    assert len(analysis.runs) == 6
    assert {run.parameter_values["t"] for run in analysis.runs} == {1, 5, 10}
    assert [run.random_seed for run in analysis.runs[:2]] == [42, 43]


def test_create_initialization_analysis_persists_supported_methods(db_session):
    service = SensitivityAnalysisService(db_session)
    payload = SensitivityAnalysisCreate(
        name="initialization comparison",
        dataset_id="ds_1",
        analysis_type="INITIALIZATION",
        base_configuration={"n_clusters": 2, "n_init": 1},
        initialization_methods=["KMEANS_PLUS_PLUS", "VNS"],
        n_runs=3,
        evaluation_metrics=["MSSC"],
    )

    analysis = service.create(payload)

    assert len(analysis.runs) == 6
    assert {run.initialization_method for run in analysis.runs} == {"KMEANS_PLUS_PLUS", "VNS"}
    assert all(run.status == SensitivityRun.STATUS_PENDING for run in analysis.runs)
