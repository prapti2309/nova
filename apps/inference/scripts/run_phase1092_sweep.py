"""Phase 10.9.2: Controlled SFT learning-rate sweep (1e-5, 3e-5, 1e-4) from EXP05 best.pt."""
import json
import random
import sys
from pathlib import Path

import torch

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from scripts.run_exp08_sft import HELD_OUT_PROMPTS, SFT_TRAIN
from training.sft import run_sft
from training.tokenizer import file_sha256, load_tokenizer
from training.train import load_checkpoint

TOK3_PATH = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
EXP05_BEST = INFERENCE_DIR / "experiments" / "exp05" / "checkpoints" / "best.pt"


def main() -> None:
    sp3 = load_tokenizer(str(TOK3_PATH))
    rng = random.Random(42)
    shuffled = list(SFT_TRAIN)
    rng.shuffle(shuffled)

    sweep = {}
    for tag, lr in [("lr1e5", 1e-5), ("lr3e5", 3e-5), ("lr1e4", 1e-4)]:
        ckpt_dir = INFERENCE_DIR / "experiments" / f"exp09_{tag}" / "checkpoints"
        summary = run_sft(
            base_checkpoint_path=str(EXP05_BEST),
            tokenizer=sp3,
            tokenizer_sha256=TOK3_SHA,
            examples=shuffled,
            output_dir=str(ckpt_dir),
            max_steps=150,
            learning_rate=lr,
            seed=42,
            eos_id=3,
        )
        ck = load_checkpoint(str(ckpt_dir / "best.pt"), expected_tokenizer_sha256=TOK3_SHA)
        m = NovaTransformer(TransformerConfig(**ck["model_config"]))
        m.load_state_dict(ck["model_state"])
        m.eval()

        outs = []
        eos_hits = 0
        for q in HELD_OUT_PROMPTS:
            p = f"User: {q}\nAssistant: "
            p_ids = torch.tensor([sp3.encode(p, out_type=int)], dtype=torch.long)
            out_ids = m.generate(p_ids, max_new_tokens=24, temperature=0.0, eos_id=3)
            if out_ids and out_ids[-1] == 3:
                eos_hits += 1
            outs.append(sp3.decode(out_ids))

        uniq = len(set(outs))
        sweep[tag] = {
            "lr": lr,
            "final_sft_loss": summary["final_sft_loss"],
            "elapsed_s": summary["elapsed_seconds"],
            "unique_outputs": uniq,
            "diversity_ratio": round(uniq / len(outs), 3),
            "eos_stop_rate": round(eos_hits / len(outs), 3),
            "sample_outputs": outs[:4],
            "best_sha256": file_sha256(ckpt_dir / "best.pt"),
        }

    print(json.dumps(sweep, indent=2))


if __name__ == "__main__":
    main()
