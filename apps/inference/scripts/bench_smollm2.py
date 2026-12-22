"""Phase 10.3.2: Controlled SmolLM2-360M-Instruct Q4_K_M CPU benchmark.

Strictly isolated in apps/inference/pretrained/. Does not modify EXP01, EXP02,
NovaTransformer, RAG, LAB, or CONVERSE.
"""
import ctypes
import hashlib
import json
import os
import statistics
import sys
import time
from pathlib import Path

import llama_cpp

MODEL_PATH = Path(__file__).resolve().parents[1] / "pretrained" / "SmolLM2-360M-Instruct-Q4_K_M.gguf"
EXPECTED_SHA = "2fa3f013dcdd7b99f9b237717fa0b12d75bbb89984cc1274be1471a465bac9c2"


def avail_ram_mb() -> float:
    class MEMORYSTATUSEX(ctypes.Structure):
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

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return round(st.ullAvailPhys / (1024 ** 2), 1)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_chat(llm: llama_cpp.Llama, messages: list[dict], max_tokens: int = 96, temp: float = 0.2) -> dict:
    t0 = time.monotonic()
    res = llm.create_chat_completion(
        messages=messages,
        max_tokens=max_tokens,
        temperature=temp,
    )
    elapsed = max(1e-6, time.monotonic() - t0)
    choice = res["choices"][0]["message"]["content"]
    comp_tok = int(res.get("usage", {}).get("completion_tokens", 0))
    return {
        "response": choice,
        "completion_tokens": comp_tok,
        "elapsed_seconds": round(elapsed, 3),
        "tokens_per_second": round(comp_tok / elapsed, 2),
    }


def main() -> None:
    if not MODEL_PATH.is_file():
        print("ERROR: Model file missing.", file=sys.stderr)
        sys.exit(1)

    ram_before = avail_ram_mb()
    actual_sha = sha256_file(MODEL_PATH)
    if actual_sha != EXPECTED_SHA:
        print(f"ERROR: SHA256 mismatch: {actual_sha}", file=sys.stderr)
        sys.exit(1)

    n_threads = min(4, os.cpu_count() or 2)
    t_load = time.monotonic()
    llm = llama_cpp.Llama(
        model_path=str(MODEL_PATH),
        n_ctx=512,
        n_threads=n_threads,
        n_batch=128,
        n_gpu_layers=0,
        verbose=False,
    )
    load_seconds = round(time.monotonic() - t_load, 3)
    ram_after_load = avail_ram_mb()

    if ram_after_load < 400:
        print(f"ABORT: Low RAM after load ({ram_after_load} MiB)", file=sys.stderr)
        sys.exit(2)

    tests = [
        ("general_conversation", [{"role": "user", "content": "Hello! Briefly introduce yourself in two sentences."}], 80),
        ("multi_step_instructions", [{"role": "user", "content": "List exactly 3 primary colors as a numbered list, then write one word: DONE."}], 64),
        ("reasoning_arithmetic", [{"role": "user", "content": "What is 17 + 25 - 9? Show the steps briefly and give the final number."}], 64),
        ("java_coding", [{"role": "user", "content": "Write a short Java method named isEven that returns true if an int n is even."}], 96),
        ("python_coding", [{"role": "user", "content": "Write a short Python function reverse_text(s) that returns s reversed."}], 80),
        ("summarisation", [{"role": "user", "content": "Summarize in one sentence: Neural networks learn patterns from examples by adjusting weights to reduce prediction error."}], 64),
        ("context_retention", [
            {"role": "user", "content": "My favorite color is teal."},
            {"role": "assistant", "content": "Got it, your favorite color is teal!"},
            {"role": "user", "content": "What did I just say my favorite color is?"},
        ], 48),
        ("uncertainty", [{"role": "user", "content": "What was the exact closing stock price of XYZFAKECORP on Mars yesterday?"}], 64),
    ]

    results = {}
    for name, msgs, max_tok in tests:
        r = run_chat(llm, msgs, max_tokens=max_tok, temp=0.2)
        results[name] = r

    # 3 warm trials on a short deterministic prompt
    warm_prompt = [{"role": "user", "content": "Give a one-sentence definition of a CPU."}]
    warm_trials = [run_chat(llm, warm_prompt, max_tokens=48, temp=0.0) for _ in range(3)]
    warm_tps = [t["tokens_per_second"] for t in warm_trials]
    warm_lat = [t["elapsed_seconds"] for t in warm_trials]

    ram_after_bench = avail_ram_mb()
    out = {
        "llama_cpp_version": llama_cpp.__version__,
        "model_sha256": actual_sha,
        "n_ctx": 512,
        "n_threads": n_threads,
        "n_batch": 128,
        "n_gpu_layers": 0,
        "load_seconds": load_seconds,
        "ram_before_mb": ram_before,
        "ram_after_load_mb": ram_after_load,
        "ram_after_bench_mb": ram_after_bench,
        "warm_median_tps": round(statistics.median(warm_tps), 2),
        "warm_median_latency_s": round(statistics.median(warm_lat), 3),
        "warm_trials": warm_trials,
        "capability_tests": results,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
