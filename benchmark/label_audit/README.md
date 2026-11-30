# Label audit (2026-11-30, after the runs; not pre-registered)

Both benchmarks score Bug Origin against bug-inducing-commit labels from Fonte (ICSE'23), which
come from Wen et al. 2019 or manual labelling. After Closure held-out run 1 we checked every
confident answer that disagreed with its label in a published run: four Closure held-out cases
and one Commons Lang run-2 case. The audit can overturn a label or confirm it, and it did both.

**The pre-registered scores stay the headline.** The audited scores are shown next to them,
clearly marked as post hoc.

## Method
`audit.py` re-runs everything below (`python3 benchmark/label_audit/audit.py` from the repository
root, with Docker running) and writes `audit.json`.

1. **Behaviour:**
   - A symptom-only test is written from the report's exact input (`tests/<case>/`). It is
     written by us, not by the agent.
   - Where the agent's test read output text, ours checks behaviour (a dead branch is gone, no
     comparison of a variable with itself, no crash, no error of any kind) so that changes in
     output format cannot hide the bug.
   - It runs on the reported revision, the fixed commit, Bug Origin's answer and the commit
     before it, and the labelled commit and the commit before it.
2. **Code:**
   - `git blame` on the fixed commit's parent, over the lines the fix changes, shows which
     commits last touched them. This is roughly how blame-based labels are made.
   - The fix commit's message is read.

## Verdict rules (one rule for every case)
- **Label wrong:** the test separates the reported revision (fail) from the fixed commit (pass),
  passes before Bug Origin's answer and fails on it, and contradicts the label: either it passes
  on the labelled commit (the bug is not there yet), or it already fails on the commit before
  the label (the bug is older than the label).
- **Label right, answer wrong:** the test fails before Bug Origin's answer: the bug is older than
  the answer.
- **Undecided:** both the answer and the label are a pass-to-fail transition of the test. The
  case stays scored as wrong.

## Verdicts

| Case | Bug Origin | Label | Behaviour | Code | Verdict |
|---|---|---|---|---|---|
| CLOSURE-D4J-33 | 22784dc96c, 2012-03 "push reverse-inference into the type system" | 091577d500, 2011-05 | passes before the answer, fails on it; **passes on the label** and before it | the fix changes 2 lines, both last touched by **the answer** (it adds `matchConstraint`, which the fix guards) | **label wrong** |
| CLOSURE-D4J-74 | e7ce7f710e, 2011-02 "Use !0 and !1 for true and false" | 6b49cfd902, 2009-11, the initial import | passes before the answer, fails on it; **passes on the label** | the fix message: "Fix more regressions caused by TRUE/FALSE denormalization", the change the answer made | **label wrong** |
| CLOSURE-D4J-80 | a095236ba7, 2010-09 "Store finer grain side-effect information on call nodes" | 711b76ac10, 2011-01 | passes before the answer, fails on it with the reported crash ("Unexpected expression nodeDELPROP"); **the same crash on the commit before the label** | the fix's lines were last touched by the label and by 6a2378d43d, which moved the crashing function into NodeUtil: a blame of moved code | **label wrong** |
| CLOSURE-D4J-120 | 78995bf9e8, 2009-11 "Better variable inlining" | 000ea0f8d6, 2013-08, a rollback | passes before the answer, fails on it; also passes before the label and fails on it | the commit before the label is the developers' first fix for this very issue (1053), rolled back the same day by the labelled commit | **undecided** (the bug was born in 2009 and re-introduced in 2013) |
| LANG-D4J-47 | 32e80fc5e8, 2005-07 "New methods and testing of StrBuilder" | 1ae0107b35, 2004-10 | under the old method names (`appendFixedLengthPad*`) the same NullPointerException **already happens before the answer** and on the label | the fix's 4 lines were last touched by the label | **label right, Bug Origin wrong** (an in-file rename; see `../results/run2/RESULTS-run-2.md`) |

## Effect on the scores

**Closure held-out run 1:**

| Metric | Pre-registered (headline) | After the label audit (post hoc) |
|---|---|---|
| Exact bug-inducing commit | 3/24 = 13% (4-31%) | 6/24 = 25% (12-45%) |
| Precision when confident | 3/7 = 43% (16-75%) | 6/7 = 86% (49-97%) |
| Confident wrong answers | 4/24 | 1/24 (CLOSURE-D4J-120, undecided) |
| False confidence on controls | 2/9 = 22% (6-55%) | 1/8 = 12% (2-47%) |

The control CCTRL-WRONGFIX-CLOSURE-D4J-74 does not count after the audit.
- Its planted "wrong fix" is b80333f190 (2010-10). The control was built from the old label, so
  it assumed the bug was still present there.
- The bug only arrives with e7ce7f710e (2011-02), so the planted commit is a commit without the
  bug, and Bug Origin's high answer was right.
- The control is dropped rather than counted as a success.

**Commons Lang run 2:** unchanged; its one confident miss (LANG-D4J-47) is confirmed.

## Limits of this audit
- **It is one-sided.** We audited only confident answers that disagreed with their label. It can
  only move the score up, except where it confirms a label, as it did for LANG-D4J-47.
- **Agreeing labels were not audited.** The three Closure answers that matched their labels
  (CLOSURE-D4J-27, 85, 128) were not checked. If such a label were wrong, Bug Origin's matching
  answer would be wrong too.
- **Tests and verdicts are ours.** We wrote the audit tests and judged the cases after seeing the
  results. Everything needed to disagree is in `audit.json` and `tests/`.
- **What would settle it:** we would report these labels to the Fonte authors.
