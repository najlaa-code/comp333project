# Direct LLM prediction vs trained model

Fixed Stage 2 test split (`split == "test"`, 170 rows). Both LLMs saw feature columns only; labels used solely for Macro-F1 scoring.

## Comparison (test Macro-F1)

| method | test_macro_f1 |
|---|---|
| Persistence | 0.836 |
| Trained model (Claude logistic) | 0.923 |
| Direct Claude | 0.849 |
| Direct ChatGPT | 0.810 |

Source CSV: `comparison.csv`. Stage 3 baselines from `prompts/modeling/comparison.md` (modeling-stage3) — not retuned.

## Did either LLM beat the trained model?

**No.** Direct Claude (0.849) is slightly above persistence (0.836) but well below the trained Claude logistic (0.923). Direct ChatGPT (0.810) is below both persistence and the trained model.

## Failure modes

- **Neither model collapsed to always-1** (Claude 127/170 positives; ChatGPT 116/170).
- **Direct Claude ≈ persistence:** disagreed with `occupancy_23 > 100` on only 2 rows; most lift/loss comes from specialty/pediatric priors.
- **Pediatric false positives:** both LLMs repeatedly predicted overcrowding for CHU Sainte-Justine when night occupancy/waiting looked high; on this test window Sainte-Justine is never overcrowded at 08:00 — a facility effect the trained logistic learns via `facility_id` one-hots.
- **Specialty false negatives:** occasional 0s for Douglas / borderline Notre-Dame / Verdun when overnight occupancy looked moderate but morning still exceeded 100%.
- **Waiting signal:** Claude used waiting as a backlog nudge; ChatGPT also used waiting/present but was more conservative overall (more FN than FP).

## Coverage / batching

- Claude: single pass, 170/170 rows matched on `facility_id` + `input_timestamp`.
- ChatGPT: Cursor GPT stand-in (chatgpt.com required login); chronological daily batches, 170/170 matched. No truncation.

## Artifacts

- `test_for_llm.csv` / `test_features_only.csv` — exported test set
- `claude_preds.csv` / `chatgpt_preds.csv` — predictions
- `score_direct_llm.py` — Macro-F1 scorer + comparison writer
- Chat records: `prompts/direct_llm/claude.md`, `prompts/direct_llm/chatgpt.md`
