"""create Stage 6 experiment evaluation metrics

Revision ID: f100_stage6
Revises: e100_stage5
"""
from alembic import op
import sqlalchemy as sa

revision = "f100_stage6"
down_revision = "e100_stage5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "experiment_metrics",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("experiment_id", sa.BigInteger(), nullable=False),
        sa.Column("metric_code", sa.String(50), nullable=False),
        sa.Column("metric_value", sa.Float(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("evaluated_samples", sa.BigInteger(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["experiment_id"], ["experiments.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("experiment_id", "metric_code", name="uq_experiment_metric_code"),
    )
    op.create_index("ix_experiment_metrics_experiment_id", "experiment_metrics", ["experiment_id"])


def downgrade() -> None:
    op.drop_index("ix_experiment_metrics_experiment_id", table_name="experiment_metrics")
    op.drop_table("experiment_metrics")
