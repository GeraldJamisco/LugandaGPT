# LugandaGPT Completion Roadmap, TAKEOVER

**Project:** LugandaGPT
**Repository:** C:\xampp\htdocs\LugandaGPT
**Audit phase:** Workstreams J (Scorecard) and K (Roadmap)
**Audit date:** 2026-12-10
**Auditor:** Cline (AI coding agent)
**Mode:** READ-ONLY proposal. Nothing in this roadmap has been implemented. No assignment below may start without Project Director authorization where marked.

---

## Workstream J: Completion Scorecard

Percentages estimate progress toward a **reliable public release**, not toward "a promising research demo". Evidence column cites the strongest artifact; UNVERIFIED items are capped accordingly. See companion reports for full evidence: Technical Audit (A, H), Model and Data Audit (B, C), Evaluation Report (D), Product Readiness (E, F, G, I).

| Workstream | Completion % | Evidence | Remaining work |
|---|---:|---|---|
| Repository architecture | 70% | Clear module boundaries, tests, manifests; but stale README/ARCHITECTURE, duplicate deployment copy, empty inference dirs | Update docs to reality (D-005 close-out), deduplicate deployment copy, fill or remove empty dirs |
| Foundation model selection | 60% | Sunflower-14B/Qwen3-14B de facto chosen and trained on (D-017, run manifests); D-005 still Open, revision unpinned (`main`) | Close D-005 via Gate 5 record; pin base revision hash |
| Model fine-tuning | 45% | Five distinct QLoRA adapters trained (v0.2-v0.6); v0.2-v0.4 artifacts in repo; v0.5/v0.6 adapters missing from repo | Recover/file v0.5+v0.6 adapters with manifests; pick champion; reproducible training lockfile |
| Dataset preparation | 35% | Versioned JSONL + SHA manifests (4,762-7,477 rows), guards working; SALT share-alike unresolved, no consent records, no conversational/colloquial native data | Licence/consent close-out; collect casual-register + honesty-entity data; document proverb-pool provenance |
| Luganda language quality | 35% | Strong time/day/formal in P1 answers; weak casual register, proverb generation; no independent native scores | Native independent scoring; colloquial data; U1 run |
| Instruction following | 40% | P1 instruction items tested; v0.2 English-reply fault seen and largely fixed by v0.4/v0.5 | Larger instruction set incl. language-of-response traps; regression gate |
| Reasoning and knowledge | 25% | Explanations fluent; precise factuality fails (distance 186/85 km vs ~130; fake book described) | Factual-entity data/retrieval decision; accuracy training set (distances etc.); honesty suite |
| Code-switching | 35% | P1 codeswitch items mostly handled by v0.4/v0.5; invented-detail faults earlier | Dedicated codeswitch set + traps (no invented times/names); casual mixes |
| Evaluation and benchmarking | 20% | Framework + blind tooling solid; 0/29 items approved; group scoring; no head-to-head; no U1/honesty runs | Approve items, independent scorers, head-to-heads, U1 + honesty suite (Evaluation Report section 5) |
| Inference backend | 10% | Batch runner works on GPU pods; no server, streaming, sessions, or concurrency | Build inference server (first assignment, below) |
| API | 0% | No LugandaGPT API; only outbound Sunbird client for base model | Design + build chat API with auth/rate limits |
| Frontend | 5% | Translation Studio (internal) exists; no chat UI | Chat frontend (modes as prompts), history, loading/error/accessibility states |
| Assistant modes | 0% | No modes in code | Implement 7 modes as system prompts over one model; evaluate per mode |
| Security | 20% | Studio hashing/CSRF/audit good; plaintext credential file on disk; no public protections/privacy | Remove credential file, TLS/auth/rate-limit/abuse controls, privacy + retention policy |
| Testing | 75% | 230/231 tests pass (1 stale failure, root-caused); no coverage/lint gates | Fix stale heldout test; add serving tests, coverage + lint gates |
| Deployment | 5% | Studio PythonAnywhere package only; no model deployment, no CI/CD | GPU endpoint deployment runbook, cost controls, monitoring |

### Overall estimate and weighting

**Overall completion: 25%** (range 20-30%). Confidence: **Medium-High** for repository state; **Medium** for model-quality inputs (v0.5/v0.6 adapters absent; no fresh inference).

