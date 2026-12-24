import pytest
import numpy as np

from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.main import app
from app.modules.artifacts import models as artifact_models
from app.modules.comparison import models as comparison_models
from app.modules.datasets.models import Dataset, DatasetColumn, DatasetValidationReport
from app.modules.datasets.router import get_dataset_service
from app.modules.datasets.service import DatasetService
from app.modules.evaluation import models as evaluation_models
from app.modules.experiments import models as experiment_models
from app.modules.experiments.models import Experiment, ExperimentConfig, ExperimentResult
from app.modules.preprocessing import models as preprocessing_models
from app.modules.sensitivity import models as sensitivity_models
from app.shared.dependencies.common import get_database
from app.storage.local_storage import LocalStorage


@compiles(BigInteger, "sqlite")
def compile_big_integer_for_sqlite(type_, compiler, **kwargs):
    return "INTEGER"


@pytest.fixture
def db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def db_session(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = TestingSession()
    data_file = tmp_path / "sample.csv"
    data_file.write_text(
        "x,y\n"
        "0,0\n"
        "0.1,0\n"
        "0,0.1\n"
        "10,10\n"
        "10.1,10\n"
        "10,10.1\n",
        encoding="utf-8",
    )
    dataset = Dataset(
        id=1,
        name="sample",
        original_file_name="sample.csv",
        file_path=str(data_file),
        file_format="csv",
        file_size=data_file.stat().st_size,
        delimiter=",",
        encoding="utf-8",
        has_header=True,
        has_target=False,
        status=Dataset.STATUS_READY,
        row_count=6,
        column_count=2,
    )
    session.add(dataset)
    session.commit()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def api_client(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = TestingSession()
    storage = LocalStorage(root=tmp_path / "storage")

    def override_dataset_service():
        return DatasetService(session=session, storage=storage)

    def override_get_database():
        yield session

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_dataset_service] = override_dataset_service
    app.dependency_overrides[get_database] = override_get_database

    try:
        with TestClient(app) as client:
            client.test_session = session
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def evaluation_context(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    db = TestingSession()
    try:
        csv_file = tmp_path / "data.csv"
        csv_file.write_text(
            "x,y,target\n"
            "0,0,A\n"
            "0.1,0,A\n"
            "0,0.1,A\n"
            "10,10,B\n"
            "10.1,10,B\n"
            "10,10.1,B\n",
            encoding="utf-8",
        )
        labels = np.array([0, 0, 0, 1, 1, 1])
        labels_path = tmp_path / "labels.npy"
        np.save(labels_path, labels)

        dataset = Dataset(
            id=1,
            name="sample",
            original_file_name="data.csv",
            file_path=str(csv_file),
            file_format="csv",
            file_size=csv_file.stat().st_size,
            delimiter=",",
            encoding="utf-8",
            has_header=True,
            has_target=True,
            target_column="target",
            status=Dataset.STATUS_READY,
            row_count=6,
            column_count=3,
        )
        experiment = Experiment(
            id=1,
            name="test",
            dataset_id=1,
            algorithm_code="IP_DCA",
            status=Experiment.STATUS_COMPLETED,
            progress_percentage=100,
            runtime_seconds=1.2,
        )
        experiment.config = ExperimentConfig(n_clusters=2, parameters={}, random_state=42)
        experiment.result = ExperimentResult(
            actual_cluster_count=2,
            iterations=5,
            mssc=0.05,
            inertia=None,
            penalty=0.0,
            penalized_objective=0.05,
            objective_value=0.05,
            rho=1.0,
            radius=17.0,
            converged=None,
            empty_clusters=0,
            noise_points=0,
            labels_path=str(labels_path),
            memberships_path=None,
            objective_history_path=None,
            centers_data=[[0.03, 0.03], [10.03, 10.03]],
        )
        db.add_all([dataset, experiment])
        db.commit()
        yield db, experiment
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
