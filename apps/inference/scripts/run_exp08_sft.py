"""Phase 10.9.1: SFT recovery experiment EXP08 initialized from EXP05 best.pt (never EXP07)."""
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

INFERENCE_DIR = Path(__file__).resolve().parents[1]
if str(INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(INFERENCE_DIR))

from app.model import NovaTransformer, TransformerConfig
from training.sft import format_and_mask_example, run_sft
from training.tokenizer import file_sha256, load_tokenizer
from training.train import load_checkpoint

TOK3_PATH = INFERENCE_DIR / "experiments" / "exp05" / "tokenizer" / "tok.model"
TOK3_SHA = "77142467a0d63ff95e572755739ef8e3a9b2ef097c5e7c7109f2597c4d971a3a"
EXP05_BEST = INFERENCE_DIR / "experiments" / "exp05" / "checkpoints" / "best.pt"

SFT_TRAIN = [
    # General conversation
    {"user": "Hello!", "assistant": "Hello! How can I help you today?"},
    {"user": "Good morning.", "assistant": "Good morning! What are we working on?"},
    {"user": "Who are you?", "assistant": "I am NOVA, an experimental local language model."},
    {"user": "Thanks a lot.", "assistant": "You are welcome! Let me know if you need more help."},
    {"user": "Bye!", "assistant": "Goodbye! Have a productive day."},
    {"user": "How does a clock work?", "assistant": "A clock counts regular ticks to measure passing time."},
    {"user": "What is rain?", "assistant": "Rain is water droplets falling from clouds to the ground."},
    {"user": "Why do birds migrate?", "assistant": "Birds migrate to find warmer weather and better food."},
    {"user": "What is gravity?", "assistant": "Gravity is the force that pulls objects with mass together."},
    {"user": "Name a season.", "assistant": "Spring is one of the four seasons."},
    # Instruction following
    {"user": "List three primary colors.", "assistant": "Red, blue, and yellow."},
    {"user": "Name two oceans.", "assistant": "The Pacific and Atlantic oceans."},
    {"user": "Say yes or no: is ice cold?", "assistant": "Yes, ice is cold."},
    {"user": "Write one word for frozen water.", "assistant": "Ice."},
    {"user": "Give three days of the week.", "assistant": "Monday, Tuesday, and Wednesday."},
    {"user": "Name a mammal that flies.", "assistant": "A bat is a mammal that can fly."},
    {"user": "Summarize why backups matter.", "assistant": "Backups protect data from accidental loss or hardware failure."},
    {"user": "Convert 1 hour to minutes.", "assistant": "One hour is 60 minutes."},
    {"user": "Name a citrus fruit.", "assistant": "Oranges are a common citrus fruit."},
    {"user": "Give an antonym for bright.", "assistant": "Dark is an antonym for bright."},
    # Technical & programming
    {"user": "What is a variable?", "assistant": "A variable stores a named value in memory."},
    {"user": "What is a loop?", "assistant": "A loop repeats a block of code while a condition holds."},
    {"user": "What does API stand for?", "assistant": "Application Programming Interface."},
    {"user": "What is HTTP?", "assistant": "HTTP is a protocol for transferring web data."},
    {"user": "What is JSON?", "assistant": "JSON is a lightweight text format for structured data."},
    {"user": "What is SQLite?", "assistant": "SQLite is a lightweight file-based relational database."},
    {"user": "What is a checkpoint?", "assistant": "A checkpoint saves weights and state so training can resume."},
    {"user": "What is a tokenizer?", "assistant": "A tokenizer splits text into subword or byte tokens."},
    {"user": "What is overfitting?", "assistant": "Overfitting happens when a model memorizes training data."},
    {"user": "What is perplexity?", "assistant": "Perplexity is the exponential of mean cross-entropy loss."},
    {"user": "What does RAG mean?", "assistant": "Retrieval-Augmented Generation."},
    {"user": "What is SHA-256?", "assistant": "SHA-256 is a cryptographic hash used to verify integrity."},
    {"user": "What is CSRF?", "assistant": "Cross-Site Request Forgery, a web session attack."},
    {"user": "How do you comment in Python?", "assistant": "Start the line with a hash symbol."},
    {"user": "What is a Boolean?", "assistant": "A Boolean represents either true or false."},
    # Reasoning & arithmetic
    {"user": "What is 2 + 2?", "assistant": "4."},
    {"user": "What is 5 + 3?", "assistant": "8."},
    {"user": "What is 10 - 4?", "assistant": "6."},
    {"user": "What is 3 * 3?", "assistant": "9."},
    {"user": "Which is larger: 7 or 12?", "assistant": "12 is larger than 7."},
    {"user": "If a box has 2 apples and you add 1, how many?", "assistant": "There are 3 apples."},
    {"user": "What comes after Thursday?", "assistant": "Friday comes after Thursday."},
    {"user": "How many sides does a triangle have?", "assistant": "A triangle has three sides."},
    {"user": "How many minutes in half an hour?", "assistant": "30 minutes."},
    {"user": "Is 9 odd or even?", "assistant": "9 is an odd number."},
    # Uncertainty & clarification
    {"user": "What will the weather be next year?", "assistant": "I cannot predict exact weather that far ahead."},
    {"user": "What is my secret password?", "assistant": "I do not have access to your private password."},
    {"user": "Guess a stock price tomorrow.", "assistant": "I cannot reliably predict future stock prices."},
    {"user": "What happened in an unlisted file?", "assistant": "I do not have enough information to answer that."},
    {"user": "Explain X.", "assistant": "Could you clarify what X refers to?"},
]

