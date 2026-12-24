"""create stage 8 sensitivity analysis tables

Revision ID: h100_stage8
Revises: g100_stage7
"""
from alembic import op
import sqlalchemy as sa

revision = "h100_stage8"
down_revision = "g100_stage7"
branch_labels = None
depends_on = None

PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade():
    op.create_table(
        "sensitivity_analyses",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.BigInteger(), sa.ForeignKey("datasets.id"), nullable=False),
        sa.Column("preprocessing_run_id", sa.BigInteger(), sa.ForeignKey("preprocessing_runs.id"), nullable=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("analysis_type", sa.String(30), nullable=False),
        sa.Column("algorithm", sa.String(50), nullable=False, server_default="IP_DCA"),
        sa.Column("n_clusters", sa.Integer(), nullable=False),
        sa.Column("parameter_config", sa.JSON(), nullable=False),
        sa.Column("initialization_methods", sa.JSON(), nullable=True),
        sa.Column("n_runs", sa.Integer(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("random_state", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("progress_percentage", sa.Float(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_sensitivity_analyses_dataset_id", "sensitivity_analyses", ["dataset_id"])
    op.create_index("ix_sensitivity_analyses_preprocessing_run_id", "sensitivity_analyses", ["preprocessing_run_id"])
    op.create_index("ix_sensitivity_analyses_analysis_type", "sensitivity_analyses", ["analysis_type"])
    op.create_index("ix_sensitivity_analyses_status", "sensitivity_analyses", ["status"])

    op.create_table(
        "sensitivity_runs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("analysis_id", sa.BigInteger(), sa.ForeignKey("sensitivity_analyses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_number", sa.Integer(), nullable=False),
        sa.Column("parameter_values", sa.JSON(), nullable=False),
        sa.Column("initialization_method", sa.String(50), nullable=True),
        sa.Column("random_seed", sa.BigInteger(), nullable=True),
        sa.Column("metric_results", sa.JSON(), nullable=True),
        sa.Column("runtime_seconds", sa.Float(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("analysis_id", "run_number", name="uq_sensitivity_run_number"),
    )
    op.create_index("ix_sensitivity_runs_analysis_id", "sensitivity_runs", ["analysis_id"])
    op.create_index("ix_sensitivity_runs_status", "sensitivity_runs", ["status"])


def downgrade():
    op.drop_index("ix_sensitivity_runs_status", table_name="sensitivity_runs")
    op.drop_index("ix_sensitivity_runs_analysis_id", table_name="sensitivity_runs")
    op.drop_table("sensitivity_runs")
    op.drop_index("ix_sensitivity_analyses_status", table_name="sensitivity_analyses")
    op.drop_index("ix_sensitivity_analyses_analysis_type", table_name="sensitivity_analyses")
    op.drop_index("ix_sensitivity_analyses_preprocessing_run_id", table_name="sensitivity_analyses")
    op.drop_index("ix_sensitivity_analyses_dataset_id", table_name="sensitivity_analyses")
    op.drop_table("sensitivity_analyses")
