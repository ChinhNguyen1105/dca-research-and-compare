from datetime import datetime
from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

PK = BigInteger().with_variant(Integer, "sqlite")


class Experiment(Base):
    __tablename__ = "experiments"
    STATUS_PENDING = "PENDING"
    STATUS_QUEUED = "QUEUED"
    STATUS_RUNNING = "RUNNING"
    STATUS_CANCELLING = "CANCELLING"
    STATUS_CANCELLED = "CANCELLED"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"

    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    name: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("datasets.id"), nullable=False, index=True)
    preprocessing_run_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("preprocessing_runs.id"), nullable=True)
    algorithm_code: Mapped[str] = mapped_column(String(50), nullable=False, default="IP_DCA")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=STATUS_PENDING, index=True)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    runtime_seconds: Mapped[float | None] = mapped_column(Float)
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    config: Mapped["ExperimentConfig"] = relationship(back_populates="experiment", cascade="all, delete-orphan", uselist=False)
    result: Mapped["ExperimentResult | None"] = relationship(back_populates="experiment", cascade="all, delete-orphan", uselist=False)
    initializations: Mapped[list["ExperimentInitialization"]] = relationship(back_populates="experiment", cascade="all, delete-orphan", order_by="ExperimentInitialization.initialization_index")
    status_logs: Mapped[list["ExperimentStatusLog"]] = relationship(back_populates="experiment", cascade="all, delete-orphan", order_by="ExperimentStatusLog.created_at")
    execution_logs: Mapped[list["ExecutionLog"]] = relationship(back_populates="experiment", cascade="all, delete-orphan", order_by="ExecutionLog.created_at")


class ExperimentConfig(Base):
    __tablename__ = "experiment_configs"
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("experiments.id"), nullable=False, unique=True)
    n_clusters: Mapped[int] = mapped_column(Integer, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, nullable=False)
    random_state: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    experiment: Mapped[Experiment] = relationship(back_populates="config")


class ExperimentResult(Base):
    __tablename__ = "experiment_results"
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("experiments.id"), nullable=False, unique=True)
    actual_cluster_count: Mapped[int] = mapped_column(Integer, nullable=False)
    iterations: Mapped[int | None] = mapped_column(Integer)
    mssc: Mapped[float | None] = mapped_column(Float)
    inertia: Mapped[float | None] = mapped_column(Float)
    penalty: Mapped[float | None] = mapped_column(Float)
    penalized_objective: Mapped[float | None] = mapped_column(Float)
    objective_value: Mapped[float | None] = mapped_column(Float)
    rho: Mapped[float | None] = mapped_column(Float)
    radius: Mapped[float | None] = mapped_column(Float)
    converged: Mapped[bool | None] = mapped_column(Boolean)
    empty_clusters: Mapped[int | None] = mapped_column(Integer)
    noise_points: Mapped[int | None] = mapped_column(Integer)
    feature_weights: Mapped[list | None] = mapped_column(JSON)
    solver_details: Mapped[dict | None] = mapped_column(JSON)
    objective_history_path: Mapped[str | None] = mapped_column(String(1000))
    labels_path: Mapped[str | None] = mapped_column(String(1000))
    memberships_path: Mapped[str | None] = mapped_column(String(1000))
    centers_data: Mapped[list | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    experiment: Mapped[Experiment] = relationship(back_populates="result")


class ExperimentInitialization(Base):
    __tablename__ = "experiment_initializations"
    __table_args__ = (
        UniqueConstraint("experiment_id", "initialization_index", name="uq_experiment_initialization_index"),
    )
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    initialization_index: Mapped[int] = mapped_column(Integer, nullable=False)
    initialization_method: Mapped[str | None] = mapped_column(String(50))
    objective_value: Mapped[float | None] = mapped_column(Float)
    mssc: Mapped[float | None] = mapped_column(Float)
    iterations: Mapped[int | None] = mapped_column(Integer)
    runtime_seconds: Mapped[float | None] = mapped_column(Numeric(12, 4))
    is_selected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    result_path: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    experiment: Mapped[Experiment] = relationship(back_populates="initializations")


class ExperimentStatusLog(Base):
    __tablename__ = "experiment_status_logs"
    __table_args__ = (Index("ix_experiment_status_logs_experiment_created", "experiment_id", "created_at"),)
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    old_status: Mapped[str | None] = mapped_column(String(30))
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    experiment: Mapped[Experiment] = relationship(back_populates="status_logs")


class ExecutionLog(Base):
    __tablename__ = "execution_logs"
    __table_args__ = (Index("ix_execution_logs_experiment_created", "experiment_id", "created_at"),)
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    experiment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False, default="INFO")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    experiment: Mapped[Experiment] = relationship(back_populates="execution_logs")
