"""Execute Phase 10.8 (EXP06: 2x context max_seq_len=128) and Phase 10.9 (EXP07: assistant-masked SFT from EXP05)."""
import ctypes
import json
import math
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.dataset import pack_sequences
from training.sft import run_sft
from training.tokenizer import file_sha256, load_tokenizer
from training.train import TrainConfig, load_checkpoint, train

TOK3_PATH = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"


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


def compute_bpb(ckpt_path: str, sp, raw_text: str, seq_len: int) -> dict:
    raw_bytes = len(raw_text.encode("utf-8"))
    ids = sp.encode(raw_text, out_type=int)
    batches = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(ids, seq_len)]
    ck = load_checkpoint(ckpt_path)
    cfg = TransformerConfig(**ck["model_config"])
    model = NovaTransformer(cfg)
    model.load_state_dict(ck["model_state"])
    model.eval()
    nll = 0.0
    tok = 0
    with torch.no_grad():
        for b in batches:
            x, y = b[:, :-1], b[:, 1:]
            logits = model(x)
            nll += float(F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), ignore_index=0, reduction="sum").item())
            tok += int((y != 0).sum().item())
    return {"raw_utf8_bytes": raw_bytes, "evaluated_tokens": tok, "bpb": round(nll / (raw_bytes * math.log(2.0)), 6)}


SFT_EXAMPLES = [
    {"user": "Hello!", "assistant": "Hello! How can I help you today?"},
    {"user": "What are you?", "assistant": "I am NOVA, an experimental language model running locally."},
    {"user": "List three primary colors.", "assistant": "The three primary colors are red, blue, and yellow."},
    {"user": "What color is the sky on a clear day?", "assistant": "The sky is blue."},
    {"user": "What is 2 + 2?", "assistant": "2 + 2 is 4."},
    {"user": "How do you define a function in Python?", "assistant": "Use the def keyword followed by the function name and parentheses."},
    {"user": "What is a checkpoint?", "assistant": "A checkpoint saves model weights and training state so work can resume."},
    {"user": "What does RAG stand for?", "assistant": "RAG stands for Retrieval-Augmented Generation."},
    {"user": "Thank you for your help.", "assistant": "You are welcome! Let me know if you need anything else."},
    {"user": "Why use validation data?", "assistant": "Validation data checks how well a model generalizes to unseen text."},
    {"user": "Can you summarize what a tokenizer does?", "assistant": "A tokenizer splits text into subword or byte tokens for a model."},
    {"user": "Goodbye.", "assistant": "Goodbye! Have a great day."},
]


def main() -> None:
    assert file_sha256(TOK3_PATH) == TOK3_SHA
    sp3 = load_tokenizer(str(TOK3_PATH))
    corpus = INFERENCE_DIR / "experiments" / "exp04" / "corpus_v3"
    train_txt = (corpus / "train.txt").read_text(encoding="utf-8")
    val_txt = (corpus / "val.txt").read_text(encoding="utf-8")
    test_txt = (corpus / "test.txt").read_text(encoding="utf-8")

    # --- Phase 10.8: EXP06 (2x context window: max_seq_len=128, seq_len=64) ---
    exp06_ckpt = INFERENCE_DIR / "experiments" / "exp06" / "checkpoints"
    tr6 = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(sp3.encode(train_txt, out_type=int), 64)]
    va6 = [torch.tensor([s], dtype=torch.long) for s in pack_sequences(sp3.encode(val_txt, out_type=int), 64)]
    mcfg6 = TransformerConfig(vocab_size=2048, dim=96, n_layers=3, n_heads=3, n_kv_heads=3, max_seq_len=128)
    tcfg6 = TrainConfig(
        model=mcfg6,
        tokenizer_sha256=TOK3_SHA,
        batch_size=1,
        grad_accum_steps=2,
        learning_rate=1e-3,
        warmup_steps=10,
        max_steps=400,
        val_interval=100,
        seed=42,
        checkpoint_dir=str(exp06_ckpt),
    )
    s6 = train(tcfg6, tr6, va6[:20], pad_id=0, cancel_check=lambda: avail_ram_mb() < 400)
    bpb6_val = compute_bpb(str(exp06_ckpt / "best.pt"), sp3, val_txt, 64)
    bpb6_test = compute_bpb(str(exp06_ckpt / "best.pt"), sp3, test_txt, 64)

    # --- Phase 10.9: EXP07 (Assistant-only masked SFT starting from EXP05 best.pt) ---
    exp07_ckpt = INFERENCE_DIR / "experiments" / "exp07" / "checkpoints"
    s7 = run_sft(
        base_checkpoint_path=str(INFERENCE_DIR / "experiments" / "exp05" / "checkpoints" / "best.pt"),
        tokenizer=sp3,
        tokenizer_sha256=TOK3_SHA,
        examples=SFT_EXAMPLES,
        output_dir=str(exp07_ckpt),
        max_steps=120,
        learning_rate=5e-4,
        seed=42,
        eos_id=3,
        cancel_check=lambda: avail_ram_mb() < 400,
    )

    ck7 = load_checkpoint(str(exp07_ckpt / "best.pt"), expected_tokenizer_sha256=TOK3_SHA)
    m7 = NovaTransformer(TransformerConfig(**ck7["model_config"]))
    m7.load_state_dict(ck7["model_state"])
    m7.eval()

    eval_prompts = [
        "User: Hello!\nAssistant: ",
        "User: What is 2 + 2?\nAssistant: ",
        "User: List three primary colors.\nAssistant: ",
        "User: What is a checkpoint?\nAssistant: ",
        "User: Hi there, can you help me?\nAssistant: ",
    ]
    sft_outputs = []
    for p in eval_prompts:
        p_ids = torch.tensor([sp3.encode(p, out_type=int)], dtype=torch.long)
        out_ids = m7.generate(p_ids, max_new_tokens=24, temperature=0.0, eos_id=3)
        sft_outputs.append({"prompt": p, "output": sp3.decode(out_ids), "eos_stopped": bool(out_ids and out_ids[-1] == 3)})

    out = {
        "exp06_summary": s6,
        "exp06_bpb_val": bpb6_val,
        "exp06_bpb_test": bpb6_test,
        "exp06_best_sha256": file_sha256(exp06_ckpt / "best.pt"),
        "exp07_sft_summary": s7,
        "exp07_best_sha256": file_sha256(exp07_ckpt / "best.pt"),
        "exp07_outputs": sft_outputs,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
