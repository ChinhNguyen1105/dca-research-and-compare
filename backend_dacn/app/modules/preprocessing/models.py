from __future__ import annotations

from datetime import datetime
from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

PK_TYPE = BigInteger().with_variant(Integer, "sqlite")
from app.core.database import Base


class PreprocessingConfig(Base):
    __tablename__ = "preprocessing_configs"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("datasets.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    selected_features: Mapped[list] = mapped_column(JSON, nullable=False)
    excluded_features: Mapped[list | None] = mapped_column(JSON, nullable=True)
    missing_value_strategy: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    outlier_strategy: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    categorical_encoding: Mapped[str] = mapped_column(String(50), nullable=False, default="ONE_HOT")
    normalization_method: Mapped[str] = mapped_column(String(50), nullable=False, default="MIN_MAX")
    normalization_parameters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    include_target: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    target_column: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, onupdate=func.now())

    runs: Mapped[list[PreprocessingRun]] = relationship(back_populates="config")


class PreprocessingRun(Base):
    __tablename__ = "preprocessing_runs"

    STATUS_PENDING = "PENDING"
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_CANCELLED = "CANCELLED"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    config_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("preprocessing_configs.id"), nullable=False, index=True)
    dataset_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("datasets.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    input_file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    output_file_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    pipeline_file_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    rows_processed: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    features_processed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    config: Mapped[PreprocessingConfig] = relationship(back_populates="runs")
