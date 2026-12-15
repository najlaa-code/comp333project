# Data Preparation: Feature Selection - Validation

**Owner:** Najlaa Achouhal
**LLMs:** ChatGPT (GPT-6), Claude (Opus 5.5, medium effort). Full prompts and responses: `feature_selection_chatgpt.md`, `feature_selection_claude.md`.
**Model used for all comparisons:** logistic regression (L2, C=1, threshold 0.5), the same pipeline as Stage 2 variant E: median imputation with missing-value indicators and standard scaling for numeric features, one-hot `facility_id`, all fit on train only.
**Metric:** macro-F1. The test set was not used for any decision in this file.

## 1. What each LLM recommended

| | ChatGPT (GPT-6) | Claude (Opus 5.5) |
|---|---|---|
| Method | L1 logistic regression + ablation of feature groups + rolling-origin CV | Pre-defined nested models (B0 persistence → M1 … M5) + rolling-origin CV scored by log-loss; no automated search |
| Expected strong features | occupancy_23, waiting_23 ("very high"), present_23, facility_id | occupancy_23, facility_id; waiting_23 possibly useful; present_23 likely redundant |
| Calendar | Keep day_sin/day_cos, test dropping month | Test day_sin/day_cos as a pair; drop month |
| Weather | Test dropping as a group | Drop |
| Final pick after seeing our results | **Full 10 features** | **4 features: facility_id, occupancy_23, waiting_23, present_23** |

Both agreed on: keep `facility_id`, don't add a separate `weekday` feature, keep day_sin/day_cos together, use rolling-origin CV by date instead of re-using the 170 validation rows, and use the test set only once.

They disagreed on the final feature set, so we ran the experiments both of them proposed.

> Process note: the results table we sent in the follow-up prompt (section 2 of both logs) was a first set of ablations we had already run, not the exact sets each LLM proposed. The table below adds every set each LLM actually proposed.

## 2. How we checked

Script: `COMP333_Stage2_Naaf/feature_selection_cv.py`
- **Validation macro-F1:** train on the 560 train rows, score on the 170 validation rows.
- **Rolling-origin CV inside train (both LLMs' main recommendation):** 4 expanding-window folds, split by date so all 17 hospitals of one night stay together, with a 1-day gap. Training windows run from 2 Sep to 15, 20, 25 and 30 Sep; each fold validates on the next 4 days. Preprocessing is refit in every fold. We report mean macro-F1 ± standard deviation, plus log-loss (Claude's suggested tiebreaker; lower is better).

