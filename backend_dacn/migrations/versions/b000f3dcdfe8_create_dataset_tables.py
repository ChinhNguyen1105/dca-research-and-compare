
"""create_dataset_tables

Revision ID: b000f3dcdfe8
Revises:
Create Date: 2026-12-02 18:30:43.702617
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b000f3dcdfe8"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# SQLite: INTEGER PRIMARY KEY supports automatic rowid generation.
# Other database engines: BIGINT.
PK_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "datasets",
        sa.Column(
            "id",
            PK_TYPE,
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("original_file_name", sa.String(255), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("file_format", sa.String(20), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "delimiter",
            sa.String(10),
            server_default=sa.text("','"),
            nullable=False,
        ),
        sa.Column(
            "encoding",
            sa.String(50),
            server_default=sa.text("'utf-8'"),
            nullable=False,
        ),
        sa.Column("row_count", sa.BigInteger(), nullable=True),
        sa.Column("column_count", sa.Integer(), nullable=True),
        sa.Column("has_header", sa.Boolean(), nullable=False),
        sa.Column("has_target", sa.Boolean(), nullable=False),
        sa.Column("target_column", sa.String(255), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_datasets_status"),
        "datasets",
        ["status"],
        unique=False,
    )

    op.create_table(
        "dataset_columns",
        sa.Column(
            "id",
            PK_TYPE,
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("column_name", sa.String(255), nullable=False),
        sa.Column("original_data_type", sa.String(50), nullable=True),
        sa.Column("detected_data_type", sa.String(50), nullable=True),
        sa.Column(
            "is_identifier",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_target",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_selected",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "missing_count",
            sa.BigInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("unique_count", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "dataset_id",
            "column_name",
            name="uq_dataset_columns_dataset_column",
        ),
    )

    op.create_table(
        "dataset_validation_reports",
        sa.Column(
            "id",
            PK_TYPE,
            primary_key=True,
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("is_valid", sa.Boolean(), nullable=False),
        sa.Column(
            "error_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "warning_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("validation_details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_table("dataset_validation_reports")
    op.drop_table("dataset_columns")

    op.drop_index(
        op.f("ix_datasets_status"),
        table_name="datasets",
    )

    op.drop_table("datasets")
