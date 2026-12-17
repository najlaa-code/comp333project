# COMP 333 — LLM-Assisted Data Science Pipeline: Predicting Montréal ER Overcrowding

**Task.** At 23:00 on day *D*, predict whether a Montréal hospital's ER stretcher occupancy at 08:00 on *D+1* will be **above 100%** (binary classification).

**Main metric.** Macro-F1, on a fixed chronological test set of 170 hospital-nights.

**Colab (final pipeline):** https://colab.research.google.com/drive/1f48oA7g1tKez93MpCM3MIIdJUYBsKdyk (runs top to bottom; the first cell clones this repo for the data)
A copy of the notebook is at [`notebooks/COMP333_Final_Pipeline.ipynb`](notebooks/COMP333_Final_Pipeline.ipynb).

**Slides:** [`slides.pdf`](slides.pdf) _(TODO)_

## Team

| Member | Main contribution |
|---|---|
| Ziqing Song (Sunnie) | Data collection (scraper) and data integration |
| Syed Nafis Ashraf (Naaf) | Stage 2 data cleaning and transformation, plus its LLM documentation |
| Najlaa Achouhal | Feature selection and the improvement table |
| Justin Tran | Stage 3 modeling, and direct LLM prediction vs the trained model |
| Alexane Dihua Masse (Alex) | Stage 4 verification |
| Nicole Koran | Final pipeline notebook (Colab), README, and PR reviews, comparison review of different LLM for two stages |

_TODO: add student IDs if required._

## LLMs used

| LLM | Version | Used for |
|---|---|---|
| Claude | Claude Opus 5.5 | data discovery, integration review, cleaning/transformation, feature selection, modeling, direct prediction, dataset-awareness check, verification review |
| ChatGPT | GPT-5.6 (`gpt-5.6-sol-high`), GPT-6 for feature selection | integration, cleaning/transformation, feature selection, modeling, direct prediction, dataset-awareness check |
| Codex (OpenAI) | Luna 6 | data discovery and verification review (second LLM, same prompt as Claude) |

## Results

| Data preparation step | Baseline | New | Delta |
|---|---:|---:|---:|
| Cleaning | 0.8378 | 0.8378 | +0.0000 |
| Transformation | 0.8378 | 0.9233 | +0.0855 |
| Feature selection | 0.8378 | 0.9233 | +0.0855 |

| Method (same 170-row test set) | Test Macro-F1 |
|---|---:|
| Persistence rule (`occupancy_23 > 100`) | 0.836 |
| Usual-answer rule (each hospital's majority label in train) | 0.915 |
| Final pipeline (logistic regression, 9 features) | 0.923 |
| Direct LLM: Claude | 0.932 |
| Direct LLM: ChatGPT | 0.932 |

**Two-LLM comparison, all stages in one table** (agreed / differed / who was right / measured gain): [`results/two_llm_comparison.md`](results/two_llm_comparison.md)

## Where to find the human judgment (per stage)

Each stage records what we asked the LLMs, what they recommended, how we checked it, and what the team kept, rejected or changed.

| Stage | LLMs | Human judgment (what we checked and decided) |
|---|---|---|
| 0. Data discovery | Claude, Codex | `prompts/data_discovery/validation.md` (28 LLM claims checked against the full files; where each LLM was wrong; 5 team decisions) and the dataset-awareness re-check in a fresh chat (`claude.md`, `codex.md`, prompt 1) |
| 1. Data integration | ChatGPT, Claude | `prompts/data_integration/validation.md` ("Decision" under each check) and `comparison.md` (Claude's extra checks reviewed, not adopted; leakage risks deferred to preparation) |
| 2a/2b. Cleaning + transformation | ChatGPT, Claude | `prompts/data_preparation/cleaning_transformation_validation.md` section 5 "Human judgment demonstrated" (e.g. rejected Claude's "3.7 years of daily data" reading; kept >100% as real, not an outlier; never imputed labels) and `cleaning_transformation_llm_record.md` (same folder) |
| 2c. Feature selection | ChatGPT, Claude | `prompts/data_preparation/feature_selection_validation.md` section 3 "Where we corrected or rejected the LLMs" (7 decisions) and section 7 (team corrected its own 4-feature conclusion) |
| 3. Modeling | ChatGPT, Claude | `prompts/modeling/comparison.md` (chose Claude's protocol, ablations) and `prompts/verification/human_judgment.md` decision 3 (choice re-justified without the test set) |
| 4. Testing / verification | Claude, Codex | `prompts/verification/human_judgment.md` (5 decisions in Nicole's own words), `comparison.md` (what each LLM found or missed, checked against the data) |
| Direct LLM prediction + dataset awareness | ChatGPT, Claude | `prompts/direct_llm/comparison.md` (tie, net 1 row; failure modes) and `awareness_comparison.md` (team conclusion: the LLMs did not know our dataset) |
| Final notebook | Claude | `prompts/final_pipeline/claude.md` ("What we corrected": a bug and three unsupported claims) |

## Repository layout

| Path | Contents |
|---|---|
| `data/` | raw sources (`raw/`, `archive/`) and the integrated dataset `integrated_er.csv` |
| `prompts/` | all prompts and LLM responses, organized by stage and by LLM (`data_discovery/`, `data_integration/`, `data_preparation/`, `modeling/`, `direct_llm/`, `final_pipeline/`, `verification/`). Cleaning and transformation prompts are in `prompts/data_preparation/cleaning_transformation_*` (copies; the originals stay in `COMP333_Stage2_Naaf/prompts/`, which the Stage 2 scripts use). |
| `notebooks/` | the final Colab notebook (`COMP333_Final_Pipeline.ipynb`) and the per-stage notebooks |
| `results/` | the improvement table, the direct-LLM comparison, and the verification write-up |
| `modeling/` | the Stage 3 grid search and model outputs |
| `COMP333_Stage2_Naaf/` | Stage 2 preparation scripts, outputs, and LLM records |
| `scraper.py`, `download.py`, `merge.py` | data collection |
