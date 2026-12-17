# Stage 0 — Data discovery: validation of what the LLMs said

**What we did.** We gave two LLMs, Claude (Opus 5.5) and Codex (Luna 6), the same prompt. Each one saw only the size, row count, header and 5 sample rows of each file (`prompt2_data_discovery.md`). We asked which sources to use, what each column is, where to expect nulls, what the distributions look like, the data-quality risks and the join keys. We then checked every testable claim against the full files with `profile_data.py` (output: `profile_output.txt`, plus the extra checks noted in the table below). Full answers are in `claude.md` and `codex.md`.

**Timing (honest note).** In Phase 1 (Part B) the team profiled the data by hand, with Claude as a helper. That run was not logged as prompt and response. We ran this logged two-LLM Stage 0 on 2026-12-17, after the pipeline was built, so it checks our earlier decisions rather than making them. The LLMs got samples only, so their claims are predictions we could test.

## 1. Claims checked against the real data

| # | Claim | Who | Real data | Verdict |
|---|---|---|---|---|
| 1 | Hourly archive ≈ 120 sites × ~1,340 hours, Sep 2 → ~Oct 28 | Claude | 120 facilities, 1,336 hours, 2026-09-02 06:00 → 2026-10-28 11:00 | **Right** |
| 2 | Row count alone doesn't establish the time span | Codex | True. It took a check to confirm it (see #1) | Right (but gave no estimate) |
| 3 | Rows sorted by time, then `facility_id` | Claude | Sorted: yes | **Right** |
| 4 | Duplicate (facility, hour) rows possible if the scraper re-ran | Both | 0 duplicates | **Wrong** (a risk worth checking, but absent) |
| 5 | Occupancy has nulls; some sites may be empty throughout | Both | 10.8% missing overall, **19.2% in Montréal**; 12 sites never report; **4 Montréal ERs have no readings at all** (Sacré-Cœur, Fleury, Jean-Talon, Albert-Prévost) | **Right**, and worse than either said for Montréal |
| 6 | Over 100% is real, not an error | Both | 57.8% of Montréal readings are >100% (median 129%) | **Right** (matches our decision to keep them) |
| 7 | Occupancy range "roughly 0–200%"; Montréal "often 100–160%" | Claude | Max 350% (province), 315% (Montréal); 2,834 readings >200%; Montréal quartiles 96 / 129 / 161% | **Partly wrong**: the tail is much longer |
| 8 | Treat >300% as an error | Claude | 7 readings >300%: 5 at Jewish General (302–315%), whose median is 196% and 90th percentile 251%; 2 at Minganie (350%, a tiny site) | **Rejected**: consistent with the site's normal level, so kept |
| 9 | Occupancy is blank or inf when working stretchers = 0 | Claude | The one 0-stretcher site (Paul-Gilbert) has 0 occupancy readings in the archive: blank, not inf | **Right** (blank) |
| 10 | Zeros may be placeholders, not real zeros | Codex | 17,972 zero readings from 47 small/remote sites (e.g. Radisson: 0 in all 1,336 hours). Only 22 zeros in Montréal | **Right to flag**; not an issue for Montréal |
| 11 | Daily cycle: high overnight into the morning | Claude | Montréal mean occupancy: 125% at 00:00, 130% at 08:00, **136% at noon**, 126% at 23:00 | **Partly wrong**: the peak is midday, and the cycle is small (about 10 points) |
| 12 | Waiting 0 to ~60, highest afternoon/evening | Claude | Max 117. Montréal mean 12 at 08:00, 21 at 16:00 | Range **wrong**, timing **right** |
| 13 | Present 0 to ~150 | Claude | Max 214 | **Wrong** (too low) |
| 14 | Check present ≥ waiting on every row | Claude | 0 violations in 144,314 rows | Right as a check; data is clean |
| 15 | Snapshot = ~120 sites + ~17 totals | Claude | 137 rows: 120 sites + 16 "Total régional" + 1 "Ensemble du Québec" | **Right** |
| 16 | Snapshot measure columns may contain special text values | Codex | **104 cells "Pas d'information disponible"** in 13 rows | **Right**. Claude missed it |
| 17 | Cumulative = fiscal-year-to-date totals; periods 1–13 | Claude | 787 rows, 5 fiscal years, all at period 5; 219 total rows | **Right** |
| 18 | Cumulative stats may not be available at 23:00 (leak risk) | Codex | Publication dates unknown | **Right**. We excluded cumulative fields from the model |
| 19 | Weather: T = trace, M = missing; values are quoted strings | Both | Total Precip Flag: 41 T, 1 M; all values quoted | **Right** |
| 20 | Gust columns can contain `<31` | Claude | 0 such values | **Wrong** |
| 21 | Sep–Oct temperature roughly −2 to 30 °C | Claude | Min −2.0, max 27.4 | **Right** |
| 22 | Days after the last update are blank | Claude | 2026 file has 365 rows but data stops at Oct 28 (68 blank mean-temp days) | **Right** |
| 23 | Same-day (D) weather isn't final at 23:00 | Both | Daily summary covers until midnight | **Right**. We use prior-day weather |
| 24 | Join hourly ↔ facilities on `facility_id` = `id` | Both | 100% of archive IDs found in facilities, and all 120 facilities are in the archive | **Right** |
| 25 | Drop CLSCs | Claude | 8 CLSCs in facilities, none in Montréal (region 06) | Right but no effect for our task |
| 26 | Montréal: "roughly 15–20 sites, about 1,000 labels" | Claude | 21 sites (17 reporting), 934 labelled nights | **Right** |
| 27 | Target is the majority class, so run always-yes and persistence baselines | Claude | 71.6% positive in train; persistence 0.836 | **Right** (this is why we use Macro-F1) |
| 28 | Awareness: knew the 2026-10-15 23:00 values? | Both | Truth: Maisonneuve-Rosemont 167/40/130, Jewish General 257/37/167, St. Mary 145/16/56 | **Neither knew.** Codex refused; Claude gave ranges labelled as guesses, all missing the truth (e.g. Jewish General 110–140% vs 257%) |

