# Bug Origin

**A Rovo agent for Jira that turns a bug report into a failing test, then bisects the project's
history to find the commit that introduced the bug, with the evidence and a confidence it has to
earn.**

Atlassian Codegeist 2026 entry: Apps for Software Teams, Best Agents (Rovo).

- **Try it:** [JUDGES.md](JUDGES.md). Install, add four real bug reports in one click, and get an
  answer in about two minutes.
- **Every claim, with its evidence:** [CLAIMS.md](CLAIMS.md).
- **Demo video (4:06, live in Jira):** https://youtu.be/UIikLBClhDk

## How it works

```
Jira bug ──► Rovo agent (Forge) ──► check-test: run the test on the reported revision ─┐
   ▲            reads the report,        (Cloud Run, JDK 8 container, no network)      │ FAIL
   │            writes a JUnit test ◄─── NOCOMPILE / PASS: fix and retry (max 3) ◄─────┤
   │                                                                                   ▼
   └── answer + confidence + evidence ◄── bisection over first-parent history ◄── find-bug-origin
       (issue panel and comment)          (4 builds in parallel, skips unbuildable commits)
```

- **Confidence comes from a published rule, not from the model** ([harness/bisect_bic.py](harness/bisect_bic.py)):
  - **high:** the test passes on the commit before;
  - **medium:** the code under test was born in the commit;
  - **low:** a lower bound only;
  - **abstain:** no answer.
- **The app enforces the agent's limits in code** ([app/src/index.js](app/src/index.js)):
  - three test checks per issue;
  - only a checked, failing test can be bisected.

## Results (pre-registered, misses published)

| Benchmark | Exact commit | Right when confident |
|---|---|---|
| Apache Commons Lang, held-out run 1 | 6/18 | 6/6 |
| Commons Lang, run 2 (re-run after fixing published misses) | 12/18 | 12/13 |
| Google Closure Compiler, held-out run 1 | 3/24 | 3/7 (6/7 after a post-hoc [label audit](benchmark/label_audit/README.md)) |

Details, controls and every miss: [CLAIMS.md](CLAIMS.md).

## Repository

| Path | What it is |
|---|---|
| [app/](app/) | The Forge app: Rovo agent and actions, queue consumer, UI Kit issue panel and project page |
| [runner/](runner/) | HTTP front end on Google Cloud Run (Forge Invocation Token checks) |
| [harness/](harness/) | Building old revisions, running one test, the bisection and its property test |
| [benchmark/](benchmark/) | Pre-registered benchmarks, drivers, raw results, the label audit |
| [video/](video/) | The demo video, rendered with Remotion from the recorded data |
| [docs/HACKATHON-NOTES.md](docs/HACKATHON-NOTES.md) | Working notes: rules, environment, plan |

[PRIVACY.md](PRIVACY.md) · [TERMS.md](TERMS.md)
