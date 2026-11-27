"""Upper bound on the Closure dev cases: bisect with the developer's own (trigger) test.

Usage: python3 oracle_closure.py > ../benchmark/closure/results/oracle-dev.json
"""

import csv
import json
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bisect_bic import bisect
from minimal_test import minimal
from selfcheck_closure import GIT, ROOT, TRIGGER, git


def one(case: dict) -> dict:
    text = urllib.request.urlopen(TRIGGER.format(case["case_id"].rsplit("-", 1)[1])).read().decode()
    test = [l[4:].strip() for l in text.splitlines() if l.startswith("--- ")][0]
    cls, method = test.split("::")
    d = tempfile.mkdtemp(prefix="mintest-")
    p = Path(d) / "src/test/java" / (cls.replace(".", "/") + ".java")
    p.parent.mkdir(parents=True)
    p.write_text(minimal(git("show", f"{case['fixed_commit']}:test/{cls.replace('.', '/')}.java"), method))
    r = bisect(GIT, case["buggy_commit"], case["fixed_commit"], test, d, workers=2)
    r.update(case_id=case["case_id"], issue=case["issue"], expected=case["bug_inducing_commit"],
             exact_match=r["answer"] == case["bug_inducing_commit"])
    return r


def main() -> None:
    dev = {r["case_id"] for r in csv.DictReader(open(ROOT / "benchmark/closure/split.csv")) if r["set"] == "dev"}
    cases = [c for c in csv.DictReader(open(ROOT / "benchmark/closure/cases.csv")) if c["case_id"] in dev]
    with ThreadPoolExecutor(3) as pool:
        out = list(pool.map(one, cases))
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
