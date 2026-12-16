# Verification stage: human judgment (Nicole)

- **Who decides:** Nicole Koran (team member). Claude Opus 5.5 (`claude-opus-5-5`) explains each issue and gives the Claude and Codex (Luna 6) positions; Nicole decides.
- **Format per decision:** the issue in plain words, facts we checked, what Claude said, what Codex said, options, Nicole's decision and reason.

## Nicole's request (verbatim, 2026-12-15 21:36 Toronto)

> Okay, so when it comes to the human judgment, I want you to explain some stuff to me and then ask me to weigh in my input. You can give options or recommendations, but you have to pretend like I know nothing and just give me the facts and the implications and all the context so that I can use my human judgment. I also want you to tell me what maybe Codex or Claude thinks so I can also use my human judgment and bring in a third thing. Now this can be on the validation stage, but this can also be on any of the stages that you need my human judgment. I can be part of that. But let's go one at a time so I can discuss with you each part. Again, keep it brief, short, to the point, add the context, and pretend I know nothing.

## Decision 1: How to read the per-hospital scores

**Issue presented to Nicole:** Stage 4 notebook (Alex, cells 26-27) says "6/17 hospitals perform weakly (<0.5), 9/17 are perfect (1.0)".

**Facts checked (compare_checks_output.txt):** each hospital has 10 test nights. The 6 "weak" hospitals made 1 mistake each (Douglas: 2), i.e. 80-90% correct. All 9 "perfect" hospitals had only one kind of night in the test (always overcrowded or never), so the model just had to repeat the obvious answer. With 10 rows, macro-F1 drops to ~0.47 after a single mistake.

**Claude:** misread; replace with errors per hospital. **Codex:** the 1.0 scores are uninformative; show class counts and confusion matrix per hospital.

**Options offered:** A) keep as is; B) replace the score table with "errors out of 10 + how many overcrowded nights" and reword the conclusion (recommended); C) drop the per-hospital section.

**Clarifying questions Nicole asked (verbatim):**

> What do you even mean by weak hospitals or perfect hospitals? Like, what does that even mean? What mistakes are we even talking about? Why does it even say the model fails at 6 hospitals? What are we doing with the number of hospitals?

> I don't understand the exact question you're asking me. You're saying we just changed the wording? Instead of weak and perfect? I mean, weak and perfect, is that describing the model? Or is that just a metric for how many mistakes it got? And what do you mean, fix the wording or drop the per ER part? What do you mean drop the Per eR part?

(Claude explained: 170 test guesses = 17 ERs x 10 nights, 160 right / 10 wrong; "weak"/"perfect" are Alex's labels on a per-ER macro-F1; worked example Verdun: 9/10 correct but macro-F1 0.47; "per-ER part" = Stage 4 notebook cells 26-27.)

**Nicole's decision (verbatim, 2026-12-15 22:28 Toronto):**

> Yeah, now that I understand the context, I want to use my human judgment, and I want to say that this could be worded a little bit better. Weak and perfect are not the right words, so we should rewrite it as in mistakes out of 10 and how many nights are crowded, and the mistakes spread across 8 ERs, 1 to 2 each.

**Outcome:** Option 1 (redo). Agrees with both LLMs; combines Claude's "mistakes out of 10" with Codex's "class counts per hospital".
**Change to make:** per-ER table shows mistakes/10 + overcrowded nights/10; conclusion text: "Mistakes are spread across 8 ERs, 1-2 each; ERs that were always or never overcrowded were easy to get right." Status: to apply in the final pipeline notebook (branch nicole-final-colab) after all decisions.

## Decision 2: How much of the model's score comes from just knowing the hospital

**Issue:** a rule with no model ("predict each ER's usual answer from the training weeks") scores 0.915; the final model scores 0.923. Persistence (overcrowded now -> overcrowded tomorrow) scores 0.836.

**Claude:** most of the model's "skill" is knowing which hospital it is; show this rule next to persistence. **Codex:** did not find this; suggested only an "always predict the majority" baseline (0.42) and persistence per hospital. Final notebook cell 19 already says in words that most lift comes from facility_id, but shows no number.

**Options offered:** A) add the 0.915 rule as a third baseline and say it plainly (recommended); B) mention it in words only on the slide; C) leave it out.

**Nicole's question + decision (verbatim, 2026-12-15 22:40 Toronto):**

> Do we not already have the 0.915 results anywhere, or is this just from Claude? Like, is this nowhere in the repo? Because if we did it and it's in the repo, and it's not in the repo, I mean, then it wouldn't hurt to just add it in the repo next to some of the other results as like a double check. I can say that was the human judgment that I asked my Claude to rerun it and verify, and I do think that with my human judgment that it's good to add more data than leave out any data that we found as an addition but not a replacement.

