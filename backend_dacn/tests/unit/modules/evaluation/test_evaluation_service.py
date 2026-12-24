from app.modules.evaluation.schemas import EvaluationRequest
from app.modules.evaluation.service import EvaluationService
from app.modules.evaluation.models import ExperimentMetric


def test_evaluate_persists_requested_metrics(evaluation_context):
    db, exp=evaluation_context
    report=EvaluationService(db).evaluate("exp_1",EvaluationRequest(metrics=["SILHOUETTE","ARI","MSSC","HARD_MSSC","DAVIES_BOULDIN"],sample_size=6))
    assert report["metrics"]["silhouette_score"] is not None
    assert report["metrics"]["ari_score"] == 1.0
    assert report["metrics"]["mssc"] == 0.05
    assert report["metrics"]["hard_mssc"] >= 0
    assert report["metrics"]["davies_bouldin_index"] is not None
    assert db.query(ExperimentMetric).filter_by(experiment_id=1).count()==5


def test_evaluation_report_reads_persisted_values(evaluation_context):
    db, exp=evaluation_context
    service=EvaluationService(db)
    service.evaluate("1",EvaluationRequest(metrics=["ARI"],sample_size=6))
    report=service.report("exp_1")
    assert report["metrics"]["ari_score"]==1.0


def test_silhouette_is_skipped_for_single_cluster(evaluation_context):
    db, exp=evaluation_context
    import numpy as np
    np.save(exp.result.labels_path,np.zeros(6,dtype=int))
    report=EvaluationService(db).evaluate("1",EvaluationRequest(metrics=["SILHOUETTE"],sample_size=6))
    assert report["metric_details"][0]["status"]=="SKIPPED"
    assert report["metrics"]["silhouette_score"] is None
