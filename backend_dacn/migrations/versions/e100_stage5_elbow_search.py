"""create stage 5 elbow search tables

Revision ID: e100_stage5
Revises: d100_stage4
"""
from alembic import op
import sqlalchemy as sa

revision = "e100_stage5"
down_revision = "d100_stage4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "elbow_searches",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("preprocessing_run_id", sa.BigInteger(), nullable=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("min_k", sa.Integer(), nullable=False),
        sa.Column("max_k", sa.Integer(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("n_init", sa.Integer(), nullable=False),
        sa.Column("max_iter", sa.Integer(), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=True),
        sa.Column("random_state", sa.BigInteger(), nullable=True),
        sa.Column("vns_init", sa.Boolean(), nullable=False),
        sa.Column("objective_type", sa.String(50), nullable=False),
        sa.Column("estimated_k", sa.Integer(), nullable=True),
        sa.Column("selected_k", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("progress_percentage", sa.Float(), nullable=False),
        sa.Column("error_message", sa.String(2000), nullable=True),
        sa.Column("chart_path", sa.String(1000), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"]),
        sa.ForeignKeyConstraint(["preprocessing_run_id"], ["preprocessing_runs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_elbow_searches_dataset_id", "elbow_searches", ["dataset_id"])
    op.create_index("ix_elbow_searches_status", "elbow_searches", ["status"])

    op.create_table(
        "elbow_search_results",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("elbow_search_id", sa.BigInteger(), nullable=False),
        sa.Column("k", sa.Integer(), nullable=False),
        sa.Column("mssc", sa.Float(), nullable=True),
        sa.Column("soft_mssc", sa.Float(), nullable=True),
        sa.Column("hard_mssc", sa.Float(), nullable=True),
        sa.Column("penalty", sa.Float(), nullable=True),
        sa.Column("normalized_penalty", sa.Float(), nullable=True),
        sa.Column("penalized_objective", sa.Float(), nullable=True),
        sa.Column("clusters_found", sa.Integer(), nullable=True),
        sa.Column("iterations", sa.Integer(), nullable=True),
        sa.Column("runtime_seconds", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["elbow_search_id"], ["elbow_searches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("elbow_search_id", "k", name="uq_elbow_search_result_search_k"),
    )
    op.create_index("ix_elbow_search_results_elbow_search_id", "elbow_search_results", ["elbow_search_id"])


def downgrade() -> None:
    op.drop_index("ix_elbow_search_results_elbow_search_id", table_name="elbow_search_results")
    op.drop_table("elbow_search_results")
    op.drop_index("ix_elbow_searches_status", table_name="elbow_searches")
    op.drop_index("ix_elbow_searches_dataset_id", table_name="elbow_searches")
    op.drop_table("elbow_searches")
