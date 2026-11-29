# Closure Compiler held-out run 1 (2026-11-29): results, misses included

Version under test: git tag `closure-heldout-1` (see `../HELDOUT-VERSION.md`). Nothing was changed
during the run. All 33 runs (24 held-out cases, 9 fresh controls) were zero-touch; no silent
platform failure occurred, so no retry was used. Raw records: `heldout-run-1.jsonl`.

**Short version:** on this second, unrelated codebase Bug Origin is much weaker than on Commons
Lang. It abstains on most bugs, which is correct when it cannot reproduce them. But its
confident answers were wrong more often than right, and that is the result we report.

## Headline (95% Wilson intervals; samples are small)

| Metric | Closure held-out | Commons Lang held-out run 1, for comparison |
|---|---|---|
| Exact bug-inducing commit | **3/24 = 13%** (4-31%) | 6/18 = 33% |
| Precision when confident | **3/7 = 43%** (16-75%) | 6/6 |
| Confident wrong answers | **4/24** | 0/18 |
| A test that fails on the reported revision | 15/24 | - |
| ... and also passes on the fixed commit (valid) | 9/24 | 11/18 |
| False confidence on controls | **2/9 = 22%** (6-55%) | 2/9 |

## Where the 24 cases went

| Outcome | Cases |
|---|---|
| exact (high or medium) | 3: CLOSURE-D4J-27 (medium), 85 (high), 128 (high) |
| **confident wrong** | 4: CLOSURE-D4J-33, 74, 80, 120 (all high) |
| agent could not write a failing test in 3 checks | 9: CLOSURE-D4J-2, 8, 31, 65, 73, 76, 82, 99, 121 |
| test also failed on the fixed commit (invalid) | 6: CLOSURE-D4J-21, 48, 60, 62, 91, 113 |
| test fails at the first commit with code | 2: CLOSURE-D4J-68, 131 |

## The confident misses: the test is valid at the ends, not across history
All four confident misses share one cause:
- The agent's test separates the reported revision from the fixed commit correctly, so it is
  valid where it was checked.
- It does not detect the same bug on older revisions, because what it looks for (an output
  fragment or a message text) changed over the years.
- **CLOSURE-D4J-74:**
  - The test looks for the wrong output fragment.
  - Before "Use !0 and !1 for true and false" (2011-02), the compiler printed booleans differently,
    so the fragment could not appear and the test "passed" although the bug was there.
  - The real origin is the initial commit (a structural miss declared in advance).
  - The same test also passed on the planted wrong fix, so the WRONGFIX-D4J-74 control failed too.
- **CLOSURE-D4J-33:**
  - The test checks one warning text.
  - The bug existed in May 2011 with a different message. The text first appears with a
    type-system change in March 2012, which became the answer.
- **CLOSURE-D4J-80:**
  - The test catches a crash from September 2010 on, four months before the real origin.
  - Either a different crash, or a short fix window like the one in dev case CLOSURE-D4J-92.
- **CLOSURE-D4J-120:**
  - The test asserts that "a!==a" does not appear.
  - That fragment appears from November 2009 for other reasons, so the answer is a commit a week
    after the initial import.

Confidence "high" means "the test passes on the commit before". That is only as good as the test's
ability to see the bug on old revisions. On Commons Lang, whose tests call one method and check
its return value, this held. On Closure, whose tests read compiler output text, it often did not.

## Controls (9)

| Control | Outcome |
|---|---|
| CCTRL-NAB-750, 565, 604, 110 | abstain (declined or no failing test) |
| CCTRL-NAB-912 | abstain (test fails at the first commit) |
| **CCTRL-NAB-1180** | **high (false)**: the agent reproduced a type-mismatch warning that the maintainers closed as invalid. The archive hides who commented, so there is no maintainer signal to weigh (declared in advance as a handicap). |
| **CCTRL-WRONGFIX-CLOSURE-D4J-74** | **high (false)**: same test as above; it cannot see the bug in the middle of history |
| CCTRL-WRONGFIX-CLOSURE-D4J-91, 73 | abstain (genuine: the test fails on the planted fix) |

## What we learned
1. **The method carries over to a second codebase; its confidence calibration does not, yet.**
   - The harness built every Closure revision we sampled, from 2009 to 2013.
   - The agent reproduced 15/24 bugs on the reported revision.
   - With a good test, the bisection is exact. In 2 of the 3 exact answers the test passes on the
     commit before and fails from it on. In the third (medium) the code under test is new in that
     commit.
2. **The weak point is the test as an oracle across history, not the search.**
   - A failing test at the reported revision is not enough.
   - The test must also recognise the bug on older code, and text-matching tests often do not.
3. **What we would try next (not claimed, decided after seeing these results):**
   - Before answering "high", replay the agent's test on the claimed origin and on a few older
     commits, with a second, independently written test. Downgrade when the two disagree.
   - Prefer semantic checks (an exception, a type, a property of the parse tree) over output text.
