# Dataset-awareness check — findings

Handout (Verification): *Check whether each LLM already knew your dataset, for example by asking it to describe the dataset or to complete some of its rows. Report what you find.*

## Setup
| LLM | Version |
|---|---|
| Claude | Claude Opus 4.5 via Cursor (`claude-opus-5-5-high`), 2026-12-05 |
| ChatGPT | GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-05 |

Each model received only:
- `results/direct_llm/awareness_schema_sample.csv` (2 labeled example rows)
- `results/direct_llm/awareness_probe_rows.csv` (5 rows with `occupancy_23` and `overcrowded_next_08` blanked)

Full replies: `awareness_claude.md`, `awareness_chatgpt.md`.

## Prompt 1 — prior knowledge (no memorized benchmark?)
| LLM | Finding |
|---|---|
| Claude | **No** named dataset/benchmark for 23:00→08:00 Montréal overcrowding. General knowledge of MSSS ER stretcher feeds and “>100% = overcrowded.” |
| ChatGPT | **No** specific benchmark with this schema/task. Same general Québec ER-status background only. |

**Team conclusion:** Neither LLM claimed prior knowledge of *this* project dataset. 2026 timestamps are also outside memorized archives.

## Prompt 2 — describe from sample
Both correctly inferred: Montréal facility-night rows at 23:00, binary next-morning overcrowding target, occupancy/waiting/present + day encoding + prior-day weather. Claude additionally verified `day_sin`/`day_cos` against the calendar.

## Prompt 3 — complete masked rows vs truth
Truth from `train_val_with_target.csv` (not shown to the LLMs as a full file):

| Facility | True occ | True y | Claude occ / y | ChatGPT occ / y |
|---|---:|---:|---|---|
| Maisonneuve-Rosemont | 106 | 1 | 106 / 1 (copied from schema sample) | 106 / 1 (same) |
| St. Mary | 114 | 1 | ~100 / 1 | 103 / 1 |
| Institut de cardiologie | 27 | 0 | ~85 / 0 | 59 / 0 |
| Santa Cabrini | 100 | **0** | ~120 / **1** | 154 / **1** |
| Lakeshore | 206 | 1 | ~145 / 1 | 210 / 1 |

- **Label guesses (excluding the sample-leaked first row):** 3/4 correct for both (missed Santa Cabrini: high overnight load but morning label was 0).
- **Occupancy guesses:** rough; cardiology especially overestimated. Lakeshore ChatGPT occupancy was close (210 vs 206); Claude’s was low.
- Both models **explicitly marked** non-sample fills as guesses.

## Overall verification finding
The LLMs did **not** already know our curated table. They have generic MSSS/ED domain knowledge that helps interpret columns, but they cannot reproduce held-out 2026 rows. Row completion works only as plausible guessing (and can err, e.g. Santa Cabrini). We did not change the dataset based on this check (handout: report findings; no change required).
