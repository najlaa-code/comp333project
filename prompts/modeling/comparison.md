# Modeling — Claude vs ChatGPT

## LLMs
| Role | Name / version |
|---|---|
| Claude plan | Claude Opus 5.5 via Cursor (`claude-opus-5-5-high`), 2026-12-04 |
| ChatGPT plan | GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-04 |

## Similarities
Both LLMs proposed the same persistence baseline (`occupancy_23 > 100`), train-only imputation/scaling/encoding, facility one-hot encoding, a small `C` / `class_weight` grid, Macro-F1 selection on validation, and a single held-out test pass.

## Differences
| Choice | Claude | ChatGPT |
|---|---|---|
| `month` | Drop (val/test are October-only) | Keep as categorical |
| Missing indicators | Yes | No |
| Decision threshold | Fixed 0.5 | Tune 0.30–0.70 on validation |
| Feature search | Explicit F1/F2/F3 sets | One full feature set |

**Protocol choice (why Claude):** we chose Claude’s protocol because a fixed threshold and no `month` are less likely to overfit 170 validation rows; ChatGPT’s test score is reported for comparison only. Test is confirmation only — not used to pick the winner.

## Ablations: what made ChatGPT’s plan lose?
ChatGPT’s original plan differs from Claude in three ways at once (`month`, tuned threshold, no missing indicators). Isolation runs on validation Macro-F1 (and confirmation test):

| Variant | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Original ChatGPT (`month` + tuned thr) | ~0.960 | 0.862 |
| Keep `month`, fix thr=0.5 | 0.946 | 0.916 |
| Drop `month`, keep tuned thr | 0.952 | 0.907 |
| Claude protocol (no `month`, thr=0.5, + missing indicators) | 0.945 | 0.923 |

**Conclusion:** threshold tuning is the larger overfit source (fixing it recovers most of the test score). Dropping `month` alone also helps. The original combined ChatGPT protocol overfits hardest. Prefer Claude’s fixed 0.5 / no-month rules.

## Where the Macro-F1 lift comes from
Claude’s validation grid (best per feature set):

| Feature set | Best val Macro-F1 |
|---|---|
| F1 core (occupancy/waiting/present) | ~0.893 |
| F2 + calendar/weather | ~0.896 |
| F3 + `facility_id` | ~0.945 |

Most of the jump is **`facility_id`**, not weather or calendar. Keep F3 for these known Montréal facilities, but do not oversell 0.95 Macro-F1 as general predictive skill from nightly conditions alone.

## Measured scores (reporting rules)
| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | 0.853 | 0.836 |
| Claude logistic (F3, C=10, thr=0.5) | 0.945 | 0.923 |
| ChatGPT logistic (thr=0.35) | — (do not cite tuned val) | 0.862 |

- ChatGPT’s threshold search produced a **validation Macro-F1 ≈ 0.960 that is not a real win** — it is an overfit artifact on 170 rows.
- C grid includes 100; selected Claude C remains **10** (edge not binding).
- Test bootstrap 95% CI (2000 resamples): persistence Macro-F1 **[0.769, 0.896]**; Claude logistic **[0.872, 0.963]**. The 0.923 vs 0.836 gap is supported; ChatGPT’s 0.862 sits near persistence.

## Practical takeaway
Report Claude F3 + persistence with an explicit facility caveat. Use test only to confirm. Document ChatGPT’s threshold grid as a failed idea that looked good on val and failed on test — without advertising the inflated val score.

## Update after verification (2026-12-15, Nicole)
The ablation table above also shows test scores, and our first write-up used ChatGPT's test 0.862 as part of the reason to reject its plan. The verification review (Claude + Codex) flagged that test should not drive a choice. We re-compared the two plans with time-based CV and **no test rows**: Claude's plan 0.911 (train) / 0.913 (train+val) vs ChatGPT's 0.896 / 0.903. The choice stays the same. Details: `prompts/verification/human_judgment.md` (decision 3), `prompts/verification/plans_cv.py`.
