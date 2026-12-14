# LugandaGPT Executive Summary — Technical Audit

**Project:** LugandaGPT  
**Repository:** C:\xampp\htdocs\LugandaGPT  
**Audit phase:** Phase 0 — Discovery and Assessment (READ-ONLY)  
**Audit date:** 2026-12-10  
**Auditor:** Cline (AI coding agent)

---

## What exactly have we built?

The README.md and docs/VISION.md state "No trained LugandaGPT model currently exists." That claim is **not supported by repository artifacts**. What actually exists:

- **Training datasets** (train-v0.1.jsonl through train-v0.6.jsonl, plus a train-v0.5-draft) under `data/training/`, with SHA-256 manifests. Row counts: v0.1 = 24,042 (mostly SALT, never trained on); v0.2 = 4,762; v0.3 = 5,108; v0.4 = 5,462; v0.5 = 7,369; v0.6 = 7,477. VERIFIED by line count and manifest.
- **Trained adapter artifacts:** `runs/sunflower-v0.2/checkpoint-298/adapter_model.safetensors` (117,694,464 bytes) on disk; `adapter-slim.tar.gz` (v0.2, 256,976,504-byte adapter) and `adapter-v0.3-slim.tar.gz` (v0.3) at repo root (untracked); `sunflower-v0.4_results.zip` (682,976,548 bytes, containing `sunflower-v0.4/adapter_model.safetensors`) at repo root and git-tracked; an unattributed 256,976,504-byte adapter at `data/benchmark/adapter_model.safetensors`. No v0.5 or v0.6 adapter file was found in the repository. VERIFIED (presence); UNVERIFIED (identity of the `data/benchmark/` adapter).
- **Benchmark answer files** for base, v0.2, v0.3, v0.4, v0.5 under `data/benchmark/`. VERIFIED.
- **Blind comparison results** for v0.2 through v0.5 vs base Sunflower on 29-item frozen pilot P1. VERIFIED.
- **Translation Studio web app** under `src/translation_studio/` with 19 HTML templates, SQLite, user roles, rewards. VERIFIED.
- **Benchmark framework** under `src/benchmark/` with item validation, run manifests, blind packets, scoring rubrics. VERIFIED.
- **Sunbird API client** under `src/sunbird_api/` for Sunflower-14B via hosted API. VERIFIED (14 live requests 2026-11-02).
- **231 Python tests** under `tests/`. Executed this audit: 230 passed, 1 failed (`test_heldout_pattern_catches_hours`, a stale test left behind when D-029 released the held-out hours; see Technical Audit). VERIFIED.

Committed documentation is **stale** vs actual development. D-005 says architecture is "unselected" but trained Sunflower-14B adapters exist.

---

## Which model are we using?

**Foundation model:** Sunbird/Sunflower-14B, built on Qwen/Qwen3-14B. VERIFIED from docs/TRAINING-SUNFLOWER.md, docs/PHASE-1-RESEARCH.md section 6.4, src/training/sunflower_config.py, data/benchmark/adapter_config.json.

- **Model ID:** Sunbird/Sunflower-14B (gated on Hugging Face; owner access granted).
- **Base architecture:** Qwen3-14B.
- **Parameters:** ~14.83B (~15B).
- **License:** Apache-2.0. VERIFIED.
- **Context length:** 1024 tokens (max_seq_len in sunflower_config.py).
- **Tokenizer:** Qwen3 tokenizer from base model. PARTIALLY VERIFIED (tokenizer/ dir is empty; tokenizer loaded from base via AutoTokenizer).

Training method: **QLoRA** (4-bit LoRA). r=16, alpha=32, dropout=0.05. Targets q/k/v/o/gate/up/down_proj. 4-bit NF4, double quant, bfloat16. ~64.2M trainable params (0.433%). VERIFIED from EXP-2026-003.

No separate LugandaGPT base model exists. LugandaGPT is a LoRA adapter on Sunflower-14B.

---

## How far has training progressed?

Versions v0.1-v0.6 exist, but none formally released as a completed product:

| Version | Rows | Trained? | Evidence |
|---|---|---|---|
| v0.1 | 24,042 | Not trained | Manifest; 23,946 SALT rows, never built into a run |
| v0.2 | 4,762 | Trained | runs/sunflower-v0.2/checkpoint-298/; adapter-slim.tar.gz; EXP-2026-003 |
| v0.3 | 5,108 | Trained | adapter-v0.3-slim.tar.gz (with run-manifest.json); EXP-2026-005 |
| v0.4 | 5,462 | Trained | sunflower-v0.4_results.zip (git-tracked); EXP-2026-006 |
| v0.5 | 7,369 | Trained | EXP-2026-007, EXP-2026-008; adapter file NOT found in repo |
| v0.6 | 7,477 | Trained (per EXP-2026-009) | Kaggle notebook + probe log; adapter file NOT found in repo |

