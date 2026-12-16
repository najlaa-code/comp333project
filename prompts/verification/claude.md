# Verification review — Claude

- **LLM:** Claude Opus 5.5 (`claude-opus-5-5`), via Claude (claude.ai project thread)
- **Date:** 2026-12-16 (UTC)
- **Repo state:** Nicole's local clone `~/Documents/GitHub/comp333project`, branch `nicole-final-colab`, read-only (no edits, no commits)
- **How:** read the files listed in the prompt; re-ran small read-only checks on copies of `stage2_11pm_to_next8am.csv`, `integrated_er.csv` and the direct-LLM prediction files (same model: logistic, C=10, 9 features). Paired with Codex, which got the identical prompt.

## Prompt (verbatim, from Nicole)

> Review the verification of this project. Do NOT edit or commit any files; just report.
>
> Project: a course data-science pipeline that predicts, at 23:00 on day D, whether a Montréal ER's stretcher occupancy at 08:00 on D+1 is >100%. Metric: macro-F1.
>
> Read these files:
> - results/verification.md and notebooks/COMP333_Stage4_Verification.ipynb (verification so far: time-series CV, confusion matrix, per-hospital macro-F1, leakage checks)
> - notebooks/COMP333_Final_Pipeline.ipynb (final pipeline, especially section 4)
> - COMP333_Stage2_Naaf/prepare_stage2.py (how the 23:00→08:00 pairs and the chronological split are built)
> - results/improvement_table.csv and results/direct_llm/comparison.csv (final scores)
>
> Then answer:
> 1) What are the weaknesses or blind spots in this verification?
> 2) What additional checks would you run, and why? Only suggest what is feasible with this data; cite the file and cell.
> 3) Does anything in the numbers look suspicious or misread?
> 4) Is there any leakage path the current checks would miss?

## Answer (verbatim)

### Short version
The pipeline itself looks sound: chronological split, train-only preprocessing, prior-day weather, and every number reproduces. The weak part is how the results are **read**. Three things matter most:
1. The per-hospital "6/17 weak hospitals" claim is a misread. Each of those hospitals had **one wrong prediction out of 10** (Douglas had 2).
2. Almost all of the model's skill is "which hospital is it". A rule that only predicts each hospital's usual label scores **0.915**, vs **0.923** for the final model.
3. The test set was used to pick the modeling protocol (Final_Pipeline cell 19), and the leakage checks mostly re-check what the code was written to do instead of checking the data.

Numbers marked "(re-run)" come from my own read-only re-run on copies of the files. Everything else is quoted from the repo.

### 1) Weaknesses and blind spots

- **The test set is small and its rows are linked.** It covers 170 rows, but that is only **10 nights (Oct 17–26) × 17 hospitals**. Hospitals on the same night share weather, weekday and citywide load, so the real sample is closer to 10 than to 170. No confidence interval is reported anywhere. A day-block bootstrap gives the final model a 95% range of about **0.87–0.97** (re-run).
- **It's a single season.** All validation and test rows fall in October (`month` is constant, as the notebook says in cell 15), and train covers Sep 2–Oct 4. Nothing shows the model works in winter or flu season, which is when ER crowding matters most.
- **"Skill" is mostly memorised hospital base rates.** This is acknowledged in cell 19, but the verification never measures it.
  - Without `facility_id`, test macro-F1 is **0.839**, the same as persistence at 0.836 (re-run).
  - A "facility majority" rule with no model at all scores **0.915** (re-run).
  - The verification should show this directly, not only mention it.
- **The confusion matrix is read for the positive class only** (verification.md, Stage4 cell 20). Accuracy, precision and recall are all for "overcrowded". For macro-F1 the weak class is "not overcrowded": the model catches 39 of 47 (recall **0.83**), and class F1 is **0.886 vs 0.960** (re-run). Those 8 false positives are the real error mode.
- **Calling the class balance "not a major problem"** (Stage4 cell 22) undersells it. The 72/28 split is the reason macro-F1 was chosen. Always predicting "overcrowded" gets 72% accuracy but only **0.42** macro-F1 (re-run).
- **The CV can't tell its two explanations apart** (Stage4 cells 11–14). The rising fold scores (0.83 → 0.97) are put down to more training data, but later periods could simply be easier. Class balance is similar in every fold (68–74% positive, re-run), so it isn't label shift. Also, `C=10` and the feature set were chosen on validation before this CV ran, so the CV is not fully independent of tuning.
- **The improvement table is cumulative but reads as per step** (`results/improvement_table.csv`). Each row is compared to the raw baseline, not to the step before it.
  - Feature selection adds **0.000** over Transformation (both 0.9233).
  - Cleaning adds 0.000 because there were no negative values to remove.
  - The whole +0.0855 comes from Transformation, and that row also *adds features* (`facility_id`, weather, calendar). So it is really feature engineering, not scaling or encoding of the same inputs.

### 2) Additional checks (all feasible with the current data)

