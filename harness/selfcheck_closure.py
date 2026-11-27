"""Harness self-check for Closure Compiler dev cases, with the developers' own tests.

Same four runs as selfcheck.py (Commons Lang): the Defects4J trigger test, cut to one method,
must FAIL on the buggy commit, PASS on the fixed one, FAIL on the bug-inducing commit and PASS
(or not compile) on its parent. Dev cases only; no agent involved.

Usage: python3 selfcheck_closure.py > ../benchmark/closure/results/selfcheck-dev.json
"""

import csv
import json
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from minimal_test import minimal
from run_test import run

ROOT = Path(__file__).resolve().parent.parent
GIT = str(ROOT / ".cache" / "closure-compiler.git")
TRIGGER = "https://raw.githubusercontent.com/rjust/defects4j/master/framework/projects/Closure/trigger_tests/{}"


def git(*a: str) -> str:
    return subprocess.run(["git", "--git-dir", GIT, *a], capture_output=True, text=True, check=True).stdout


def check(case: dict) -> dict:
    bug_id = case["case_id"].rsplit("-", 1)[1]
    text = urllib.request.urlopen(TRIGGER.format(bug_id)).read().decode()
    test = [l[4:].strip() for l in text.splitlines() if l.startswith("--- ")][0]
    cls, method = test.split("::")
    src = git("show", f"{case['fixed_commit']}:test/{cls.replace('.', '/')}.java")
    d = tempfile.mkdtemp(prefix="mintest-")
    path = Path(d) / "src/test/java" / (cls.replace(".", "/") + ".java")
    path.parent.mkdir(parents=True)
    path.write_text(minimal(src, method))
    bic = case["bug_inducing_commit"]
    commits = {"buggy": case["buggy_commit"], "fixed": case["fixed_commit"], "bic": bic,
               "bic_parent": git("rev-parse", bic + "^").strip()}
    runs = {k: run(GIT, c, test, d) for k, c in commits.items()}
    expect = {"buggy": {"FAIL"}, "fixed": {"PASS"}, "bic": {"FAIL"}, "bic_parent": {"PASS", "NOCOMPILE"}}
    return {"case_id": case["case_id"], "issue": case["issue"], "test": test,
            "results": {k: v["result"] for k, v in runs.items()},
            "seconds": {k: v.get("seconds") for k, v in runs.items()},
            "as_expected": {k: runs[k]["result"] in expect[k] for k in expect},
            "errors": {k: (v.get("log_tail") or v.get("reason", ""))[-600:] for k, v in runs.items()
                       if v["result"] in ("ERROR", "NOCOMPILE")}}


def main() -> None:
    dev = {r["case_id"] for r in csv.DictReader(open(ROOT / "benchmark/closure/split.csv")) if r["set"] == "dev"}
    cases = [c for c in csv.DictReader(open(ROOT / "benchmark/closure/cases.csv")) if c["case_id"] in dev]
    with ThreadPoolExecutor(4) as pool:
        out = list(pool.map(check, cases))
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
