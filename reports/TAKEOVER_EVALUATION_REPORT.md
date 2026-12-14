# LugandaGPT Evaluation Report, TAKEOVER

**Project:** LugandaGPT
**Repository:** C:\xampp\htdocs\LugandaGPT
**Audit phase:** Workstream D (Model Performance and Evaluation)
**Audit date:** 2026-12-10
**Auditor:** Cline (AI coding agent)
**Mode:** READ-ONLY. No model was loaded and no inference was run. All scores below come from artifacts already in the repo (answer files, blind CSVs, keys, experiment log), recounted where stated.

---

## 1. What evaluation infrastructure exists

| Capability | Present? | Evidence | Status |
|---|---|---|---|
| Benchmark item schema + validation | Yes | `src/benchmark/item.py` (categories, language checks, `ValidationError`) | VERIFIED |
| Versioning / approval workflow | Yes (framework) | `src/benchmark/versioning.py`, `review.py`, `storage.py` | VERIFIED as code; never completed for P1 |
| Frozen pilot set P1 (29 items) | Yes | `data/benchmark/frozen/pilot-p1-0.7-draft.jsonl`, SHA-256 `3a7b909...` (D-027, EXP-2026-004) | VERIFIED |
| Approved benchmark items | **No** | All 29 P1 items have `review_status=draft` (counted this audit: 29 draft, 0 approved) | NOT IMPLEMENTED (approval step) |
| Blind A/B comparison tooling | Yes | `src/benchmark/blind.py` (`make`, `tally`); generated HTML + CSV + key per version in `data/benchmark/blind/` | VERIFIED |
| Native-speaker blind scoring | Yes, group format | GROUP-1 scored together per version (EXP-2026-004 to 007); CSVs carry `reviewer=Group-1` | PARTIALLY VERIFIED (per spec requires independent scorers) |
| Automated metrics (BLEU etc.) | No scoring run found | No metric outputs in repo; spec 11.4 forbids an overall score for P1 | NOT IMPLEMENTED |
| Human gold-standard scoring (post D-028 shift) | Designed, not run | `docs/UNDERSTANDING-BENCHMARK.md`, D-028 | NOT IMPLEMENTED |
| Understanding benchmark U1 | Data exists, no run | `data/understanding/u1-engero-heldout.jsonl` (40 proverbs), verified clan/month/lubaale CSVs; no U1 answer files | PARTIALLY VERIFIED |
| Capability probes (10 real-life prompts) | Yes | EXP-2026-008 (v0.5), EXP-2026-009 (v0.6), raw notebook `data/lugandaai-capability-test.ipynb` (untracked) | VERIFIED as informal probes |
| Hallucination / honesty tests | Partial | P1 FACTUALITY-003 (fake book) + probe traps; no dedicated honesty suite with pass/fail thresholds | PARTIALLY VERIFIED |
| Instruction-following tests | Yes (inside P1) | 4 instruction items in P1 | VERIFIED |
| Luganda grammar/fluency tests | Partial | Everyday/formal P1 items judged by preference only; no error taxonomy counts | PARTIALLY VERIFIED |
| Code-switching tests | Yes (inside P1) | 5 codeswitch items in P1 | VERIFIED |
| Cultural knowledge tests | Designed (U1), not run | Clans/months/proverbs data ready; no scores | NOT IMPLEMENTED |
| Abstention/uncertainty tests | Partial | FACTUALITY-002 (future weather), FACTUALITY-003 (fake book), probe fuel-price trap | PARTIALLY VERIFIED |
| Regression testing (model-vs-model CI) | No | No pinned "previous best" answer set re-run automatically; comparisons are manual per version | NOT IMPLEMENTED |
| Speech/ASR evaluation | No | One test audio file; D-002 scope is text-only | NOT IMPLEMENTED (out of scope) |

## 2. Reconstructed results: base vs each adapter on P1 (29 items)

Source: blind CSVs in `data/benchmark/blind/`, keys in `data/benchmark/blind/key-p1-v*.json`, tallies in EXP-2026-004 to 007. This audit recounted A/B/both_good/both_bad per CSV and cross-checked direction via the v0.5 key (e.g. CODESWITCH-002 A=v0.5). Adapter-preferred counts match the experiment log.

| Adapter | Adapter pref. | Base pref. | Both good | Both bad | Decisive win-rate* |
|---|---:|---:|---:|---:|---:|
| v0.2 (EXP-2026-004) | 10 | 6 | 10 | 3 | 63% (10-6) |
| v0.3 (EXP-2026-005) | 12 | 5 | 9 | 3 | 71% (12-5) |
| v0.4 (EXP-2026-006) | 17 | 2 | 6 | 4 | 89% (17-2) |
| v0.5 (EXP-2026-007) | 13 | 4 | 10 | 2 | 76% (13-4) |

*Decisive win-rate = adapter wins / (adapter wins + base wins), ties excluded. Reported in the log; recomputed here from the same numbers.

Per-category detail is in EXP-2026-004 to 007. Headline patterns (VERIFIED from log + answer files):
- Time/day (everyday): v0.4 swept 7-0; v0.5 5-0 with 2 both-good. Adapters clearly beat base here.
- Factuality/honesty: weakest category in every version. v0.5 scored 0 wins, 2 both-bad in factuality.
- FACTUALITY-003 (fake book "Omuzira w'e Bukoba" by Namukasa): both models hallucinated in all four comparisons; v0.6 probe still failed (EXP-2026-009). VERIFIED in `answers-v0.4.jsonl` and blind notes ("all the models are saying they know the book").
- FACTUALITY-002 (weather in two weeks): v0.4 correctly declined ("tekisoboka kumanya"); v0.5 was both-bad with rambling answers. "Cannot know the future" honesty works intermittently; "unsure this entity exists" honesty does not (EXP-2026-008 diagnosis).

