# Adapter Inventory (Assignment 009)

**Project:** LugandaGPT
**Inventory date:** 2026-12-10
**Method:** read-only inspection. Archive members were hashed by streaming
bytes in memory; nothing was extracted to disk, no checkpoint was loaded,
and no inference was run. Safetensors headers (tensor names, dtypes,
shapes, data_offsets) were read as metadata only.

Verification labels: VERIFIED, PARTIALLY VERIFIED, UNVERIFIED, MISMATCH,
MISSING. Identity is never inferred from filename or size alone.

## Summary

| Version | Adapter present in repo? | Best evidence | Status |
|---|---|---|---|
| v0.2 | Yes (multiple copies, one truncated) | Run manifest + trainer_state (step 298) inside archives | VERIFIED (archived copies); loose copy MISMATCH |
| v0.3 | Yes (slim archive) | Run manifest inside `adapter-v0.3-slim.tar.gz` | VERIFIED |
| v0.4 | Yes (inside ZIP + checkpoint-342) | ZIP members + `__huggingface_repos__.json` commit + trainer_state (step 342) | VERIFIED |
| v0.5 | **No adapter file found** | EXP-2026-007/008 log records + dataset manifest only | MISSING (adapter); training PARTIALLY VERIFIED |
| v0.6 | **No adapter file found** | EXP-2026-009 probe record + dataset manifest + Kaggle notebook only | MISSING (adapter); training PARTIALLY VERIFIED |
| Unattributed (`data/benchmark/`) | Yes, identity unknown | Config says Sunflower-14B base, PEFT 0.22.0; hash matches no archived adapter | UNVERIFIED (do not assign) |

## Archive-level hashes (whole files)

| File | Bytes | SHA-256 | Git status |
|---|---:|---|---|
| `adapter-slim.tar.gz` | 237,832,439 | `1901f553c1e9afb7f9ef79388944d4f57a422eca1ea13aa112018a21686cc927` | untracked |
| `adapter-v0.3-slim.tar.gz` | 237,826,359 | `e5b457835e5478a63a67615187c8a223b05dfd587f001c632b1a6537c098de3c` | untracked |
| `pod-bundle.tar.gz` | 397,151 | `d4996c0f113256309986610846f847faa9d48256d01b464d452ba8b62bd03901` | untracked; code+data bundle, no adapter weights |
| `sunflower-v0.2-adapter.tar.gz` | 596,022,853 | `c9f3962fc0c461a498d09ea673c5b38828410cb5d22719eadbfb032977ee4538` | untracked |
| `sunflower-v0.4_results.zip` | 682,976,548 | `6e515c9f88ea133d57f8a85d8c40989299d0bcc38795bd22f5add44315e0df69` | **tracked** (added in commit `4a30d45`); `.git` is ~966 MB |
| `runs/sunflower-v0.2/checkpoint-298/adapter_model.safetensors` | 117,694,464 | `5061e0b872960c01351ee4d45f200a8b32852e120846f7e2d3ed4b99ef21b1aa` | ignored (`runs/`) |
| `data/benchmark/adapter_model.safetensors` | 256,976,504 | `741313ebe797b8ebbeda6bd06172500e21a5403fd6d823d379adad8274defa24` | untracked |
| `data/benchmark/adapter_config.json` | 1,201 | tracked (`git ls-files`); committed in `4a30d45` | pairs with the unattributed adapter by location only |

## Member-level adapter hashes