| Check | Why | Where |
|---|---|---|
| **Day-block bootstrap CI** on test macro-F1 and on the model−LLM and model−persistence gaps (resample the 10 test nights) | Shows what is a real difference. I got model−persistence **+0.03 to +0.14** (real) and LLM−model **−0.02 to +0.04** (a tie). | Add after Final_Pipeline cell 22 |
| **Facility-only baseline** (predict each hospital's majority label from train) and a **"no facility_id" ablation** | Splits the lift into hospital base rate vs actual 23:00 signal. Re-run: 0.915 and 0.839. | Final_Pipeline cell 20 (next to persistence) |
| **Per-hospital accuracy + error count** instead of per-hospital macro-F1, and flag hospitals whose 10 test labels are all one class | Per-hospital macro-F1 on 10 rows breaks down (see Q3) | Stage4 cell 26 |
| **Per-class F1 / class-0 recall** | Macro-F1 is the average of the two; report both halves | Stage4 cell 18, Final_Pipeline cell 25 |
| **Recompute features and labels from raw data**: for each row, look up `occupancy_23` at (facility, D 23:00) and `occupancy_next_08` at (facility, D+1 08:00) directly in `data/integrated_er.csv` and assert they match | The only leakage check that tests the *data*, not the code | Stage4 cell 30 / Final_Pipeline cell 29 |
| **Label-threshold sensitivity** (>95, >100, >105) | **7 test labels are exactly 100%** and count as "not overcrowded". Re-run scores: 0.927 / 0.923 / 0.916, so the result is stable but should be shown. | `prepare_stage2.py` line 74; Final_Pipeline cell 6 |
| **Sliding-window CV** (fixed-size training window) next to the expanding one | Separates "more data helps" from "later weeks are easier" | Stage4 cell 11 |
| **Refit on train+val before scoring test** | The direct LLMs saw 730 labelled rows while the model saw 560. Re-run: the model still gets 0.9233, so the comparison is fair, but say so. | Final_Pipeline cell 22 |
| **Re-derive the LLM thresholds from train+val** and check they're what you get from labelled data alone | Supports that the LLM rules weren't tuned with test knowledge (see Q4) | `results/direct_llm/`, Final_Pipeline cell 22 |

### 3) Suspicious or misread numbers

- **Per-hospital macro-F1 is misread** (verification.md; Stage4 cell 27). With 10 rows per hospital, a single mistake makes a 0.47:
  - The 0.4737 hospitals (Verdun, LaSalle, Lachine, Santa Cabrini, Sainte-Justine) had **1 error in 10 (90% accuracy)**. All their true labels were one class, so the other class's F1 is 0 and the average halves.
  - Douglas (0.44) had 2 errors.
  - The "perfect" 1.0 hospitals had only one class in the test labels (all overcrowded, or never), so they were the easy cases.
  - Overall, **10 of 17 hospitals have a single class in test**. "6/17 hospitals perform weakly" should become "errors are spread as 1–2 per hospital at 8 community, pediatric and mental-health sites; the big hospitals are always overcrowded and trivially right".
  - The line "each hospital has the same number of records, so it is not a records problem" misses the point: 10 is too few for per-hospital macro-F1 to mean anything.
- **The two direct-LLM prediction files are byte-identical** (`claude_preds.csv` = `chatgpt_preds.csv`), even though each LLM states different thresholds. I applied each LLM's stated rule (from `prompts/direct_llm/*_response_raw.md`) to the test features, and **each reproduces its file 170/170**. The rules differ only in ranges where no test value falls, so the match is genuine, not a copy error. But it means the 2-LLM comparison on this stage has **no spread**, and the slides should say so instead of presenting it as two independent confirmations.
- **0.932 vs 0.923 is not "LLM beats model."** They differ on 5 rows, a net of 1. Cell 23 already says this correctly. Keep that wording in the slides.
- **The 0.0855 delta is credited to "Transformation"**, but it comes from adding `facility_id` (see Q1).
- **Small things:**
  - verification.md says the standard deviation shows "only a small variation"; a 0.83–0.97 range over 5 folds is moderate.
  - `results/improvement_table.csv` has no confidence interval.

### 4) Leakage paths the current checks would miss

- **The test set was used to choose the modeling protocol** (Final_Pipeline cell 19 markdown). ChatGPT's threshold-tuned protocol was rejected partly because it scored *test* 0.862. That makes 0.923 a slightly optimistic, test-selected number. Naaf's `outputs/test_once.json` (0.9066) and Justin's earlier PRs also scored test more than once. Fix: say the choice was made on validation/CV only, or report the test number as "after selection".
- **Test labels were inside the direct LLMs' workspace.** The direct LLMs ran in Cursor with the repo open, and `results/direct_llm/_score_labels_only.csv` sits in the same folder. The prompts say "do not open it", but nothing checks that. Mitigating evidence: the stated rules reproduce the predictions exactly, and the README says labels weren't provided. Still, the protocol can't prove it. A clean redo would upload only the two CSVs to the Claude/ChatGPT apps, as the handout prefers.
- **The leakage checks are tautological:**
  - Stage4 cell 38 compares `cols` to a hand-typed allowlist; it would pass even if `occupancy_23` had been built from the wrong hour.
  - Stage4 cell 35 just re-prints the Stage 2 code.
  - Final_Pipeline cell 29's `previous_date < input_date` holds by construction.
  - The cumulative-stats check only searches column names for "cumul"/"annee". Cumulative columns like `nb_visites_total` or `dms_total` would slip through if added.
  - The value-level recompute in Q2 closes these gaps.
- **The weather consistency guard never runs** (`prepare_stage2.py` lines 88–89). It drops duplicates by date and *then* checks for duplicated dates, which can't fail. If a date had two different weather values, one would be kept silently. Low risk today, since it is one station joined by date, but the guard gives false comfort.
- **Real-time availability of the 23:00 and 08:00 snapshots isn't verified.** Every `ts_local` is on the hour (re-run), so these are scraper or archive slot times, not the time the source published the figure. If the "23:00" value was actually published or updated after 23:00, the input is slightly later than claimed. This can't be fully checked with this data, so it should be stated as an assumption.
- **No leakage across the split boundaries:** the 1-day embargo plus the 9-hour horizon is enough, and `facility_id` base rates are learned from train only. So that part is fine.
