
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# SQLite requires INTEGER PRIMARY KEY for automatic rowid generation.
# Other database engines continue to use BIGINT.
PK_TYPE = BigInteger().with_variant(Integer, "sqlite")


class Dataset(Base):
    __tablename__ = "datasets"

    STATUS_UPLOADED = "UPLOADED"
    STATUS_VALIDATING = "VALIDATING"
    STATUS_READY = "READY"
    STATUS_INVALID = "INVALID"
    STATUS_DELETED = "DELETED"

    id: Mapped[int] = mapped_column(
        PK_TYPE,
        primary_key=True,
        autoincrement=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    original_file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    file_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    file_format: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    delimiter: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default=",",
        server_default=text("','"),
    )

    encoding: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="utf-8",
        server_default=text("'utf-8'"),
    )

    row_count: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    column_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    has_header: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    has_target: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    target_column: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=func.now(),
    )

    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        onupdate=func.now(),
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    columns: Mapped[list[DatasetColumn]] = relationship(
        back_populates="dataset",
    )

    validation_reports: Mapped[list[DatasetValidationReport]] = relationship(
        back_populates="dataset",
    )


class DatasetColumn(Base):
    __tablename__ = "dataset_columns"

    __table_args__ = (
        UniqueConstraint(
            "dataset_id",
            "column_name",
            name="uq_dataset_columns_dataset_column",
        ),
    )

    id: Mapped[int] = mapped_column(
        PK_TYPE,
        primary_key=True,
        autoincrement=True,
    )

    dataset_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("datasets.id"),
        nullable=False,
    )

    column_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    original_data_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    detected_data_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    is_identifier: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("0"),
    )

    is_target: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("0"),
    )

    is_selected: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("1"),
    )

    missing_count: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    unique_count: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=func.now(),
    )

    dataset: Mapped[Dataset] = relationship(
        back_populates="columns",
    )


class DatasetValidationReport(Base):
    __tablename__ = "dataset_validation_reports"

    id: Mapped[int] = mapped_column(
        PK_TYPE,
        primary_key=True,
        autoincrement=True,
    )

    dataset_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("datasets.id"),
        nullable=False,
    )

    is_valid: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    error_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    warning_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    validation_details: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=func.now(),
    )

    dataset: Mapped[Dataset] = relationship(
        back_populates="validation_reports",
    )