HELD_OUT_PROMPTS = [
    "Hi there!",
    "What is 4 + 4?",
    "Name two colors.",
    "What does CPU stand for?",
    "What is a function?",
    "Say thank you politely.",
    "Is water wet?",
    "What comes after Monday?",
    "Do you know my bank balance?",
    "Summarize why tests matter.",
]


def main() -> None:
    assert file_sha256(TOK3_PATH) == TOK3_SHA
    sp3 = load_tokenizer(str(TOK3_PATH))

    # Deterministic loss-masking unit test
    p_txt = "User: Hi\nAssistant: "
    p_ids = sp3.encode(p_txt, out_type=int)
    ids, lbls = format_and_mask_example(sp3, "Hi", "Hello!", max_seq_len=64, eos_id=3)
    assert all(l == -100 for l in lbls[: len(p_ids)]), "Prompt tokens must be masked with -100!"
    assert lbls[-1] == 3, "Assistant EOS token must receive supervision!"

    # Shuffle deterministically and train EXP08 from EXP05 best.pt
    rng = random.Random(42)
    shuffled = list(SFT_TRAIN)
    rng.shuffle(shuffled)

    exp_dir = INFERENCE_DIR / "experiments" / "exp08"
    ckpt_dir = exp_dir / "checkpoints"
    summary = run_sft(
        base_checkpoint_path=str(EXP05_BEST),
        tokenizer=sp3,
        tokenizer_sha256=TOK3_SHA,
        examples=shuffled,
        output_dir=str(ckpt_dir),
        max_steps=150,
        learning_rate=1e-4,
        seed=42,
        eos_id=3,
    )

    ck8 = load_checkpoint(str(ckpt_dir / "best.pt"), expected_tokenizer_sha256=TOK3_SHA)
    m8 = NovaTransformer(TransformerConfig(**ck8["model_config"]))
    m8.load_state_dict(ck8["model_state"])
    m8.eval()

    results = []
    for q in HELD_OUT_PROMPTS:
        p = f"User: {q}\nAssistant: "
        p_ids = torch.tensor([sp3.encode(p, out_type=int)], dtype=torch.long)
        out_ids = m8.generate(p_ids, max_new_tokens=24, temperature=0.0, eos_id=3)
        results.append(
            {
                "question": q,
                "output": sp3.decode(out_ids),
                "eos_stopped": bool(out_ids and out_ids[-1] == 3),
            }
        )

    unique_outputs = len({r["output"] for r in results})
    out = {
        "experiment_id": "exp08",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "masking_unit_test": "PASS",
        "train_examples": len(SFT_TRAIN),
        "held_out_prompts": len(HELD_OUT_PROMPTS),
        "sft_summary": summary,
        "best_checkpoint_sha256": file_sha256(ckpt_dir / "best.pt"),
        "unique_outputs": unique_outputs,
        "diversity_ratio": round(unique_outputs / len(results), 3),
        "eos_stop_rate": round(sum(1 for r in results if r["eos_stopped"]) / len(results), 3),
        "results": results,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
