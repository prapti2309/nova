# N.O.V.A. — Phase 10.9.6 Final Diagnostic Report
## `EXP10` Failure Analysis & Capability Diagnostics

**Date:** 2026-12-22  
**Mode:** Strictly read-only diagnostic. No training or artefact modifications performed.

---

## 1. Integrity & Reproduction
- **`EXP10` `best.pt` SHA-256:** `f9dcea98b2144a16b5d0884a0930d1915f26f754d24173b8c4fceb9abbce0fa1` (**MATCH**)
- **SFT Implementation (`sft.py`):** **Verified CORRECT** (assistant-only `-100` prompt masking and EOS supervision work properly).
- **Collapse reproducible:** **YES** (exact greedy + sampling outputs reproduced).

## 2. Dataset Distribution (`exp10/dataset/train.jsonl`)
- **`2,000` examples**, **`1,972` unique responses** (`"yes"` repeated **`15×`**).
- **Categories:** `open_qa: 1,091` (`54.6%`), `classification: 566` (**`28.3%`**), `brainstorming: 242`, `general_qa: 80`, `creative_writing: 21`.
- **Response token lengths:** min `1`, max `47`, mean `18.04`.
  - `< 5` tokens: **`9.3%`** | `< 10` tokens: **`26.5%`** | `< 20` tokens: **`58.8%`** | `< 40` tokens: **`96.8%`**.

## 3. Token Probability & Sampling Diagnostics (`"User: List three primary colors.\nAssistant: "`)
- **First-token entropy:** **`5.355` nats** (very flat — **not** a sharp delta spike!)
- **First-token EOS prob:** `0.0033`
- **Top-5 first tokens:** `▁B` (`0.0640`), `▁The` (`0.0564`), `▁M` (`0.0528`), `▁S` (`0.0480`), `▁A` (`0.0452`)
- **Sampled outputs (`temp=0.7, top_p=0.9, seeds 1–3`):** `"The."`, `"Do"`, `"Min"`

## 4. Ranked Root Causes
1. **Model capacity & undertraining (Confirmed / Strongly supported):** `725K` params after `0.5` epoch (`1,000` steps) produces a flat `5.355`-nat entropy distribution; greedy decoding simply selects the marginal mode (`▁B` = `6.4%`).
2. **Short-answer / classification bias (Confirmed):** `28.3%` classification pairs and `26.5%` responses `< 10` tokens pull outputs toward 1–2 tokens.
3. **SFT masking bug (Not supported):** Masking and EOS supervision are verified correct.

## 5. Final Decision & Recommended `EXP11`
- **`EXP05` remains the best custom baseline.**
- **Most justified `EXP11` (pending approval):** Filter out `classification` and `< 10`-token responses from `dolly-15k`, and train for more epochs (or keep Option B pretrained track for real chat quality on a host with more RAM / Apple Silicon).