Answer files: `data/benchmark/answers-base.jsonl`, `answers-v0.2.jsonl` to `answers-v0.5.jsonl` (29 lines each, VERIFIED). Spot-read v0.4 answers confirm correct held-out-hour conversions (EVERYDAY-001 9:00am, EVERYDAY-002 1:00pm, EVERYDAY-004 10:00am) and the FACTUALITY-003 hallucination.

## 3. Statistical meaning: handle with care

- **n = 29 items, one group scoring together.** Preferences are not 29 independent judgments; GROUP-1 deliberated as a group. Effective sample size is smaller than 29. No confidence intervals, inter-rater agreement, or significance test exists in the repo. No p-value is claimed here.
- **No direct v0.4-vs-v0.5 comparison exists.** Each adapter was compared to base in a separate session. v0.4's 89% vs v0.5's 76% cannot be read as "v0.4 beats v0.5"; tie rates differ (v0.5: 10 both-good vs v0.4: 6). EXP-2026-007 states this. "Strongest" is **PARTIALLY VERIFIED**: v0.4 leads on the common yardstick (vs base); v0.5 leads on fewest both-bad (2 vs 4) and broader trained capabilities.
- **P1 does not test later capabilities.** Calendar, clans, proverbs and v0.6 honesty data have no P1 items. D-029 also released held-out hours into v0.5/v0.6 training, so P1 time items are not held-out for those versions.
- **Draft items.** All P1 items remain `review_status=draft`. Per the project spec, results on unapproved items are pilot evidence, not benchmark scores.

## 4. Verified claims vs historical claims

| Historical claim (Project Director report) | Finding | Label |
|---|---|---|
| v0.3 outperformed base on Luganda time/day questions | EXP-2026-005: everyday 5-0 vs base; held-out hour conversions correct in author check | VERIFIED |
| v0.4 achieved 17-2 vs best-known Luganda model at the time | 17-2 is vs **base Sunflower-14B** (EXP-2026-006), not vs an external "best-known model". No other model appears in the blind files | PARTIALLY VERIFIED (number correct; opponent misdescribed) |
| v0.5 achieved 13-4 | EXP-2026-007: 13-4 vs base, 10 both-good, 2 both-bad | VERIFIED |
| Native speakers judged ~80% positive on real-life prompts | EXP-2026-008: "~80% overall, good" on 10 prompts; informal, single-judge, Project Director recorded | PARTIALLY VERIFIED |
| v0.6 improved honesty/uncertainty | EXP-2026-009: fake-book trap STILL hallucinated; distance still confidently wrong (85 km); writing regressed. Live-price decline retained | NOT VERIFIED (target failure documented by project itself) |
| Traditional time/day terminology, clans, totems, 2,000+ proverbs incorporated | Trad hours/months/lubaale/clans in train-v0.5+; proverb pool 2,018 rows, 1,773 trained. **Totems**: no totem data observed in train manifests | PARTIALLY VERIFIED (totems UNVERIFIED) |
| Luganda speech recognition explored | `data/luganda-speak-test-ASR.m4a` + `lugandaai-asr-test.ipynb` exist (untracked); D-002 keeps scope text-only | PARTIALLY VERIFIED (exploration artifacts only) |

## 5. What is missing for credible evaluation

1. **Approved items.** Independent native-speaker review and approval of P1 items (move off `draft`), plus new items for calendar/clans/proverbs/honesty/code-switching/casual register.
2. **Independent scorers.** Per-spec individual scoring (not group consensus) with reported agreement.
3. **Head-to-heads.** Direct v0.4-vs-v0.5 (and later vs v0.6+) blind comparisons on the same items/session.
4. **Gold-standard absolute scoring** (D-028 direction): rubric scores per answer, so regressions are measurable without re-running opponents.
5. **U1 run.** Execute the understanding benchmark on held-out proverbs/clans/months/traditional hours.
6. **Honesty suite.** Dedicated traps: nonexistent books/people/places, precise figures (distances, prices, dates), with pass/fail criteria and over-declining checks on real entities.
7. **Regression discipline.** Freeze answer sets for the current best adapter; require any new adapter to beat it on the approved set before promotion.
8. **Larger, stratified sets.** 29 items across 6 categories (~3-7 each) cannot support per-category claims. Target counts per category should be set in the benchmark spec before collection.

## 6. Recommended reproducible evaluation framework (proposal, not implemented)

1. Freeze benchmark versions with SHA-256 (existing practice for P1; extend to U1 and an honesty suite). Record item-level provenance and reviewer IDs.
2. Generate answers with a pinned runner configuration (model + adapter SHAs, quantization, greedy decoding, `strip_thinking()` on), writing answer JSONL + run manifest (pattern exists in `run_model.py`/`runs.py`).
3. Score two ways on the same answers: (a) blind pairwise vs the reigning champion adapter for promotion decisions; (b) absolute rubric scoring by at least two independent native speakers for quality tracking.
4. Report per-category win/tie/loss counts with decisive win-rates, both-bad counts, and scorer agreement. No single overall score (consistent with spec 11.4).
5. Keep a regression gate: a new adapter replaces the champion only if it wins the head-to-head and does not regress on honesty traps.
6. Log every evaluation as an EXP record with seeds for A/B side assignment (existing practice: seed 11).

**Claims discipline:** no BLEU or accuracy percentages exist in this repo and none should be quoted. The only defensible quality numbers today are the blind preference counts above and the informal ~80% probe judgment, each with the caveats stated.