# Modeling — Claude vs ChatGPT

## Similarities
Both LLMs proposed the same persistence baseline (`occupancy_23 > 100`), train-only imputation/scaling/encoding, facility one-hot encoding, a small `C` / `class_weight` grid, Macro-F1 selection on validation, and a single held-out test pass.

## Differences (protocol, locked before test)
| Choice | Claude | ChatGPT |
|---|---|---|
| `month` | Drop (val/test are October-only) | Keep as categorical |
| Missing indicators | Yes | No |
| Decision threshold | Fixed 0.5 | Tune 0.30–0.70 on validation |
| Feature search | Explicit F1/F2/F3 sets | One full feature set |

**Team protocol lock (validation generalization rules only):** adopt Claude’s protocol — fixed threshold 0.5, no `month`, train-only fit — because those rules are less likely to overfit a 170-row validation set. Test is confirmation only, not used to pick the winner.

## Where the Macro-F1 lift comes from
Claude’s validation grid (best per feature set):

| Feature set | Best val Macro-F1 |
|---|---|
| F1 core (occupancy/waiting/present) | ~0.893 |
| F2 + calendar/weather | ~0.896 |
| F3 + `facility_id` | ~0.945 |

Most of the jump is **`facility_id`**, not weather or calendar. The logistic model is partly learning “which hospital is usually overcrowded,” which Phase 1 already showed via strong hospital-level prevalence differences. Keep F3 if the deployment setting is these known Montréal facilities, but do not oversell 0.95 Macro-F1 as general predictive skill from nightly conditions alone.

## Measured scores (reporting rules)
| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | 0.853 | 0.836 |
| Claude logistic (F3, C=10, thr=0.5) | 0.945 | 0.923 |
| ChatGPT logistic (thr=0.35) | — (do not cite tuned val) | 0.862 |

- ChatGPT’s threshold search produced a **validation Macro-F1 ≈ 0.960 that is not a real win** — it is an overfit artifact on 170 rows. Do not present that number as a competing result.
- Within each plan, configs were selected on validation correctly. Choosing the **team protocol** uses Claude’s pre-specified generalization rules (fixed 0.5, no month), not a post-hoc pick after comparing test scores.

## Practical takeaway
Report Claude F3 + persistence with an explicit facility caveat. Use test only to confirm. Document ChatGPT’s threshold grid as a failed idea that looked good on val and failed on test — without advertising the inflated val score.
