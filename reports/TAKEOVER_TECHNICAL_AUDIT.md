# LugandaGPT Technical Audit — Repository and Project Structure

**Project:** LugandaGPT  
**Repository:** C:\xampp\htdocs\LugandaGPT  
**Audit phase:** Workstream A  
**Audit date:** 2026-12-10  
**Auditor:** Cline (AI coding agent)

---

## Directory Structure

Top-level directories (VERIFIED via directory listing):

| Directory | Purpose | Status |
|---|---|---|
| `src/` | Source code (benchmark, training, sunbird_api, translation_studio, open_data, rule_data, training_data, inference, evaluation, data) | Implemented |
| `data/` | Datasets (training, benchmark, synthetic, external, processed, raw, rules, source, studio, understanding) | Implemented |
| `docs/` | Documentation (decisions, architecture, roadmap, evaluation plan, benchmark spec, etc.) | Implemented |
| `tests/` | Python test suite (231 tests) | Implemented |
| `configs/` | Experiment and model configurations | Empty (.gitkeep only) |
| `checkpoints/` | Model checkpoints | Empty (.gitkeep only) |
| `tokenizer/` | Tokenizer tooling | Empty (.gitkeep only) |
| `reports/` | Reports and experiment records | Implemented |
| `runs/` | Training run outputs (git-ignored) | Partially (v0.2 found) |
| `scripts/` | Build and cleanup scripts | Implemented |
| `tools/` | HTML review/compare tools | Implemented |
| `archive/` | Archived Gemma 1B, RunPod, reporter material | Implemented |
| `deployment/` | PythonAnywhere deployment package | Implemented |
| `.venv-gemma/` | Local Python virtual environment | Implemented |

README.md documents `src/`, `configs/`, `tokenizer/`, `data/`, `docs/`, `tests/`, `reports/`, `checkpoints/` but omits `.venv-gemma`, `Claude outputs`, `deployment`, `runs`, `scripts`, `tools`. PARTIALLY VERIFIED.

---

## Main Application Entry Points

| Entry point | Purpose | Status |
|---|---|---|
| `python -m sunbird_api check` | Verify Sunbird API token | Implemented, unit-tested |
| `python -m sunbird_api chat "..."` | Send one prompt to Sunflower | Implemented |
| `python -m sunbird_api translate-source` | Get Sunflower translation suggestions | Implemented |
| `python -m benchmark run_model --items ... --output ...` | Run benchmark items through model | Implemented |
| `python -m benchmark blind make --a ... --b ...` | Create blind A/B comparison page | Implemented |
| `python -m benchmark blind tally --key ... --csv ...` | Tally blind comparison results | Implemented |
| `python -m benchmark validate ...` | Validate benchmark item file | Implemented |
| `python -m training train_sunflower --train ... --dry-run` | Dry-run QLoRA training config | Implemented |
| `python -m training train_sunflower --train ... --confirm-approval D-021` | Real QLoRA training run | Implemented (requires GPU + approval) |
| `python -m training_data build --output ...` | Build training dataset JSONL | Implemented |
| `python -m translation_studio serve` | Start local Translation Studio | Implemented |
| `python -m translation_studio init-db` | Initialize studio database | Implemented |

No `python -m inference` or `python -m evaluation` entry points exist. `src/inference/` and `src/evaluation/` directories are empty. NOT IMPLEMENTED.

---

## Backend Architecture

The backend is not a unified application. It is a collection of independent Python modules:

1. **`src/benchmark/`** — Item schema validation (`item.py`), versioning/approval (`versioning.py`), run manifests (`runs.py`), review records (`review.py`), storage (`storage.py`), constants (`constants.py`), errors (`errors.py`), CLI (`cli.py`), model runner (`run_model.py`), blind comparison (`blind.py`).
2. **`src/training/`** — QLoRA training script (`train_sunflower.py`), pinned config (`sunflower_config.py`), data loading (`sunflower_data.py`), error classes (`errors.py`).
3. **`src/training_data/`** — Dataset builder (`build.py`) combining rule data, native situations, SALT, proverbs, clans, honesty.
4. **`src/rule_data/`** — Luganda time/day rules (`time_days.py`), spelling normalizer (`normalize.py`).
5. **`src/open_data/`** — External data fetch (`fetch.py`) and cleaning (`clean.py`).
6. **`src/sunbird_api/`** — Sunbird API client (`client.py`), CLI (`cli.py`).
7. **`src/translation_studio/`** — WSGI web app (`app.py`), auth (`auth.py`), database (`db.py`), workflow (`workflow.py`), reward rules (`reward_rules.py`), source import (`source_import.py`).

No application server, no WSGI production config for model serving, no database connection pooling for inference, no request queue, no load balancer. NOT IMPLEMENTED.

---

