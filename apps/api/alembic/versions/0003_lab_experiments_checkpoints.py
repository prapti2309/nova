"""Add lab_experiments, lab_checkpoints, and lab_model_versions tables (Phase 09.6)."""
from alembic import op
import sqlalchemy as sa

revision = "0003_lab_experiments_checkpoints"
down_revision = "0002_lab_training_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())
    if not insp.has_table("lab_experiments"):
        op.create_table(
            "lab_experiments",
            sa.Column("id", sa.String(80), primary_key=True),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("model_id", sa.String(36), sa.ForeignKey("lab_models.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("dataset_id", sa.String(36), sa.ForeignKey("lab_datasets.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("tokenizer_sha256", sa.String(64), nullable=True),
            sa.Column("status", sa.String(32), nullable=False, server_default="active"),
            sa.Column("best_val_loss", sa.Text(), nullable=True),
            sa.Column("latest_global_step", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
    if not insp.has_table("lab_checkpoints"):
        op.create_table(
            "lab_checkpoints",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("experiment_id", sa.String(80), sa.ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("job_id", sa.String(36), sa.ForeignKey("lab_training_jobs.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("storage_name", sa.String(120), nullable=False),
            sa.Column("checkpoint_type", sa.String(32), nullable=False, server_default="periodic"),
            sa.Column("global_step", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("train_loss", sa.Text(), nullable=True),
            sa.Column("val_loss", sa.Text(), nullable=True),
            sa.Column("perplexity", sa.Text(), nullable=True),
            sa.Column("tokenizer_sha256", sa.String(64), nullable=True),
            sa.Column("dataset_sha256", sa.String(64), nullable=True),
            sa.Column("file_sha256", sa.String(64), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False),
            sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
    if not insp.has_table("lab_model_versions"):
        op.create_table(
            "lab_model_versions",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("experiment_id", sa.String(80), sa.ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("checkpoint_id", sa.String(36), sa.ForeignKey("lab_checkpoints.id", ondelete="RESTRICT"), nullable=False, index=True),
            sa.Column("version_tag", sa.String(64), unique=True, nullable=False),
            sa.Column("tokenizer_sha256", sa.String(64), nullable=True),
            sa.Column("status", sa.String(32), nullable=False, server_default="candidate"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("promoted_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    op.drop_table("lab_model_versions")
    op.drop_table("lab_checkpoints")
    op.drop_table("lab_experiments")
