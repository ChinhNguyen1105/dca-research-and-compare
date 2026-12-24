"""create preprocessing tables

Revision ID: c100_preprocessing
Revises: b000f3dcdfe8
"""
from alembic import op
import sqlalchemy as sa

revision = "c100_preprocessing"
down_revision = "b000f3dcdfe8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "preprocessing_configs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("selected_features", sa.JSON(), nullable=False),
        sa.Column("excluded_features", sa.JSON(), nullable=True),
        sa.Column("missing_value_strategy", sa.JSON(), nullable=True),
        sa.Column("outlier_strategy", sa.JSON(), nullable=True),
        sa.Column("categorical_encoding", sa.String(50), nullable=False),
        sa.Column("normalization_method", sa.String(50), nullable=False),
        sa.Column("normalization_parameters", sa.JSON(), nullable=True),
        sa.Column("include_target", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("target_column", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_preprocessing_configs_dataset_id", "preprocessing_configs", ["dataset_id"])

    op.create_table(
        "preprocessing_runs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("config_id", sa.BigInteger(), nullable=False),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("input_file_path", sa.String(1000), nullable=False),
        sa.Column("output_file_path", sa.String(1000), nullable=True),
        sa.Column("pipeline_file_path", sa.String(1000), nullable=True),
        sa.Column("rows_processed", sa.BigInteger(), nullable=True),
        sa.Column("features_processed", sa.Integer(), nullable=True),
        sa.Column("processing_summary", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["config_id"], ["preprocessing_configs.id"]),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_preprocessing_runs_config_id", "preprocessing_runs", ["config_id"])
    op.create_index("ix_preprocessing_runs_dataset_id", "preprocessing_runs", ["dataset_id"])
    op.create_index("ix_preprocessing_runs_status", "preprocessing_runs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_preprocessing_runs_status", table_name="preprocessing_runs")
    op.drop_index("ix_preprocessing_runs_dataset_id", table_name="preprocessing_runs")
    op.drop_index("ix_preprocessing_runs_config_id", table_name="preprocessing_runs")
    op.drop_table("preprocessing_runs")
    op.drop_index("ix_preprocessing_configs_dataset_id", table_name="preprocessing_configs")
    op.drop_table("preprocessing_configs")
