# LugandaGPT Model and Data Audit

**Project:** LugandaGPT  
**Repository:** C:\xampp\htdocs\LugandaGPT  
**Audit phase:** Workstreams B and C  
**Audit date:** 2026-12-10  
**Auditor:** Cline (AI coding agent)

---

## Workstream B — Model and Training Audit

### Foundation Model

| Field | Value | Evidence | Status |
|---|---|---|---|
| Model ID | Sunbird/Sunflower-14B | docs/TRAINING-SUNFLOWER.md, docs/PHASE-1-RESEARCH.md 6.4, src/training/sunflower_config.py, data/benchmark/adapter_config.json | VERIFIED |
| Base architecture | Qwen3-14B | docs/PHASE-1-RESEARCH.md 6.4 | VERIFIED |
| Parameters | ~14.83B (~15B) | docs/PHASE-1-RESEARCH.md 6.4 | VERIFIED |
| License | Apache-2.0 | docs/TRAINING-SUNFLOWER.md | VERIFIED |
| Context length | 1024 tokens | src/training/sunflower_config.py (max_seq_len) | VERIFIED |
| Tokenizer | Qwen3 (from base) | AutoTokenizer.from_pretrained in run_model.py | PARTIALLY VERIFIED |
| Revision | 83faf5eb... (HF); "main" (config default) | docs/PHASE-1-RESEARCH.md 6.4; sunflower_config.py DEFAULT_REVISION | PARTIALLY VERIFIED |

No separate LugandaGPT base model exists. LugandaGPT is a QLoRA adapter on Sunflower-14B.

### Training Method

QLoRA (4-bit quantized LoRA):
- LoRA rank r=16, alpha=32, dropout=0.05
- Target modules: q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj
- 4-bit NF4 quantization, double quantization, bfloat16 compute
- Trainable params: ~64.2M (0.433% of 14.83B)
- Source: src/training/sunflower_config.py, data/benchmark/adapter_config.json, EXP-2026-003

### Training Versions

| Version | Rows | Trained? | Location | Evidence |
|---|---|---|---|---|
| v0.1 | 24,042 | No | data/training/train-v0.1.jsonl | Manifest; 23,946 SALT rows; never trained on |
| v0.2 | 4,762 | Yes | runs/sunflower-v0.2/checkpoint-298/; adapter-slim.tar.gz | Physically present; EXP-2026-003 |
| v0.3 | 5,108 | Yes | adapter-v0.3-slim.tar.gz (with run-manifest.json) | EXP-2026-005; manifest sha matches run manifest |
| v0.4 | 5,462 | Yes | sunflower-v0.4_results.zip (git-tracked) | EXP-2026-006; checkpoint-342 inside zip |
| v0.5 | 7,369 | Yes | No adapter file in repo | EXP-2026-007, EXP-2026-008; Kaggle run |
| v0.6 | 7,477 | Yes (per EXP-2026-009) | No adapter file in repo | Kaggle notebook; probe log; honesty NOT fixed |

### Training Details (from EXP-2026-003)

- Compute: RunPod RTX 4090 (24 GB), ~40.6 min, under $20 cap (D-021)
- Hyperparameters: 1 epoch, batch 1 x grad_accum 16, lr 2e-4 cosine, seed 7, paged_adamw_8bit
- Max seq len: 1024
- Warmup ratio: skipped (transformers 5.x incompatibility)

### Checkpoints

- `runs/` is git-ignored (.gitignore line 230). `checkpoints/` is empty (.gitkeep only).
- On disk (loose): `runs/sunflower-v0.2/checkpoint-298/adapter_model.safetensors` (117,694,464 bytes).
- In archives at repo root: `adapter-slim.tar.gz` (v0.2 full adapter, 256,976,504 bytes + config + run-manifest), `adapter-v0.3-slim.tar.gz` (v0.3, same 256,976,504-byte size + run-manifest), `sunflower-v0.4_results.zip` (683 MB; contains `sunflower-v0.4/adapter_model.safetensors` and `checkpoint-342/` with optimizer state). Only the v0.4 zip is git-tracked (`git ls-files`); the slim tars, `pod-bundle.tar.gz` and `sunflower-v0.2-adapter.tar.gz` are untracked.
- An unattributed adapter `data/benchmark/adapter_model.safetensors` (256,976,504 bytes, SHA-256 prefix `741313eb...`) sits beside `adapter_config.json` (base `Sunbird/Sunflower-14B`, r=16, alpha=32). No manifest identifies its version. UNVERIFIED.
- Sizes differ between the v0.2 checkpoint-298 file (117.7 MB) and the slim-tar adapters (257.0 MB). Reason not investigated (possibly merged vs raw adapter, or different save format); flagged, not assumed.
- No v0.5 or v0.6 adapter file exists anywhere in the repo (searched by name and by `*.safetensors` outside `.venv-gemma`). EXP-2026-007 to 009 record Kaggle runs, so adapters likely remain in Kaggle outputs. BLOCKED (requires repo-owner retrieval; loading was out of scope).
- No checkpoint was loaded in this audit (per assignment: do not load large checkpoints to establish existence).

