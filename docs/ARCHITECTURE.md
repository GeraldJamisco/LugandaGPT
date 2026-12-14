# Architecture

This document describes **system boundaries**. Sections 1-3 and 6 are
implemented as tooling; section 4 has been exercised by recorded QLoRA
runs; section 7 (inference/deployment) is **not implemented**.

> **Status:** Mixed. Training/evaluation tooling and experimental adapters
> exist (v0.2-v0.4 archived; v0.5/v0.6 adapter files missing from repo).
> No inference server, public API, or chat frontend exists.

**Selection state (pending Gate 5 approval):**
- Model family/architecture: `Sunbird/Sunflower-14B` (Qwen3-14B) in
  practice under D-017/D-021; formal selection proposed in
  `docs/GATE-5-PROPOSAL.md`. D-005 remains Open until the Director approves.
- Base revision: unresolved conflict (`"main"` in manifests vs recorded
  commit `83faf5eb...`). See `docs/ADAPTER_INVENTORY.md`. Do not pin config
  until Gate 5 is approved.
- Tokenizer: base-model tokenizer via `AutoTokenizer`; no project tokenizer.
- Training method: QLoRA (see `docs/TRAINING-REPRODUCIBILITY.md`).
- Compute provider: episodic RunPod/Kaggle GPUs; no serving deployment.

The working direction (D-017) names Sunflower-14B as the baseline and the
preferred candidate base. Gate 5 in `docs/WORKING-PLAN.md` closes D-005.

---

## System boundaries

The system is conceived as a pipeline with clear boundaries between stages.
Each stage should be independently testable and documented.

### 1. Data ingestion and provenance
- Accepts data from approved sources only.
- Records provenance, license, acquisition date, and origin per dataset.
- Governed by `data/README.md`.
- Nothing is acquired without project-director approval.

### 2. Data cleaning and quality validation
- Normalization, filtering, deduplication, and quality checks.
- Tooling written in Python, with tests.
- Produces versioned, integrity-checked datasets.

### 3. Tokenizer evaluation
- Compares candidate tokenizers on Luganda-specific measures (e.g.,
  token fertility, vocabulary coverage of Luganda morphology).
- Produces a documented recommendation, or explicitly leaves the choice
  open.

### 4. Model training or adaptation
- **QLoRA implemented and exercised** (`src/training/train_sunflower.py`,
  EXP-2026-003 onwards). Runs only after explicit approval, an approved
  experiment design, and an approved budget (D-021). Adapters inventoried
  in `docs/ADAPTER_INVENTORY.md`; environment in
  `docs/TRAINING-REPRODUCIBILITY.md`.
- On this machine (~8 GB RAM, limited free disk), only code, tests, and
  tiny-sample smoke checks are realistic.

### 5. Instruction tuning
- **Conditional**, performed only if justified by earlier results.

### 6. Evaluation and human review
- Automated evaluation plus mandatory native-speaker assessment.
- Benchmark kept separate from training data to limit contamination.
- See `docs/EVALUATION_PLAN.md`.

### 7. Inference and future deployment
- **Not implemented.** `src/inference/` is empty; batch evaluation via
  `src/benchmark/run_model.py` is not a serving stack. Requires an
  approved, validated model and director sign-off (Gate 8).

---

## Environment constraints

The primary development machine has approximately **8 GB RAM and limited
free disk space**. Therefore:

- Local development focuses on **code, small samples, tests, and evaluation
  tooling**.
- Large-scale data processing and training will not run on this machine.

## Dependency policy

**Training stack pinned from recorded evidence only**
(`requirements-training.txt`: torch 2.8.0+cu128, transformers 5.22.2,
peft 0.21.2, bitsandbytes 0.50.2 from EXP-2026-003). Unrecorded packages
stay explicitly unpinned there. New dependencies should be justified and
minimal, and recorded per experiment.
