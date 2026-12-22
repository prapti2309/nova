import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    status = Column(String(32), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    theme = Column(String(16), default="system", nullable=False)  # system | light | dark
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SessionRecord(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    csrf_token = Column(String(64), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose = Column(String(32), nullable=False)  # email_verify | password_reset
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), default="New conversation", nullable=False)
    document_scope = Column(String(32), default="manual", nullable=False)  # manual | library
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.seq")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=new_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(24), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    seq = Column(Integer, nullable=False, default=1)
    parent_message_id = Column(String(36), nullable=True)
    revision = Column(Integer, default=1, nullable=False)
    citations_json = Column(Text, default="[]", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    object_key = Column(String(255), unique=True, nullable=False)
    filename = Column(String(255), nullable=False)
    detected_format = Column(String(16), nullable=False)  # pdf | txt | docx
    size_bytes = Column(Integer, nullable=False)
    page_count = Column(Integer, nullable=True)
    status = Column(String(32), default="ready", nullable=False)  # uploading | validating | scanning | processing | indexing | ready | failed
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class ConversationDocument(Base):
    __tablename__ = "conversation_documents"
    __table_args__ = (UniqueConstraint("conversation_id", "document_id", name="uq_conv_doc"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True, default=new_uuid)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    section = Column(String(120), nullable=True)
    chunking_version = Column(String(32), default="v1", nullable=False)
    embedding_version = Column(String(32), default="pending", nullable=False)

    document = relationship("Document", back_populates="chunks")


class ChunkEmbedding(Base):
    __tablename__ = "chunk_embeddings"

    document_chunk_id = Column(String(36), ForeignKey("document_chunks.id", ondelete="CASCADE"), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    model_name = Column(String(128), nullable=False)
    dimension = Column(Integer, nullable=False)
    vector_blob = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    requests_count = Column(Integer, default=0, nullable=False)
    documents_count = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class LabModel(Base):
    __tablename__ = "lab_models"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_lab_model_name_ver"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False)
    version = Column(String(48), nullable=False)
    architecture = Column(String(64), default="NovaTransformer", nullable=False)
    config_json = Column(Text, default="{}", nullable=False)
    param_count = Column(Integer, nullable=True)
    context_length = Column(Integer, default=2048, nullable=False)
    vocab_size = Column(Integer, nullable=True)
    tokenizer_ref = Column(String(160), nullable=True)
    checkpoint_ref = Column(String(160), nullable=True)
    status = Column(String(32), default="registered", nullable=False)  # registered | inactive
    experimental = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
class LabDataset(Base):
    __tablename__ = "lab_datasets"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False)
    version = Column(String(48), nullable=False)
    format = Column(String(16), nullable=False)  # txt | jsonl
    source = Column(String(255), nullable=False)
    licence = Column(String(120), nullable=False)
    sha256 = Column(String(64), unique=True, nullable=False, index=True)
    storage_key = Column(String(160), unique=True, nullable=True)
    size_bytes = Column(Integer, nullable=False)
    record_count = Column(Integer, nullable=False)
    status = Column(String(32), default="validated", nullable=False)  # validated | inactive
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class LabTrainingJob(Base):
    __tablename__ = "lab_training_jobs"

    id = Column(String(36), primary_key=True, default=new_uuid)
    model_id = Column(String(36), ForeignKey("lab_models.id", ondelete="RESTRICT"), nullable=False, index=True)
    dataset_id = Column(String(36), ForeignKey("lab_datasets.id", ondelete="RESTRICT"), nullable=False, index=True)
    experiment_id = Column(String(80), nullable=False, index=True)
    status = Column(String(32), default="queued", nullable=False)  # queued|preparing|running|completed|failed|cancelled|interrupted
    config_json = Column(Text, default="{}", nullable=False)
    current_step = Column(Integer, default=0, nullable=False)
    total_steps = Column(Integer, default=100, nullable=False)
    train_loss = Column(Text, nullable=True)
    val_loss = Column(Text, nullable=True)
    tokens_processed = Column(Integer, default=0, nullable=False)
    failure_reason = Column(Text, nullable=True)
    cancel_requested = Column(Boolean, default=False, nullable=False)
    checkpoint_ref = Column(String(160), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class LabExperiment(Base):
    __tablename__ = "lab_experiments"

    id = Column(String(80), primary_key=True)  # slug / identifier (e.g. exp01)
    name = Column(String(120), nullable=False)
    description = Column(Text, default="", nullable=False)
    model_id = Column(String(36), ForeignKey("lab_models.id", ondelete="SET NULL"), nullable=True, index=True)
    dataset_id = Column(String(36), ForeignKey("lab_datasets.id", ondelete="SET NULL"), nullable=True, index=True)
    config_json = Column(Text, default="{}", nullable=False)
    tokenizer_sha256 = Column(String(64), nullable=True)
    status = Column(String(32), default="active", nullable=False)  # active | archived | immutable
    best_val_loss = Column(Text, nullable=True)
    latest_global_step = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class LabCheckpoint(Base):
    __tablename__ = "lab_checkpoints"

    id = Column(String(36), primary_key=True, default=new_uuid)
    experiment_id = Column(String(80), ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True)
    job_id = Column(String(36), ForeignKey("lab_training_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    storage_name = Column(String(120), nullable=False)  # e.g. latest.pt, best.pt
    checkpoint_type = Column(String(32), default="periodic", nullable=False)  # latest|best|periodic|final
    global_step = Column(Integer, default=0, nullable=False)
    train_loss = Column(Text, nullable=True)
    val_loss = Column(Text, nullable=True)
    perplexity = Column(Text, nullable=True)
    tokenizer_sha256 = Column(String(64), nullable=True)
    dataset_sha256 = Column(String(64), nullable=True)
    file_sha256 = Column(String(64), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class LabModelVersion(Base):
    __tablename__ = "lab_model_versions"

    id = Column(String(36), primary_key=True, default=new_uuid)
    experiment_id = Column(String(80), ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True)
    checkpoint_id = Column(String(36), ForeignKey("lab_checkpoints.id", ondelete="RESTRICT"), nullable=False, index=True)
    version_tag = Column(String(64), unique=True, nullable=False)
    tokenizer_sha256 = Column(String(64), nullable=True)
    status = Column(String(32), default="candidate", nullable=False)  # candidate | active | archived
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    promoted_at = Column(DateTime(timezone=True), nullable=True)


class LabEvaluation(Base):
    __tablename__ = "lab_evaluations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False)
    evaluation_type = Column(String(48), default="held_out_lm", nullable=False)  # held_out_lm|synthetic|external
    experiment_id = Column(String(80), ForeignKey("lab_experiments.id", ondelete="RESTRICT"), nullable=False, index=True)
    checkpoint_id = Column(String(36), ForeignKey("lab_checkpoints.id", ondelete="RESTRICT"), nullable=False, index=True)
    dataset_id = Column(String(36), ForeignKey("lab_datasets.id", ondelete="SET NULL"), nullable=True, index=True)
    tokenizer_sha256 = Column(String(64), nullable=True)
    config_json = Column(Text, default="{}", nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # pending|running|completed|failed|archived
    device = Column(String(32), default="cpu", nullable=False)
    results_json = Column(Text, nullable=True)
    failure_reason = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