**Methodology (not a simple average):** weights reflect public-release criticality. Product-path items (inference backend, API, frontend, modes, evaluation credibility, dataset rights) carry the most weight because a trained adapter without serving, rights clearance, or credible evaluation cannot be released. Research-path items (architecture docs, lab tests) carry less. Indicative weights: inference 15%, API 10%, frontend 10%, modes 5%, evaluation 15%, dataset 10%, model fine-tuning 10%, language quality aggregate 10%, security 5%, deployment 5%, architecture/selection/testing 5%. A model with strong pilot preferences but no serving interface scores low overall by design: here, adapters exist (roughly half the model work) while serving/API/frontend/modes are near zero, pulling the weighted total to about one quarter.

**By lens:**
- Research progress: ~60% (hypotheses tested, iterations logged, failures diagnosed honestly in EXP-2026-008/009).
- Model development progress: ~45% (five adapters, clear iteration gains vs base on narrow skills; champion unconfirmed; honesty target missed).
- Engineering progress: ~50% (disciplined tooling/tests/manifests; no serving engineering).
- Product development progress: ~5% (studio is internal tooling; no user product).
- Production readiness: ~5% (security basics in studio only; no endpoint, privacy, monitoring, or deployment).

---

## Workstream K: Completion Roadmap

Phases are adapted to actual repo state. "Approval" means Project Director approval is required before starting (per AGENTS.md gates). Complexity: S = days, M = 1-3 weeks, L = 1-2 months (single engineer, part-time caveats apply).

### Phase 1: Critical foundations (do first; mostly local, low spend)

**P1.1 Truth-in-docs + decision close-out**
- Objective: make committed docs match reality; close D-005 honestly.
- Files: `README.md`, `docs/ARCHITECTURE.md`, `docs/VISION.md`, `docs/DECISIONS.md` (new Gate 5 record), `docs/WORKING-PLAN.md`.
- Dependencies: none. Risks: none. Acceptance: no doc claims "no model exists"; D-005 closed or explicitly superseded with Sunflower-14B rationale; base revision hash pinned in `sunflower_config.py`.
- Complexity: S. Approval: **Yes** (architecture decision record).

**P1.2 Artifact + secret hygiene**
- Objective: remove `docs/teacher_passwords_and_usernames.md` from disk (rotate any live credentials it held); decide canonical adapter storage (plan for the 683 MB zip in Git, tag v0.2/v0.3/v0.4 archives, recover v0.5/v0.6 adapters from Kaggle with run manifests); identify `data/benchmark/adapter_model.safetensors`.
- Files: `.gitignore`, repo-root archives, `runs/`, `data/benchmark/`.
- Dependencies: Kaggle access for v0.5/v0.6 retrieval. Risks: Git history changes need care. Acceptance: no plaintext credentials on disk; every adapter version indexed with config + manifest + SHA-256.
- Complexity: S-M. Approval: **Yes** (secret handling, possible history change).

**P1.3 Fix stale test + reproducibility pin**
- Objective: update `test_heldout_pattern_catches_hours` to D-029 reality; add pinned training requirements (versions from EXP-2026-003) and a coverage/lint gate.
- Files: `tests/test_training_data.py`, new `requirements-training.txt`.
- Dependencies: none. Risks: low. Acceptance: full suite green; pod install from pinned file reproduces dry-run.
- Complexity: S. Approval: No (routine engineering).

### Phase 2: Model quality (needs GPU sessions; Kaggle free first)

**P2.1 Champion selection: v0.4 vs v0.5 head-to-head (+ v0.6 if adapter recovered)**
- Objective: one blind session, same items, independent scorers; include U1 subset and honesty traps so v0.5's extra capabilities count.
- Files: `src/benchmark/run_model.py`, `src/benchmark/blind.py`, `data/benchmark/frozen/`, new EXP record.
- Dependencies: P1.2 (adapters present), P3.1 (approved items, or run explicitly as pilot). Risks: scorer availability. Acceptance: per-category counts + decisive win-rate published; named champion adapter with SHA-256.
- Complexity: M. Approval: **Yes** if paid GPU needed; No if free Kaggle suffices.

**P2.2 Honesty and factuality program (v0.7 targeting)**
- Objective: fix the documented failure class: entity-existence abstention, precise-figure calibration (real distances/prices or decline), follow-up-question conversational style (EXP-2026-009 notes).
- Files: `src/training_data/build.py`, `data/synthetic/` (new entity-honesty set with contrastive real entities to prevent over-declining), `docs/DECISIONS.md`.
- Dependencies: P2.1 champion; native writers. Risks: over-declining real entities; entity facts may need retrieval (separate decision). Acceptance: honesty-suite criteria met on traps with no regression on real-entity controls.
- Complexity: L. Approval: **Yes** (new training run; possible retrieval decision).

