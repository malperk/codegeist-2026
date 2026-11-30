"""Label audit: re-examine the benchmark's bug-inducing-commit labels where Bug Origin was confident
and disagreed with them. See README.md in this folder for the criteria and the verdicts.

For each audited case:
1. behaviour: a symptom-only test written from the report's exact input (tests/<case>/) runs on
   the reported revision, the fixed commit, Bug Origin's answer and the commit before it, the
   labelled commit and the commit before it;
2. code: `git blame` on the fixed commit's parent, over the lines the fix changes, lists the
   commits that last touched them, and the fix commit's message is printed.

Usage (from the repository root, Docker running): python3 benchmark/label_audit/audit.py
Writes benchmark/label_audit/audit.json.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness"))
from run_test import run  # noqa: E402

HERE = Path(__file__).resolve().parent
GITS = {"closure": str(ROOT / ".cache/closure-compiler.git"), "lang": str(ROOT / ".cache/commons-lang.git")}
CLOSURE_TEST = "com.google.javascript.jscomp.CompilerBugOriginTest::testAlt"
LANG_TEST = "org.apache.commons.lang3.text.StrBuilderBugOriginTest::testAlt"

# Every confident answer that disagreed with its label in a published run.
AUDITED = [
    ("CLOSURE-D4J-33", "closure", "benchmark/closure/results/heldout/heldout-run-1.jsonl"),
    ("CLOSURE-D4J-74", "closure", "benchmark/closure/results/heldout/heldout-run-1.jsonl"),
    ("CLOSURE-D4J-80", "closure", "benchmark/closure/results/heldout/heldout-run-1.jsonl"),
    ("CLOSURE-D4J-120", "closure", "benchmark/closure/results/heldout/heldout-run-1.jsonl"),
    ("LANG-D4J-47", "lang", "benchmark/results/run2/run-2.jsonl"),
]


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "--git-dir", GITS[repo], *args], capture_output=True, text=True).stdout.strip()


def case_row(case_id: str) -> dict:
    path = ROOT / ("benchmark/closure/cases.csv" if case_id.startswith("CLOSURE") else "benchmark/cases.csv")
    return next(r for r in csv.DictReader(open(path)) if r["case_id"] == case_id)


def answer_of(case_id: str, results: str) -> dict:
    for line in open(ROOT / results):
        r = json.loads(line)
        if r["case_id"] == case_id:
            return r["record"]["result"]
    raise KeyError(case_id)


def blame_fix(repo: str, fix: str) -> dict[str, int]:
    """Commits that last touched the lines a fix changes (for pure additions: the two lines around)."""
    diff = git(repo, "show", "-U0", "--format=", fix, "--", "src")
    counts: dict[str, int] = {}
    path = None
    for line in diff.splitlines():
        if line.startswith("--- a/"):
            path = line[6:]
        elif line.startswith("--- /dev/null"):
            path = None
        m = re.match(r"@@ -(\d+)(?:,(\d+))? ", line)
        if m and path and "/test/" not in path:
            start, n = int(m.group(1)), int(m.group(2) or 1)
            lo, hi = (start, start + n - 1) if n else (max(start, 1), start + 1)
            out = git(repo, "blame", "-l", "-s", "-L", f"{lo},{hi}", f"{fix}^", "--", path)
            for b in out.splitlines():
                sha = b.split()[0].lstrip("^")
                counts[sha] = counts.get(sha, 0) + 1
    return counts


def main() -> None:
    report = []
    for case_id, repo, results in AUDITED:
        row, ans = case_row(case_id), answer_of(case_id, results)
        label = row["bug_inducing_commit"]
        points = {
            "reported": row["buggy_commit"], "fixed": row["fixed_commit"],
            "answer": ans["answer"], "before answer": ans["previous_commit"],
            "label": label, "before label": git(repo, "rev-parse", f"{label}^") or None,
        }
        test = CLOSURE_TEST if repo == "closure" else LANG_TEST
        tests = str(HERE / "tests" / case_id)

        def go(item):
            name, sha = item
            if not sha:
                return name, None, "no such commit"
            o = run(GITS[repo], sha, test, tests)
            fail = next((l for l in o.get("log_tail", "").splitlines() if l.startswith("FAILURE")), "")
            return name, o["result"], fail.split(": ", 1)[-1][:300]

        with ThreadPoolExecutor(4) as ex:
            behaviour = {n: {"commit": points[n], "result": r, "failure": f}
                         for n, r, f in ex.map(go, points.items())}
        blame = blame_fix(repo, row["fixed_commit"])
        full = {git(repo, "rev-parse", s): c for s, c in blame.items()}
        entry = {
            "case": case_id, "confidence": ans["confidence"],
            "fix_subject": git(repo, "log", "-1", "--format=%s", row["fixed_commit"]),
            "answer_subject": git(repo, "log", "-1", "--format=%ad %s", "--date=short", ans["answer"]),
            "label_subject": git(repo, "log", "-1", "--format=%ad %s", "--date=short", label),
            "behaviour": behaviour,
            "fix_lines_last_touched_by": {git(repo, "log", "-1", "--format=%h %ad %s", "--date=short", s)[:100]: c
                                          for s, c in sorted(full.items(), key=lambda x: -x[1])},
            "fix_touches_answer_lines": full.get(git(repo, "rev-parse", ans["answer"]), 0),
            "fix_touches_label_lines": full.get(git(repo, "rev-parse", label), 0),
        }
        report.append(entry)
        print(json.dumps(entry, indent=1), flush=True)
    (HERE / "audit.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