## Frontend Architecture

| Component | Path | Status |
|---|---|---|
| Translation Studio (WSGI web app) | `src/translation_studio/app.py` | Implemented, local-only |
| Studio templates (19 HTML files) | `src/translation_studio/templates/` | Implemented |
| Studio static assets (CSS, JS, images) | `src/translation_studio/static/` | Implemented |
| Blind comparison page generator | `src/benchmark/blind.py` (PAGE template) | Implemented (HTML output) |
| Luganda compare tool | `tools/luganda-compare/index.html` | Static HTML, starting point |
| Rules check tools | `tools/rules-check/*.html` | Static HTML files |
| Benchmark review tools | `tools/benchmark-review/*.html` | Static HTML files |
| Chat frontend | None | NOT IMPLEMENTED |

The Translation Studio is a local-only WSGI application binding to 127.0.0.1:8765. It has no public registration, no TLS, no external authentication. NOT IMPLEMENTED for public use.

No chat UI, no conversation history UI, no model response display, no assistant mode selector exists. NOT IMPLEMENTED.

---

## Request Flow: Interface to Model (and Where It Breaks)

There is **no end-to-end user request flow**. The pieces exist separately:

1. **Intended flow** (per EXP-2026-006 decision text): browser chat frontend -> Laravel app (`LUGANDA_AI_ENDPOINT`) -> GPU inference endpoint -> Sunflower-14B + LoRA adapter. **VERIFIED as intent only**: the string `LUGANDA_AI_ENDPOINT` appears once in the repo (`docs/EXPERIMENT_LOG.md:306`); no Laravel code, no frontend, and no endpoint implementation exist in this repository. NOT IMPLEMENTED.
2. **What actually works today:**
   - `src/benchmark/run_model.py`: CLI batch generation over benchmark JSONL (loads base in 4-bit NF4, optionally attaches `--adapter`, greedy, strips Qwen3 `<think>` blocks via `strip_thinking()`). An evaluation runner, not a server. VERIFIED by code inspection.
   - `src/sunbird_api/client.py` (`SunbirdClient.chat`): stdlib-only HTTP client to the external Sunbird API (`POST /tasks/chat/completions`, models `sunflower-9b`/`sunflower-14b`). Calls the *hosted base model*, not the LugandaGPT adapters. VERIFIED.
   - `src/translation_studio/`: local WSGI app for human translation/review. It never calls a model. VERIFIED.
3. **Break point:** between "model that can be trained/generate in batch" and "product that serves users" there is no inference server, no HTTP API, no chat page. `src/inference/` and `src/evaluation/` exist as directories but are empty (verified: no files). NOT IMPLEMENTED.

---

## API Endpoints

| Endpoint / interface | Location | Status |
|---|---|---|
| Sunbird external API client (`POST /tasks/chat/completions`, `/auth/token`, `/auth/me`) | `src/sunbird_api/client.py` | Implemented; outbound only |
| Translation Studio routes (login, dashboard, work items, review, rewards, admin) | `src/translation_studio/app.py` (WSGI) | Implemented, local-only |
| Model serving API for LugandaGPT adapters | None | NOT IMPLEMENTED |
| Public REST/JSON API for end users | None | NOT IMPLEMENTED |

No Flask, FastAPI, uvicorn or gunicorn usage was found in `src/` (searched). The studio uses the Python standard library WSGI stack; deployment uses a WSGI entry point (`deployment/translation-studio/wsgi.py`, `application = create_app(...)`) suitable for PythonAnywhere.

---

## Configuration Management

| Mechanism | Location | Status |
|---|---|---|
| Pinned model identity + hyper-parameters | `src/training/sunflower_config.py` (`BASE_MODEL`, `LORA`, `DEFAULTS`, `MAX_APPROVED_USD = 20.0`); identity cannot be overridden (`build_config` raises `ConfigError`) | VERIFIED |
| Training run manifest (config + data SHA-256 + resolved revision) | Written by `src/training/train_sunflower.py`; example inside `adapter-v0.3-slim.tar.gz` | VERIFIED |
| Dataset manifests (rows, SHA-256, source counts, decisions) | `data/training/*.jsonl.manifest.json` | VERIFIED |
| Environment secrets | `.env` at repo root (git-ignored, `.gitignore:65`); key name `sunbird_API_TOKEN` present, value not inspected | VERIFIED (key name only) |
| `configs/` directory | Empty (`.gitkeep` only) | Config lives in code, not in `configs/` |

Gap: `DEFAULT_REVISION = "main"` in `sunflower_config.py`. The base revision is not pinned to a commit hash, so a future Hub update could silently change the base. The run manifest records `resolved_revision`, mitigating after the fact. PARTIALLY VERIFIED.

---

## Database, Authentication, User Management

