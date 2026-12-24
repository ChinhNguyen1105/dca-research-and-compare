from datetime import datetime
from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text, Float, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

PK = BigInteger().with_variant(Integer, "sqlite")

class AlgorithmComparison(Base):
    __tablename__ = "algorithm_comparisons"
    STATUS_PENDING = "PENDING"
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_CANCELLED = "CANCELLED"

    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("datasets.id"), nullable=False, index=True)
    preprocessing_run_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("preprocessing_runs.id"), nullable=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    n_clusters: Mapped[int] = mapped_column(Integer, nullable=False)
    metrics: Mapped[list] = mapped_column(JSON, nullable=False)
    random_state: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True, default=STATUS_PENDING)
    progress_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    runs: Mapped[list["ComparisonRun"]] = relationship(back_populates="comparison", cascade="all, delete-orphan")

class ComparisonRun(Base):
    __tablename__ = "comparison_runs"
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    comparison_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("algorithm_comparisons.id", ondelete="CASCADE"), nullable=False, index=True)
    algorithm_code: Mapped[str] = mapped_column(String(50), nullable=False)
    parameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING")
    runtime_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    labels_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    centers_data: Mapped[list | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    comparison: Mapped[AlgorithmComparison] = relationship(back_populates="runs")