### Training Logs

EXP-2026-003 through EXP-2026-009 in docs/EXPERIMENT_LOG.md contain detailed training records. VERIFIED.

### Reproducibility

- Training data builds are reproducible via `python -m training_data build` with pinned SHA-256 manifests
- Training config is pinned in `src/training/sunflower_config.py` (identity cannot be overridden)
- Base model revision defaults to "main" (not pinned to a specific commit) — PARTIAL GAP
- Training code imports heavy libraries (torch, transformers, peft) only inside run_training(), so dry-run works without GPU
- VERIFIED: build.py and train_sunflower.py are deterministic and validated by tests
- Loss: start ~1.554, final train_loss 0.7517

### Per-version detail

| Version | Training env | Loss / steps | Notes |
|---|---|---|---|
| v0.2 | RunPod RTX 4090, ~40.6 min (EXP-2026-003) | start ~1.554, final 0.7517 | First candidate; 5-prompt qualitative check only |
| v0.3 | RunPod RTX 4090, ~50 min (EXP-2026-005) | 0.7164, 320 steps | SALT into-Luganda only (`salt_to_english: false`) |
| v0.4 | Kaggle 2x T4 free, ~6 h (EXP-2026-006) | ~0.51-0.58, 342 steps | Adds set-4 honesty/code-switch data; checkpoint-342 in zip |
| v0.5 | Kaggle 2x T4 free, ~8 h 45 m (EXP-2026-007) | 1 epoch | Adds calendar, clans (49), proverbs (1,773); `salt_to_english: true` |
| v0.6 | Kaggle (EXP-2026-009 probe) | Not recorded in log excerpt | Adds 36 honesty examples x3 = 108 rows; probe: book hallucination NOT fixed, distance still wrong, writing regressed |

All runs: 1 epoch, seed 7, `paged_adamw_8bit`, lr 2e-4 cosine, batch 1 x grad_accum 16, max_seq_len 1024 (per `sunflower_config.py` and run manifests). `warmup_ratio` was skipped on transformers 5.x (EXP-2026-003). Version labels v0.2 to v0.6 are **genuinely distinct adapters** (distinct data SHAs, manifests, answer files, blind CSVs), not mere documentation labels. VERIFIED for v0.2 to v0.4 (artifacts); PARTIALLY VERIFIED for v0.5/v0.6 (log + notebooks, no adapter files).

