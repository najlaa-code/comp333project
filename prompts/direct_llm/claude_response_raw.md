# Claude — Direct LLM Prediction (overcrowded_next_08)

Inputs used (only): `results/direct_llm/train_val_with_target.csv` (730 labeled rows, 17 facilities, 2026-09-02 to 2026-10-15) and `results/direct_llm/test_features_only.csv` (170 rows, 17 facilities × 10 days, 2026-10-17 to 2026-10-26).

Label: `overcrowded_next_08 = 1` iff next-day 08:00 stretcher occupancy % > 100.

## Analysis summary

- **Base rate:** 72.5% positive overall. Day of week, the weather columns, and the weekly trend change the rate by only a few points, so I treated them as noise.
- **`occupancy_23` is the dominant signal.** The positive rate is 0% when occupancy is at or below 60%, 12% at 60–80%, 59% at 80–100%, and over 90% above 100%. Using a flat cutoff of `occupancy_23 > 100` gives 88% accuracy on the last 10 days.
- **The facility effect is large.** The same 23:00 occupancy level leads to different 08:00 outcomes at different hospitals:
  - **Always overcrowded (43/43 positive):** Maisonneuve-Rosemont, Royal Victoria, Lakeshore, MGH, Jewish General, CHUM (83/85 for the two "CENTRE HOSPITALIER" sites combined), and St. Mary's.
  - **Community hospitals that flip around 75–93%:** Verdun has a clean split, with negatives at 69% or below and positives at 77% or above. LaSalle, Lachine, Santa Cabrini, and Notre-Dame flip at about 86–93%.
  - **Mental-health and cardiology sites rarely flip:** Douglas, Institut universitaire en santé mentale, and Institut de cardiologie stay positive in only 0–9% of rows.
  - **Pediatric sites are different:** CHU Sainte-Justine is usually negative even at 23:00 occupancy of 100–169%, and only turns positive at 175% or higher. At Montreal Children's, readings of 67% or below are always negative, and readings of 92% or above are mostly positive (about 80%).
- **`waiting_23` and `present_23`** mostly track occupancy and the facility, and they added nothing reliable beyond the facility thresholds.
- **Validation:** I fit thresholds on the earlier days and tested on the last 10 days (170 rows). Per-facility thresholds scored **94.7%**. A flat cutoff of 100 scored 88.2%, and always predicting 1 (the majority class) scored 75.3%. A logistic regression with a one-hot facility encoding plus occupancy, waiting, and present counts scored 94–96%, which is essentially the same, so I kept the simple, interpretable rule.
- Every test `occupancy_23` value falls inside its facility's training range, so no extrapolation was needed.

## Decision rule

Predict `1` iff `occupancy_23 > T[facility]`, with the thresholds fit per facility on all labeled data. Ties were broken toward 100.

| facility_id | Facility | T |
|---|---|---|
| 12934659 | Maisonneuve-Rosemont | always 1 |
| 51223295 | Royal Victoria | always 1 |
| 51228278 | Général du Lakeshore | always 1 |
| 51236297 | CHUM | always 1 |
| 51248219 | Général de Montréal | always 1 |
| 51248243 | St. Mary's | always 1 |
| 51248250 | Général Juif | always 1 |
| 51218097 | Verdun | 73 |
| 51228310 | Lachine | 86 |
| 51235919 | Santa Cabrini | 87 |
| 51236313 | Notre-Dame | 89 |
| 51224392 | LaSalle | 93 |
| 51223279 | Montréal pour enfants | 80 |
| 51222800 | CHU Sainte-Justine | 170 |
| 51235190 | Douglas | 100 |
| 51235307 | Inst. univ. santé mentale | 100 |
| 51248201 | Institut de cardiologie | 100 |

On the full labeled set this rule scores 96.3%. That number is in-sample; the honest estimate is the 94.7% from the time-split holdout above.

## Output / coverage

- File: `results/direct_llm/claude_preds.csv`, with the header `facility_id,input_timestamp,prediction`.
- **170/170 test rows covered**, one per (facility_id, input_timestamp) key, with no duplicates and no missing values.
- Prediction counts: 126 ones and 44 zeros.
