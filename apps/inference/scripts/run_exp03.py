"""Phase 10.6.4: Controlled EXP03 execution reusing EXP02 Tokenizer v2.

Strictly isolated under apps/inference/experiments/exp03/.
Does NOT modify EXP01, EXP02, or NovaTransformer.
"""
import ctypes
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.dataset import pack_sequences
from training.eval_studio import evaluate_checkpoint
from training.tokenizer import file_sha256, load_tokenizer
from training.train import TrainConfig, load_checkpoint, train

EXP02_TOK_PATH = INFERENCE_DIR / "experiments" / "exp02" / "tokenizer" / "tok.model"
EXP02_TOK_SHA = "64863f136acc0d9615e171680b3796c1f0570128e04214eb9911321c6b95104d"


def avail_ram_mb() -> float:
    class MS(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    s = MS()
    s.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return round(s.ullAvailPhys / (1024 ** 2), 1)


TRAIN_SENTENCES = [
    "Language models predict the next token using patterns learned from text sequences.",
    "Causal self-attention prevents each token from looking ahead to future tokens.",
    "Rotary positional embeddings encode relative order directly inside attention heads.",
    "RMSNorm scales activations by their root mean square for stable gradient flow.",
    "SwiGLU blends a gated SiLU activation with a linear projection in every layer.",
    "Subword tokenization splits rare words into common pieces that share meaning.",
    "Byte pair encoding merges frequent adjacent symbols iteratively during vocabulary building.",
    "Checkpoints store model weights, optimizer moments, step counts, and random states.",
    "Atomic checkpoint writes protect against partial files when a process terminates early.",
    "Validation splits measure generalization on text that never appeared during training.",
    "Overfitting occurs when training loss drops while held-out validation loss rises.",
    "Perplexity summarizes uncertainty by exponentiating the mean cross-entropy loss.",
    "Gradient clipping bounds parameter updates to avoid exploding numerical values.",
    "Cosine learning rate decay smoothly lowers the step size across training steps.",
    "AdamW decouples weight decay from adaptive gradient momentum updates.",
    "Reproducible research records exact random seeds, configs, and artifact checksums.",
    "SHA-256 hashes detect accidental corruption or silent modification of saved files.",
    "Deterministic data splits ensure fair comparisons between separate model experiments.",
    "FastAPI serves structured JSON endpoints with automatic request validation.",
    "Authentication confirms a user identity before granting access to protected routes.",
    "Authorization enforces role boundaries so administrators control engineering tools.",
    "CSRF tokens protect cookie-authenticated mutations against forged cross-site requests.",
    "Rate limiting slows repeated abusive requests to login and completion endpoints.",
    "Password hashing with Argon2id resists brute-force attacks with memory hardness.",
    "SQLite provides a reliable single-file database for local development workflows.",
    "PostgreSQL scales relational workloads with concurrent transactions and indexing.",
    "Alembic manages incremental schema migrations without destroying existing user records.",
    "Retrieval-augmented generation fetches relevant text before generating an answer.",
    "Dense embeddings place sentences with similar topics near each other in vector space.",
    "Cosine similarity compares normalized vectors by measuring the angle between them.",
    "Chunking divides long documents into manageable passages with source page metadata.",
    "Keyword search matches exact terms while semantic search captures paraphrased meaning.",
    "PDF extraction reads text page by page while enforcing strict size and page limits.",
    "DOCX files store structured paragraphs inside compressed XML archives.",
    "Empty or corrupted documents must fail safely instead of polluting the index.",
    "Private storage keeps uploaded documents outside publicly served web directories.",
    "Hardware telemetry monitors available memory, disk capacity, and compute devices.",
    "Resource preflight rejects training jobs whose memory estimate exceeds safe limits.",
    "Explicit device selection prevents silent fallback from GPU to CPU execution.",
    "Model registries track architecture configs, versions, and promotion history.",
    "Candidate model versions require explicit administrator approval before activation.",
    "Experiment tracking links each training run to its dataset and tokenizer provenance.",
    "Immutable baseline checkpoints preserve reference results for future comparisons.",
    "Mid-loop cancellation stops training cleanly between optimization steps.",
    "Cooperative workers save a recoverable checkpoint when asked to cancel early.",
    "Crash recovery marks interrupted jobs so they can resume from valid checkpoints.",
    "Corrupted newest checkpoints fall back safely to earlier verified best checkpoints.",
    "RNG state restoration helps resumed runs follow identical batch trajectories.",
    "Unit tests verify individual functions with fast isolated assertions.",
    "Integration tests exercise real API routes, databases, and file operations together.",
    "Regression tests catch unintended breakage after refactoring or adding features.",
    "Frontend builds compile TypeScript types and bundle static browser assets.",
    "Polling intervals should cancel cleanly when a user leaves a monitoring view.",
    "AbortController terminates streaming requests promptly when generation is stopped.",
    "Markdown rendering must sanitize links and avoid unsafe HTML injection.",
    "Tables organize structured metrics clearly for quick engineering comparison.",
    "Consistent error messages help operators diagnose failures without leaking secrets.",
    "Structured logs record timestamps, status codes, and correlation identifiers.",
    "Environment variables keep deployment configuration separate from source code.",
    "Backward compatibility ensures older checkpoints continue loading after updates.",
    "Clean module boundaries prevent circular imports and simplify maintenance.",
    "Small focused changes are easier to review, test, and revert when necessary.",
    "Honest reporting distinguishes verified runtime evidence from rough estimates.",
    "Automatic metrics measure token prediction accuracy rather than true understanding.",
    "Qualitative prompt checks reveal repetition, coherence, and formatting flaws.",
    "Short context windows limit how many prior turns a model can remember accurately.",
    "Greedy decoding picks the highest probability token at every generation step.",
    "Temperature scaling flattens or sharpens the next-token probability distribution.",
    "Top-k sampling restricts choices to the k most likely candidate tokens.",
    "Top-p sampling keeps the smallest set of tokens exceeding a probability threshold.",
    "Quantization stores weights with fewer bits to reduce memory and disk footprint.",
    "CPU inference trades speed for accessibility when no GPU accelerator is present.",
    "Instruction-tuned models follow user requests better than raw base models.",
    "Multi-turn chat formats separate system rules, user prompts, and assistant replies.",
    "Document grounding reduces invented claims by citing retrieved source passages.",
    "Unanswerable questions should elicit honest uncertainty rather than guessed facts.",
    "Version control preserves history so teams can inspect every change over time.",
    "Code review helps spot edge cases, logic errors, and security risks early.",
    "Documentation explains architecture decisions and operational startup commands.",
    "Modular services let inference scale independently from web API handling.",
    "Streaming responses lower perceived latency by emitting tokens as they arrive.",
    "Batch size controls how many sequences contribute to a single gradient update.",
    "Gradient accumulation simulates larger batches while staying within tight memory.",
    "Warmup steps ramp the learning rate up gently at the start of optimization.",
    "Token throughput measures how many tokens a system processes per second.",
    "Cold-start latency includes model loading while warm latency measures steady runs.",
    "Peak memory consumption determines whether a workload fits safely on a host.",
    "Disk utilization matters when storing datasets, logs, and periodic checkpoints.",
    "Checksums verify that downloaded weights match their official published hashes.",
    "Open-weight models still carry license terms that govern redistribution and use.",
    "Permissive licenses such as Apache-2.0 allow broad research and product adoption.",
    "Privacy rules prohibit training public models on personal user conversations.",
    "Synthetic smoke tests confirm wiring but never prove real-world language ability.",
    "Fair benchmarks evaluate competing models on the same held-out dataset.",
    "Different vocabularies make raw perplexity numbers non-comparable across runs.",
    "Caching loaded models avoids paying initialization overhead on every request.",
    "Lazy initialization keeps API startup fast when optional models are unused.",
    "Timeouts prevent hung external calls from exhausting server worker threads.",
    "Graceful shutdown lets running tasks persist state before a process exits.",
    "Observability turns runtime metrics and errors into actionable operational insight.",
    "Clear goals keep engineering milestones focused, measurable, and realistic.",
    "Iterative evaluation guides model improvement better than blind parameter scaling.",
]

EVAL_SENTENCES = [
    "Unseen validation sentences reveal whether a model memorizes or generalizes well.",
    "Consistent tokenization lets engineers compare loss across controlled experiments.",
    "Regular evaluation detects plateauing progress before wasting compute resources.",
    "Safe deletion guards prevent removing checkpoints needed by active training jobs.",
    "Transparent limitations build trust more effectively than exaggerated benchmark claims.",
    "Separate inference processes isolate heavy tensor operations from web request loops.",
    "Normalized text removes stray whitespace before splitting corpora into sequences.",
    "Deduplication keeps repeated boilerplate from inflating apparent dataset diversity.",
    "License verification confirms legal rights before adding any external corpus.",
    "Strict isolation keeps experimental models away from production user traffic.",
    "Parameter counts estimate static weight size before adding optimizer state memory.",
    "Dynamic range issues are reduced by normalizing hidden vectors in every block.",
    "Attention masks block future positions during parallel teacher-forced training.",
    "Evaluation mode disables dropout so predictions remain repeatable across calls.",
    "Disabling gradient tracking during evaluation saves both memory and compute time.",
    "Top-1 accuracy counts how often the highest logit matches the target token.",
    "Top-5 accuracy checks whether the true next token appears among five candidates.",
    "Latency measurements distinguish prompt processing time from token decoding speed.",
    "Median statistics resist distortion from occasional operating-system pauses.",
    "Small controlled runs uncover bugs quickly at negligible hardware cost.",
    "Immutable reports preserve historical evidence so progress stays auditable.",
    "Explicit promotion separates research candidates from approved assistant models.",
    "Database transactions keep metadata updates consistent with stored files.",
    "Path validation blocks directory traversal attempts on dataset and checkpoint APIs.",
    "Constant-time comparison avoids timing leaks when checking security tokens.",
    "Isolated temporary databases keep automated test suites repeatable and clean.",
    "Accurate status transitions prevent queued jobs from appearing as running early.",
    "Recoverable checkpoints make unexpected process crashes cheap to resume.",
    "Clear prompt formatting helps compact models follow concise user instructions.",
    "Grounded answers quote relevant facts without fabricating missing details.",
    "Reproducible seeds allow engineers to replay identical training trajectories.",
    "Honest baselines establish the starting point for every future improvement.",
]


def main() -> None:
    ram_before = avail_ram_mb()
    actual_tok_sha = file_sha256(EXP02_TOK_PATH)
    if actual_tok_sha != EXP02_TOK_SHA:
        raise ValueError(f"Tokenizer v2 SHA-256 mismatch: {actual_tok_sha}")

    # Verify uniqueness & zero overlap
    assert len(TRAIN_SENTENCES) >= 100
    assert len(EVAL_SENTENCES) >= 30
    assert len(set(TRAIN_SENTENCES)) == len(TRAIN_SENTENCES)
    assert len(set(EVAL_SENTENCES)) == len(EVAL_SENTENCES)
    assert set(TRAIN_SENTENCES).isdisjoint(set(EVAL_SENTENCES))

    exp_dir = INFERENCE_DIR / "experiments" / "exp03"
    corpus_dir = exp_dir / "corpus"
    ckpt_dir = exp_dir / "checkpoints"
    corpus_dir.mkdir(parents=True, exist_ok=True)

    train_path = corpus_dir / "train.txt"
    eval_path = corpus_dir / "eval.txt"
    train_path.write_text("\n".join(TRAIN_SENTENCES) + "\n", encoding="utf-8")
    eval_path.write_text("\n".join(EVAL_SENTENCES) + "\n", encoding="utf-8")

    manifest = {
        "dataset_id": "nova-exp03-unique-cc0",
        "version": "1.0.0",
        "licence": "CC0-1.0 (original authored technical prose)",
        "contains_user_data": False,
        "train_unique_sentences": len(TRAIN_SENTENCES),
        "eval_unique_sentences": len(EVAL_SENTENCES),
        "overlap_count": 0,
        "train_sha256": file_sha256(train_path),
        "eval_sha256": file_sha256(eval_path),
    }
    (corpus_dir / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    sp = load_tokenizer(str(EXP02_TOK_PATH))
    tr_ids = sp.encode(train_path.read_text(encoding="utf-8"), out_type=int)
    ev_ids = sp.encode(eval_path.read_text(encoding="utf-8"), out_type=int)
    train_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(tr_ids, 32)]
    eval_batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(ev_ids, 32)]

    mcfg = TransformerConfig(
        vocab_size=sp.get_piece_size(),
        dim=96,
        n_layers=3,
        n_heads=3,
        n_kv_heads=3,
        max_seq_len=64,
    )
    probe = NovaTransformer(mcfg)
    total_params = sum(p.numel() for p in probe.parameters())
    del probe

    tconfig = TrainConfig(
        model=mcfg,
        tokenizer_sha256=actual_tok_sha,
        batch_size=1,
        grad_accum_steps=2,
        learning_rate=1e-3,
        warmup_steps=8,
        max_steps=160,
        val_interval=20,
        seed=42,
        checkpoint_dir=str(ckpt_dir),
    )

    summary = train(tconfig, train_batches, eval_batches, pad_id=0)
    best_ckpt = ckpt_dir / "best.pt"
    best_sha = file_sha256(best_ckpt)

    eval_result = evaluate_checkpoint(
        checkpoint_path=str(best_ckpt),
        eval_batches=eval_batches,
        expected_checkpoint_sha256=best_sha,
        expected_tokenizer_sha256=actual_tok_sha,
        pad_id=0,
        seed=42,
        device="cpu",
        evaluation_type="held_out_lm",
    )

    ck = load_checkpoint(str(best_ckpt), expected_tokenizer_sha256=actual_tok_sha)
    model = NovaTransformer(mcfg)
    model.load_state_dict(ck["model_state"])
    model.eval()

    samples = []
    for prompt in [
        "Language models predict",
        "Checkpoints store model",
        "Retrieval-augmented generation",
    ]:
        p_ids = torch.tensor([sp.encode(prompt, out_type=int)], dtype=torch.long)
        out_ids = model.generate(p_ids, max_new_tokens=20, temperature=0.8, top_k=20, seed=42)
        samples.append({"prompt": prompt, "generated": sp.decode(out_ids)})

    ram_after = avail_ram_mb()
    metrics = {
        "experiment_id": "exp03",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "total_params": total_params,
        "vocab_size": sp.get_piece_size(),
        "tokenizer_sha256": actual_tok_sha,
        "best_checkpoint_sha256": best_sha,
        "ram_before_mb": ram_before,
        "ram_after_mb": ram_after,
        "dataset_manifest": manifest,
        "training_summary": summary,
        "held_out_evaluation": eval_result,
        "samples": samples,
    }
    raw = json.dumps(metrics, indent=2)
    (exp_dir / "experiment_report.json").write_text(raw, encoding="utf-8")
    out_path = INFERENCE_DIR.parent.parent / "NOVA_PHASE_10_6_4_EXP03_METRICS.json"
    out_path.write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
