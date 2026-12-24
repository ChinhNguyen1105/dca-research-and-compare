from datetime import datetime
from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

PK = BigInteger().with_variant(Integer, "sqlite")

class Artifact(Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        CheckConstraint(
            "(dataset_id IS NOT NULL) + (preprocessing_run_id IS NOT NULL) + "
            "(experiment_id IS NOT NULL) + "
            "(comparison_run_id IS NOT NULL) + (sensitivity_run_id IS NOT NULL) = 1",
            name="ck_artifact_exactly_one_owner",
        ),
    )
    id: Mapped[int] = mapped_column(PK, primary_key=True, autoincrement=True)
    dataset_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True, index=True)
    preprocessing_run_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("preprocessing_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    experiment_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=True, index=True)
    comparison_run_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("comparison_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    sensitivity_run_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("sensitivity_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    artifact_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_format: Mapped[str] = mapped_column(String(30), nullable=False)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
