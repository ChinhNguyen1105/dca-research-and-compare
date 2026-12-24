"""create stage 7 algorithm comparison tables

Revision ID: g100_stage7
Revises: f100_stage6
"""
from alembic import op
import sqlalchemy as sa

revision = "g100_stage7"
down_revision = "f100_stage6"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "algorithm_comparisons",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.BigInteger(), sa.ForeignKey("datasets.id"), nullable=False),
        sa.Column("preprocessing_run_id", sa.BigInteger(), sa.ForeignKey("preprocessing_runs.id"), nullable=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("n_clusters", sa.Integer(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("random_state", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("progress_percentage", sa.Float(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_algorithm_comparisons_dataset_id", "algorithm_comparisons", ["dataset_id"])
    op.create_index("ix_algorithm_comparisons_status", "algorithm_comparisons", ["status"])
    op.create_table(
        "comparison_runs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("comparison_id", sa.BigInteger(), sa.ForeignKey("algorithm_comparisons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("algorithm_code", sa.String(50), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("runtime_seconds", sa.Float(), nullable=True),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("labels_path", sa.String(1000), nullable=True),
        sa.Column("centers_data", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_comparison_runs_comparison_id", "comparison_runs", ["comparison_id"])

def downgrade():
    op.drop_index("ix_comparison_runs_comparison_id", table_name="comparison_runs")
    op.drop_table("comparison_runs")
    op.drop_index("ix_algorithm_comparisons_status", table_name="algorithm_comparisons")
    op.drop_index("ix_algorithm_comparisons_dataset_id", table_name="algorithm_comparisons")
    op.drop_table("algorithm_comparisons")
