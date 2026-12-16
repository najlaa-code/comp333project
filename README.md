# COMP 333 — LLM-Assisted Data Science Pipeline: Predicting Montréal ER Overcrowding

**Task.** At 23:00 on day *D*, predict whether a Montréal hospital's ER stretcher occupancy at 08:00 on *D+1* will be **above 100%** (binary classification).

**Main metric.** Macro-F1, on a fixed chronological test set of 170 hospital-nights.

**Colab (final pipeline):** _TODO: add the Colab link_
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
| Nicole Koran | Final pipeline notebook (Colab), README, and PR reviews |

_TODO: add student IDs if required._

## LLMs used

| LLM | Version | Used for |
|---|---|---|
| Claude | Claude Opus 5.5 | integration review, cleaning/transformation, feature selection, modeling, direct prediction, dataset-awareness check |
| ChatGPT | GPT-5.6 (`gpt-5.6-sol-high`), GPT-6 for feature selection | integration, cleaning/transformation, feature selection, modeling, direct prediction, dataset-awareness check |

## Results

| Data preparation step | Baseline | New | Delta |
|---|---:|---:|---:|
| Cleaning | 0.8378 | 0.8378 | +0.0000 |
| Transformation | 0.8378 | 0.9233 | +0.0855 |
| Feature selection | 0.8378 | 0.9233 | +0.0855 |

| Method (same 170-row test set) | Test Macro-F1 |
|---|---:|
| Persistence rule (`occupancy_23 > 100`) | 0.836 |
| Final pipeline (logistic regression, 9 features) | 0.923 |
| Direct LLM: Claude | 0.932 |
| Direct LLM: ChatGPT | 0.932 |

## Repository layout

| Path | Contents |
|---|---|
| `data/` | raw sources (`raw/`, `archive/`) and the integrated dataset `integrated_er.csv` |
| `prompts/` | all prompts and LLM responses, organized by stage and by LLM (`data_integration/`, `data_preparation/`, `modeling/`, `direct_llm/`, `final_pipeline/`). Cleaning and transformation prompts are in `COMP333_Stage2_Naaf/prompts/`. |
| `notebooks/` | the final Colab notebook (`COMP333_Final_Pipeline.ipynb`) and the per-stage notebooks |
| `results/` | the improvement table, the direct-LLM comparison, and the verification write-up |
| `modeling/` | the Stage 3 grid search and model outputs |
| `COMP333_Stage2_Naaf/` | Stage 2 preparation scripts, outputs, and LLM records |
| `scraper.py`, `download.py`, `merge.py` | data collection |
