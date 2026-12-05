# Direct LLM prediction record

## Prompt idea

Predict `overcrowded_next_08` directly for each feature row, without training a model or consulting labels. The target is 1 when next-day 08:00 ER stretcher occupancy exceeds 100%.

## Decision criteria

- Treated high 23:00 occupancy as the main persistence signal while allowing occupancy to ease overnight.
- Used high waiting and present counts as evidence of a backlog that could persist into the morning.
- Leaned 0 for Douglas, IUSMM, and Institut de cardiologie unless conditions were clearly extreme.
- Considered occupancy and waiting jointly for pediatric hospitals because overnight clearing may differ.
- Used day-of-week context for borderline cases and gave weather little weight.

## Batching notes

Reviewed the 170 rows in chronological daily batches, preserving input order and making a binary judgment for each row. No model was fitted and no target-label or modeling-output files were consulted.

Predictions are in `results/direct_llm/chatgpt_preds.csv`.

This was run via Cursor GPT as a ChatGPT stand-in because chatgpt.com required login.
