"""create stage 10 artifact management and data privacy tables

Revision ID: j100_stage10
Revises: i100_stage9
"""
from alembic import op
import sqlalchemy as sa

revision = "j100_stage10"
down_revision = "i100_stage9"
branch_labels = None
depends_on = None
PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade():
    op.create_table(
        "artifacts",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.BigInteger(), sa.ForeignKey("datasets.id", ondelete="CASCADE"), nullable=True),
        sa.Column("preprocessing_run_id", sa.BigInteger(), sa.ForeignKey("preprocessing_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("experiment_id", sa.BigInteger(), sa.ForeignKey("experiments.id", ondelete="CASCADE"), nullable=True),
        sa.Column("elbow_search_id", sa.BigInteger(), sa.ForeignKey("elbow_searches.id", ondelete="CASCADE"), nullable=True),
        sa.Column("comparison_run_id", sa.BigInteger(), sa.ForeignKey("comparison_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("sensitivity_run_id", sa.BigInteger(), sa.ForeignKey("sensitivity_runs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("artifact_type", sa.String(50), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("file_format", sa.String(30), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "(CASE WHEN dataset_id IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN preprocessing_run_id IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN experiment_id IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN elbow_search_id IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN comparison_run_id IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN sensitivity_run_id IS NOT NULL THEN 1 ELSE 0 END) = 1",
            name="ck_artifact_exactly_one_owner",
        ),
    )
    for column in ("dataset_id", "preprocessing_run_id", "experiment_id", "elbow_search_id", "comparison_run_id", "sensitivity_run_id", "artifact_type"):
        op.create_index(f"ix_artifacts_{column}", "artifacts", [column])

    op.create_table(
        "privacy_assessments",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.BigInteger(), sa.ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("detected_features", sa.JSON(), nullable=True),
        sa.Column("warnings", sa.JSON(), nullable=True),
        sa.Column("validation_status", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_privacy_assessments_dataset_id", "privacy_assessments", ["dataset_id"])

    op.create_table(
        "anonymization_runs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("dataset_id", sa.BigInteger(), sa.ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("method", sa.String(50), nullable=False),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("input_file_path", sa.String(1000), nullable=False),
        sa.Column("output_file_path", sa.String(1000), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_anonymization_runs_dataset_id", "anonymization_runs", ["dataset_id"])

    op.create_table(
        "data_retention_policies",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("retention_period_days", sa.Integer(), nullable=False),
        sa.Column("auto_delete", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("apply_to_datasets", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("apply_to_experiments", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("retention_period_days > 0", name="ck_retention_period_positive"),
    )

    op.create_table(
        "privacy_audits",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity_type", sa.String(40), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    for column in ("action", "entity_type", "entity_id"):
        op.create_index(f"ix_privacy_audits_{column}", "privacy_audits", [column])


def downgrade():
    for column in ("action", "entity_type", "entity_id"):
        op.drop_index(f"ix_privacy_audits_{column}", table_name="privacy_audits")
    op.drop_table("privacy_audits")
    op.drop_table("data_retention_policies")
    op.drop_index("ix_anonymization_runs_dataset_id", table_name="anonymization_runs")
    op.drop_table("anonymization_runs")
    op.drop_index("ix_privacy_assessments_dataset_id", table_name="privacy_assessments")
    op.drop_table("privacy_assessments")
    for column in ("dataset_id", "preprocessing_run_id", "experiment_id", "elbow_search_id", "comparison_run_id", "sensitivity_run_id", "artifact_type"):
        op.drop_index(f"ix_artifacts_{column}", table_name="artifacts")
    op.drop_table("artifacts")
