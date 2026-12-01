"""Build app/src/samples.json: real bug reports that the project page can add to a judge's Jira.

Uses the benchmark driver's mirroring rules: the original summary and description, and only the
comments written before the fix was committed (so no comment reveals the fix). The fixed commit
and the expected answer are never included.

Usage: python3 app/scripts/build_samples.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmark"))
import driver  # noqa: E402

# Cases Bug Origin answered exactly with confidence high in every published run, one Closure case,
# and one report the maintainers closed as invalid (Bug Origin should decline it).
# "expected" (the benchmark's label) is shown to the person on the project page only; the agent
# reads issue fields, never this file.
SAMPLES = ["LANG-D4J-13", "LANG-D4J-6", "CLOSURE-D4J-85", "R2CTRL-NAB-LANG-639"]


# The test the agent wrote for each sample in a published run, so the panel can replay the search
# on a site without Rovo. The agent's own reasoning is not replayed: only its checked test.
RECORDED = {"LANG-D4J-13": "benchmark/results/run2/run-2.jsonl", "LANG-D4J-6": "benchmark/results/run2/run-2.jsonl",
            "CLOSURE-D4J-85": "benchmark/closure/results/heldout/heldout-run-1.jsonl"}


def recorded_test(case_id: str) -> dict | None:
    path = RECORDED.get(case_id)
    if not path:
        return None
    for line in open(ROOT / path):
        r = json.loads(line)
        if r["case_id"] == case_id:
            rec = r["record"]
            return {"testClass": rec["testClass"], "testMethod": rec["testMethod"], "testSource": rec["testSource"],
                    "from": f"{path} ({r['issue']}, {r['created_at'][:10]})"}
    return None


def main() -> None:
    out = []
    for case_id in SAMPLES:
        row = driver.lookup(case_id)
        if case_id.startswith("CLOSURE-"):
            cutoff = driver.datetime.fromisoformat(driver.subprocess.run(
                ["git", "--git-dir", driver.CLOSURE_GIT, "log", "-1", "--format=%cI", row["fixed_commit"]],
                capture_output=True, text=True, check=True).stdout.strip())
            summary, description, _ = driver.closure_text(row["report_url"], cutoff)
            num = row["issue"].rsplit("-", 1)[1]
            out.append({"id": case_id, "repo": "closure-compiler", "revision": row["buggy_commit"],
                        "expected": row["bug_inducing_commit"],
                        "summary": f"[closure-compiler #{num}] {summary}", "description": description,
                        "source": row["report_url"]})
            continue
        fixed = row.get("fixed_commit")
        cutoff = driver.commit_time(fixed) if fixed else None
        summary, description, _ = driver.mirror_text(row["jira_issue"], cutoff)
        revision = row.get("buggy_commit") or row["revision"]
        out.append({"id": case_id, "repo": "commons-lang", "revision": revision,
                    "expected": row.get("bug_inducing_commit") or "decline (closed as not a bug)",
                    "summary": f"[{row['jira_issue']}] {summary}", "description": description,
                    "source": f"https://issues.apache.org/jira/browse/{row['jira_issue']}"})
    for s in out:
        s["recorded"] = recorded_test(s["id"])
    path = ROOT / "app/src/samples.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for s in out:
        print(s["id"], s["revision"][:10], s["summary"][:80], len(s["description"]))


if __name__ == "__main__":
    main()