| Artifact | Location inside archive / path | Member SHA-256 | Config evidence | Manifest evidence | Status |
|---|---|---|---|---|---|
| v0.2 final | `adapter-slim.tar.gz` → `runs/sunflower-v0.2/adapter_model.safetensors` (also `sunflower-v0.2-adapter.tar.gz` → same member path) | `92e53d60273c59611f8f23a3a011bc7744f60b83050d629fed4bfe792043dd4e` | `adapter_config.json` member sha `3df26aae...`; PEFT 0.21.2 per checkpoint README | `run-manifest.json` sha `c918d1db...`: train-v0.2 sha `37c37b4e...`, 4,762 rows, revision `"main"` | VERIFIED |
| v0.2 checkpoint-298 | `sunflower-v0.2-adapter.tar.gz` → `runs/sunflower-v0.2/checkpoint-298/adapter_model.safetensors` (256,976,504 bytes) | Full-size member; see note below | `trainer_state.json`: epoch 1.0, global_step 298/298 | Same v0.2 run family as above | VERIFIED (archived member) |
| v0.2 loose checkpoint-298 | `runs/sunflower-v0.2/checkpoint-298/adapter_model.safetensors` (117,694,464 bytes) | `5061e0b8...` (above) | No config/tokenizer files beside it on disk (only README + safetensors) | Header declares 560 F32 tensors with `data_offsets` ending at 256,901,120, beyond the 117.7 MB file: **truncated copy** | **MISMATCH** (do not use; use archived member) |
| v0.3 final | `adapter-v0.3-slim.tar.gz` → `runs/sunflower-v0.3/adapter_model.safetensors` | `0c0002cc56e81f53a2d2f3d4d67734be9fb58cb722f100c4a8ee3757ee49c415` | `adapter_config.json` member sha `3595fb5a...` | `run-manifest.json` sha `9c124796...`: train-v0.3 sha `654746cc...`, 5,108 rows, revision `"main"` | VERIFIED |
| v0.4 final + checkpoint-342 | `sunflower-v0.4_results.zip` → `sunflower-v0.4/adapter_model.safetensors` and `sunflower-v0.4/checkpoint-342/adapter_model.safetensors` (identical bytes) | `5b53f89ad0e62c8ba7d2083266e2ffe76788c99d50c90e14fe7a3529e98c9524` | `adapter_config.json` sha `46039a14...`, PEFT 0.21.3; checkpoint-342 also has optimizer/scheduler/rng/training_args | No `run-manifest.json` in ZIP; `__huggingface_repos__.json` records base commit `83faf5eb318dd1814786944e279204de665646fa`; `trainer_state.json` step 342/342; bundled `answers-v0.4.jsonl` is byte-identical to repo copy | VERIFIED (identity); manifest gap noted |
| Unattributed | `data/benchmark/adapter_model.safetensors` | `741313eb...` (above) | `data/benchmark/adapter_config.json`: base `Sunbird/Sunflower-14B`, r=16/alpha=32, PEFT 0.22.0 (differs from v0.2/v0.4 configs); file timestamps 2026-11-22 | None beside it. Header: 560 F32 tensors, same shapes/offsets as v0.2-final, but content hash matches **none** of v0.2/v0.3/v0.4 members | **UNVERIFIED** (do not assign to any version) |

Note on v0.2 checkpoint-298: its archived member hash, recomputed directly
from the tar stream, is `92e53d60273c59611f8f23a3a011bc7744f60b83050d629fed4bfe792043dd4e`
(256,976,504 bytes), identical to the v0.2 final adapter member in both
tars. Checkpoint-298 was the final (only-epoch) checkpoint at 298/298 steps.

All six headers checked declare 560 F32 tensors (LoRA A/B for 7 target
modules x 40 layers x 2) with `data_offsets` ending at 256,901,120. Only
the loose checkpoint-298 file is shorter than its declared payload.

## Base model and revision evidence (conflict flagged, not resolved)

- `src/training/sunflower_config.py`: `BASE_MODEL = "Sunbird/Sunflower-14B"`, `DEFAULT_REVISION = "main"`.
- v0.2 and v0.3 run manifests: `revision: "main"`, `resolved_revision: "main"`.
- `docs/PHASE-1-RESEARCH.md` section 6.4: candidate snapshot revision `83faf5eb318dd1814786944e279204de665646fa` (recorded 2026-05-23).
- `sunflower-v0.4_results.zip` -> `__huggingface_repos__.json`: `commitHash` `83faf5eb318dd1814786944e279204de665646fa` for `Sunbird/Sunflower-14B`.

The exact `main` commit resolved at v0.2/v0.3 training time is not recorded
as a hash in their manifests. Do not rewrite config to `83faf5eb...` until
the Project Director approves the Gate 5 record (see `docs/GATE-5-PROPOSAL.md`).

## v0.5 and v0.6 recovery status (D3)

Dataset preparation: VERIFIED. `train-v0.5.jsonl` (7,369 rows, manifest sha
`6563ad54...` per D-035) and `train-v0.6.jsonl` (7,477 rows, manifest sha
`596858d4...` per D-036) exist with manifests.