### Known limitations (all versions)
- Entity-existence honesty fails: confidently describes a likely-nonexistent book (FACTUALITY-003; EXP-2026-008 #10, EXP-2026-009). v0.4, v0.5 and v0.6 all fail this probe.
- Precise-number factuality weak: Kampala-Masaka distance answered 186 km (v0.5) then 85 km (v0.6); real ~130 km (EXP-2026-008/009).
- Proverb generation weak/possibly invented (EXP-2026-008/009), despite 1,773 proverb-completion rows in training.
- Casual/colloquial register thin; training native data is formal situations (see Workstream C).
- Qwen3 `<think>` leakage occurred in v0.3 (EXP-2026-005); fixed in the runner by `strip_thinking()`; 0 leaks reported for v0.4/v0.5.

---

## Workstream C, Dataset and Data Quality Audit

### Inventory (VERIFIED by manifests, line counts, and spot reads)

| Dataset | File(s) | Rows | Composition |
|---|---|---|---|
| train-v0.1 | `data/training/train-v0.1.jsonl` | 24,042 | 23,946 SALT + 96 targeted; superseded before training |
| train-v0.2 | `data/training/train-v0.2.jsonl` | 4,762 | 4,000 SALT (capped), 99 native x6, 56 time/day x3 |
| train-v0.3 | `data/training/train-v0.3.jsonl` | 5,108 | SALT into-Luganda only; +44 time-frames x2 |
| train-v0.4 | `data/training/train-v0.4.jsonl` | 5,462 | 201 native x6; + set-4 honesty/code-switch |
| train-v0.5 | `data/training/train-v0.5.jsonl` (+ draft 5,596) | 7,369 | + trad hours 26, lubaale days 7, months 22, clans 49, engero 1,773 |
| train-v0.6 | `data/training/train-v0.6.jsonl` | 7,477 | + honesty 36 x3 = 108 |

Measured on train-v0.6.jsonl this audit (lightweight parse):
- 7,477 rows; sources: salt_train 4,000 (53.5%), engero_completion 1,773 (23.7%), native_situations 1,206 (16.1%), rule_time_days 198, honesty_v0.6 108, rule_time_frames 88, clans_comprehension 49, trad_hours 26, months 22, lubaale_days 7.
- Approx. 147,056 words across all messages (~2.06 MB file). Tiny by LLM fine-tune standards; the adapter steers style/behavior rather than teaching Luganda from scratch.
- Unique user prompts: 6,128 of 7,477 rows (1,349 repeats by design: native x6, rules x3, honesty x3 weighting).
- Empty assistant turns: 0. Stray-script rows (CJK/Cyrillic/kana/Hangul/fullwidth): 0. Builder guard `STRAY_SCRIPT` working.

### Origins and licensing
- **SALT** (`Sunbird/salt`): gated, CC BY-SA 4.0 (share-alike). 4,000 train-split pairs capped per version; dev/test excluded; 4 corrections applied, 1 dropped (manifests). Share-alike obligations for adapted training data are **not resolved** in the repo beyond decision references D-023/D-024. PARTIALLY VERIFIED. Additional risk: Sunflower-14B was likely trained on SALT-family data, so base-pretraining overlap cannot be excluded. UNVERIFIED.
- **Native situations**: written by the native-speaker group (201 unique by v0.4), under `data/synthetic/`. Project-owned per D-019, but formal consent/compensation/licence records are absent (`data/README.md` confirms none recorded). PARTIALLY VERIFIED.
- **Rule-generated**: time/day, time-frames, traditional hours, lubaale days, months from `src/rule_data/` and verified CSVs in `data/understanding/`. Cleanest provenance in the project. VERIFIED.
- **Proverbs (engero)**: `data/engero.txt` (2,030 lines), `data/understanding/engero-pool.jsonl` (2,018 rows); 1,773 in training, 40-proverb U1 held-out (`u1-engero-heldout.jsonl`). Pool source/licence not documented in-repo. UNVERIFIED.
- **Clans**: `clans-verified.csv` (55 lines incl. header); 49 unique in train-v0.5/v0.6; process in D-034. PARTIALLY VERIFIED.
- **English source pilot** (`data/source/pilot-v1/`): 100 + 24 items, English only, zero Luganda translations. Not training data. VERIFIED.
- **Luganda Wikipedia**: explicitly excluded in every manifest. VERIFIED.
- **Ensibuko / Luganda Common Pile**: no reference found in this repo (searched README, docs, data README, src). No integration. Projects independent as far as this repo shows. VERIFIED (absence).

### Preprocessing and quality controls
- Builder: `src/training_data/build.py` (chat JSONL + SHA-256 manifest). Normalizer: `src/rule_data/normalizer` (`normalize.py`). Open-data cleaning: `src/open_data/clean.py`; untracked `scripts/clean_corpus.py` also exists.
- Deduplication: exact-duplicate prompts are intentional (repeat weighting). No semantic dedup measured.
- Quality issues:
  - P1 wording drift: benchmark "zibeera mmeka" vs training "ziba mmeka" (EXP-2026-004). Minor, documented.
  - SALT is 53.5% of v0.6 rows; translation pairs dominate volume despite weighting.
  - No native conversational transcripts; "native" data = group situations + rule data. Colloquial gap acknowledged (D-036).
  - Spelling inconsistency rate not measured in this audit. UNVERIFIED.
  - Corruption scan clean: 0 empty answers, 0 stray-script rows, UTF-8 parse clean (train-v0.6 measured).

### Splits and leakage
- SALT train split only; dev/test excluded (manifests). VERIFIED.
- Held-out hours {8, 9, 10am, 1, 2pm} + held-out day facts excluded v0.2-v0.4 (D-020), then **released into training by D-029** for v0.5/v0.6. P1 time items using those hours are therefore not held-out for v0.5/v0.6; cross-version P1 comparisons on those items are not like-for-like. VERIFIED (`released_D029` in manifests).
- Exact overlap measured this audit: **0 of 29 P1 prompts appear verbatim** in train-v0.4/v0.5/v0.6 user turns. Paraphrase-level overlap not measured. PARTIALLY VERIFIED.
- U1 40-proverb held-out separated by design (D-033); overlap not re-measured. UNVERIFIED.

### Available vs processed vs actually trained on
- Available: sources above, plus untracked `data/processed/`, `data/external/`, `data/raw/`, ASR test audio (`data/luganda-speak-test-ASR.m4a`, 97 KB; D-002 keeps scope text-only).
- Processed: train-v0.1 to v0.6 JSONL + manifests; benchmark drafts/frozen; studio SQLite (`data/studio/studio.sqlite3`, git-ignored).
- Actually trained on: v0.2 (4,762), v0.3 (5,108), v0.4 (5,462), v0.5 (7,369), v0.6 (7,477) per EXP-2026-003 to 009. train-v0.1 (24,042) built, never trained on. VERIFIED.