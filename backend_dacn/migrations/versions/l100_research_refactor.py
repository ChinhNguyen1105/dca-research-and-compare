from alembic import op
import sqlalchemy as sa

revision = "l100_research_refactor"
down_revision = "k100_experiment_tracking"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("experiment_results") as batch_op:
        batch_op.add_column(sa.Column("inertia", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("objective_value", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("radius", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("converged", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("empty_clusters", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("noise_points", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("feature_weights", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("solver_details", sa.JSON(), nullable=True))

    with op.batch_alter_table("elbow_searches") as batch_op:
        batch_op.add_column(sa.Column("algorithm_code", sa.String(50), nullable=False, server_default="IP_DCA"))
        batch_op.add_column(sa.Column("algorithm_parameters", sa.JSON(), nullable=True))

    with op.batch_alter_table("elbow_search_results") as batch_op:
        batch_op.add_column(sa.Column("objective_value", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("silhouette_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("noise_points", sa.Integer(), nullable=True))

    for table in (
        "cluster_profile_features",
        "cluster_profiles",
        "privacy_assessments",
        "anonymization_runs",
        "data_retention_policies",
        "privacy_audits",
    ):
        op.drop_table(table)


def downgrade():
    pass
