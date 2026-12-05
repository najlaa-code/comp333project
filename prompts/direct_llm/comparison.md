# Direct LLM vs trained model — comparison

## Protocol (handout Section 3)
Each LLM received `train_val_with_target.csv` (**with** `overcrowded_next_08`) plus `test_features_only.csv` (170 rows, no target), then predicted the test rows. Labels in `_score_labels_only.csv` were used only for Macro-F1 scoring afterward.

## LLMs
| Run | Name / version |
|---|---|
| Direct Claude | Claude Opus 5.5 via Cursor (`claude-opus-5-5-high`), 2026-12-05 |
| Direct ChatGPT | GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-05 |

## Verdict (test Macro-F1)
| method | test_macro_f1 |
|---|---:|
| Persistence | 0.836 |
| Trained model (Claude logistic) | 0.923 |
| Direct Claude | **0.932** |
| Direct ChatGPT | **0.932** |

Point estimates are slightly higher than the trained model (**0.932** vs **0.923**) after labeled train+val analysis (facility-specific occupancy thresholds), but the methods disagree on only **5/170** test rows (LLM right on 3, model on 2) — **net 1 row**, so in practice **tied**. Predictions matched each other on all 170 test rows.

## Why this differs from the first attempt
The first PR gave features-only / zero-shot heuristics and landed near persistence (Claude disagreed with `occupancy_23 > 100` on only 2 rows). With the target column available for analysis, both LLMs rediscovered strong facility base rates — the same signal that drives most of the trained logistic’s lift.

## Failure modes (still)
- Rules are essentially memorized facility thresholds from Sep–mid-Oct; fragile if hospital behavior shifts.
- Both models produced identical test predictions here, so the two-LLM comparison does not diversify errors on this window.
- Cursor workspace redo is weaker than a Claude/ChatGPT app upload for the dataset-awareness / verification story.

## Coverage
Both prediction files: **170/170** joined on `facility_id` + `input_timestamp`.

## Dataset-awareness (handout §4)
See `awareness_comparison.md`. Neither LLM claimed prior knowledge of this curated dataset; row-completion was guessing (3/4 non-sample labels correct; Santa Cabrini missed).
