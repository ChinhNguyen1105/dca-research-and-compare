"""create stage 9 cluster analysis tables

Revision ID: i100_stage9
Revises: h100_stage8
"""
from alembic import op
import sqlalchemy as sa

revision = "i100_stage9"
down_revision = "h100_stage8"
branch_labels = None
depends_on = None

PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade():
    op.create_table(
        "cluster_profiles",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("experiment_id", sa.BigInteger(), sa.ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("cluster_label", sa.Integer(), nullable=False),
        sa.Column("sample_count", sa.BigInteger(), nullable=False),
        sa.Column("percentage", sa.Float(), nullable=False),
        sa.Column("profile_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("experiment_id", "cluster_label", name="uq_cluster_profile_experiment_label"),
    )
    op.create_index("ix_cluster_profiles_experiment_id", "cluster_profiles", ["experiment_id"])

    op.create_table(
        "cluster_profile_features",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("cluster_profile_id", sa.BigInteger(), sa.ForeignKey("cluster_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("feature_name", sa.String(255), nullable=False),
        sa.Column("mean_value", sa.Float(), nullable=True),
        sa.Column("median_value", sa.Float(), nullable=True),
        sa.Column("min_value", sa.Float(), nullable=True),
        sa.Column("max_value", sa.Float(), nullable=True),
        sa.Column("std_deviation", sa.Float(), nullable=True),
        sa.Column("statistics", sa.JSON(), nullable=True),
        sa.UniqueConstraint("cluster_profile_id", "feature_name", name="uq_cluster_profile_feature"),
    )
    op.create_index("ix_cluster_profile_features_cluster_profile_id", "cluster_profile_features", ["cluster_profile_id"])


def downgrade():
    op.drop_index("ix_cluster_profile_features_cluster_profile_id", table_name="cluster_profile_features")
    op.drop_table("cluster_profile_features")
    op.drop_index("ix_cluster_profiles_experiment_id", table_name="cluster_profiles")
    op.drop_table("cluster_profiles")
