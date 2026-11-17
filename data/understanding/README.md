# data/understanding — U1 benchmark material

Spec: `../../docs/UNDERSTANDING-BENCHMARK.md`. Decision: D-028.

## Files
- `diagnostic-probe-v0.1-draft.jsonl` — prompts (no answer key) to run on base + v0.4; native group grades the actual model outputs to map gaps.
- `collection-proverbs-template.csv` — fill with real Luganda proverbs. Columns: proverb, literal meaning, real meaning/lesson, when used, split (train/test), who verified. Example rows are marked EX- and must be replaced.
- `collection-clans-template.csv` — fill with Buganda clans and totems. Example rows are marked EX- and must be verified/replaced.

## Rules
- Keep ~1 in 5 items as `split=test` (held-out). Those NEVER enter training.
- Pick test proverbs that teach understanding when explained cold (not the most famous ones only).
- Every row needs a native verifier before it counts (D-028).