| Feature set (who proposed it) | # feat. | Val macro-F1 | CV macro-F1 | CV log-loss |
|---|---|---|---|---|
| B0 persistence: occupancy_23 > 100 (Claude) | 1 | 0.853 | 0.855 | n/a |
| Full 10 (current) | 10 | **0.952** | 0.930 ± 0.039 | 0.161 |
| No weather (ChatGPT B) | 7 | 0.937 | 0.929 ± 0.032 | 0.160 |
| No calendar (ChatGPT C) | 7 | 0.944 | 0.933 ± 0.027 | 0.158 |
| Core operational, no facility (ChatGPT D) | 3 | 0.893 | 0.887 ± 0.012 | 0.266 |
| **Core + facility (ChatGPT E, Claude M3, Claude's pick)** | **4** | 0.931 | **0.943 ± 0.033** | **0.157** |
| Core + facility + day sin/cos (ChatGPT F, Claude M4) | 6 | 0.922 | 0.929 ± 0.032 | 0.160 |
| occupancy only (Claude M1) | 1 | 0.884 | 0.879 ± 0.021 | 0.282 |
| occupancy + facility (Claude M2) | 2 | 0.922 | 0.931 ± 0.030 | 0.161 |
| occupancy + facility + waiting (Claude M3a) | 3 | 0.929 | 0.927 ± 0.025 | 0.160 |
| occupancy + facility + waiting/present ratio (Claude M3b) | 2+ratio | 0.922 | 0.927 ± 0.036 | 0.162 |
| All 10, L1 C=0.1 (ChatGPT) | 10 | 0.921 | 0.902 ± 0.030 | 0.280 |
| All 10, L1 C=1 (ChatGPT) | 10 | 0.929 | 0.924 ± 0.020 | 0.144 |

L1 with C=1 set the coefficients of day_sin and temp_max_prev_day to zero. With C=0.1 it zeroed all calendar and weather features and also waiting_23.

We also checked facts in the data that the LLMs made claims about:
- `month`: all 170 validation rows are October (month = 10); 492 of 560 training rows are September. Every CV training window is September only.
- Missing values in train: none in occupancy/waiting/present; 17 rows in each of the 3 weather columns.
- Validation: 10 distinct days, 42 negative rows.
- Correlation in train: present_23 vs waiting_23 = 0.84, present_23 vs occupancy_23 = 0.75.

## 3. Where we corrected or rejected the LLMs

| # | LLM | What it said | What we found | Decision |
|---|---|---|---|---|
| 1 | ChatGPT | Keep weather because removing it costs 0.015 on validation (follow-up answer) | In CV, removing weather changes nothing (0.930 → 0.929) and log-loss improves slightly (0.161 → 0.160). The validation gap is 1–2 predictions. | **Rejected:** drop weather |
| 2 | ChatGPT | Keep month (follow-up answer) | month is constant (October) in validation, so it can only shift every prediction by the same amount. It is constant in every CV training window too, so it cannot be tested at all on this data. A November row would have a month value never seen in training. | **Rejected:** drop month (agrees with Claude) |
| 3 | ChatGPT | waiting_23 expected to be "very high" importance | L1 (C=0.1) zeroed waiting_23. Adding waiting_23 to occupancy + facility: +0.007 on validation, −0.004 in CV. Not confirmed on its own. | Kept only as part of the operational group (see #6) |
| 4 | Claude | Remove missing-value indicators for columns with no missing values, because they are constant | Not an issue in our pipeline: scikit-learn's `SimpleImputer(add_indicator=True)` only creates indicators for columns with missing values in training, which here are only the 3 weather columns. | **Rejected:** no change needed |
| 5 | Claude | Validation has "about 46 negatives" | It has 42. Its point (macro-F1 is coarse on 170 rows) still holds. | Corrected the number |
| 6 | Claude | M2 (occupancy + facility) "will probably capture nearly all the performance" | M2 CV 0.931 vs 0.943 when waiting_23 + present_23 are added, with lower log-loss. The two features add value together, not separately. | **Partly rejected:** keep waiting + present |
| 7 | Claude | Use a waiting_23 / present_23 ratio instead of present_23 | Ratio version: CV 0.927, below keeping both raw counts (0.943) | **Rejected:** keep raw counts |

## 4. Decision and why

**Final feature set: 4 features: `facility_id`, `occupancy_23`, `waiting_23`, `present_23`.** We drop month, day_sin, day_cos and the 3 weather features.

Why we chose it over ChatGPT's pick (full 10):
- **Best on the method both LLMs recommended:** highest CV macro-F1 (0.943 vs 0.930) and lowest CV log-loss (0.157 vs 0.161) among the L2 models.
- **The full set wins only on the single 170-row validation split.** The gap (0.952 vs 0.931, about 2 predictions on 10 days) is within noise, and it comes mainly from month, which we showed cannot be validated.
- **Generalization:** the dropped features are tied to September–October (calendar month, falling temperature). The kept features describe the ER's state at 23:00 and do not depend on season.
- **No feature was dropped on validation score alone.** Each decision used CV and a fact checked in the data.

## 5. Measured effect

| Comparison | Full 10 | Selected 4 | Delta |
|---|---|---|---|
| Validation macro-F1 (single split) | 0.952 | 0.931 | −0.021 |
| CV macro-F1, mean of 4 folds | 0.930 | 0.943 | +0.014 |
| CV log-loss (lower is better) | 0.161 | 0.157 | −0.004 |

Test macro-F1 for the final model is reported once in `results/improvement_table.csv` after Alex's final modeling step. We did not look at test scores for any of these feature sets.

## 6. Did using two LLMs help?

Yes. ChatGPT supplied the L1 and ablation experiments; Claude supplied the persistence baseline (val 0.853), log-loss as a less noisy tiebreaker, and the argument against month. Their final picks disagreed, and that disagreement is what made us run CV instead of accepting the higher single validation score. Without the second opinion we would have kept all 10 features based on one 170-row split.

## Passed on to other stages
- **Alex (modeling):** L1 with C=1 had the lowest CV log-loss of all runs (0.144). Worth testing C and the penalty type in modeling. Both LLMs suggested tuning the 0.5 threshold inside CV, not on validation.
- **Justin (verification):** both LLMs suggested per-hospital macro-F1 and a day-level block bootstrap. Claude suggested a McNemar test between the full and selected models.

## 7. Update after Stage 3 (final model C=10)

Stage 3 chose logistic regression with C=10. Our results above used C=1, so we re-ran both feature sets with the final settings:

| Feature set (C=10) | Val | CV | Test |
|---|---|---|---|
| 4 features | 0.932 | 0.923 | 0.924 |
| 9 features (no month) | 0.945 | 0.925 | 0.923 |

At C=10 they tie, so our earlier 4-feature win depended on C=1. We corrected our own conclusion: what holds under both settings is dropping month. It is October in every validation and test row and constant in every CV training window, so it cannot be validated, and Stage 3's ablation reached the same conclusion. Final: 9 features, no month, matching the Stage 3 model. Effect: test 0.923 → 0.923 (Δ 0.000), validation 0.937 → 0.945 (+0.008). Same score with one fewer feature, and that feature would break on November data.
