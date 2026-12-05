# Direct LLM vs trained model — short comparison

## Verdict
Neither direct LLM beat the trained Claude logistic (test Macro-F1 **0.923**). Direct Claude **0.849** edged persistence **0.836**; Direct ChatGPT **0.810** did not.

## Why the trained model wins
Stage 3 showed most Macro-F1 lift came from `facility_id` one-hots. Direct LLMs only apply soft facility-type priors and otherwise behave like persistence + waiting heuristics — they miss hospital-specific base rates (e.g. Sainte-Justine never overcrowded on this test window despite high overnight occupancy).

## Failure modes
| Pattern | Direct Claude | Direct ChatGPT |
|---|---|---|
| Always-1 collapse | No (127/170 ones) | No (116/170 ones) |
| ≈ persistence | Yes (2 disagreements) | Closer but still persistence-like (9 disagreements) |
| Pediatric FP (Sainte-Justine) | Heavy | Heavy |
| Specialty / borderline FN | Some (Douglas, Notre-Dame, Verdun) | More FN overall |

## Coverage
Both prediction files have **170/170** rows joined on `facility_id` + `input_timestamp`. ChatGPT run used Cursor GPT as a stand-in because chatgpt.com required login; no rows dropped to truncation.