**Translation Studio database** (`src/translation_studio/db.py`, SQLite):
- Tables include users, sessions (with CSRF tokens), audit events, translations, reviews, rewards/payments. CSRF schema VERIFIED in `db.py`.
- Path: `data/studio/studio.sqlite3` (git-ignored per `data/README.md`).

**Authentication** (`src/translation_studio/auth.py`):
- Passwords: PBKDF2-HMAC-SHA256, 310,000 iterations, 16-byte salt (`hash_password`); verification uses `hmac.compare_digest`. VERIFIED.
- Sessions: 12-hour tokens stored SHA-256-hashed; CSRF token per session, enforced in `app.py` via `hmac.compare_digest`. VERIFIED.
- Roles: `admin`, `translator`, `reviewer` with public IDs (A-/T-/R-###). VERIFIED.
- No public registration, no password-reset flow, no MFA. Accounts are created by an admin. Internal tool, not a consumer auth system.

**Model serving auth:** none exists, because no serving endpoint exists. NOT IMPLEMENTED.

---

## Deployment Infrastructure

| Item | Location | Status |
|---|---|---|
| PythonAnywhere deployment package (Translation Studio only) | `deployment/translation-studio/` (wsgi.py, requirements.txt, `src/` copy, release zip) | Implemented for the studio |
| GPU training | RunPod RTX 4090 (v0.2, v0.3) and free Kaggle 2x T4 (v0.4, v0.5, per EXP-2026-006/007) | Recorded in experiment log |
| Model inference hosting | None | NOT IMPLEMENTED |
| CI/CD | No `.github/workflows` found | NOT IMPLEMENTED |

Note: `deployment/translation-studio/src/` is a **vendored copy** of studio and training sources. Duplicate code that will drift from `src/`.

---

## Implemented, Partial, Placeholder, Dead, Duplicate

**Implemented (VERIFIED):**
- Benchmark framework: item schema/validation (`src/benchmark/item.py`), versioning/approval (`versioning.py`), run manifests (`runs.py`), blind A/B generation and tally (`blind.py`), model runner (`run_model.py`), CLI (`cli.py`).
- QLoRA training pipeline with approval guard (`--confirm-approval D-021`), dry-run mode, CUDA check (`train_sunflower.py`).
- Dataset builder with guards: held-out pattern (neutralized by D-029), stray-script guard `STRAY_SCRIPT` (no CJK/Cyrillic/kana/Hangul in training rows), SALT filtering (`src/training_data/build.py`).
- Translation Studio (source import, translation, review, rewards, admin, audit).
- Sunbird API client with request cap, retries, prompt-hash ledger (`src/sunbird_api/client.py`).
- Rule data (Luganda time/day generation, `src/rule_data/time_days.py`) and spelling normalizer (`normalize.py`); open-data fetch/clean (`src/open_data/`).

**Partially implemented:**
- Benchmark approval: framework supports approve/reject, but all 29 frozen P1 items are `review_status=draft` (verified by count). Approval never completed.
- Understanding benchmark U1: designed (`docs/UNDERSTANDING-BENCHMARK.md`); data files exist (`data/understanding/u1-engero-heldout.jsonl`, verified clan/month/lubaale CSVs); no U1 eval run artifacts found.
- `tools/luganda-compare/index.html`: static preference page; not wired to any backend.

**Placeholder / empty:**
- `src/inference/`, `src/evaluation/`: empty directories. NOT IMPLEMENTED.
- `configs/`, `checkpoints/`, `tokenizer/`: `.gitkeep` only. Tokenizer loads from the base model at runtime; there is no project tokenizer artifact.
- Assistant modes (General, Learn, Write, Business, Farmer, Research, Code): no implementation found in `src/`. NOT IMPLEMENTED.

**Dead or obsolete:**
- `archive/2026-11-02-gemma-runpod-reporter/`: archived Gemma-1B approach (D-018).
- Retired PHP/cPanel deployment edition (D-014); release zip remains under `deployment/releases/`.
- Root adapter archives (untracked): `adapter-slim.tar.gz`, `adapter-v0.3-slim.tar.gz`, `pod-bundle.tar.gz`, `sunflower-v0.2-adapter.tar.gz`. `sunflower-v0.4_results.zip` (683 MB) is git-tracked.
- Kaggle notebooks under `data/` are untracked and duplicate `src/training` logic outside the tested codebase.

**Duplicate functionality:**
- `deployment/translation-studio/src/` duplicates `src/translation_studio/` and parts of training code, including modules (`inference.py`, `modeling.py`, `artifacts.py`, `environment.py`, `runner.py`) with no same-named files under `src/training/`. Drift risk; canonical copy unclear.
- Blind HTML pages generated per version under `data/benchmark/blind/` (v0.2 to v0.5).

---

## Dependency Overview

| Layer | Dependencies (evidence) | Notes |
|---|---|---|
| Studio (runtime) | Python stdlib WSGI; `requirements-studio.txt`; `deployment/translation-studio/requirements.txt` | Minimal-dependency rule observed |
| Benchmark/training (library) | Tests run on plain Python; heavy imports deferred inside functions | `run_model.py`, `train_sunflower.py` import torch/transformers/peft only inside run functions |
| Benchmark/training (GPU pod) | torch, transformers, peft, bitsandbytes, datasets, accelerate; EXP-2026-003 records transformers 5.22.2, peft 0.21.2, torch 2.8.0+cu128 | Not pinned in a root training requirements file; versions recorded per experiment |
| Sunbird client | Python stdlib only (`urllib`) | VERIFIED |
| Local LLM smoke env | `.venv-gemma/` (archived Gemma path) | See EXP-2026-001/002 |

No root `pyproject.toml` was found. Reproducibility relies on experiment-log version notes plus run manifests, not a lockfile.

---

## Tests and Code Quality (Workstream H evidence)

- Test files: 15 files under `tests/` (benchmark blind/cli/item/review/runs/versioning, open_data, open_data_clean, rule_data, sunbird_api, sunflower_training, training_data, training_pilot, training_source_pilot, translation_studio).
- Executed in this audit (2026-12-10): `python -m pytest tests/ -q --tb=line` gave **230 passed, 1 failed, 87.12s**. No skipped count was reported in the summary line.
- The one failure: `tests/test_training_data.py::TrainingDataTests::test_heldout_pattern_catches_hours`. Root cause VERIFIED: D-029 released held-out clock hours into training and `HELDOUT_PATTERN` in `src/training_data/build.py` was deliberately neutralized to a pattern that matches nothing, but the test still asserts the old behavior on `"Ssaawa 1:00pm"`. Stale test, not a code regression. Fixing it requires a code change, out of scope for this read-only audit; it is a roadmap item.
- Coverage: `.gitignore` anticipates `.coverage`/`htmlcov/`, but no coverage percentage was measured in this audit. UNVERIFIED.
- Lint/type-check: no ruff/mypy/flake8 configuration found at repo root. NOT IMPLEMENTED as a gate.
- Build: no build step; packages run from `src/` via `PYTHONPATH=src` (per `docs/TRAINING-SUNFLOWER.md`).

### Git state (verified 2026-12-10)
- HEAD: `e8a4332` (main), "Log EXP-2026-009: v0.6 probe, honesty on book NOT fixed".
- Recent history is experiment-log and decision commits (D-034 to D-036, EXP-2026-007 to 009), consistent with a research log, not releases.
- Working tree untracked at audit start: Kaggle notebooks, `data/processed/`, `data/training/train-v0.6.jsonl.manifest.json`, `docs/data-sources-catalog.md`, `scripts/clean_corpus.py`, two `tools/rules-check/*.html` files, plus the TAKEOVER reports drafted during this audit. No tracked-file modifications. Uncommitted work left untouched.

---

## Unclear Architecture Decisions

1. **D-005 still Open vs models trained.** `docs/DECISIONS.md` D-005 says architecture, parameter count and training strategy are "unselected" and close only via Gate 5, yet Sunflower-14B QLoRA adapters v0.2 to v0.6 were trained under D-017/D-021. The record was never updated to reflect the de facto selection. Documentation debt.
2. **Committed docs are stale.** `README.md` states "No trained LugandaGPT model currently exists" and "No GPU training run has occurred"; `docs/ARCHITECTURE.md` states nothing is implemented and no trained model exists. Both are contradicted by `runs/`, adapter archives, `data/benchmark/answers-*.jsonl`, and EXP-2026-003 to 009. The docs describe the project as of before 2026-11-09.
3. **Serving target unclear.** EXP-2026-006 plans a RunPod endpoint plus Laravel frontend (`LUGANDA_AI_ENDPOINT`). No such code is in this repo. Whether the frontend lives here or in a separate repository is UNVERIFIED from this repo alone.
4. **Unattributed adapter** at `data/benchmark/adapter_model.safetensors` (256,976,504 bytes) has no manifest beside it. Which version it is cannot be confirmed without loading it (out of scope). UNVERIFIED.
5. **Two training code shapes.** `deployment/translation-studio/src/training/` contains modules (`inference.py`, `modeling.py`, `artifacts.py`, `environment.py`, `runner.py`) with no same-named files under `src/training/`. Which copy is canonical is unclear.
6. **Ensibuko boundary.** No reference to Ensibuko or Luganda Common Pile was found in `README.md`, `docs/`, `data/README.md`, or `src/` (searched). The projects appear independent in this repo; no integration code exists. VERIFIED (absence in searched files).