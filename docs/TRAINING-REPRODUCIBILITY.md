# Training Reproducibility Record (Assignment 009, D7)

This record describes the environment and configuration **as recorded** in
`docs/EXPERIMENT_LOG.md` and run manifests. It changes no hyperparameter
and invents no version. Gaps are stated as gaps.

## Recorded training environment (EXP-2026-003, the only fully logged run)

| Item | Recorded value | Source |
|---|---|---|
| Date | 2026-11-09 | EXP-2026-003 |
| Host | RunPod, 1x RTX 4090 (24 GB) | EXP-2026-003 |
| PyTorch | `2.8.0+cu128` | EXP-2026-003 (also Compute environment line) |
| transformers | `5.22.2` | EXP-2026-003 Software versions |
| peft | `0.21.2` | EXP-2026-003; also checkpoint README "Framework versions: PEFT 0.21.2" |
| bitsandbytes | `0.50.2` | EXP-2026-003 |
| Python | **Not recorded for the pod run** | Gap. (Local CPU smokes EXP-2026-001/002 used Python 3.13.14, a different environment; do not substitute.) |
| CUDA / driver | Only the `cu128` torch build label is recorded | Gap: no driver/toolkit version in repo |
| accelerate, datasets, huggingface_hub, safetensors, tokenizers | **Not recorded** | Gap. `datasets` is imported in `train_sunflower.py`; versions must come from a future recorded run before pinning. See `requirements-training.txt`. |

Pinned form: `requirements-training.txt` (created under this assignment).
It pins only the four VERIFIED versions above. Installing it was **not**
attempted under this assignment.

Later runs are less completely recorded: EXP-2026-004 states versions were
installed by `pip install -U` and "not recorded per package". v0.4's
archived adapter config records PEFT 0.21.3; the unattributed benchmark
config records PEFT 0.22.0. Treat those as per-artifact observations, not
as a single environment.

## Training configuration (pinned in code; unchanged by this assignment)

Source: `src/training/sunflower_config.py` (`build_config` refuses to
override identity fields) and run manifests inside the adapter archives.

- Base model: `Sunbird/Sunflower-14B` (Qwen3-14B architecture), license Apache-2.0.
- Base revision: `"main"` in config and in v0.2/v0.3 manifests (`resolved_revision: "main"`). Exact commit unresolved; see `docs/ADAPTER_INVENTORY.md`.
- Quantization: 4-bit NF4, double quantization, bf16 compute.
- LoRA: r=16, alpha=32, dropout=0.05, bias none, targets q/k/v/o/gate/up/down_proj; 64,225,280 trainable params (0.433%) per EXP-2026-003.
- `max_seq_len` 1024, epochs 1, batch 1 x grad_accum 16, lr 2e-4 cosine, weight_decay 0.0, seed 7, optimizer `paged_adamw_8bit` (in `train_sunflower.py`).
- Known quirk: `warmup_ratio` unsupported by transformers 5.x was skipped (EXP-2026-003); `train_sunflower.py` now passes only supported `TrainingArguments`.
- Approval gate: real runs require `--confirm-approval D-021`; budget cap $20 enforced by `validate_config`.

## Dataset version identification

- Build: `python -m training_data.build` (see `src/training_data/build.py`).
- Each build writes `<file>.manifest.json` with SHA-256, row count, per-source
  counts, repeat factors, decisions list, released hours, and exclusions
  (`salt dev/test`, `wikipedia`, `held-out day facts`).
- Frozen sets: train-v0.2 (4,762; sha `37c37b4e...`), train-v0.3 (5,108;
  `654746cc...`), train-v0.4 (5,462), train-v0.5 (7,369; `6563ad54...`, D-035),
  train-v0.6 (7,477; `596858d4...`, D-036). Do not regenerate silently;
  any rebuild must reproduce the manifest SHA or be recorded as a new version.
- Guards in `build()`: `HELDOUT_PATTERN` tripwire (inert for clock hours
  since D-029) and `STRAY_SCRIPT` (no CJK/Cyrillic/kana/Hangul/fullwidth).
  Held-out day facts stay excluded via `src/rule_data/time_days.py`
  (`HOLDOUT_DAY_FACTS`), covered by `tests/test_training_data.py`.

## How run manifests must be recorded (existing mechanism)

`src/training/train_sunflower.py` writes `run-manifest.json` beside the
adapter containing: train file + SHA-256, data summary by source, full
config, `resolved_revision`, and adapter dir. To close the known gaps,
future recorded runs should additionally capture: Python version,
`pip freeze` (or equivalent) output, GPU/driver/CUDA versions, and the
resolved base commit hash (not only `"main"`). Until then, claims of exact
reproduction beyond EXP-2026-003's four pinned packages are UNVERIFIED.

## What "reproduced" may honestly mean today

- Dataset: YES, bit-exact, if the manifest SHA-256 matches after rebuild.
- Code/config: YES, pinned in `sunflower_config.py` (identity-locked).
- Environment: PARTIAL. Four packages pinned from EXP-2026-003; Python,
  driver/CUDA, and the accelerate/datasets stack unresolved.
- Base weights: PARTIAL. `main` is a moving target; v0.4 ZIP records commit
  `83faf5eb...`, v0.2/v0.3 manifests do not record a hash. See Gate 5 proposal.
- Outputs: NO guarantee. GPU nondeterminism and unpinned transitive deps
  mean retraining should be judged by evaluation, not by byte equality.