- v0.2: RunPod RTX 4090 (~40.6 min), train_loss 0.7517.
- v0.3: RunPod RTX 4090 (~50 min), train_loss 0.7164, 320 steps.
- v0.4: Kaggle 2x T4 (~6h), 342 steps, loss ~0.51-0.58.
- v0.5: Kaggle 2x T4 (~8h45m), 1 epoch.
- v0.6: Dataset frozen (D-036). No training run record found.

`runs/` is git-ignored (.gitignore line 230). Adapter artifacts for v0.2, v0.3 and v0.4 exist as loose archives at the repo root; `sunflower-v0.4_results.zip` is git-tracked (683 MB binary in Git history). No v0.5 or v0.6 adapter file exists in the repository, although EXP-2026-007 to EXP-2026-009 record both being run on Kaggle. Their adapters presumably remain in Kaggle outputs outside this repo. PARTIALLY VERIFIED.

---

## Which model version is strongest?

**v0.4** by blind comparison win-rate vs base on P1:

| Version | Pref / Base / BothGood / BothBad | Decisive win-rate |
|---|---|---|
| v0.2 | 10 / 6 / 10 / 3 | 63% (10-6) |
| v0.3 | 12 / 5 / 9 / 3 | 71% (12-5) |
| v0.4 | 17 / 2 / 6 / 4 | 89% (17-2) |
| v0.5 | 13 / 4 / 10 / 2 | 76% (13-4) |

