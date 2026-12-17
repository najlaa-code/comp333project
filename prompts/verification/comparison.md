# Verification review: Claude vs Codex (comparison + checks)

- **Stage:** Testing / verification (Stage 4)
- **LLMs compared:** Claude Opus 5.5 (`claude-opus-5-5`, claude.ai) → `claude.md`; Codex model **Luna 6** (OpenAI Codex app) → `codex.md`. Both got the **identical prompt** (in both files).
- **Comparison done by:** Claude Opus 5.5 (`claude-opus-5-5`) in a separate claude.ai thread, 2026-12-15 evening (Toronto time), at Nicole's request.
- **Repo state checked:** `~/Documents/GitHub/comp333project`, branch `nicole-final-colab`, read-only (copies of files; nothing edited or committed; `git status` clean).
- **Check script + output:** `compare_checks.py`, `compare_checks_output.txt` (same model as the final notebook: logistic, C=10, 9 features, scikit-learn 1.10, on `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`; reproduces test macro-F1 0.9233 and confusion matrix [[39, 8], [2, 121]]).

## Nicole's request in this thread (verbatim)

> Okay, let's start a new thread where we're going to compare the results of Claude and Codex. By the way, I use Codex Luna 6. So we're going to compare both of the answers of the LLM and watch their judgment. And make sure you're logging everything that we do in this conversation, because we will have to post this.

## 1. Where they agree (both found it)

| Point | Claude | Codex | Holds up? |
|---|---|---|---|
| Test set is small (170 rows, 10 per hospital) and one short period | yes | yes | Yes: 10 nights, Oct 17–26 |
| 17 rows per night are linked, so the real sample is closer to 10 nights | yes | yes | Yes (reasoning, not a test) |
| No confidence interval on the final score | yes (gave a bootstrap: ~0.87–0.97) | yes (no number) | Yes |
| CV is inside train, not independent of tuning; rising fold scores could be "later weeks are easier", not "more data" | yes | yes | Yes |
| "Small variation" overstates it (folds 0.833–0.971, sd 0.050) | yes | yes | Yes: Stage4 cell 13 |
| Class-balance discussion too reassuring; report per-class F1 | yes (always-1 = 0.42 macro-F1) | yes (+ balanced accuracy) | Yes: class 0 F1 0.886, class 1 F1 0.960, balanced acc 0.907 |
| Per-hospital 1.0 scores are uninformative | yes | yes | Yes: **all 9** perfect hospitals had only one class in their 10 test labels |
| Cleaning delta 0.000 = no evidence cleaning helped; Feature selection adds 0.000 over Transformation | yes | yes | Yes: `improvement_table.csv` |
| The two direct LLMs should not count as two independent confirmations | yes (files byte-identical) | yes (same 5 disagreeing rows) | Yes: md5 identical |
| Leakage checks test the code/column list, not the data; recompute pairs/labels from source | yes | yes | Yes: Stage4 cell 38, Final cell 29 |
| Weather/snapshot publication time can't be proven from this data | yes | yes | Yes (stated assumption) |

## 2. Only Claude found it

| Finding | Checked? |
|---|---|
| **Facility-only rule scores 0.915** vs model 0.923, so most "skill" is hospital base rates | **Confirmed** 0.9150 |
| **0.47 hospitals = 1 wrong prediction out of 10** (Douglas 2) | **Confirmed** (see Claude error below for the *why*) |
| **Test set was used to choose the modeling protocol** (Final cell 19: ChatGPT plan rejected partly on test 0.862) | **Confirmed**: cell 19 says so. Codex only said it "cannot rule out" this, and missed that cell 19 states it outright |
| Direct-LLM prediction files are byte-identical, but each LLM's stated rule reproduces them | Identical: **confirmed**. Rule reproduction from Claude's earlier run, not redone here |
| Test labels file (`_score_labels_only.csv`) sat in the LLMs' Cursor workspace | File is in `results/direct_llm/`: **confirmed** |
| "Transformation" +0.0855 really comes from **adding features** (facility_id, weather, calendar) | Consistent with Final cells 11–16 |
| Weather duplicate guard in `prepare_stage2.py` can never fail (drop duplicates, then check duplicates) | From Claude's earlier read; not re-checked here |
| Label-threshold sensitivity; 7 test labels are exactly 100% | **Confirmed** 7 |

