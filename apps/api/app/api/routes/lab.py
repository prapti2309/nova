"""Read-only administrator-only LAB APIs (Remediation 09.1).

Strictly GET-only, protected by require_admin, with strict path-traversal
validation and zero fabricated metrics or model metadata.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import require_admin
from app.models.schema import User

router = APIRouter(prefix="/api/v1/lab", tags=["lab"])

_SAFE_ID = re.compile(r"^[a-zA-Z0-9_-]{1,80}$")
_API_ROOT = Path(__file__).resolve().parents[3]
_REPO_ROOT = _API_ROOT.parent.parent
_EXPERIMENTS_DIR = (_REPO_ROOT / "apps" / "inference" / "experiments").resolve()
_EVALUATIONS_DIR = (_API_ROOT / "evaluations").resolve()


def _safe_child(base: Path, child_id: str) -> Path:
    if not _SAFE_ID.match(child_id):
        raise HTTPException(status_code=400, detail="Invalid identifier.")
    target = (base / child_id).resolve()
    if base not in target.parents:
        raise HTTPException(status_code=400, detail="Invalid path.")
    return target


def _read_json_safe(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (ValueError, OSError):
        return None


def _summarize_experiment(exp_dir: Path) -> dict:
    report = _read_json_safe(exp_dir / "experiment_report.json") or _read_json_safe(exp_dir / "reports" / "report.json")
    cfg = _read_json_safe(exp_dir / "config.json")
    tok_meta = _read_json_safe(exp_dir / "tok.meta.json")
    ckpt_dir = exp_dir / "checkpoints"
    ckpts = [p.name for p in ckpt_dir.glob("*.pt")] if ckpt_dir.is_dir() else []
    metrics_file = exp_dir / "metrics" / "metrics.jsonl"

    return {
        "experiment_id": exp_dir.name,
        "status": "completed" if report else "unknown",
        "experimental": True,
        "has_config": cfg is not None,
        "has_report": report is not None,
        "has_metrics": metrics_file.is_file(),
        "has_tokenizer": (exp_dir / "tok.model").is_file(),
        "tokenizer_sha256": tok_meta.get("sha256") if tok_meta else (report.get("tokenizer_sha256") if report else None),
        "checkpoints": sorted(ckpts),
        "total_params": report.get("total_params") if report else None,
        "best_val_loss": report.get("best_val_loss") if report else None,
        "metrics": report.get("metrics") if report else None,
    }


@router.get("/experiments")
def list_experiments(admin: User = Depends(require_admin)):
    if not _EXPERIMENTS_DIR.is_dir():
        return {"experiments": []}
    items = [
        _summarize_experiment(p)
        for p in sorted(_EXPERIMENTS_DIR.iterdir())
        if p.is_dir() and _SAFE_ID.match(p.name)
    ]
    return {"experiments": items}


@router.get("/experiments/{experiment_id}")
def get_experiment(experiment_id: str, admin: User = Depends(require_admin)):
    exp_dir = _safe_child(_EXPERIMENTS_DIR, experiment_id)
    if not exp_dir.is_dir():
        raise HTTPException(status_code=404, detail="Experiment not found.")
    summary = _summarize_experiment(exp_dir)
    summary["config"] = _read_json_safe(exp_dir / "config.json")
    summary["report"] = _read_json_safe(exp_dir / "experiment_report.json") or _read_json_safe(exp_dir / "reports" / "report.json")
    return {"experiment": summary}


@router.get("/experiments/{experiment_id}/metrics")
def get_experiment_metrics(
    experiment_id: str,
    limit: int = Query(default=200, ge=1, le=1000),
    admin: User = Depends(require_admin),
):
    exp_dir = _safe_child(_EXPERIMENTS_DIR, experiment_id)
    if not exp_dir.is_dir():
        raise HTTPException(status_code=404, detail="Experiment not found.")
    mf = exp_dir / "metrics" / "metrics.jsonl"
    if not mf.is_file():
        return {"experiment_id": experiment_id, "records": []}
    records = []
    for line in mf.read_text(encoding="utf-8", errors="ignore").splitlines():
        if len(records) >= limit:
            break
        raw = line.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                records.append(obj)
        except ValueError:
            continue
    return {"experiment_id": experiment_id, "records": records}


@router.get("/checkpoints")
def list_checkpoints(admin: User = Depends(require_admin)):
    if not _EXPERIMENTS_DIR.is_dir():
        return {"checkpoints": []}
    out = []
    for exp_dir in sorted(_EXPERIMENTS_DIR.iterdir()):
        if not exp_dir.is_dir() or not _SAFE_ID.match(exp_dir.name):
            continue
        ckpt_dir = exp_dir / "checkpoints"
        if not ckpt_dir.is_dir():
            continue
        for f in sorted(ckpt_dir.glob("*.pt")):
            if not f.is_file():
                continue
            st = f.stat()
            out.append(
                {
                    "experiment_id": exp_dir.name,
                    "filename": f.name,
                    "size_bytes": st.st_size,
                    "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                    "integrity_verified": False,
                }
            )
    return {"checkpoints": out}


@router.get("/models")
def list_models(admin: User = Depends(require_admin)):
    exps = list_experiments(admin=admin)["experiments"]
    return {
        "architecture": {
            "name": "NovaTransformer",
            "type": "decoder-only Transformer",
            "components": ["RMSNorm", "RoPE", "causal self-attention (MHA/GQA)", "SwiGLU"],
            "tokenizer": "SentencePiece BPE",
        },
        "models": [
            {
                "id": e["experiment_id"],
                "experimental": True,
                "trainable_conversational_ready": False,
                "total_params": e["total_params"],
                "checkpoints": e["checkpoints"],
                "tokenizer_sha256": e["tokenizer_sha256"],
                "best_val_loss": e["best_val_loss"],
            }
            for e in exps
        ],
    }


@router.get("/evaluations")
def list_evaluations(admin: User = Depends(require_admin)):
    if not _EVALUATIONS_DIR.is_dir():
        return {"evaluations": []}
    items = []
    for p in sorted(_EVALUATIONS_DIR.iterdir()):
        if not p.is_dir() or not _SAFE_ID.match(p.name):
            continue
        report = _read_json_safe(p / "report.json")
        items.append(
            {
                "evaluation_id": p.name,
                "available": report is not None,
                "model": report.get("model") if report else None,
                "dimension": report.get("dimension") if report else None,
                "corpus_sha256": report.get("corpus_sha256") if report else None,
            }
        )
    return {"evaluations": items}


@router.get("/evaluations/{evaluation_id}")
def get_evaluation(evaluation_id: str, admin: User = Depends(require_admin)):
    ev_dir = _safe_child(_EVALUATIONS_DIR, evaluation_id)
    report = _read_json_safe(ev_dir / "report.json")
    if report is None:
        raise HTTPException(status_code=404, detail="Evaluation report not found.")
    return {"evaluation_id": evaluation_id, "report": report}


@router.get("/system")
def get_system_status(admin: User = Depends(require_admin)):
    from app.core.config import get_settings
    from app.services.hardware_service import collect_snapshot

    s = get_settings()
    snap = collect_snapshot(_API_ROOT, _API_ROOT / "data" / "lab_datasets", _EXPERIMENTS_DIR)
    return {
        **snap,
        "accelerator": {
            "cuda_reported": snap["gpu"]["cuda_available"],
            "status": snap["gpu"]["status"],
            "note": "No GPU telemetry configured on CPU-only development host." if not snap["gpu"]["cuda_available"] else "CUDA device detected.",
        },
        "inference_configured": bool(s.inference_service_url),
        "semantic_indexing_enabled": s.semantic_indexing_enabled,
        "embedding_model": s.embedding_model,
    }


@router.get("/hardware/telemetry")
def get_hardware_telemetry(admin: User = Depends(require_admin)):
    from app.services.hardware_service import collect_snapshot

    return collect_snapshot(_API_ROOT, _API_ROOT / "data" / "lab_datasets", _EXPERIMENTS_DIR)


@router.get("/hardware/history")
def get_hardware_history(
    limit: int = Query(default=60, ge=1, le=120),
    admin: User = Depends(require_admin),
):
    from app.services.hardware_service import get_history

    return {"samples": get_history(limit=limit)}


# --- Remediation 09.3: Persistent Model & Dataset Registry ---
import hashlib
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import verify_csrf
from app.core.database import get_db
from app.models.schema import LabDataset, LabModel


def _require_admin_csrf(pair=Depends(verify_csrf)) -> User:
    from app.core.config import get_settings
    user = pair[0]
    if not get_settings().is_admin_email(user.email):
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return user


class ResourcePreflightReq(BaseModel):
    param_count: int = Field(ge=100, le=50_000_000_000)
    batch_size: int = Field(ge=1, le=1024)
    context_length: int = Field(ge=8, le=32768)
    grad_accum_steps: int = Field(default=1, ge=1, le=256)
    requested_device: str = Field(default="auto", max_length=16)
    allow_fallback: bool = False


@router.post("/hardware/preflight")
def preflight_training_resources(
    body: ResourcePreflightReq,
    admin: User = Depends(_require_admin_csrf),
):
    from app.services.hardware_service import collect_snapshot, estimate_training_resources

    snap = collect_snapshot(_API_ROOT, _API_ROOT / "data" / "lab_datasets", _EXPERIMENTS_DIR, record_history=False)
    return estimate_training_resources(
        param_count=body.param_count,
        batch_size=body.batch_size,
        context_length=body.context_length,
        grad_accum_steps=body.grad_accum_steps,
        requested_device=body.requested_device,
        allow_fallback=body.allow_fallback,
        snapshot=snap,
    )


class RegisterLabModelReq(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    version: str = Field(min_length=1, max_length=48)
    architecture: str = "NovaTransformer"
    config: dict = Field(default_factory=dict)
    param_count: int | None = None
    context_length: int = Field(default=2048, ge=16, le=131072)
    vocab_size: int | None = None
    tokenizer_ref: str | None = None
    checkpoint_ref: str | None = None
    experimental: bool = True


class UpdateLabModelReq(BaseModel):
    status: str | None = Field(default=None, pattern="^(registered|inactive)$")
    checkpoint_ref: str | None = None
    tokenizer_ref: str | None = None


class RegisterLabDatasetReq(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    version: str = Field(min_length=1, max_length=48)
    format: str = Field(pattern="^(txt|jsonl)$")
    source: str = Field(min_length=1, max_length=255)
    licence: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=5_000_000)


def _ser_model(m: LabModel) -> dict:
    return {
        "id": m.id,
        "name": m.name,
        "version": m.version,
        "architecture": m.architecture,
        "config": json.loads(m.config_json or "{}"),
        "param_count": m.param_count,
        "context_length": m.context_length,
        "vocab_size": m.vocab_size,
        "tokenizer_ref": m.tokenizer_ref,
        "checkpoint_ref": m.checkpoint_ref,
        "status": m.status,
        "experimental": m.experimental,
        "created_at": m.created_at.isoformat(),
    }


def _ser_dataset(d: LabDataset) -> dict:
    return {
        "id": d.id,
        "name": d.name,
        "version": d.version,
        "format": d.format,
        "source": d.source,
        "licence": d.licence,
        "sha256": d.sha256,
        "size_bytes": d.size_bytes,
        "record_count": d.record_count,
        "status": d.status,
        "created_at": d.created_at.isoformat(),
    }


@router.get("/registry/models")
def list_registry_models(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = db.query(LabModel).order_by(LabModel.created_at.desc()).all()
    return {"models": [_ser_model(m) for m in items]}


@router.post("/registry/models", status_code=201)
def register_registry_model(payload: RegisterLabModelReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    if db.query(LabModel).filter(LabModel.name == payload.name, LabModel.version == payload.version).first():
        raise HTTPException(status_code=409, detail="Model name and version already registered.")
    m = LabModel(
        name=payload.name,
        version=payload.version,
        architecture=payload.architecture,
        config_json=json.dumps(payload.config),
        param_count=payload.param_count,
        context_length=payload.context_length,
        vocab_size=payload.vocab_size,
        tokenizer_ref=payload.tokenizer_ref,
        checkpoint_ref=payload.checkpoint_ref,
        experimental=payload.experimental,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"model": _ser_model(m)}


@router.patch("/registry/models/{model_id}")
def update_registry_model(model_id: str, payload: UpdateLabModelReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    m = db.query(LabModel).filter(LabModel.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Registered model not found.")
    if payload.status is not None:
        m.status = payload.status
    if payload.checkpoint_ref is not None:
        m.checkpoint_ref = payload.checkpoint_ref
    if payload.tokenizer_ref is not None:
        m.tokenizer_ref = payload.tokenizer_ref
    db.commit()
    db.refresh(m)
    return {"model": _ser_model(m)}


@router.get("/registry/datasets")
def list_registry_datasets(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = db.query(LabDataset).order_by(LabDataset.created_at.desc()).all()
    return {"datasets": [_ser_dataset(d) for d in items]}


@router.post("/registry/datasets", status_code=201)
def register_registry_dataset(payload: RegisterLabDatasetReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    raw_lines = [ln.strip() for ln in payload.content.splitlines() if ln.strip()]
    if not raw_lines:
        raise HTTPException(status_code=400, detail="Dataset contains no records.")
    if payload.format == "jsonl":
        for ln in raw_lines:
            try:
                obj = json.loads(ln)
                if not isinstance(obj, dict) or not str(obj.get("text", "")).strip():
                    raise ValueError("Missing text field")
            except ValueError:
                raise HTTPException(status_code=400, detail="Malformed JSONL record.")

    import os
    import tempfile
    import uuid
    from app.core.config import get_settings

    raw_bytes = payload.content.encode("utf-8")
    if len(raw_bytes) > 5_000_000:
        raise HTTPException(status_code=413, detail="Dataset exceeds 5 MB byte limit.")
    digest = hashlib.sha256(raw_bytes).hexdigest()
    if db.query(LabDataset).filter(LabDataset.sha256 == digest).first():
        raise HTTPException(status_code=409, detail="Dataset with identical checksum already registered.")

    # Atomic write to private storage using generated UUID key (never client paths)
    store_dir = Path(get_settings().lab_dataset_dir).resolve()
    store_dir.mkdir(parents=True, exist_ok=True)
    storage_key = f"{uuid.uuid4().hex}.{payload.format}"
    target = store_dir / storage_key
    fd, tmp_name = tempfile.mkstemp(dir=str(store_dir), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw_bytes)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise HTTPException(status_code=500, detail="Failed to store dataset file.")

    ds = LabDataset(
        name=payload.name,
        version=payload.version,
        format=payload.format,
        source=payload.source,
        licence=payload.licence,
        sha256=digest,
        storage_key=storage_key,
        size_bytes=len(raw_bytes),
        record_count=len(raw_lines),
        status="validated",
    )
    try:
        db.add(ds)
        db.commit()
        db.refresh(ds)
    except Exception:
        db.rollback()
        if target.exists():
            target.unlink()
        raise
    return {"dataset": _ser_dataset(ds)}


@router.delete("/registry/datasets/{dataset_id}")
def deactivate_registry_dataset(dataset_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    ds = db.query(LabDataset).filter(LabDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Registered dataset not found.")
    ds.status = "inactive"
    db.commit()
    return {"ok": True, "status": ds.status}


@router.get("/registry/models/{model_id}")
def get_registry_model(model_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = db.query(LabModel).filter(LabModel.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Registered model not found.")
    return {"model": _ser_model(m)}


@router.get("/registry/datasets/{dataset_id}")
def get_registry_dataset(dataset_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ds = db.query(LabDataset).filter(LabDataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Registered dataset not found.")
    return {"dataset": _ser_dataset(ds)}


# --- Phase 09.4: Persistent Training Job Orchestration ---
from app.models.schema import LabTrainingJob, utcnow

_ACTIVE_JOB_STATES = ("queued", "preparing", "running")


class CreateTrainingJobReq(BaseModel):
    model_id: str
    dataset_id: str
    experiment_id: str = Field(min_length=2, max_length=80)
    total_steps: int = Field(default=40, ge=1, le=1_000_000)
    config: dict = Field(default_factory=dict)


def _ser_job(j: LabTrainingJob) -> dict:
    return {
        "id": j.id,
        "model_id": j.model_id,
        "dataset_id": j.dataset_id,
        "experiment_id": j.experiment_id,
        "status": j.status,
        "config": json.loads(j.config_json or "{}"),
        "current_step": j.current_step,
        "total_steps": j.total_steps,
        "train_loss": j.train_loss,
        "val_loss": j.val_loss,
        "tokens_processed": j.tokens_processed,
        "failure_reason": j.failure_reason,
        "cancel_requested": j.cancel_requested,
        "checkpoint_ref": j.checkpoint_ref,
        "created_at": j.created_at.isoformat(),
    }


@router.get("/training/jobs")
def list_training_jobs(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = db.query(LabTrainingJob).order_by(LabTrainingJob.created_at.desc()).all()
    return {"jobs": [_ser_job(j) for j in items]}


@router.post("/training/jobs", status_code=201)
def create_training_job(payload: CreateTrainingJobReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    if not _SAFE_ID.match(payload.experiment_id):
        raise HTTPException(status_code=400, detail="Invalid experiment identifier.")
    if payload.experiment_id.lower() == "exp01":
        raise HTTPException(status_code=409, detail="EXP01 is an immutable baseline and cannot be overwritten.")

    model = db.query(LabModel).filter(LabModel.id == payload.model_id, LabModel.status == "registered").first()
    if not model:
        raise HTTPException(status_code=404, detail="Registered active model not found.")
    dataset = db.query(LabDataset).filter(LabDataset.id == payload.dataset_id, LabDataset.status == "validated").first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Validated active dataset not found.")

    active = (
        db.query(LabTrainingJob)
        .filter(LabTrainingJob.experiment_id == payload.experiment_id, LabTrainingJob.status.in_(_ACTIVE_JOB_STATES))
        .first()
    )
    if active:
        raise HTTPException(status_code=409, detail="An active training job already exists for this experiment.")

    job = LabTrainingJob(
        model_id=model.id,
        dataset_id=dataset.id,
        experiment_id=payload.experiment_id,
        status="queued",
        total_steps=payload.total_steps,
        config_json=json.dumps(payload.config),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"job": _ser_job(job)}


@router.get("/training/jobs/{job_id}")
def get_training_job(job_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    j = db.query(LabTrainingJob).filter(LabTrainingJob.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="Training job not found.")
    return {"job": _ser_job(j)}


@router.post("/training/jobs/{job_id}/cancel")
def cancel_training_job(job_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    j = db.query(LabTrainingJob).filter(LabTrainingJob.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="Training job not found.")
    if j.status not in _ACTIVE_JOB_STATES:
        raise HTTPException(status_code=409, detail=f"Job in status '{j.status}' cannot be cancelled.")
    j.cancel_requested = True
    if j.status == "queued":
        j.status = "cancelled"
        j.finished_at = utcnow()
    db.commit()
    db.refresh(j)
    return {"job": _ser_job(j)}


@router.post("/training/jobs/{job_id}/resume")
def resume_training_job(job_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    j = db.query(LabTrainingJob).filter(LabTrainingJob.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="Training job not found.")
    if j.status not in ("interrupted", "cancelled"):
        raise HTTPException(status_code=409, detail=f"Job in status '{j.status}' cannot be resumed.")
    if not j.checkpoint_ref:
        raise HTTPException(status_code=409, detail="No recoverable checkpoint is associated with this job.")
    j.status = "queued"
    j.cancel_requested = False
    j.finished_at = None
    db.commit()
    db.refresh(j)
    return {"job": _ser_job(j)}


# --- Phase 09.6: Experiment, Checkpoint & Model Version Management ---
from app.models.schema import LabCheckpoint, LabExperiment, LabModelVersion


class CreateExperimentReq(BaseModel):
    id: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    model_id: str | None = None
    dataset_id: str | None = None
    config: dict = Field(default_factory=dict)
    tokenizer_sha256: str | None = None


class UpdateExperimentReq(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)


class RegisterCheckpointReq(BaseModel):
    experiment_id: str
    job_id: str | None = None
    storage_name: str = Field(min_length=1, max_length=120)
    checkpoint_type: str = Field(default="periodic", max_length=32)
    global_step: int = Field(ge=0)
    train_loss: str | None = None
    val_loss: str | None = None
    perplexity: str | None = None
    tokenizer_sha256: str | None = None
    dataset_sha256: str | None = None


class RegisterModelVersionReq(BaseModel):
    experiment_id: str
    checkpoint_id: str
    version_tag: str = Field(min_length=1, max_length=64)
    notes: str = Field(default="", max_length=1000)


def _ser_exp(e: LabExperiment) -> dict:
    return {
        "id": e.id,
        "name": e.name,
        "description": e.description,
        "model_id": e.model_id,
        "dataset_id": e.dataset_id,
        "config": json.loads(e.config_json or "{}"),
        "tokenizer_sha256": e.tokenizer_sha256,
        "status": e.status,
        "best_val_loss": e.best_val_loss,
        "latest_global_step": e.latest_global_step,
        "created_at": e.created_at.isoformat() if e.created_at else None,
        "updated_at": e.updated_at.isoformat() if e.updated_at else None,
    }


def _ser_ckpt(c: LabCheckpoint) -> dict:
    return {
        "id": c.id,
        "experiment_id": c.experiment_id,
        "job_id": c.job_id,
        "storage_name": c.storage_name,
        "checkpoint_type": c.checkpoint_type,
        "global_step": c.global_step,
        "train_loss": c.train_loss,
        "val_loss": c.val_loss,
        "perplexity": c.perplexity,
        "tokenizer_sha256": c.tokenizer_sha256,
        "dataset_sha256": c.dataset_sha256,
        "file_sha256": c.file_sha256,
        "size_bytes": c.size_bytes,
        "verified": c.verified,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


def _ser_ver(v: LabModelVersion) -> dict:
    return {
        "id": v.id,
        "experiment_id": v.experiment_id,
        "checkpoint_id": v.checkpoint_id,
        "version_tag": v.version_tag,
        "tokenizer_sha256": v.tokenizer_sha256,
        "status": v.status,
        "notes": v.notes,
        "created_at": v.created_at.isoformat() if v.created_at else None,
        "promoted_at": v.promoted_at.isoformat() if v.promoted_at else None,
    }


@router.get("/registry/experiments")
def list_registry_experiments(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(LabExperiment).order_by(LabExperiment.created_at.desc()).all()
    return {"experiments": [_ser_exp(r) for r in rows]}


@router.post("/registry/experiments", status_code=201)
def create_registry_experiment(body: CreateExperimentReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    if not _SAFE_ID.match(body.id):
        raise HTTPException(status_code=400, detail="Invalid experiment ID.")
    if body.id.lower() == "exp01":
        raise HTTPException(status_code=409, detail="EXP01 is reserved and immutable.")
    if db.query(LabExperiment).filter(LabExperiment.id == body.id).first():
        raise HTTPException(status_code=409, detail="Experiment ID already exists.")
    e = LabExperiment(
        id=body.id,
        name=body.name,
        description=body.description,
        model_id=body.model_id,
        dataset_id=body.dataset_id,
        config_json=json.dumps(body.config),
        tokenizer_sha256=body.tokenizer_sha256,
        status="active",
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return {"experiment": _ser_exp(e)}


@router.patch("/registry/experiments/{experiment_id}")
def update_registry_experiment(experiment_id: str, body: UpdateExperimentReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    e = db.query(LabExperiment).filter(LabExperiment.id == experiment_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    if e.id.lower() == "exp01" or e.status == "immutable":
        raise HTTPException(status_code=409, detail="Immutable experiment cannot be modified.")
    if body.name is not None:
        e.name = body.name
    if body.description is not None:
        e.description = body.description
    db.commit()
    db.refresh(e)
    return {"experiment": _ser_exp(e)}


@router.post("/registry/experiments/{experiment_id}/archive")
def archive_registry_experiment(experiment_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    e = db.query(LabExperiment).filter(LabExperiment.id == experiment_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    if e.id.lower() == "exp01" or e.status == "immutable":
        raise HTTPException(status_code=409, detail="EXP01 cannot be archived or deleted.")
    e.status = "archived"
    db.commit()
    db.refresh(e)
    return {"experiment": _ser_exp(e)}


@router.get("/registry/experiments/compare")
def compare_experiments(a: str = Query(...), b: str = Query(...), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ea = db.query(LabExperiment).filter(LabExperiment.id == a).first()
    eb = db.query(LabExperiment).filter(LabExperiment.id == b).first()
    if not ea or not eb:
        raise HTTPException(status_code=404, detail="One or both experiments not found.")
    comparable = (ea.dataset_id == eb.dataset_id) and (ea.tokenizer_sha256 == eb.tokenizer_sha256)
    return {
        "a": _ser_exp(ea),
        "b": _ser_exp(eb),
        "directly_comparable": comparable,
        "comparability_note": (
            "Experiments share dataset and tokenizer."
            if comparable
            else "Dataset or tokenizer differs; metrics are not directly comparable."
        ),
    }


@router.post("/registry/checkpoints", status_code=201)
def register_checkpoint(body: RegisterCheckpointReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    exp_dir = _safe_child(_EXPERIMENTS_DIR, body.experiment_id)
    if not re.match(r"^[a-zA-Z0-9._-]{1,120}\.pt$", body.storage_name):
        raise HTTPException(status_code=400, detail="Invalid checkpoint filename.")
    ckpt_file = (exp_dir / "checkpoints" / body.storage_name).resolve()
    if exp_dir not in ckpt_file.parents or not ckpt_file.is_file():
        raise HTTPException(status_code=404, detail="Checkpoint file not found inside experiment directory.")
    raw = ckpt_file.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    e = db.query(LabExperiment).filter(LabExperiment.id == body.experiment_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Experiment record not found.")
    c = LabCheckpoint(
        experiment_id=body.experiment_id,
        job_id=body.job_id,
        storage_name=body.storage_name,
        checkpoint_type=body.checkpoint_type,
        global_step=body.global_step,
        train_loss=body.train_loss,
        val_loss=body.val_loss,
        perplexity=body.perplexity,
        tokenizer_sha256=body.tokenizer_sha256,
        dataset_sha256=body.dataset_sha256,
        file_sha256=sha,
        size_bytes=len(raw),
        verified=True,
    )
    db.add(c)
    if body.global_step > e.latest_global_step:
        e.latest_global_step = body.global_step
    db.commit()
    db.refresh(c)
    return {"checkpoint": _ser_ckpt(c)}


@router.get("/registry/checkpoints")
def list_registry_checkpoints(experiment_id: str | None = None, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.query(LabCheckpoint)
    if experiment_id:
        q = q.filter(LabCheckpoint.experiment_id == experiment_id)
    return {"checkpoints": [_ser_ckpt(r) for r in q.order_by(LabCheckpoint.created_at.desc()).all()]}


@router.post("/registry/checkpoints/{checkpoint_id}/verify")
def verify_registry_checkpoint(checkpoint_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    c = db.query(LabCheckpoint).filter(LabCheckpoint.id == checkpoint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Checkpoint not found.")
    exp_dir = _safe_child(_EXPERIMENTS_DIR, c.experiment_id)
    ckpt_file = (exp_dir / "checkpoints" / c.storage_name).resolve()
    if exp_dir not in ckpt_file.parents or not ckpt_file.is_file():
        c.verified = False
        db.commit()
        return {"verified": False, "reason": "Checkpoint file missing."}
    actual_sha = hashlib.sha256(ckpt_file.read_bytes()).hexdigest()
    ok = actual_sha == c.file_sha256
    c.verified = ok
    db.commit()
    return {"verified": ok, "expected_sha256": c.file_sha256, "actual_sha256": actual_sha}


@router.delete("/registry/checkpoints/{checkpoint_id}")
def delete_registry_checkpoint(checkpoint_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    c = db.query(LabCheckpoint).filter(LabCheckpoint.id == checkpoint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Checkpoint not found.")
    if c.experiment_id.lower() == "exp01":
        raise HTTPException(status_code=409, detail="EXP01 checkpoints are protected and cannot be deleted.")
    active_job = db.query(LabTrainingJob).filter(
        LabTrainingJob.experiment_id == c.experiment_id,
        LabTrainingJob.status.in_(("queued", "preparing", "running")),
    ).first()
    if active_job:
        raise HTTPException(status_code=409, detail="Cannot delete checkpoint while an active job uses this experiment.")
    remaining = db.query(LabCheckpoint).filter(LabCheckpoint.experiment_id == c.experiment_id).count()
    if remaining <= 1:
        raise HTTPException(status_code=409, detail="Cannot delete the last remaining checkpoint for an experiment.")
    db.delete(c)
    db.commit()
    return {"deleted": True, "id": checkpoint_id}


@router.post("/registry/model-versions", status_code=201)
def register_model_version(body: RegisterModelVersionReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    c = db.query(LabCheckpoint).filter(LabCheckpoint.id == body.checkpoint_id, LabCheckpoint.experiment_id == body.experiment_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Checkpoint not found for the specified experiment.")
    if db.query(LabModelVersion).filter(LabModelVersion.version_tag == body.version_tag).first():
        raise HTTPException(status_code=409, detail="Version tag already exists.")
    v = LabModelVersion(
        experiment_id=body.experiment_id,
        checkpoint_id=body.checkpoint_id,
        version_tag=body.version_tag,
        tokenizer_sha256=c.tokenizer_sha256,
        status="candidate",
        notes=body.notes,
    )
    db.add(v)
    db.commit()
    db.refresh(v)
    return {"model_version": _ser_ver(v)}


@router.get("/registry/model-versions")
def list_model_versions(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(LabModelVersion).order_by(LabModelVersion.created_at.desc()).all()
    return {"model_versions": [_ser_ver(r) for r in rows]}


@router.post("/registry/model-versions/{version_id}/promote")
def promote_model_version(version_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    v = db.query(LabModelVersion).filter(LabModelVersion.id == version_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Model version not found.")
    if v.status == "archived":
        raise HTTPException(status_code=409, detail="Archived model version cannot be promoted.")
    db.query(LabModelVersion).filter(LabModelVersion.status == "active").update({"status": "candidate"})
    v.status = "active"
    v.promoted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(v)
    return {"model_version": _ser_ver(v)}


# --- Phase 09.7: Model Evaluation Studio & Quality Analysis ---
from app.models.schema import LabEvaluation


class CreateEvaluationReq(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    evaluation_type: str = Field(default="held_out_lm", max_length=48)
    experiment_id: str
    checkpoint_id: str
    dataset_id: str | None = None
    device: str = Field(default="cpu", max_length=16)
    config: dict = Field(default_factory=dict)


def _ser_eval(ev: LabEvaluation) -> dict:
    return {
        "id": ev.id,
        "name": ev.name,
        "evaluation_type": ev.evaluation_type,
        "experiment_id": ev.experiment_id,
        "checkpoint_id": ev.checkpoint_id,
        "dataset_id": ev.dataset_id,
        "tokenizer_sha256": ev.tokenizer_sha256,
        "config": json.loads(ev.config_json or "{}"),
        "status": ev.status,
        "device": ev.device,
        "results": json.loads(ev.results_json) if ev.results_json else None,
        "failure_reason": ev.failure_reason,
        "started_at": ev.started_at.isoformat() if ev.started_at else None,
        "completed_at": ev.completed_at.isoformat() if ev.completed_at else None,
        "created_at": ev.created_at.isoformat() if ev.created_at else None,
    }


@router.get("/registry/evaluations")
def list_registry_evaluations(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(LabEvaluation).order_by(LabEvaluation.created_at.desc()).all()
    return {"evaluations": [_ser_eval(r) for r in rows]}


@router.post("/registry/evaluations", status_code=201)
def create_registry_evaluation(body: CreateEvaluationReq, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    ckpt = db.query(LabCheckpoint).filter(
        LabCheckpoint.id == body.checkpoint_id,
        LabCheckpoint.experiment_id == body.experiment_id,
    ).first()
    if not ckpt:
        raise HTTPException(status_code=404, detail="Checkpoint not found for experiment.")
    ev = LabEvaluation(
        name=body.name,
        evaluation_type=body.evaluation_type,
        experiment_id=body.experiment_id,
        checkpoint_id=body.checkpoint_id,
        dataset_id=body.dataset_id,
        tokenizer_sha256=ckpt.tokenizer_sha256,
        config_json=json.dumps(body.config),
        status="pending",
        device=body.device,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {"evaluation": _ser_eval(ev)}


@router.get("/registry/evaluations/compare")
def compare_registry_evaluations(a: str = Query(...), b: str = Query(...), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ea = db.query(LabEvaluation).filter(LabEvaluation.id == a).first()
    eb = db.query(LabEvaluation).filter(LabEvaluation.id == b).first()
    if not ea or not eb:
        raise HTTPException(status_code=404, detail="One or both evaluations not found.")
    compatible = (ea.tokenizer_sha256 == eb.tokenizer_sha256) and (ea.dataset_id == eb.dataset_id)
    return {
        "a": _ser_eval(ea),
        "b": _ser_eval(eb),
        "directly_comparable": compatible,
        "comparability_note": (
            "Evaluations share tokenizer and evaluation dataset."
            if compatible
            else "Tokenizer or evaluation dataset differs; scores are not directly comparable."
        ),
    }


@router.get("/registry/evaluations/{evaluation_id}")
def get_registry_evaluation(evaluation_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    ev = db.query(LabEvaluation).filter(LabEvaluation.id == evaluation_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    return {"evaluation": _ser_eval(ev)}


@router.post("/registry/evaluations/{evaluation_id}/archive")
def archive_registry_evaluation(evaluation_id: str, admin: User = Depends(_require_admin_csrf), db: Session = Depends(get_db)):
    ev = db.query(LabEvaluation).filter(LabEvaluation.id == evaluation_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    ev.status = "archived"
    db.commit()
    db.refresh(ev)
    return {"evaluation": _ser_eval(ev)}
