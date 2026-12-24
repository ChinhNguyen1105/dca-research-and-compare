"""add per-initialization, status-transition, and execution log tables

Revision ID: k100_experiment_tracking
Revises: j100_stage10
"""
from alembic import op
import sqlalchemy as sa

revision = "k100_experiment_tracking"
down_revision = "j100_stage10"
branch_labels = None
depends_on = None
PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade():
    op.create_table(
        "experiment_initializations",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.BigInteger(), sa.ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("initialization_index", sa.Integer(), nullable=False),
        sa.Column("initialization_method", sa.String(50), nullable=True),
        sa.Column("objective_value", sa.Float(), nullable=True),
        sa.Column("mssc", sa.Float(), nullable=True),
        sa.Column("iterations", sa.Integer(), nullable=True),
        sa.Column("runtime_seconds", sa.Numeric(12, 4), nullable=True),
        sa.Column("is_selected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("result_path", sa.String(1000), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("experiment_id", "initialization_index", name="uq_experiment_initialization_index"),
    )
    op.create_index("ix_experiment_initializations_experiment_id", "experiment_initializations", ["experiment_id"])

    op.create_table(
        "experiment_status_logs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.BigInteger(), sa.ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("old_status", sa.String(30), nullable=True),
        sa.Column("new_status", sa.String(30), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_experiment_status_logs_experiment_id", "experiment_status_logs", ["experiment_id"])
    op.create_index("ix_experiment_status_logs_experiment_created", "experiment_status_logs", ["experiment_id", "created_at"])

    op.create_table(
        "execution_logs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.BigInteger(), sa.ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("level", sa.String(20), nullable=False, server_default="INFO"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_execution_logs_experiment_id", "execution_logs", ["experiment_id"])
    op.create_index("ix_execution_logs_experiment_created", "execution_logs", ["experiment_id", "created_at"])


def downgrade():
    op.drop_index("ix_execution_logs_experiment_created", table_name="execution_logs")
    op.drop_index("ix_execution_logs_experiment_id", table_name="execution_logs")
    op.drop_table("execution_logs")
    op.drop_index("ix_experiment_status_logs_experiment_created", table_name="experiment_status_logs")
    op.drop_index("ix_experiment_status_logs_experiment_id", table_name="experiment_status_logs")
    op.drop_table("experiment_status_logs")
    op.drop_index("ix_experiment_initializations_experiment_id", table_name="experiment_initializations")
    op.drop_table("experiment_initializations")
