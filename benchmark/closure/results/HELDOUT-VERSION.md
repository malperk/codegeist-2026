# Version under test for the Closure held-out run

Frozen 2026-11-29 after the dev rounds (`dev-runs/LOG.md`) and before any held-out case or
Closure control was run. Nothing changes between this commit and the end of the run.

- Git commit: the commit tagged `closure-heldout-1` (this file is part of it)
- Forge app: Bug Origin, environment development (prompt, conventions and token table as in this commit)
- Runner image: europe-west2-docker.pkg.dev/life-after-code-2026/codegeist/lang-runner:037ed0d
- Bisection workers: 4 (Cloud Run, 4 vCPU, 8 GiB)
- Cases: the 24 held-out cases in `../split.csv`; controls: all 9 in `../controls.csv`
- Protocol: `../BENCHMARK.md`, including the 2026-11-29 amendment (one retry after a silent Rovo failure)
- Trigger: Automation rule "Bug Origin on new bug" on the demo site; no human touch