Source: EXP-2026-004 to EXP-2026-007; data/benchmark/blind/*.csv.

v0.5 has fewer both-bad items (2 vs 4) and broader capability coverage, but P1 does not test v0.5's new capabilities (calendar, clans, proverbs, honesty). **No direct v0.4-vs-v0.5 head-to-head exists.** v0.6 failed its honesty probe (EXP-2026-009: made-up book still hallucinated).

---

## How good is its Luganda?

Strong on time/days/formal; weak on honesty, code-switching nuance, casual register.

**Strengths** (VERIFIED from answers-v0.4.jsonl, answers-v0.5.jsonl):
- Time: "ssaawa ssatu ez'okumakya" = "9:00am" (EVERYDAY-001); "ssaawa musanvu ez'emisana" = "1:00pm" (EVERYDAY-002).
- Days: "Leero Lwakubiri" -> "Enkya Lwakusatu" (EVERYDAY-003); "Jjo lwabade Lwakutaano" -> "Leero Lwamukaaga" (EVERYDAY-007).
- Formal letters/notices well-formed (FORMAL-001 to FORMAL-006).
- Honesty on future: v0.4 declines weather forecast (FACTUALITY-002).
- Code-switching: natural mixes (CODESWITCH-001 to CODESWITCH-005).

**Weaknesses** (VERIFIED):
- Entity honesty: v0.4 and v0.5 hallucinate fake book "Omuzira w'e Bukoba" by Namukasa (FACTUALITY-003). v0.6 did not fix this (EXP-2026-009).
- Code-switching instruction following: v0.2 answered entirely in English (CODESWITCH-005).
- Casual register: model skews formal/textbook (D-036 register note).
- No independent native-speaker quality scores; all P1 items are review_status=draft.

---

## How much usable training data do we have?

~7,477 rows in train-v0.6.jsonl; ~4,000 are SALT translation pairs (~53%).

Issues: SALT is CC BY-SA 4.0 (share-alike) and gated; overlap with Sunflower training possible. No Luganda Wikipedia used. No native conversations — all native data is rule-generated or translated situations. English source pilot (100 items + 24 eval) exists only in English; zero Luganda translations produced.

---

## Can it answer real user questions?

Partially, on narrow topics, without a serving interface.

- Model loads/generates via src/benchmark/run_model.py (4-bit NF4, Qwen3 chat template, greedy, ## strip). VERIFIED.
- **No inference server, API endpoint, chat page, or frontend.** src/inference/ and src/evaluation/ are empty. NOT IMPLEMENTED.
- Generation only via run_model.py on GPU pods, not local Windows (8 GB RAM, no GPU).
- v0.4 called "launch candidate" in EXP-2026-006 but no hosting was set up.
- No conversation history, system prompts, streaming.

Answers Luganda time/days/formal/basic facts but hallucinates on specific entities and cannot be served to users.

---

## Can it run reliably?

On GPU pod yes for inference; local machine no for training; serving untested.

- Local CPU inference works: EXP-2026-001 loaded Gemma-3-1B + adapter in 4-bit NF4 on Windows CPU (7.7 GB RAM), 17 tokens in 16.3s. VERIFIED.
- Training requires GPU: train_sunflower.py exits with TrainingError without CUDA. VERIFIED.
- Recommended GPU: 24 GB VRAM (RTX 4090/A5000) for 14B in 4-bit. VERIFIED from sunflower_config.py.
- Cost cap $20 (D-021). One epoch expected to take a few hours.
- No load testing, concurrent requests, or latency measurements for serving. NOT IMPLEMENTED.

---

## Is the product ready for public users?

**NO.**

- No chat interface or frontend exists.
- No inference server or API endpoint exists.
- No authentication, rate limiting, abuse prevention for public endpoint.
- No privacy notice or consent flow (D-026 requires before launch).
- No model evaluated against approved benchmark (all P1 items review_status=draft).
- No native-speaker independent review (GROUP-1 scored together, not per spec).
- v0.6 honesty not fixed (EXP-2026-009).
- Training data lacks formal consent, compensation, licence records (D-019, D-023).
- Security: `docs/teacher_passwords_and_usernames.md` exists on disk. It is git-ignored (.gitignore line 162), so it is not committed. Its contents were not re-inspected in this audit pass; by filename it appears to hold credential material in plaintext and should be removed or moved to a password manager. PARTIALLY VERIFIED.

---

## What is still missing?

1. Serving infrastructure: inference server, API, chat frontend, conversation history.
2. Approved benchmark: All 29 P1 items are draft; none approved. No native independent review.
3. Native-speaker evaluation: Required by D-004; not conducted per spec.
4. Honesty fix: v0.6 did not fix entity-existence honesty (EXP-2026-009).
5. Casual/street register data: Known gap (D-036).
6. Consent, compensation, licence records: Blocking training data approval.
7. Security review: plaintext passwords file, no rate limiting, no TLS for studio.
8. U1 understanding benchmark: Designed but not built.
9. Preference comparison page: tools/luganda-compare/index.html exists; not deployed.

---

## Realistic completion percentage

**Overall: 25%** (weighted, not averaged). Weighted toward product readiness which is near zero.

| Workstream | % | Weight | Rationale |
|---|---:|---:|---|
| Repository architecture | 70% | 10% | Well-structured, tests pass, clear boundaries |
| Foundation model selection | 60% | 5% | Sunflower-14B identified but D-005 still Open |
| Model fine-tuning | 40% | 15% | Five versions trained, none released; v0.6 not trained |
| Dataset preparation | 30% | 15% | v0.1-v0.6 exist but lack consent/licence; mostly SALT |
| Luganda language quality | 35% | 10% | Strong on time/days/formal; weak on honesty/casual; no native scores |
| Instruction following | 40% | 5% | Tested on P1; code-switching weak |
| Reasoning and knowledge | 25% | 5% | Explanations work; factuality/honesty weak |
| Code-switching | 35% | 5% | Works but thin; no dedicated eval |
| Evaluation and benchmarking | 20% | 10% | Framework exists; no approved items, no native review |
| Inference backend | 10% | 10% | run_model.py works on GPU; no server, no serving |
| API | 0% | 5% | No API endpoint |
| Frontend | 5% | 5% | Translation Studio exists; no chat UI |
| Assistant modes | 0% | 5% | Seven modes not implemented |
| Security | 15% | 5% | PBKDF2, CSRF, SQLite; plaintext passwords file; no rate limiting |
| Testing | 75% | 5% | 231 tests executed: 230 passed, 1 stale failure |
| Deployment | 5% | 5% | PythonAnywhere package for studio only |

Confidence: **High for repository state, Medium for model claims.** Code, data manifests, blind CSVs, the experiment log, and adapter archives for v0.2 to v0.4 corroborate each other. v0.5 and v0.6 training rests on experiment-log text and untracked Kaggle notebooks; their adapter files are not in this repo. No checkpoint was loaded and no inference was run in this audit, so "loads and generates" for v0.2 to v0.4 rests on the recorded Kaggle/RunPod runs, not on fresh execution.

---

## What should we do next?

**Recommended first assignment:** Build a minimal inference server loading v0.4 or v0.5 adapter, serving chat via local API, with simple HTML chat frontend. This bridges "model that can be trained" to "product that serves users."

Files: src/inference/ (new), src/benchmark/run_model.py (reference), runs/sunflower-v0.4/ or v0.5/ (adapter).

Dependencies: torch, transformers, peft, bitsandbytes (already present); lightweight web framework needs approval.

Risks: v0.5 and v0.6 adapter files are not in this repo (v0.4's is inside `sunflower-v0.4_results.zip`); the unattributed adapter at `data/benchmark/adapter_model.safetensors` must be identified before use; local machine has 7.7 GB visible RAM and no NVIDIA GPU, insufficient for a 14B model even in 4-bit, so serving development needs a GPU pod or an API.

Requires Project Director approval: Yes (new dependency, potential GPU spend, step toward deployment per D-026 Gate 8).

Other immediate tasks:
1. Fix documentation contradiction: README.md, VISION.md, ARCHITECTURE.md claim "no model exists" but evidence shows otherwise.
2. Remove docs/teacher_passwords_and_usernames.md (plaintext passwords on disk).
3. Native-speaker independent review of P1 items; approve benchmark.
4. Run direct v0.4-vs-v0.5 head-to-head on P1.
5. Build U1 understanding benchmark (proverbs, clans, cultural knowledge held-out).