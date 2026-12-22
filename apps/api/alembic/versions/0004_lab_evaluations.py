"""Add lab_evaluations table (Phase 09.7)."""
from alembic import op
import sqlalchemy as sa

revision = "0004_lab_evaluations"
down_revision = "0003_lab_experiments_checkpoints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("lab_evaluations"):
        op.create_table(
            "lab_evaluations",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("evaluation_type", sa.String(48), nullable=False, server_default="held_out_lm"),
            sa.Column("experiment_id", sa.String(80), sa.ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("checkpoint_id", sa.String(36), sa.ForeignKey("lab_checkpoints.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("dataset_id", sa.String(36), sa.ForeignKey("lab_datasets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("tokenizer_sha256", sa.String(64), nullable=True),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
            sa.Column("device", sa.String(32), nullable=False, server_default="cpu"),
            sa.Column("results_json", sa.Text(), nullable=True),
            sa.Column("failure_reason", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("lab_evaluations")