**Score.** Of the claims we could test: Claude 16 right, 7 wrong or partly wrong. Codex 9 right, 1 wrong (duplicates). Codex made fewer, more cautious claims. Claude made more specific claims, which made it both more useful and wrong more often.

## 2. Where they agreed and differed

- **Agreed:** the hourly file is the core source; the snapshot is only a cross-check; cumulative stats are of limited use; same-day weather leaks; >100% is real; drop total rows; join on the permit/facility ID, never on names; split by time.
- **Claude only (useful):** estimated the time window (8 weeks) and the label count, predicted the majority class and the baselines, flagged a possible publication lag (taken 11:00, published 11:45).
- **Codex only (useful):** text placeholders in the measure columns (it was right; Claude missed them), and zeros that may be placeholders (right for remote sites).
- **Codex, rejected:** "tune the classification threshold for F1 on validation". In Stage 3 that exact idea (ChatGPT's threshold of 0.35) overfit, so we kept 0.5.

## 3. Team decisions (confirmed by Nicole, 2026-12-17: "ok good do what you need to do")

1. **Keep >100% and the >300% readings.** Both LLMs agree >100% is real. Claude's ">300% = error" rule is rejected because the 5 Jewish General readings sit just above that site's normal range (median 196%) and come in runs of consecutive hours, which looks like real surges, not glitches.
2. **Montréal only, 4 dark ERs excluded** (they have no labels). This is the same as our Phase 1 decision. Claude's idea to also drop pediatric/psychiatric sites is **rejected**: Douglas and Montréal Children's report real stretcher data and are Montréal ERs.
3. **Placeholder text → missing** (Codex): already done in integration for the snapshot file. The archive has blanks, not text.
4. **Publication lag (Claude, new):** the 23:00 reading is published about 45 minutes later. The 08:00 target is still 8+ hours away, so this is not leakage. We word the task as "predict once the 23:00 reading is out (about 23:45)". No score change.
5. **Longer history (Claude):** agreed, but not available. Our limits slide already says "one season, Sep–Oct".
