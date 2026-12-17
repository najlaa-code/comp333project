> Copy of `COMP333_Stage2_Naaf/prompts/stage2/stage2_comparison_and_validation.md` (Naaf, Stage 2), placed here so all prompts sit under `prompts/` by stage and LLM. The original stays in `COMP333_Stage2_Naaf/` because the Stage 2 scripts and notebooks use that folder.

# COMP 333 — Stage 2 LLM comparison and human verification
**Contributor:** Syed Ashraf (40196481)  
**Source reviewed:** team's `comp333project-main (1).zip`; `COMP333_Stage2_Naaf` folder.  
**Task:** At 23:00 on day D, predict whether ER stretcher occupancy at 08:00 on D+1 is strictly greater than 100%.  
**Primary evaluation metric:** macro-F1 (team's selected metric).  

## 1. Consultations actually performed

**ChatGPT:** The initial Stage 2 implementation involved an earlier ChatGPT consultation, documented in `cleaning_transformation_llm_record.md`. Five additional consultations were subsequently completed covering missing-value handling, outlier detection, feature transformation, leakage prevention, and feature selection. The actual prompts, response summaries, verification findings, and decisions are documented in `cleaning_transformation_chatgpt.md`.

**Claude:** A separate consultation covered missing-value handling, outlier detection, feature transformation, leakage prevention, and validation strategies. The original submitted prompt is preserved in `cleaning_transformation_claude.md`, and Claude's complete response is preserved in `cleaning_transformation_claude.md`. Recommendations were evaluated against the dataset before being accepted or rejected.

## 2. Comparison and decisions

| Issue | ChatGPT work in repo | Claude suggestion | What we verified / decision |
|---|---|---|---|
| Record frequency | Used hourly `ts_local` and exact 23:00 → 08:00 joins | Interpreted 1,336 records per facility as 3.7 years of daily data | **Rejected this interpretation:** source timestamps are hourly over Sep–Oct 2026, not years of daily data. |
| Missing targets | Exclude absent 08:00 labels from supervised fitting/scoring | Same; inspect reporting gaps | **Accepted**, and keep missing outcomes distinct from zero occupancy. Further missingness-mechanism analysis is optional, not yet run. |
| Missing predictors | Training-only median preprocessing and missing indicators | Capped forward-fill, staleness indicators and training-only median | **Partly accepted:** training-only fitting verified in existing pipeline; carry-forward **not implemented** or measured, so no performance claim. |
| Extreme occupancy | IQR flagging, preserve genuine values over 100% | Keep real surges; assess facility-specific MAD or rolling quantiles | **Accepted preserving target surges.** Facility-specific robust checks remain proposed, not completed. |
| Feature construction | 23:00 predictors, calendar and previous-day weather in experimental variants | More lags, rolling windows, holidays, forecast weather | **Deferred new features** pending time-availability audits and agreement on final four-feature model. Forecast weather not in current dataset. |
| Leakage | Chronological splitting, train-only preprocessing, no same-day full weather | Same; audit as-of timestamps and use rolling-origin CV | **Agreed.** Full as-of-source audit and rolling CV not yet established by this comparison. |
| Evaluation | Original Stage 2 logged positive-class F1; later team improvement table uses macro-F1 | PR-AUC, calibration and facility-level breakdown | **Macro-F1 remains primary** for team consistency. Additional metrics are suggestions, not completed checks. |

## 3. Direct checks against the uploaded integrated CSV

- **28,056** facility-time records across **21** facilities; source runs from **2026-09-02** through **2026-10-28**.
- **5,383** missing occupancy readings; **22,673** observed occupancy values. A *non-missing hourly reading* is not automatically a usable next-morning training example.
- The CSV has no duplicate (`facility_id`, `ts_local`) rows.
- Four facilities have no observed occupancy readings in this archive.
- Claude's daily-data arithmetic was a reasonable arithmetic calculation with an **incorrect unit assumption**. `28,056 / 21 = 1,336` hourly records per facility; this is ~55.7 days, not 3.7 years.
- The original Stage 2 script documented **934** paired 23:00 → next-day 08:00 labeled examples; the raw-data audit above is separate from verifying model metrics.

## 4. Measured changes: provenance and limitations

The repository's existing official `results/improvement_table.csv` reports **test macro-F1** as follows:

| Stage | Macro-F1 | Change relative to raw baseline |
|---|---:|---:|
| Raw baseline | 0.837808 | — |
| After cleaning | 0.837808 | +0.000000 |
| After transformation | 0.923341 | +0.085533 (rounded) |
| After feature selection | 0.923341 | +0.085533 (rounded) |

These values are **transcribed from the current team output**, not rerun here. The existing notes say the selected feature configuration includes nine predictors; Naj has also communicated a final four-feature list: `facility_id`, `occupancy_23`, `waiting_23`, `present_23`. **Do not present the table as four-feature final-model evidence until Naj reconciles this difference.** The raw baseline and cleaned model may use different eligible rows; check a fixed-row comparison before attributing any improvement to preparation alone.

No new Claude suggestion has yet been implemented and benchmarked, so **do not claim Claude improved macro-F1**.

## 5. Human judgment demonstrated

1. **Corrected an LLM error:** Checked the raw timestamps and rejected Claude's daily-data interpretation.
2. **Kept domain-realistic outliers:** Overcrowding greater than 100% is the target phenomenon, not automatically bad data.
3. **Prevented target fabrication:** Kept unobserved 08:00 outcomes missing rather than imputing them.
4. **Limited information to prediction time:** Excluded same-day retrospective weather from the 23:00 feature set pending release-time verification.
5. **Preserved honest results:** Reported no measured improvement after basic cleaning, and made no claim that untested Claude proposals helped.

## 6. Remaining handoff checks (not completed)

- Naj to confirm whether four-feature or nine-feature configuration is final.
- Compare raw/cleaned/transformed/selected stages using identical eligible prediction pairs, chronological splits and macro-F1.
- Confirm the exact prompt submitted to Claude from Claude's chat history.
- Add this comparison and original response to shared repo; do not overwrite Naj's modeling notebook.
- Optionally implement facility-specific robust outlier flags as an additional **separate** experiment, and measure its effect before reporting it.
