# LugandaGPT

An early-stage research project to build a **Luganda-native conversational
language model**.

> **Status: early-stage research with trained experimental adapters.**
> LugandaGPT adapters (QLoRA on `Sunbird/Sunflower-14B`) v0.2 to v0.4 are
> archived in this repo (see `docs/ADAPTER_INVENTORY.md`); v0.5/v0.6 records
> exist but their adapter files are not in this repo. There is still **no
> inference server, public API, chat frontend, or assistant modes**, and
> data-rights/consent items remain open. Foundation-model selection is
> proposed at Gate 5 (`docs/GATE-5-PROPOSAL.md`); D-005 stays Open until
> the Project Director approves it.

## Mission

Build an AI system that understands and generates natural Luganda and can
hold useful, context-aware conversations in the language, in formal and
educated Luganda, everyday and colloquial Luganda, and Luganda-English
code-switching. LugandaGPT is not a translation application, a language
education website, or a wrapper around another provider's chatbot API.

The initial scope is **text-only**. The working direction (D-017) is to
measure Sunbird's Sunflower-14B on the project benchmark and, if the
evidence supports it, train a LoRA or QLoRA adapter on an open-weight base.
In practice, QLoRA adapters on `Sunbird/Sunflower-14B` (Qwen3-14B) were
trained under D-021 (see `docs/EXPERIMENT_LOG.md` EXP-2026-003 onwards).
The formal base-selection decision (Gate 5) is drafted in
[docs/GATE-5-PROPOSAL.md](docs/GATE-5-PROPOSAL.md) and awaits Project
Director approval; D-005 remains Open until then. The exact base revision
(`"main"` in manifests vs recorded commit `83faf5eb...`) is flagged there
and in [docs/ADAPTER_INVENTORY.md](docs/ADAPTER_INVENTORY.md).

## Current development status

- Phase 0 (project foundation, documentation, Git hygiene) and early preparation are underway.
- Phase 1 research (`docs/PHASE-1-RESEARCH.md`) and the benchmark specification (approved 1.0, D-007) exist. A frozen 29-item pilot set P1 exists (all items still `review_status=draft`); blind comparisons vs base Sunflower are recorded for adapters v0.2-v0.5 (EXP-2026-004 to 007). Treat these as pilot evidence, not approved benchmark scores.
- Versioned Luganda training sets exist (`data/training/train-v0.2.jsonl` to `train-v0.6.jsonl` with SHA-256 manifests; SALT share-alike and contributor consent records remain open, see `data/README.md`). A project-authored English source draft exists for the 100-example pilot; native translation and review are at an early stage (dated snapshot in `docs/WORKING-PLAN.md` section 7).
- Source-validation, benchmark, training, and Sunbird API tooling is present. GPU QLoRA training runs have occurred (RunPod/Kaggle; EXP-2026-003 onwards). The Gemma 1B training setup was archived on 2026-11-02 (D-018).
- The Sunbird API connection (`src/sunbird_api/`, [guide](docs/SUNBIRD-API.md)) is built and unit-tested. A 14-request live test on 2026-11-02 succeeded. Sunbird publishes no API price, so spending beyond that test is not approved until the price is known.
- The Python Translation Studio in `src/translation_studio/` is the sole supported implementation for native-speaker translation and review.
- Experimental adapters have been trained and pilot-evaluated (above). No inference server, public API, chat frontend, or assistant modes exist yet; `src/inference/` is empty.
- The project reporter was archived on 2026-11-02 and is not running.

See the [roadmap](docs/ROADMAP.md) for the staged plan.

## Repository structure

```
LugandaGPT/
├── AGENTS.md            Engineering rules and working arrangement
├── README.md            This file
├── archive/             Archived Gemma 1B, Runpod, and reporter material (restorable)
├── configs/             Experiment and model configurations (none active)
├── checkpoints/         Model checkpoints (ignored by Git; empty)
├── data/                Data governance, English source draft, and no approved training data
├── docs/                Project documentation
├── reports/             Gate, source, and research reports
├── src/                 Benchmark, source-draft, Translation Studio, and Sunbird API code
├── tests/               Python test suite
└── tokenizer/           Tokenizer tooling and pinned checks
```

## Documentation

- [Vision](docs/VISION.md): mission, goals, scope, non-goals
- [Architecture](docs/ARCHITECTURE.md): proposed system boundaries
- [Roadmap](docs/ROADMAP.md): phased plan
- [Working plan](docs/WORKING-PLAN.md): gate sequence from the Sunflower baseline to a demonstration
- [Decisions](docs/DECISIONS.md): architecture decision records
- [Experiment log](docs/EXPERIMENT_LOG.md): experiment record template
- [Evaluation plan](docs/EVALUATION_PLAN.md): benchmark and rubric design
- [Benchmark specification](docs/BENCHMARK-SPECIFICATION.md): approved benchmark specification
- [Pilot data specification](docs/PILOT-DATA-SPECIFICATION.md): Luganda training schema and English source draft
- [English source pilot report](reports/ENGLISH-SOURCE-PILOT-REPORT.md): counts, validation, and outstanding translation work
- [Translation Studio](docs/TRANSLATION-STUDIO.md): local translation and review web application setup
- [Translation Studio report](reports/TRANSLATION-STUDIO-REPORT.md): implementation, test, and limitation report
- [PythonAnywhere deployment guide](deployment/translation-studio/README.md): package contents and manual deployment instructions
- [Sunbird API guide](docs/SUNBIRD-API.md): running Sunflower through Sunbird's API and collecting translation suggestions
- [Archive](archive/2026-11-02-gemma-runpod-reporter/README.md): what was archived on 2026-11-02 and how to restore it
- [Data governance](data/README.md): dataset requirements and rules
- [Agents](AGENTS.md): engineering instructions and working arrangement

## Development principles

- Inspect before editing; explain purpose before implementing.
- Prefer small, testable changes.
- Never invent results, scores, or provenance; never claim a model was
  trained or evaluated unless it actually was.
- Separate measured results, assumptions, and proposals.
- Native Luganda speakers are required for language-quality evaluation.
- Python for ML and data tooling, with minimal dependencies.

## Data and model-training restrictions

- Publicly accessible text is **not** automatically licensed for training or
  redistribution. Datasets are governed by [data/README.md](data/README.md).
- No dataset acquisition, scraping, or paid compute without project-director
  approval.
- No large model or dataset downloads without approval.
- No credentials in code, logs, or commits; no private data or model weights
  pushed to GitHub.

The local development machine has roughly 8 GB RAM and limited free disk
space, so local work focuses on code, small samples, tests, and evaluation
tooling.

See [AGENTS.md](AGENTS.md) for the full set of rules and approval gates.
