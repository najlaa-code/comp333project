# Direct LLM prediction vs trained model

Handout protocol: give the LLM the dataset **with** the target column (train+val), ask it to analyze and predict the held-out test features, then score Macro-F1 on the same Stage 2 test split.

## Files
| File | Role |
|---|---|
| `train_val_with_target.csv` | 730 labeled rows given to each LLM |
| `test_features_only.csv` | 170 test rows **without** labels (for prediction) |
| `_score_labels_only.csv` | Test labels for scoring only — do not feed to the LLM |
| `claude_preds.csv` / `chatgpt_preds.csv` | Predictions |
| `score_direct_llm.py` / `comparison.csv` | Scorer + table |

## Comparison (test Macro-F1)

| method | test_macro_f1 |
|---|---:|
| Persistence | 0.836 |
| Trained model (Claude logistic) | 0.923 |
| Direct Claude | 0.932 |
| Direct ChatGPT | 0.932 |

## Direct LLM vs trained model

Direct Claude and Direct ChatGPT both score **0.932** Macro-F1 vs the trained Claude logistic **0.923** (persistence **0.836**). The point estimate is slightly higher, but the direct LLMs disagree with the trained model on only **5/170** test rows (LLM correct on 3, model on 2) — a **net difference of 1 row**, so in practice **tied**. Bootstrap resampling of the 0.009 gap goes both ways. Lift vs persistence still comes from facility-specific `occupancy_23` thresholds (17 disagreements with flat persistence).

## Models
- Claude Opus 5.5 via Cursor (`claude-opus-5-5-high`), 2026-12-05
- GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-05

Chat records: `prompts/direct_llm/`.

## Dataset-awareness check (handout §4)
Both Cursor LLMs were asked whether they already knew this dataset, to describe a small schema sample, and to complete five masked rows. **Neither recognized a named benchmark**; fills were guesses (see `prompts/direct_llm/awareness_comparison.md`). Probe artifacts: `awareness_schema_sample.csv`, `awareness_probe_rows.csv`.
