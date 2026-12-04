# Bug Origin: every claim, with the evidence one click away

Bug Origin is a Forge app for Jira. Its Rovo agent reads a bug report, writes a JUnit test that
reproduces the bug, and checks the test on the revision the bug was reported against. A runner
on Google Cloud Run then bisects the project's git history with that test to find the commit
that introduced the bug. The answer is posted on the issue with a confidence level. When the
evidence does not single out one commit, the app abstains instead of guessing.

How to try it yourself: [JUDGES.md](JUDGES.md).

Links point to files in this repository. Numbers come with 95% Wilson intervals in the linked
result files; the samples are small, so read them as ranges.

## What it does

| Claim | Evidence |
|---|---|
| It works on real bug reports from real projects: Apache Commons Lang (Apache Jira) and Google Closure Compiler (Google Code archive). | [benchmark/cases.csv](benchmark/cases.csv), [benchmark/closure/cases.csv](benchmark/closure/cases.csv) |
| Every benchmark case ran end to end with zero human touches. A mirrored issue starts the agent; the agent writes and checks a test; the runner bisects; the answer is posted. | `human_touches` in every line of [Lang run 1](benchmark/results/heldout/heldout-run-1.jsonl), [Lang run 2](benchmark/results/run2/run-2.jsonl) and [Closure run 1](benchmark/closure/results/heldout/heldout-run-1.jsonl) |
| The agent's test is checked before any search. It must fail on the reported revision, enforced in code, not in the prompt; the benchmark also requires it to pass on the fixed commit. | `checkTest` and `startBisect` in [app/src/index.js](app/src/index.js); validation at the top of `bisect` in [harness/bisect_bic.py](harness/bisect_bic.py) |
| The confidence levels have a published definition. **High:** the test passes on the commit before. **Medium:** the code under test was born in that commit. **Low:** a lower bound only. **Abstain:** no answer. | docstrings of `bisect` and `born_or_moved` in [harness/bisect_bic.py](harness/bisect_bic.py) |
| The search handles real history. It skips commits that do not build, walks back over islands where the test cannot compile, and checks for break-fix-break histories. A property test on simulated histories finds 0 confident wrong answers in 1000 (the earlier version gave 14 in 500). | [harness/test_bisect.py](harness/test_bisect.py) |
| Each test runs in a container with no network, built from the commit itself. | `docker run --network none` in [harness/run_test.py](harness/run_test.py) |
| The runner accepts only calls signed by Atlassian for this app (Forge Invocation Token), so there is no shared secret. | `authorised` in [runner/server.py](runner/server.py) |

## How well it works (pre-registered, misses published)

| Claim | Evidence |
|---|---|
| The benchmark was committed before any run: cases from published research (Fonte, ICSE'23; Defects4J), a seeded dev/held-out split, and controls. | Lang: commit `73a253b` ([BENCHMARK.md](benchmark/BENCHMARK.md)); Closure: commit `b3db679` ([closure/BENCHMARK.md](benchmark/closure/BENCHMARK.md)) |
| The version under test was frozen with a git tag before each held-out run. | tags `heldout-run-1`, `run-2`, `closure-heldout-1`; [HELDOUT-VERSION.md](benchmark/results/HELDOUT-VERSION.md), [closure HELDOUT-VERSION.md](benchmark/closure/results/HELDOUT-VERSION.md) |
| **Commons Lang, held-out run 1:** 6/18 exact, precision when confident 6/6, 0 confident wrong; 2/9 false confidence on controls. | [RESULTS-heldout-run-1.md](benchmark/results/heldout/RESULTS-heldout-run-1.md) |
| **Commons Lang, run 2:** a re-run on the same 18 cases after fixing published misses, so not a fresh held-out result. 12/18 exact, precision 12/13, 1 confident wrong; 1/9 false confidence on fresh controls. | [RESULTS-run-2.md](benchmark/results/run2/RESULTS-run-2.md) |
| **Closure Compiler, held-out run 1** (second, unrelated codebase): 3/24 exact and precision 3/7 against the pre-registered labels. | [RESULTS-heldout-run-1.md (Closure)](benchmark/closure/results/heldout/RESULTS-heldout-run-1.md) |
| **Label audit, post hoc:** three of the four Closure answers that disagreed with their labels are label errors. With the audit, Closure is 6/24 exact with precision 6/7. The audit also confirmed a Lang label against us. | [benchmark/label_audit/](benchmark/label_audit/README.md), reproducible with `audit.py` |
| Misses are published with their causes, and fixes are recorded per round. | "misses" sections of each results file; dev logs [Lang](benchmark/results/dev-runs/LOG.md), [Closure](benchmark/closure/results/dev-runs/LOG.md) |
| Planted wrong fixes are blocked. A control claims a "fix" that still contains the bug; a valid test fails there, so Bug Origin must not answer. 8 of 9 such controls across the three runs were blocked. The ninth (Closure) was built from a label that the audit found wrong: the planted commit has no bug, and the answer was right. | controls tables in the three results files |
| It declines reports that maintainers closed as "not a bug" (declined, or no failing test written): 4 of 6 in Lang run 1, 5 of 6 in Lang run 2, 5 of 6 on Closure, where the archive hides who commented. | same |

## Where it is weak (stated, not hidden)
- **Test writing:**
  - Closure: the agent produced a valid failing test for only 9 of 24 reports.
  - Lang: 11 of 18 in run 1, 16 of 18 in run 2.
- **Narrow fix windows:** a bug that is fixed for 1-3 commits and then re-introduced can be
  stepped over. This was declared before the Closure run.
- **Codebases:** the runner builds Commons Lang and Closure Compiler. A new codebase needs a
  build recipe (see `CODEBASES` in [app/src/codebases.js](app/src/codebases.js) and
  [harness/run_test.py](harness/run_test.py)).

## Judging criteria

| Criterion | Where to look |
|---|---|
| Technological implementation | A Rovo agent with three actions, an event queue consumer, a Forge remote to Cloud Run, Forge Invocation Token checks, UI Kit views, and a reproducible bisection harness with a property test. |
| Design | The project page adds four real sample reports in one click. The issue panel shows the agent's test, the bisection and the answer with its evidence. See [JUDGES.md](JUDGES.md). |
| Potential impact | Finding where a regression came from is manual `git bisect` work today. The results above show how often Bug Origin gets it right and when it declines. |
| Innovation | The agent may only produce a test, and the test is the only evidence the app accepts. Confidence follows a published rule, not the language model. The benchmark labels were audited and corrected with the tool's own method. |
| Presentation | Demo video (4:06), built around one continuous live screen recording in Jira Cloud: https://youtu.be/UIikLBClhDk |
