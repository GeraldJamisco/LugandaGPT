# Vision

## Mission

LugandaGPT is a research and engineering project to build a
**Luganda-native conversational language model**: a system that understands
and generates natural Luganda and can hold useful, context-aware
conversations in the language.

## What this is not

LugandaGPT is **not**:

- merely a translation application;
- a Luganda education website;
- a thin wrapper around another provider's chatbot API.

The goal is a model with genuine command of Luganda, not a translation
shim placed over a general-purpose model.

## Long-term goal

An AI system that can:

- understand and generate natural Luganda;
- communicate in formal and educated Luganda;
- handle everyday and colloquial Luganda;
- handle Luganda-English code-switching;
- follow instructions;
- maintain conversational context;
- explain concepts and answer questions;
- perform useful reasoning;
- reflect Ugandan linguistic and cultural context accurately.

## Initial scope

- **Text-only.** Audio, speech, and multimodal work are out of scope for now.
- Focus on Luganda, with Luganda-English code-switching as a required
  capability.

## Target language varieties

LugandaGPT should handle a range of registers and varieties, including:

- **Formal / educated Luganda**, as used in writing, education, and
  formal settings.
- **Everyday Luganda**, meaning ordinary conversational usage.
- **Colloquial Luganda**, covering informal speech, slang, and regional
  variation.
- **Luganda-English code-switching**, the common mixing of Luganda and
  English in everyday Ugandan communication.

## Intended capabilities

Instruction following, multi-turn conversation, explanation, reasoning,
register adaptation, and cultural/linguistic interpretation.

## Non-goals

- Translation as the primary product.
- Photo/textbook-style language-teaching content.
- Speech, image, or multimodal capabilities (initial phase).
- Deployment or public release before evaluation and approval.

## Current status

**Experimental QLoRA adapters exist; no releasable product exists.**
Adapters v0.2 to v0.4 on `Sunbird/Sunflower-14B` (Qwen3-14B) are archived
in this repo (`docs/ADAPTER_INVENTORY.md`); v0.5/v0.6 training is recorded
in `docs/EXPERIMENT_LOG.md` but their adapter files are not in this repo.
Pilot blind comparisons against base Sunflower are recorded (EXP-2026-004
to 007) on a 29-item draft set; they are not approved benchmark scores and
do not establish release readiness. There is still no inference server,
public API, chat frontend, or assistant modes. Data-rights and consent
items (SALT CC BY-SA; contributor records) remain open.

Implementation strategy is therefore partially settled in practice
(QLoRA on Sunflower-14B under D-017/D-021) but **not formally closed**:
Gate 5 selection is proposed in `docs/GATE-5-PROPOSAL.md` for Project
Director review, and D-005 stays Open until approved. See
`docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and `docs/DECISIONS.md`.