**Repo check (Claude, grep of the repo):** the *idea* is already there: Claude's Stage 3 modeling answer (`prompts/modeling/claude.md` line 154) recommended a "facility-majority baseline", and `results/modeling_macro_f1.md` line 12 says most lift comes from facility_id. But the rule's **test score was never computed or reported**. (The 0.9153 in `modeling/outputs/chatgpt_results.json` is an unrelated validation-grid row.)

**Outcome:** Option A, as an addition (not a replacement): add the facility-majority rule (0.915) as an extra baseline row next to persistence in the final notebook comparison, labelled as a verification double-check Nicole asked for.

## Decision 3: The test set was peeked at when choosing the modeling plan

**Issue:** final notebook cell 19: ChatGPT's modeling plan (tuned threshold) was rejected partly because it scored 0.862 on the **test** set. Test is supposed to be used once, at the end.

**Claude:** this is a leak of test information into a decision; 0.923 is a "post-selection" score; say so. **Codex:** said it "cannot rule out" test being used for decisions but did not spot that cell 19 states it.

**Options offered:** A) keep the decision, be transparent (reword cell 19 + slide note), recommended; B) re-justify the choice using validation/CV only; C) leave as is.

**Nicole's decision (verbatim, 2026-12-15 22:46 Toronto):**

> Let's re-justify the plan. And remove the test mention. Because with human judgment, I agree we shouldn't have picked the LLM based on some tests. I mean, I think it's okay if an LLM gave us popular models to choose from. But it shouldn't have run tests and then chose the models. Do you know what I mean? But since we're already at the end of the project, I think we should just re-justify the plan with CSV stuff, CV numbers, and remove the test mention. Unless this, maybe we shouldn't remove the test mention, maybe we should just have additional human judgment and validation using LLM tools, just to see if it would have changed anything. This more goes to show how LLM models can influence and over-engineer at first by doing a bunch of tests instead of following direct plans.

**Check Nicole asked for (Claude ran it; `plans_cv.py`, `plans_cv_output.txt`; zero test rows used):** each LLM's selected Stage 3 config (from `modeling/outputs/*_results.json`), scored with expanding-window time CV, nights kept together.

| Plan | Single validation split (what Stage 3 used) | CV on train (5 folds) | CV on train+val (6 folds) |
|---|---|---|---|
| ChatGPT: facility+month, C=1, threshold 0.35 | **0.9595** | 0.896 ± 0.042 | 0.903 ± 0.051 |
| Claude: facility, C=10, threshold 0.5 | 0.9451 | **0.911 ± 0.050** | **0.913 ± 0.040** |

Ablations: ChatGPT features at threshold 0.5 -> 0.909 / 0.912; Claude features at threshold 0.35 -> 0.912 / 0.916. So the ChatGPT plan's drop comes mainly from its tuned 0.35 threshold, which fit the one validation split.

**Result:** without test, the choice stays the same: Claude's plan wins on CV. The single validation split alone would have picked ChatGPT's plan (0.9595); that "win" came from tuning the threshold on 170 rows and does not hold over 5-6 time folds. Test is not needed to justify the choice.

**Outcome:** re-justify cell 19 with the CV numbers. Keep one transparent sentence that test was originally looked at and that the CV re-check (no test) gives the same choice (Nicole's "unless... maybe we shouldn't remove the test mention" -> keep it as history, not as the reason). Lesson for the slide (Nicole): LLMs tend to over-engineer (grids of thresholds and tests) instead of following a simple, pre-set plan; human judgment brought it back to a plan checked on validation/CV only.

**Nicole's standing note (verbatim, 22:46):**

> By the way, when I say all of my human judgment inputs, I hope you keep all of it, because the more the merrier.

## Decision 4: The two "direct LLM" predictions are identical

**Issue:** `results/direct_llm/claude_preds.csv` and `chatgpt_preds.csv` are byte-identical (same md5), both 0.9325. Each LLM's written rule, applied to the test features, reproduces its file 170/170 (Claude's earlier check), so it's probably not a copy error: both learned "per-hospital occupancy thresholds", and their rules differ only where no test value falls. But the LLMs ran in Cursor with the repo open, where `_score_labels_only.csv` (test labels) also sits.

**Claude:** genuine match, but no spread, so it's one result not two; the protocol can't prove the labels were not read. **Codex:** suspicious, check raw files before treating as independent corroboration.

**Options offered:** A) keep, state plainly that both converged on the same rule and the labels file was in the workspace (recommended); B) redo direct-LLM prediction cleanly in the Claude/ChatGPT apps with only the two CSVs uploaded; C) leave as is.

