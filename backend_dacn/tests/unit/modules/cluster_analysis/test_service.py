import numpy as np
import pytest
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.modules.datasets.models import Dataset
from app.modules.experiments.models import Experiment, ExperimentResult
from app.modules.cluster_analysis.service import ClusterAnalysisService
from app.modules.cluster_analysis import models as cluster_models
from app.modules.preprocessing import models as preprocessing_models
from app.modules.evaluation import models as evaluation_models
from app.modules.comparison import models as comparison_models
from app.modules.sensitivity import models as sensitivity_models


@compiles(BigInteger, "sqlite")
def compile_bigint_sqlite(type_, compiler, **kwargs):
    return "INTEGER"


@pytest.fixture
def analysis_context(tmp_path):
    csv_path = tmp_path / "features.csv"
    csv_path.write_text(
        "transaction_frequency,product_count\n"
        "1,1\n2,1\n3,2\n"
        "8,4\n9,5\n10,5\n",
        encoding="utf-8",
    )
    labels_path = tmp_path / "labels.npy"
    np.save(labels_path, np.array([0, 0, 0, 1, 1, 1]))

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    db = Session()

    dataset = Dataset(
        id=1, name="sample", original_file_name="features.csv",
        file_path=str(csv_path), file_format="csv", file_size=csv_path.stat().st_size,
        delimiter=",", encoding="utf-8", has_header=True, has_target=False,
        status=Dataset.STATUS_READY, row_count=6, column_count=2,
    )
    experiment = Experiment(
        id=1, dataset_id=1, algorithm_code="IP_DCA",
        status=Experiment.STATUS_COMPLETED, progress_percentage=100,
    )
    experiment.result = ExperimentResult(
        actual_cluster_count=2, labels_path=str(labels_path),
        centers_data=[[2.0, 1.33], [9.0, 4.67]],
    )
    db.add_all([dataset, experiment])
    db.commit()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_generate_profiles_and_persist_statistics(analysis_context):
    service = ClusterAnalysisService(analysis_context)
    result = service.generate_profiles("exp_1")

    assert result["total_samples"] == 6
    assert [p["sample_count"] for p in result["profiles"]] == [3, 3]
    assert result["profiles"][0]["feature_statistics"][0]["mean"] == 2.0
    assert result["profiles"][1]["feature_statistics"][0]["mean"] == 9.0
    assert sum(p["percentage"] for p in result["profiles"]) == pytest.approx(100.0)


def test_interpretation_is_grounded_in_dataset_statistics(analysis_context):
    service = ClusterAnalysisService(analysis_context)
    service.generate_profiles("1")
    result = service.get_interpretation("1", 1)

    assert result["cluster_label"] == 1
    assert result["supporting_statistics"]
    assert any("cao hơn" in item for item in result["characteristics"])


def test_unknown_feature_is_rejected(analysis_context):
    service = ClusterAnalysisService(analysis_context)
    with pytest.raises(Exception) as exc:
        service.generate_profiles("1", features=["not_a_feature"])
    assert getattr(exc.value, "error_code", None) == "INVALID_ANALYSIS_FEATURES"


def test_regeneration_replaces_profiles_without_duplicates(analysis_context):
    service = ClusterAnalysisService(analysis_context)
    service.generate_profiles("1")
    service.generate_profiles("1")
    result = service.get_profiles("1")
    assert len(result["profiles"]) == 2