Training execution: PARTIALLY VERIFIED. EXP-2026-007 (v0.5 blind run),
EXP-2026-008 (v0.5 capability probe), and EXP-2026-009 (v0.6 probe) record
Kaggle execution and outputs; untracked notebooks
`data/lugandaai-kaggle-train-v0.5.ipynb` (9,535 bytes, 2026-11-21) and
`data/lugandaai-kaggle-train-v0.6.ipynb` (9,529 bytes, 2026-11-25) exist.
Notebooks were inventoried by name/size/date only under this assignment;
their cells were not treated as executed-output evidence.

Adapter generation: implied by the probe records, not independently
documented with trainer_state or run manifests in this repo.

Adapter recovery: **MISSING**. No v0.5 or v0.6 `adapter_model.safetensors`
exists anywhere in the repository (searched loose files and archive/ZIP
member lists; `.venv-gemma` excluded as unrelated; `archive/` and
`Claude outputs/` contain no safetensors). Adapters presumably remain in
Kaggle outputs outside this repo.

Adapter verification: BLOCKED until recovery. Evidence needed to verify:
recovered adapter bytes + `adapter_config.json` + run manifest (or
trainer_state) whose train-file SHA-256 matches D-035/D-036, then a member
hash recorded in this inventory. External-account access and downloads
require separate authorization and were not attempted.

## Proposed canonical storage (recommendation only; nothing moved)

```
checkpoints/
  v0.2/
    adapter_model.safetensors      (from adapter-slim.tar.gz member, sha 92e53d60...)
    adapter_config.json
    run-manifest.json
    trainer_state.json             (from sunflower-v0.2-adapter.tar.gz checkpoint-298)
  v0.3/  ... (from adapter-v0.3-slim.tar.gz)
  v0.4/
    adapter_model.safetensors      (from sunflower-v0.4_results.zip member, sha 5b53f89a...)
    adapter_config.json
    (no run-manifest in ZIP: record gap; keep __huggingface_repos__.json + trainer_state)
  v0.5/  MISSING (placeholder until Kaggle recovery is authorized)
  v0.6/  MISSING (placeholder until Kaggle recovery is authorized)
  unattributed/
    adapter_model.safetensors      (data/benchmark copy; keep segregated until identified)
```

Rules proposed: large binaries stay out of Git (keep `checkpoints/`
ignored; store archives in one approved off-Git location with this
inventory as the index); the tracked 683 MB ZIP needs a Director-approved
removal plan (never a silent history rewrite); the truncated loose
`runs/.../checkpoint-298` copy must be labelled do-not-use rather than
treated as the v0.2 checkpoint.

## Credential hygiene remediation plan (D4, plan only)

File: `docs/teacher_passwords_and_usernames.md` (590 bytes, last write
2026-10-24). Contents were **not opened** under this assignment.

Established facts (metadata only):
1. Tracked or untracked? **Untracked/ignored.** `git ls-files` returns
   nothing; `git check-ignore -v` matches `.gitignore:162`.
2. In Git history? **No evidence of any commit.** `git log --all --
   docs/teacher_passwords_and_usernames.md` and `git rev-list --all --
   <path>` returned no commits. (This proves no committed copy in this
   clone's history; it cannot prove the file was never shared by other means.)
3. Rotation needed? **Assume yes until the Director confirms otherwise.**
   Any credential that ever sat in plaintext on a dev machine should be
   treated as exposed to anyone with machine/backup access. Rotation is
   the Director's/account owner's action; this assignment neither rotates
   nor deletes.
4. Safe removal (requires explicit Director approval before execution):
   confirm no process needs the file; move it out of the repo to an
   encrypted vault or destroy it per Director instruction; verify with
   `git status` that nothing tracked changed; never paste contents into
   chat, tickets, or reports.
5. Prevention: keep `.gitignore:162` and `*.env` rules; add a pre-commit
   habit/check for credential-like filenames; store live credentials only
   in a password manager / environment variables (pattern already used by
   `src/sunbird_api/client.py`); `.env` currently defines only the key name
   `sunbird_API_TOKEN` (value not inspected).

Outstanding Director decisions: delete vs vault the file; rotate affected
credentials (studio teacher accounts and any reused passwords); confirm
whether the same material exists in backups/chats outside the repo.