**Nicole's question (verbatim, 22:52):**

> I'm not sure if they were actually ran on the exact same files. But what are you saying? You gave them the exact same files and they scored the same? So is that good or bad? Like, is that what we were supposed to get? I don't even see how this is a point.

(Claude clarified: same input files is expected and fine; the point is that all 170 individual yes/no answers are identical, not just the score; that's not bad in itself, it just means the 2-LLM comparison at this stage shows agreement, not two independent results; only real risk is the test-answer file sitting in the same folder.)

**Nicole's decision (verbatim, 22:53):**

> I think it's okay. We're just observing something, and we're observing that both LLMs use the same kind of prediction, and we're the exact same. So my human judgment is to just treat it as that.

**Outcome:** report it as an observation: both LLMs converged on the same per-hospital threshold rule and produced identical predictions (one shared result, 0.932). No redo.

## Decision 5: What limits do we admit on the Verification slide?

**Facts (checked):** test = 10 nights (Oct 17-26), all one season; no confidence interval (Claude's night-resampling estimate: about 0.87-0.97); 4 of the model's 10 mistakes are nights where 08:00 occupancy was exactly 100% (labelled "not overcrowded" because the rule is >100) - found by Claude in the comparison, neither LLM's review reported it; changing the cutoff to >95 or >105 barely moves the score (0.927 / 0.916, Claude's earlier check).

**Claude:** state small test + one season, add a confidence interval, show label-cutoff sensitivity. **Codex:** same on small test/no uncertainty; did not look at cutoff.

**Options offered:** A) all three on the slide (recommended); B) only 1 (small test, one season) and 2 (no error range); C) skip limits.

**Nicole's decision (verbatim, 2026-12-15 23:01 Toronto):**

> I think only 1 and 2. That's my human judgment. I think 3 is a little bit over-engineering. It's a little bit much and nitpicky. We chose our scope and that's it. Changing the scope at this point would change most of the tests and comparisons.

**Outcome:** Option B. Slide limits = small test (10 October nights, one season) + no error range (about 0.87-0.97 by resampling nights). The exactly-100% finding stays in the log only (Nicole overrode Claude's recommendation: label definition is fixed project scope).

## Summary of verification-stage human judgment

| # | Issue | Claude | Codex | Nicole decided | Change |
|---|---|---|---|---|---|
| 1 | Per-ER "weak/perfect" scores | misread | 1.0s uninformative | Reword | Per-ER table: mistakes/10 + overcrowded nights; "mistakes spread across 8 ERs, 1-2 each" |
| 2 | "Usual answer" rule 0.915 | add it | missed | Add as extra (not replacement) | New baseline row next to persistence |
| 3 | Test used to pick plan | be transparent | "can't rule out" | Re-justify with CV, keep history | CV re-check (no test): Claude plan 0.911-0.913 vs ChatGPT 0.896-0.903, same choice; cell 19 reworded |
| 4 | Identical direct-LLM files | one result, not two | suspicious | Observation only | One sentence: both LLMs used same rule, identical predictions |
| 5 | Limits on slide | 3 points | 2 points | Only small test + no error range | Slide "limits" line; exactly-100% kept in log only |

## Changes applied to the repo (Nicole chose "Apply notebook changes now", 2026-12-15 23:01 Toronto)

Branch `nicole-final-colab` (draft PR #10). Notebook re-run top to bottom; all existing numbers unchanged (test 0.9233, improvement table, CV 0.9112 ± 0.0503).

- `notebooks/COMP333_Final_Pipeline.ipynb`
  - Stage 3 markdown (Decision 3): plan choice justified on validation/CV only; one "history" line says test 0.862 was looked at first and the no-test re-check gives the same choice.
  - New code cell after the persistence cell (Decision 3): CV of both LLM plans, 0 test rows. ChatGPT 0.8964 / 0.9028, Claude 0.9112 / 0.9131.
  - Persistence cell + comparison table (Decision 2): new "Usual-answer rule (hospital majority)" row, test 0.9150 (validation 0.9357), added next to existing rows.
  - Interpretation under the comparison (Decisions 2 + 4): usual-answer note; identical LLM files reported as an observation.
  - New 4.2b "Mistakes per hospital" (Decision 1): table of nights / overcrowded nights / mistakes; "10 mistakes across 8 of 17 hospitals, 1-2 each".
  - New 4.3b night-resampling error range (Decision 5): 0.87-0.97.
  - New "Limits of this verification" under the summary (Decision 5): small test / one season; no exact error range.
- `results/verification.md` (Decision 1): correction paragraph under the per-hospital table (original text kept above it).
- `prompts/verification/`: this log (prompt, both LLM answers, comparison, human judgment, check scripts + outputs).
