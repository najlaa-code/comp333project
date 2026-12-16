# Final pipeline notebook — Claude record

**LLM:** Claude Opus 5.5, via Claude Code, 2026-12-15
**Owner:** Nicole Koran
**Output:** `notebooks/COMP333_Final_Pipeline.ipynb`, `README.md`

## What we asked
Combine the team's existing stage code into one Colab notebook with only the final agreed pipeline:
- one section per stage: integration, preparation (baseline, cleaning, transformation, feature selection), modeling, testing
- macro-F1 printed after each prep step
- baseline, final model and direct-LLM predictions scored on the same test set
- a short note per stage naming which LLM helped and what the team changed

Reuse the team's code and numbers. Do not change any result.

## What the LLM produced
- One notebook that rebuilds integration from the raw files, then builds the 23:00 → 08:00 pairs and the chronological split inline. It reuses the logic of `COMP333_Stage2_Naaf/prepare_stage2.py`, `results/run_prep_improvement.py`, `notebooks/COMP333_Stage3_Modeling.ipynb`, `results/direct_llm/score_direct_llm.py` and `notebooks/COMP333_Stage4_Verification.ipynb`.
- A draft README.

## How we validated it
- Ran the notebook top to bottom locally: 0 errors.
- Asserted that the improvement table equals `results/improvement_table.csv`: it matches exactly.
- Checked that the direct-LLM scores (0.932), the confusion matrix ([39 8],[2 121]) and the time-based CV (0.911 ± 0.050) match the team's earlier results.
- Checked that the rebuilt integrated table matches `data/integrated_er.csv` in shape and columns.

## What we corrected
- **Bug:** a duplicate `facility_id` column in the direct-LLM join. Fixed and re-run.
- **Unsupported attribution:** the first draft said both LLMs proposed the cyclical day-of-week features. We checked the Stage 2 prompt files: ChatGPT proposed scaling and one-hot encoding, both LLMs agreed on no same-day weather, and the sin/cos features came from the team. The text was corrected.
- **Misleading word:** the draft said the 4- and 9-feature sets "tie", while the validation numbers it printed differ (0.9315 vs 0.9451). Reworded: they tie under rolling-origin CV at C=10, as recorded in `prompts/data_preparation/feature_selection_validation.md`.
- **Cleaning delta of +0.000:** checked against the data instead of explaining it away. There are 0 negative readings and 0 missing 23:00 values in the labelled pairs, so the explanation in the notebook states exactly that.
- **README team roles:** inferred from git history. To be confirmed by the team.
