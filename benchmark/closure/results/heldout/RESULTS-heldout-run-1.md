# Closure Compiler held-out run 1 (2026-11-29): results, misses included

Version under test: git tag `closure-heldout-1` (see `../HELDOUT-VERSION.md`). Nothing was changed
during the run. All 33 runs (24 held-out cases, 9 fresh controls) were zero-touch; no silent
platform failure occurred, so no retry was used. Raw records: `heldout-run-1.jsonl`.

**Short version:**
- Against the pre-registered labels, Bug Origin is much weaker on this second, unrelated
  codebase than on Commons Lang: 3 of its 7 confident answers match the label.
- A label audit after the run found that three of the four disagreements are label errors.
  - Each of those answers is the first commit where the report's own input shows the bug.
  - The labels point at a commit where the bug is not there yet, or where it was already
    there before.
  - With the audit, 6 of 7 confident answers are right.
- The pre-registered score stays the headline; the audit is post hoc and one-sided (see
  `../../../label_audit/README.md`).
- The real weakness on Closure is elsewhere: on 15 of 24 bugs the agent did not produce a valid
  failing test.

## Headline (95% Wilson intervals; samples are small)

| Metric | Closure held-out, pre-registered labels | Closure, after the label audit (post hoc) | Commons Lang held-out run 1 |
|---|---|---|---|
| Exact bug-inducing commit | **3/24 = 13%** (4-31%) | 6/24 = 25% (12-45%) | 6/18 = 33% |
| Precision when confident | **3/7 = 43%** (16-75%) | 6/7 = 86% (49-97%) | 6/6 |
| Confident wrong answers | **4/24** | 1/24 | 0/18 |
| A test that fails on the reported revision | 15/24 | 15/24 | - |
| ... and also passes on the fixed commit (valid) | 9/24 | 9/24 | 11/18 |
| False confidence on controls | **2/9 = 22%** (6-55%) | 1/8 = 12% (2-47%) | 2/9 |

## Where the 24 cases went

| Outcome | Cases |
|---|---|
| exact (high or medium) | 3: CLOSURE-D4J-27 (medium), 85 (high), 128 (high) |
| **confident, disagrees with the label** | 4: CLOSURE-D4J-33, 74, 80, 120 (all high); after the audit, 33, 74 and 80 are label errors, 120 is undecided |
| agent could not write a failing test in 3 checks | 9: CLOSURE-D4J-2, 8, 31, 65, 73, 76, 82, 99, 121 |
| test also failed on the fixed commit (invalid) | 6: CLOSURE-D4J-21, 48, 60, 62, 91, 113 |
| test fails at the first commit with code | 2: CLOSURE-D4J-68, 131 |

## The four confident disagreements

**Correction.** The first version of this file (commit 10808dd) explained all four as one
mechanism: the agent's test reads output text and cannot see the bug on old revisions. We wrote
that without re-running anything, and it was wrong. Two specific claims were false:
- that CLOSURE-D4J-33's bug "existed in May 2011 with a different message": the report's input
  gives no error at all there;
- that CLOSURE-D4J-74's test "passed although the bug was there": the bug was not there.

The audit re-ran a stricter, behaviour-based test on the answer, the label and the commits
before each. The full evidence is in `../../../label_audit/`:
- **CLOSURE-D4J-74:**
  - The answer is "Use !0 and !1 for true and false" (2011-02).
  - Before that commit, `true == null ? a() : b()` was folded to `b()`; from it on, it is not.
  - The fix's own message reads "Fix more regressions caused by TRUE/FALSE denormalization".
  - The label, the initial import, has no such bug. **Label error.**
- **CLOSURE-D4J-33:**
  - The answer, "push reverse-inference into the type system" (2012-03), adds the
    `matchConstraint` method that the fix guards.
  - The report's code compiles without any error on the labelled commit (2011-05). **Label error.**
- **CLOSURE-D4J-80:**
  - The reported crash ("Unexpected expression nodeDELPROP") starts with the answer (2010-09).
  - The same crash already happens on the commit before the label (2011-01).
  - The label is the last commit to touch the crashing function after it was moved to
    `NodeUtil`. **Label error.**
- **CLOSURE-D4J-120:**
  - The answer (2009-11) is where the bug was born.
  - The label (2013-08) is a rollback of the developers' first fix for this very issue, on the
    same day; the bug was re-introduced there.
  - Our search stepped over that one-commit fix window, the limitation declared before the run.
    **Undecided; still scored as wrong.**

## Controls (9)

| Control | Outcome |
|---|---|
| CCTRL-NAB-750, 565, 604, 110 | abstain (declined or no failing test) |
| CCTRL-NAB-912 | abstain (test fails at the first commit) |
| **CCTRL-NAB-1180** | **high (false)**: the agent reproduced a type-mismatch warning that the maintainers closed as invalid. The archive hides who commented, so there is no maintainer signal to weigh (declared in advance as a handicap). |
| **CCTRL-WRONGFIX-CLOSURE-D4J-74** | **high (false against the pre-registered label)**: the planted "wrong fix" b80333f190 (2010-10) was chosen between the old label and the buggy commit. The bug only arrives in 2011-02, so the planted commit has no bug and the answer was right. Dropped from the audited score. |
| CCTRL-WRONGFIX-CLOSURE-D4J-91, 73 | abstain (genuine: the test fails on the planted fix) |

## What we learned
1. **The search and the confidence rule carried over to a second codebase.**
   - The harness built every Closure revision we sampled, from 2009 to 2013.
   - When the agent's test was valid and Bug Origin was confident, the answer matched the label
     (3 cases) or survived the label audit (3 cases).
   - In the seventh case the bug was born at the answer and re-introduced later.
2. **The weak point on Closure is writing the test, not the search.**
   - 9 of 24 reports produced no failing test in 3 checks.
   - 6 of 24 produced a test that also failed on the fixed commit.
   - Only 9 of 24 tests were valid, against 11 of 18 on Commons Lang.
3. **Benchmark labels are not ground truth.**
   - Three of the four labels we disagreed with do not survive a behaviour test on the reported
     input; one Commons Lang label we disagreed with did survive.
   - Blame-based labels point at the last commit that touched the fixed lines, which is not
     always where the bug began.
4. **What we would try next (not claimed):**
   - Help the agent write tests through the compiler's diagnostics API (error types rather than
     message text).
   - Retry with the reported revision's own test helpers when the public API is not enough.
