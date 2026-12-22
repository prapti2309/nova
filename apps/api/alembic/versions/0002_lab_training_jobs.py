"""Add lab_training_jobs table (Phase 09.4)."""
from alembic import op
import sqlalchemy as sa

revision = "0002_lab_training_jobs"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("lab_training_jobs"):
        return
    op.create_table(
        "lab_training_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("model_id", sa.String(36), sa.ForeignKey("lab_models.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("dataset_id", sa.String(36), sa.ForeignKey("lab_datasets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("experiment_id", sa.String(80), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("current_step", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_steps", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("train_loss", sa.Text(), nullable=True),
        sa.Column("val_loss", sa.Text(), nullable=True),
        sa.Column("tokens_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("checkpoint_ref", sa.String(160), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_lab_training_jobs_model_id", "lab_training_jobs", ["model_id"])
    op.create_index("ix_lab_training_jobs_dataset_id", "lab_training_jobs", ["dataset_id"])
    op.create_index("ix_lab_training_jobs_experiment_id", "lab_training_jobs", ["experiment_id"])


def downgrade() -> None:
    op.drop_index("ix_lab_training_jobs_experiment_id", table_name="lab_training_jobs")
    op.drop_index("ix_lab_training_jobs_dataset_id", table_name="lab_training_jobs")
    op.drop_index("ix_lab_training_jobs_model_id", table_name="lab_training_jobs")
    op.drop_table("lab_training_jobs")
