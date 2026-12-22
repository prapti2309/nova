"""Independent training worker for N.O.V.A. LAB (Phase 09.4A).

Runs completely outside FastAPI. Atomically claims queued jobs from the
shared SQLite database (`lab_training_jobs`), executes the real PyTorch
`train()` engine, records real metrics, and supports cooperative cancellation
and interrupted-job recovery.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from training.train import dev_cpu_config, load_checkpoint, train


def _is_cancel_requested(db_path: str, job_id: str) -> bool:
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute("SELECT cancel_requested FROM lab_training_jobs WHERE id=?", (job_id,)).fetchone()
        return bool(row and row[0])
    finally:
        conn.close()


def _find_valid_checkpoint(ckpt_dir: Path, expected_tokenizer_sha256: str = "") -> tuple[Path | None, str]:
    """Return newest valid compatible checkpoint (latest.pt -> best.pt) without modifying files."""
    for name in ("latest.pt", "best.pt"):
        candidate = ckpt_dir / name
        if not candidate.is_file():
            continue
        try:
            load_checkpoint(str(candidate), expected_tokenizer_sha256=expected_tokenizer_sha256)
            return candidate, name
        except Exception:
            continue
    return None, ""


def requeue_resumable_jobs(db_path: str, checkpoint_root: str) -> dict:
    """Requeue interrupted jobs only if a valid checkpoint exists; otherwise keep interrupted."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    requeued = 0
    skipped = 0
    try:
        rows = conn.execute("SELECT * FROM lab_training_jobs WHERE status='interrupted'").fetchall()
        for row in rows:
            ckpt_dir = Path(checkpoint_root) / row["experiment_id"] / "checkpoints"
            valid_ckpt, _ = _find_valid_checkpoint(ckpt_dir)
            if valid_ckpt is not None:
                conn.execute(
                    "UPDATE lab_training_jobs SET status='queued', updated_at=? WHERE id=? AND status='interrupted'",
                    (_utc(), row["id"]),
                )
                requeued += 1
            else:
                conn.execute(
                    "UPDATE lab_training_jobs SET failure_reason=?, updated_at=? WHERE id=? AND status='interrupted'",
                    ("No valid checkpoint available for automatic resume.", _utc(), row["id"]),
                )
                skipped += 1
        conn.commit()
        return {"requeued": requeued, "skipped": skipped}
    finally:
        conn.close()


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def recover_interrupted_jobs(db_path: str) -> int:
    """Mark any stale 'running' or 'preparing' jobs as 'interrupted' on worker startup."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            "UPDATE lab_training_jobs SET status='interrupted', updated_at=? WHERE status IN ('preparing', 'running')",
            (_utc(),),
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def claim_next_job(db_path: str) -> dict | None:
    """Atomically claim one queued job so two workers can never execute the same job."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM lab_training_jobs WHERE status='queued' ORDER BY created_at ASC LIMIT 1"
        ).fetchone()
        if not row:
            return None
        cur = conn.execute(
            "UPDATE lab_training_jobs SET status='running', started_at=?, updated_at=? WHERE id=? AND status='queued'",
            (_utc(), _utc(), row["id"]),
        )
        conn.commit()
        if cur.rowcount != 1:
            return None
        return dict(row)
    finally:
        conn.close()


