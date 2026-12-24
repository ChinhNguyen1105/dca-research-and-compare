"""remove elbow search data and artifact ownership

Revision ID: m100_remove_elbow_search
Revises: l100_research_refactor
"""

from alembic import op
import sqlalchemy as sa


revision = "m100_remove_elbow_search"
down_revision = "l100_research_refactor"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Elbow artifacts cannot have another owner by design, so remove them before
    # tightening the owner constraint and dropping the elbow owner column.
    op.execute("DELETE FROM artifacts WHERE elbow_search_id IS NOT NULL")

    with op.batch_alter_table("artifacts") as batch_op:
        batch_op.drop_constraint("ck_artifact_exactly_one_owner", type_="check")
        batch_op.drop_index("ix_artifacts_elbow_search_id")
        batch_op.drop_column("elbow_search_id")
        batch_op.create_check_constraint(
            "ck_artifact_exactly_one_owner",
            "(dataset_id IS NOT NULL) + (preprocessing_run_id IS NOT NULL) + "
            "(experiment_id IS NOT NULL) + (comparison_run_id IS NOT NULL) + "
            "(sensitivity_run_id IS NOT NULL) = 1",
        )

    op.drop_index("ix_elbow_search_results_elbow_search_id", table_name="elbow_search_results")
    op.drop_table("elbow_search_results")
    op.drop_index("ix_elbow_searches_status", table_name="elbow_searches")
    op.drop_index("ix_elbow_searches_dataset_id", table_name="elbow_searches")
    op.drop_table("elbow_searches")


def downgrade() -> None:
    raise NotImplementedError("Elbow search removal is irreversible.")
