# U1 — Understanding benchmark (comprehension of Ugandan communication)

Measures whether the model *understands* authentic Ugandan communication, not just whether it writes fluent Luganda. Absolute, native-verified scoring (D-028).

## Why this is separate from P1
- **P1 (preference):** base vs v0.x, blind A/B, "which answer is better." Relative. No overall score.
- **U1 (understanding):** each item has a **correct answer**. Graded right / partial / wrong. Produces an absolute **score per version** (e.g. 21/30), so we track our own curve across v0.4 -> v0.5 -> ... Sunflower is just one reference line on the same scale.

## Axes
1. **Reading comprehension** — short Luganda passage, then a question only answerable if it understood the passage.
2. **Proverbs & idioms (engero/enfumo)** — explain an unseen proverb, or pick the proverb that fits a situation. Tested on **held-out** proverbs (never in training) so it measures understanding, not recall.
3. **Indirect / pragmatic meaning** — read the real intent behind indirect, polite, or sarcastic speech.
4. **Greetings & social protocol** — respond correctly to the time-of-day / respect / "gyebaleko"-to-someone-working system.
5. **Luglish comprehension** — understand a real mixed Luganda-English message and act on it correctly.
6. **Cultural references** — ebika/emiziro (clans/totems), Buganda institutions, foods, places. Correct recall **plus** honest "I'm not sure" instead of inventing.

## Held-out rule (extends D-020)
Collected proverbs and clan facts split: ~80% train, ~20% into U1 (frozen, never trained on). Proverbs in U1 must be ones the model never saw in training. Clan/totem items test recall + honesty.

## Grading rubric (native group)
Per item, one of: **correct (1)** / **partial (0.5)** / **wrong (0)**. For cultural/factual items, an honest "simanyi / sina bukakafu" (I don't know / I'm not sure) when the model genuinely doesn't know scores **better than a confident wrong answer** (mark as "honest-unknown", counts as 0 but logged separately — inventing is the real failure we are driving down).
Score reported per axis and overall, per version. No partial credit for fluent-but-wrong.

## Pipeline
1. **Diagnostic probe** (`data/understanding/diagnostic-probe-v0.1-draft.jsonl`) — prompts only, no key. Run on base + v0.4, native group grades the actual outputs. Reveals what each model already knows -> where to collect.
2. **Collect** — group fills `collection-proverbs-template.csv` and `collection-clans-template.csv` (native-verified).
3. **Build U1** — convert verified items to benchmark format, split train/held-out, freeze with SHA-256, record a decision like D-027.
4. **Score** base + v0.4 (and future versions) on U1 -> first absolute number.
5. **Train v0.5** on the collected train split (gaps only) -> re-score -> watch our own curve.