**P2.3 Casual register + code-switching depth**
- Objective: native conversational/colloquial examples and natural Luganda-English mixes; explicit no-invented-details training (times/names).
- Files: Translation Studio collection workflow, `data/synthetic/`, `src/training_data/build.py`.
- Dependencies: contributor terms/compensation clarity. Risks: paperwork delays collection. Acceptance: new sets pass benchmark-review approval; codeswitch category holds up head-to-head.
- Complexity: L. Approval: **Yes** (data collection + training).

### Phase 3: Evaluation (parallel with Phase 2; gates promotion)

**P3.1 Approve P1 + build U1/honesty suites**
- Objective: independent native review of 29 P1 items; freeze U1 (proverbs/clans/months/trad-hours) and an honesty suite with thresholds.
- Files: `data/benchmark/frozen/`, `data/understanding/`, `src/benchmark/versioning.py` workflow, Translation Studio review queues.
- Dependencies: evaluator time/budget. Acceptance: items `review_status=approved` with reviewer IDs; suites frozen with SHA-256.
- Complexity: M. Approval: **Yes** (evaluator commitments).

**P3.2 Regression discipline**
- Objective: champion answer set frozen; every new adapter must beat champion head-to-head and pass honesty traps before promotion.
- Files: `src/benchmark/runs.py`, `docs/EXPERIMENT_LOG.md` process.
- Acceptance: written promotion rule in benchmark spec; applied to next candidate.
- Complexity: S (process) once P3.1 done. Approval: No.

### Phase 4: Product integration (after champion + serving decision)

**P4.1 Inference server (RECOMMENDED FIRST IMPLEMENTATION ASSIGNMENT)**
- Objective: minimal server loading champion adapter (4-bit, `strip_thinking()` on), chat API with history, private access first.
- Files: new `src/inference/` (server, session store); reuse `run_model.py` generation settings.
- Dependencies: P1.2 artifacts, P2.1 champion, web-framework decision. Risks: needs 24 GB GPU; local machine cannot host. Acceptance: Luganda chat round-trip over HTTP on GPU, multi-turn, with measured latency/memory.
- Complexity: M. Approval: **Yes** (new dependency + GPU spend; Gate 8).

**P4.2 Chat frontend + assistant modes**
- Objective: simple chat UI; seven modes as system prompts over one model; loading/error/accessibility states; mobile-first.
- Files: frontend location decided with P4.1 (Laravel per EXP-2026-006 intent, or in-repo); mode prompt definitions under version control.
- Dependencies: P4.1. Risk: scope creep into seven separate builds. Acceptance: each mode selectable and measurably changes behavior on probe prompts.
- Complexity: M-L. Approval: **Yes** (deployment direction).

### Phase 5: Production preparation (private beta, then public)

**P5.1 Security + privacy hardening**
- Objective: endpoint auth, rate limiting, abuse controls, input limits, TLS, logging/monitoring, privacy notice + consent + retention/deletion.
- Files: P4.1 serving layer, `docs/` privacy/terms, deployment configs.
- Dependencies: P4.1/P4.2. Acceptance: pre-launch checklist vs D-026 gates signed off.
- Complexity: M. Approval: **Yes** (Gate 8; any public release).

**P5.2 Deployment + cost runbook**
- Objective: scheduled GPU endpoint (beta-hours only), stop-pod discipline, adapter backups outside Git, rollback notes.
- Dependencies: P5.1. Acceptance: documented start/stop + cost ceiling; restore drill from archived adapter completed.
- Complexity: S-M. Approval: **Yes** (spend).

### Recommended first implementation assignment (after Director authorization)

**P4.1 minimal inference server for the champion adapter, scoped as a local/private spike:** load v0.4 (artifact verified in `sunflower-v0.4_results.zip`) or the P2.1 winner, expose one chat endpoint reusing `run_model.py` settings (4-bit NF4, greedy or low-temperature, `strip_thinking()` on), prove multi-turn Luganda chat plus latency on a 24 GB GPU pod, and record an EXP entry. Why first: every product claim depends on servability; it is the known missing link between a trainable model and a usable product, and its latency/cost/concurrency envelope will size Phases 4-5 honestly. It must not be exposed publicly until P5.1 gates pass. Execution order note: P1.1-P1.3 and P3.1 are cheaper and unblock P4.1's inputs; if only one engineering task can start immediately, P1.2+P1.3 (hygiene/recovery) should precede or accompany it.