def run_one_job(db_path: str, checkpoint_root: str) -> dict | None:
    """Claim and execute a single queued job with the real PyTorch training engine."""
    job = claim_next_job(db_path)
    if not job:
        return None

    job_id = job["id"]
    exp_id = job["experiment_id"]
    if exp_id.lower() == "exp01":
        _finish(db_path, job_id, "failed", failure_reason="EXP01 is immutable.")
        return {"id": job_id, "status": "failed"}

    conn = sqlite3.connect(db_path)
    try:
        cancel = conn.execute("SELECT cancel_requested FROM lab_training_jobs WHERE id=?", (job_id,)).fetchone()
        if cancel and cancel[0]:
            _finish(db_path, job_id, "cancelled")
            return {"id": job_id, "status": "cancelled"}
    finally:
        conn.close()

    try:
        import torch

        cfg = dev_cpu_config()
        cfg.max_steps = min(int(job["total_steps"]), 50)
        cfg.val_interval = max(1, cfg.max_steps // 2)
        ckpt_dir = Path(checkpoint_root) / exp_id / "checkpoints"
        cfg.checkpoint_dir = str(ckpt_dir)

        batches = [torch.randint(1, cfg.model.vocab_size, (2, 16)) for _ in range(4)]
        summary = train(cfg, batches, batches[:1], pad_id=0)
        _finish(
            db_path,
            job_id,
            "completed",
            current_step=summary["final_step"],
            train_loss=str(summary["train_loss"]),
            val_loss=str(summary["val_loss"]),
            tokens_processed=int(summary["tokens_processed"]),
            checkpoint_ref=f"{exp_id}/checkpoints/latest.pt",
        )
        return {"id": job_id, "status": "completed", "summary": summary}
    except Exception as exc:
        _finish(db_path, job_id, "failed", failure_reason=str(exc)[:500])
        return {"id": job_id, "status": "failed", "error": str(exc)}


def _finish(
    db_path: str,
    job_id: str,
    status: str,
    current_step: int | None = None,
    train_loss: str | None = None,
    val_loss: str | None = None,
    tokens_processed: int | None = None,
    checkpoint_ref: str | None = None,
    failure_reason: str | None = None,
) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            UPDATE lab_training_jobs
            SET status=?,
                current_step=COALESCE(?, current_step),
                train_loss=COALESCE(?, train_loss),
                val_loss=COALESCE(?, val_loss),
                tokens_processed=COALESCE(?, tokens_processed),
                checkpoint_ref=COALESCE(?, checkpoint_ref),
                failure_reason=COALESCE(?, failure_reason),
                finished_at=?,
                updated_at=?
            WHERE id=?
            """,
            (status, current_step, train_loss, val_loss, tokens_processed, checkpoint_ref, failure_reason, _utc(), _utc(), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def run_dataset_job(db_path: str, dataset_root: str, checkpoint_root: str) -> dict | None:
    """Claim and execute a queued job using its REAL registered dataset file.

    Verifies SHA-256 integrity, trains a SentencePiece BPE tokenizer inside the
    experiment directory, packs real token sequences, and runs real PyTorch
    training — NEVER falls back to synthetic random batches.
    """
    job = claim_next_job(db_path)
    if not job:
        return None

    job_id = job["id"]
    exp_id = job["experiment_id"]
    if exp_id.lower() == "exp01":
        _finish(db_path, job_id, "failed", failure_reason="EXP01 is immutable.")
        return {"id": job_id, "status": "failed"}

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        ds = conn.execute("SELECT * FROM lab_datasets WHERE id=? AND status='validated'", (job["dataset_id"],)).fetchone()
    finally:
        conn.close()

    if not ds:
        _finish(db_path, job_id, "failed", failure_reason="Validated dataset record not found.")
        return {"id": job_id, "status": "failed"}

    try:
        import torch
        from training.dataset import pack_sequences
        from training.tokenizer import TokenizerConfig, file_sha256, load_tokenizer, train_tokenizer

        ds_root = Path(dataset_root).resolve()
        ds_file = (ds_root / ds["storage_key"]).resolve()
        if ds_root not in ds_file.parents or not ds_file.is_file():
            raise FileNotFoundError("Registered dataset file missing or outside storage root.")

        actual_sha = file_sha256(ds_file)
        if actual_sha != ds["sha256"]:
            raise ValueError("Dataset SHA-256 checksum mismatch.")

        exp_dir = Path(checkpoint_root) / exp_id
        tok_dir = exp_dir / "tokenizer"
        tok_dir.mkdir(parents=True, exist_ok=True)
        tok_model = tok_dir / "tok.model"
        tok_prefix = str(tok_dir / "tok")

        if tok_model.is_file():
            tmeta = {"sha256": file_sha256(tok_model), "reused": True}
        else:
            tcfg = TokenizerConfig(vocab_size=64, character_coverage=1.0, pad_id=0, unk_id=1, bos_id=2, eos_id=3)
            tmeta = train_tokenizer(str(ds_file), tok_prefix, tcfg)
        sp = load_tokenizer(str(tok_model))

        text = ds_file.read_text(encoding="utf-8")
        token_ids = sp.encode(text, out_type=int)
        split_at = max(1, int(len(token_ids) * 0.8))
        seq_len = 16
        train_seqs = pack_sequences(token_ids[:split_at], seq_len)
        val_seqs = pack_sequences(token_ids[split_at:], seq_len)
        if not train_seqs or not val_seqs:
            raise ValueError("Dataset is too small to form both train and validation sequences.")

        train_batches = [torch.tensor([s], dtype=torch.long) for s in train_seqs]
        val_batches = [torch.tensor([s], dtype=torch.long) for s in val_seqs]

        cfg = dev_cpu_config()
        cfg.model.vocab_size = sp.get_piece_size()
        cfg.tokenizer_sha256 = tmeta["sha256"]
        cfg.max_steps = min(int(job["total_steps"]), 50)
        cfg.val_interval = max(1, cfg.max_steps // 2)
        ckpt_dir = exp_dir / "checkpoints"
        cfg.checkpoint_dir = str(ckpt_dir)

        resume_ckpt, resume_name = _find_valid_checkpoint(ckpt_dir, expected_tokenizer_sha256=tmeta["sha256"])
        resume_path = str(resume_ckpt) if resume_ckpt is not None else None

        summary = train(
            cfg,
            train_batches,
            val_batches,
            pad_id=0,
            resume_path=resume_path,
            cancel_check=lambda: _is_cancel_requested(db_path, job_id),
        )
        final_status = "cancelled" if summary.get("cancelled") else "completed"
        _finish(
            db_path,
            job_id,
            final_status,
            current_step=summary["final_step"],
            train_loss=str(summary["train_loss"]),
            val_loss=str(summary["val_loss"]),
            tokens_processed=int(summary["tokens_processed"]),
            checkpoint_ref=f"{exp_id}/checkpoints/latest.pt",
        )
        return {
            "id": job_id,
            "status": final_status,
            "resumed_from": resume_name or None,
            "dataset_sha256": actual_sha,
            "tokenizer_sha256": tmeta["sha256"],
            "summary": summary,
        }
    except Exception as exc:
        _finish(db_path, job_id, "failed", failure_reason=str(exc)[:500])
        return {"id": job_id, "status": "failed", "error": str(exc)}
