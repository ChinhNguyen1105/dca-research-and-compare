from __future__ import annotations

from datetime import datetime
from sqlalchemy import (
    BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text, Float,
    func, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

PK = BigInteger().with_variant(Integer, "sqlite")


class SensitivityAnalysis(Base):
    __tablename__ = "sensitivity_analyses"

    STATUS_PENDING = "PENDING"
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_CANCELLED = "CANCELLED"

    TYPE_PARAMETER = "PARAMETER"
    TYPE_STABILITY = "STABILITY"

    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("datasets.id"), nullable=False, index=True)
    preprocessing_run_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("preprocessing_runs.id"), nullable=True, index=True
    )
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    analysis_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(50), nullable=False, default="IP_DCA")
    n_clusters: Mapped[int] = mapped_column(Integer, nullable=False)
    # Stores the immutable base configuration and parameter variation design.
    parameter_config: Mapped[dict] = mapped_column(JSON, nullable=False)
    initialization_methods: Mapped[list | None] = mapped_column(JSON, nullable=True)
    n_runs: Mapped[int] = mapped_column(Integer, nullable=False)
    metrics: Mapped[list] = mapped_column(JSON, nullable=False)
    random_state: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=STATUS_PENDING, index=True)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    runs: Mapped[list["SensitivityRun"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", order_by="SensitivityRun.run_number"
    )


class SensitivityRun(Base):
    __tablename__ = "sensitivity_runs"
    __table_args__ = (
        UniqueConstraint("analysis_id", "run_number", name="uq_sensitivity_run_number"),
    )

    STATUS_PENDING = "PENDING"
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_CANCELLED = "CANCELLED"

    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    analysis_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("sensitivity_analyses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parameter_values: Mapped[dict] = mapped_column(JSON, nullable=False)
    initialization_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    random_seed: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    metric_results: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    runtime_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=STATUS_PENDING, index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    analysis: Mapped[SensitivityAnalysis] = relationship(back_populates="runs")