## 3. Only Codex found it

| Finding | Checked? |
|---|---|
| **Threshold sweep on validation only** | **Ran it.** Validation picks 0.5 (0.9451; 0.4 → 0.9368, 0.6 → 0.9305), so the frozen-threshold test score stays 0.9233. Good check, result is stable |
| **Performance by test night** | **Ran it.** Errors spread over nights (0–3 per night, macro-F1 0.77–1.00). Not driven by a few easy nights |
| Check for exact duplicate rows | **Ran it.** 0 duplicates in every split |
| Direct-LLM score is 0.9325, table rounds to 0.932 | Correct (Final cell 22) |
| Validation margin for the 9-feature set is small (0.9451 vs 0.9368 vs 0.9315) | Correct: about 1–2 rows on 170 |
| Baseline row's `n` may not be the same 170 rows | **Not an issue**: n = 170 printed, and cleaning removed no rows, so raw and clean test rows are the same |
| Pipeline predictions use row order, could misalign with labels | **Not a real risk in the current code**: `final_pipe.predict(test[cols])` and `test[LABEL]` come from the same DataFrame. Worth a one-line assert, not a finding |
| Per-hospital persistence baseline | Not run per hospital; overall persistence makes 22 errors vs model 10 |

## 4. Mistakes or weak spots in each answer

**Claude**
- **Wrong explanation for the 0.47 scores.** Claude said those hospitals' true labels "were all one class". Only Sainte-Justine was (10 negative). Lachine, LaSalle, Verdun and Santa Cabrini had 9 positive + 1 negative, and the model missed the single negative. Same result (1 error → other class F1 = 0 → average ≈ 0.47), wrong reason. The conclusion ("1 error in 10, not weak") still holds.
- Missed the validation-only threshold check, per-night breakdown and duplicate check that Codex suggested.

**Codex**
- Missed the biggest finding: the **facility-only rule (0.915)**.
- Missed that the **0.47 scores are 1 error each**; it only flagged the 1.0 scores.
- Said test use for decisions "cannot be ruled out" but didn't notice **Final cell 19 says test 0.862 was used** to reject ChatGPT's protocol.
- Didn't open the prediction files, so it didn't see they're **identical**.
- Two of its "suspicious" points (baseline n, row order) don't hold up on inspection.
- Gave almost no numbers of its own; it re-checked the notebook's arithmetic but ran nothing new.

## 5. New finding from the comparison (neither LLM reported it)

- **4 of the model's 10 test errors are rows where 08:00 occupancy is exactly 100%** (Lachine, LaSalle, Verdun, Santa Cabrini). These are labelled "not overcrowded" because the rule is >100, and the model predicted "overcrowded". So half the 8 false positives are boundary cases. Claude raised threshold sensitivity (>95/>100/>105) but didn't link it to the errors.
- Errors list (from `compare_checks_output.txt`): Sainte-Justine 10-21, Lachine 10-26, LaSalle 10-24, Verdun 10-17, Douglas 10-17 + 10-20 (missed overcrowding), Notre-Dame 10-17, Santa Cabrini 10-24, Montréal Children's 10-20 + 10-22.

## 6. Verdict on judgment

- **Claude** was more specific and ran its own numbers, which found the two most important issues (facility-only 0.915; 0.47 = 1 error). It made one factual slip in explaining the 0.47 mechanism.
- **Codex** was more cautious and methodical. Its suggested checks were sound and validation-only (good practice), but it mostly restated the notebook and missed the facts that change the story. Two of its concerns didn't hold up.
- **Overlap is large** (11 shared points), so the core weaknesses are well established. The unique findings are where each adds value.

## 7. What Nicole decided

See `human_judgment.md` (5 decisions, Nicole's words verbatim, with the checks she asked for: `plans_cv.py` / `plans_cv_output.txt`).

## Repo mapping (when copying into the repo)

- `claude.md` → `prompts/verification/claude_review.md`
- `codex.md` → `prompts/verification/codex_review.md`
- `comparison.md` → `prompts/verification/comparison.md`
- `human_judgment.md` → `prompts/verification/human_judgment.md`
- `compare_checks.py`, `compare_checks_output.txt`, `plans_cv.py`, `plans_cv_output.txt` → `prompts/verification/` (or `results/`)
