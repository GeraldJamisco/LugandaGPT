# Proposed Gate 5 Decision Record (Assignment 009, D9): Foundation Model Selection

**Status: PROPOSAL for Project Director review. This does not close D-005.**
Gate 5 (per `docs/WORKING-PLAN.md`): "Is Sunflower-14B the right base? Check
that the API model matches the Hugging Face weights, test fit on a rented
GPU, review licences, then close D-005." Approval needed: Owner.

## Proposed decision

Select `Sunbird/Sunflower-14B` (architecture Qwen3-14B, Apache-2.0) as the
LugandaGPT foundation model for QLoRA adaptation, superseding the
"unselected" position in D-005 for this base only. LugandaGPT artifacts are
LoRA adapters on this base (v0.2-v0.6), not standalone models.

## Evidence already in the repository

- Candidate snapshot recorded 2026-05-23: revision
  `83faf5eb318dd1814786944e279204de665646fa`, ~14.77B params, gated,
  base `Qwen/Qwen3-14B` (`docs/PHASE-1-RESEARCH.md` section 6.4).
- Licence declared Apache-2.0 on the model card summary recorded there and
  in `docs/TRAINING-SUNFLOWER.md`. (Full licence review remains a Gate 5
  checklist item; this proposal does not certify it.)
- GPU fit tested in practice: QLoRA training and batch inference ran on
  RunPod RTX 4090 (EXP-2026-003/005) and Kaggle 2x T4 (v0.4+ records);
  recommended VRAM 24 GB in `sunflower_config.py`.
- Adaptation benefit measured narrowly: blind P1 preferences vs base
  (v0.2: 10-6, v0.3: 12-5, v0.4: 17-2, v0.5: 13-4; see TAKEOVER Evaluation
  Report) with stated small-sample limits. This supports "adaptation helps
  on tested categories", not general superiority.
- API-vs-weights equivalence (Gate 5 checklist): NOT evidenced in repo.
  The Sunbird API client exists (`src/sunbird_api/`) with a 14-request live
  test (2026-11-02), but no recorded check that API `sunflower-14b` output
  matches the HF weights. Remains open below.

## Blocker: base revision conflict (must resolve at approval)

- Config + v0.2/v0.3 run manifests use revision `"main"`; the resolved
  commit hash was not recorded (`resolved_revision: "main"`).
- The v0.4 ZIP's `__huggingface_repos__.json` and PHASE-1-RESEARCH record
  commit `83faf5eb318dd1814786944e279204de665646fa`.
- Recommendation: at approval, the Director confirms whether
  `83faf5eb...` is the intended pin for future runs. Only then may
  `DEFAULT_REVISION` in `sunflower_config.py` change (out of scope here).
  Past v0.2/v0.3 runs cannot be retroactively re-pinned from repo evidence.

## What approval would and would not authorize

Would: close D-005 via a new decision record (e.g. D-037) citing this
evidence; permit config pinning of the confirmed revision; update
`README.md`/`VISION.md`/`ARCHITECTURE.md` status lines (drafted under
Assignment 009, marked provisional until approval).

Would not: authorize training spend, dataset acquisition, deployment, or
claims beyond measured pilot results. Data-rights items (SALT CC BY-SA
share-alike; contributor consent/compensation records) stay open and are
not settled by base selection.

## Alternatives considered

- Stay unselected (keep D-005 Open): rejected as proposal because five
  adapters already train on this base; honesty favors recording the de
  facto selection with its limits.
- Re-open base search now: not proposed. Cost/coverage of a new search is
  unjustified until champion selection (v0.4 vs v0.5 head-to-head) and
  honesty evaluation show the base itself is the constraint.
