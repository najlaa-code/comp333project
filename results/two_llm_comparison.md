# Two-LLM comparison, stage by stage

LLMs: Claude (Opus 5.5) and ChatGPT (GPT-5.6; GPT-6 for feature selection). For verification the second LLM was Codex (Luna 6). Metric everywhere: test Macro-F1 on the same 170 rows, unless the row says validation or CV. Each row links to the full prompts, answers and checks.

## Where they agreed, differed, and who was right

| Stage | Agreed | Differed | Who was right (how we checked) | Record |
|---|---|---|---|---|
| 0. Data discovery (Claude vs Codex) | Hourly archive is the core source; same-day weather and cumulative stats leak; >100% is real; join on facility ID | Claude made specific estimates (8 weeks, ~1,000 labels, majority class); Codex stayed cautious and flagged text placeholders and fake zeros | Claude 16 of 23 testable claims right (too-narrow ranges; wanted to drop >300%); Codex 9 of 10 right, and caught the "Pas d'information disponible" placeholder Claude missed | `prompts/data_discovery/validation.md` |
| 1. Integration | Join on facility ID, drop total rows, flag cumulative stats and same-day weather as leakage risks | Claude added merge checks (`validate="m:1"`, `indicator=True`, time-zone check) | Both right; our checks already showed 100% ID match and 0 duplicate hospital-hours, so Claude's extras changed nothing | `prompts/data_integration/` |
| 2a/2b. Cleaning + transformation | Chronological split, train-only preprocessing, one-hot `facility_id`, no same-day weather, >100% is real (not an outlier) | Claude read the hourly file as "3.7 years of daily data"; Claude suggested a capped forward-fill | ChatGPT right on the data shape (timestamps are Sep–Oct 2026 hourly). Forward-fill not adopted (never measured) | `prompts/data_preparation/cleaning_transformation_*` |
| 2c. Feature selection | Occupancy, waiting, present and `facility_id` matter | ChatGPT: keep all 10 incl. `month` and weather. Claude: only 4 features | Neither fully. Validation: ChatGPT 10 = 0.937, Claude 4 = 0.932, combined answer (drop only `month`) = 0.945. `month` is constant in validation/test, so it cannot be validated | `prompts/data_preparation/feature_selection_validation.md` |
| 3. Modeling | Persistence baseline, logistic regression, small C grid, select on validation | ChatGPT tuned the threshold (0.35) and kept `month`; Claude fixed 0.5 and dropped `month` | Claude. ChatGPT's 0.960 validation was overfit to 170 rows. Time-based CV with no test rows: Claude 0.911 vs ChatGPT 0.896 (train), 0.913 vs 0.903 (train+val) | `prompts/modeling/comparison.md`, `prompts/verification/plans_cv.py` |
| 4. Verification (Claude vs Codex) | Test is small (10 nights), no error range, leakage checks only test the code, the two direct-LLM results are not independent | Claude found the per-hospital "usual answer" rule (0.915) and that the "weak hospital" scores were 1 mistake each. Codex ran a threshold sweep and per-night error check | Both partly. Claude more specific but mis-explained the 0.47 scores; Codex sound but missed the key facts. Checked with `compare_checks.py` | `prompts/verification/comparison.md` |
| Direct prediction | Both found per-hospital occupancy thresholds | None: identical predictions on all 170 rows | Tie: both 0.932 | `prompts/direct_llm/comparison.md` |
| Awareness check | Neither knew the dataset | — | Row completions were guesses | `prompts/direct_llm/awareness_comparison.md` |

## How using both improved the result (measured)

1. **Feature selection: one LLM corrected the other.** Taking only the claim both could defend (drop `month`) beat each LLM's own pick on validation: 0.945 vs 0.937 (ChatGPT) and 0.932 (Claude). Test stayed 0.923 with one fewer feature, and the model no longer breaks on November data.
2. **Modeling: Claude's protocol exposed ChatGPT's overfit.** ChatGPT's tuned threshold looked best on validation (0.960) but scored 0.862 on test; Claude's fixed 0.5 scored 0.923. We re-checked the choice with time-based CV only (no test rows): +0.015 for Claude's plan (0.911 vs 0.896).
3. **Verification: two reviewers found different problems.** Claude's review added the usual-answer baseline (0.915), which shows most of the model's skill is knowing which ERs are usually full. Codex's threshold sweep confirmed 0.5 is the right cut-off. Checking each against the data also caught a wrong explanation from Claude.
4. **Data discovery: each caught what the other missed.** Codex found the text placeholder (104 cells) that Claude missed; Claude estimated the data window and label count that Codex wouldn't. Neither knew our data (awareness check).
5. **Cleaning: comparing them caught a misread.** Claude's "3.7 years of daily data" contradicted ChatGPT; checking the timestamps settled it.
