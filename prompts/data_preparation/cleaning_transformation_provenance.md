> Copy of `COMP333_Stage2_Naaf/prompts/stage2/consultation_provenance.md` (Naaf, Stage 2), placed here so all prompts sit under `prompts/` by stage and LLM. The original stays in `COMP333_Stage2_Naaf/` because the Stage 2 scripts and notebooks use that folder.

# COMP 333 — Stage 2 LLM Consultation and Validation Record

**Project:** Predicting Next-Day Emergency Room Overcrowding in Montréal  
**Contributor:** Syed Nafis Ashraf (40196481)  
**Responsibility:** Data Cleaning, Transformation, and Validation  
**LLM Platforms:** ChatGPT (OpenAI) and Claude (Anthropic)

## 1. Consultation Objectives

Two large language models were used to review the Stage 2 data preparation process, assess potential methodological problems, and identify improvements.

The consultations focused on missing values, outlier detection, preprocessing, feature engineering, data leakage prevention, and feature selection.

Recommendations were assessed against the project dataset, Python implementation, and available evaluation results. Proposed improvements were distinguished from tested implementations.

## 2. ChatGPT Consultations

Five technical follow-up consultations were completed.

### Consultation 1 — Missing Data and Reporting Gaps

Reviewed missing occupancy measurements, facility-level reporting gaps, strategies for handling missing predictors, and methods to prevent target leakage.

**Findings:** The source dataset contains 28,056 observations from 21 facilities, including 5,383 missing occupancy readings. Missing future target values must not be replaced with artificial labels.

**Decision:** Preserve unknown outcomes, investigate hospital-level reporting gaps, and fit any predictor imputation using training data only.

### Consultation 2 — Outlier Detection

Evaluated global and facility-specific IQR methods and the distinction between abnormal values and genuine overcrowding.

**Findings:** High occupancy can represent real hospital pressure rather than measurement error.

**Decision:** Preserve plausible occupancy readings above 100%, flag unusual observations for investigation, and avoid automatic removal or clipping of valid overcrowding cases.

### Consultation 3 — Data Transformation

Reviewed numerical imputation, scaling, categorical encoding, and feature engineering for logistic regression.

**Findings:** Median imputation, numerical scaling, and one-hot encoding are reasonable candidate transformations, provided they are fitted using historical training data only.

**Decision:** Maintain leakage-safe preprocessing and evaluate the effect of additional transformations using consistent chronological validation data.

### Consultation 4 — Leakage Prevention

Reviewed temporal splits, feature availability, target alignment, and preprocessing safeguards.

**Findings:** An earlier exploratory experiment used 8 AM inputs rather than the project's intended 11 PM inputs. These experiments should not be reported as equivalent.

**Decision:** Use the defined 11 PM prediction cutoff, verify next-day 8 AM labels, preserve chronological splits, and exclude future-derived information from predictors.

### Consultation 5 — Feature Selection

Evaluated the proposed features: facility_id, occupancy_23, waiting_23, and present_23.

**Findings:** The four-feature configuration is interpretable and relevant, but some earlier improvement-table results describe a broader feature set.

**Decision:** Retain the four-feature model as a candidate pending a controlled comparison and confirmation of the team's final configuration.

**ChatGPT evidence:** The consultation questions, detailed response summaries, validation findings, and decisions are documented in `cleaning_transformation_chatgpt.md`.

## 3. Claude Consultation

### Technical Review — Data Quality, Transformation, and Leakage Prevention

Claude was consulted about missing-value treatment, outlier detection, feature transformation, and preventing data leakage in the next-day ER overcrowding prediction task.

The consultation covered a dataset containing 28,056 observations from 21 facilities, with 5,383 missing occupancy values.

### Recommendations Examined

- Investigate missing-data patterns and facility-level reporting gaps.
- Consider bounded forward filling and missingness indicators where justified.
- Use facility-specific methods to identify unusual occupancy values.
- Preserve genuine overcrowding observations rather than clipping values above 100%.
- Explore lagged and rolling features constructed from historical data.
- Prevent leakage using chronological evaluation and training-only transformations.

### Independent Verification

Claude's interpretation of the dataset's time frequency was checked against the source timestamps. The source records are hourly, not daily, so an interpretation implying approximately 3.7 years of daily observations was rejected.

Additional recommendations involving forward filling, rolling features, and expanded historical predictors were treated as proposals rather than demonstrated improvements.

### Human Decision

Retain the existing validated cleaning rules and chronological safeguards. Evaluate additional preprocessing strategies only after checking data availability and measuring their contribution through controlled experiments.

**Claude evidence:** The submitted consultation prompt is stored in `cleaning_transformation_claude.md`, and the response is stored in `cleaning_transformation_claude.md`.

## 4. Comparison of LLM Recommendations

| Area | ChatGPT | Claude | Human Decision |
| --- | --- | --- | --- |
| Missing values | Training-only imputation; exclude missing targets | Investigate reporting gaps; consider limited forward fill | Preserve missing targets; test imputation alternatives |
| Outliers | IQR flags; preserve genuine overcrowding | Facility-specific robust detection | Investigate flagged values rather than automatically deleting them |
| Transformation | Scaling, encoding, historical predictors | Additional lags and rolling features | Adopt only leakage-safe, validated features |
| Data leakage | Chronological splits and training-only fitting | As-of timestamp auditing and rolling validation | Enforce 11 PM cutoff and chronological evaluation |
| Feature selection | Compare four-feature and broader models with macro-F1 | Evaluate historical feature additions | Prefer validated performance and interpretability |

## 5. Validation Evidence

The Stage 2 work documents:

- 28,056 integrated hospital-hour observations across 21 facilities.
- 5,383 missing occupancy values.
- 934 verified 11 PM-to-next-day-8 AM prediction pairs.
- Preservation of genuine occupancy above 100%.
- IQR-based outlier screening.
- Chronological training, validation, and test evaluation.
- Macro-F1 as the agreed primary model metric.

The recorded improvement table reports macro-F1 values of 0.837808 before transformation and 0.923341 afterward. This comparison requires consistent feature definitions and evaluation samples before the improvement can be attributed to particular preprocessing changes.

## 6. Conclusions and Human Judgment

The consultations were used as technical reviews rather than unquestioned instructions.

Recommendations were accepted when consistent with the dataset, project requirements, and reproducible implementation. Incorrect assumptions were rejected, and untested suggestions were documented as limitations or future experiments.

The final model feature set and official performance figures should remain consistent across the Python scripts, evaluation results, project report, and presentation.

## 7. Supporting Evidence

- `cleaning_transformation_chatgpt.md` — five ChatGPT consultation prompts, response summaries, and validation decisions.
- `cleaning_transformation_claude.md` — Claude consultation prompt.
- `cleaning_transformation_claude.md` — Claude response.
- `cleaning_transformation_validation.md` — cross-model comparison and dataset checks.
- `cleaning_transformation_source_audit.json` — data-quality evidence.
- `../../COMP333_Stage2_Naaf/prepare_stage2.py` — data preparation implementation.
- `../../COMP333_Stage2_Naaf/COMP333_Stage2_Naaf.ipynb` — reproducible Stage 2 notebook.


