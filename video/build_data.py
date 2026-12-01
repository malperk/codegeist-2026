"""Generate the video's data files from the benchmark results, so every number on screen is traceable.

  python3 build_data.py
writes src/data/checks.json (scene 4) and src/data/scoreboard.json (scene 7).
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "src" / "data"


def load(path: str) -> list[dict]:
    return [json.loads(l) for l in open(ROOT / path)]


def board(rows: list[dict]) -> dict:
    cases = [r for r in rows if r["score"]["kind"] == "case"]
    ctr = [r for r in rows if r["score"]["kind"] != "case"]
    return {"cases": len(cases), "exact": sum(r["score"]["exact_match"] for r in cases),
            "confident": sum(r["score"]["confident"] for r in cases),
            "confidentWrong": sum(r["score"]["confident_wrong"] for r in cases),
            "controls": len(ctr), "falseConfidence": sum(r["score"]["false_confidence"] for r in ctr)}


run2 = load("benchmark/results/run2/run-2.jsonl")
case = next(r for r in run2 if r["case_id"] == "LANG-D4J-45")
checks = [{"result": c["result"], "seconds": c["seconds"],
           "line": next((l.strip() for l in c["output"].splitlines() if "error:" in l or l.startswith("FAILURE")), ""),
           } for c in case["record"]["checks"]]
(OUT / "checks.json").write_text(json.dumps({"case": "LANG-D4J-45", "issue": case["issue"], "checks": checks,
                                             "source": "benchmark/results/run2/run-2.jsonl"}, indent=1))
closure_rows = load("benchmark/closure/results/heldout/heldout-run-1.jsonl")
closure = board(closure_rows)
# Valid test = the bisection ran past validation (the test failed on the reported revision and passed
# on the fix); matches "9/24" in the Closure results file.
closure["validTests"] = sum(1 for r in closure_rows if r["score"]["kind"] == "case"
                            and (r["record"].get("result") or {}).get("runs", 0) > 2)
run2_board = board(run2)
# Label audit (post hoc): verdicts are written in benchmark/label_audit/README.md; the counts here are
# derived from audit.json with the same rule: the label is wrong when the answer is a pass-to-fail
# transition and the test passes on the label or already fails before it.
audit = json.load(open(ROOT / "benchmark/label_audit/audit.json"))
def verdict(e):
    b = {k: v["result"] for k, v in e["behaviour"].items()}
    if b["before answer"] == "FAIL":
        return "label right"
    if b["answer"] == "FAIL" and b["before answer"] == "PASS" and (b["label"] == "PASS" or b["before label"] == "FAIL"):
        return "label wrong"
    return "undecided"
verdicts = {e["case"]: verdict(e) for e in audit}
wrong_labels = sum(1 for c, v in verdicts.items() if c.startswith("CLOSURE") and v == "label wrong")
closure_audited = {"exact": closure["exact"] + wrong_labels, "confident": closure["confident"]}
sb = {"run1": board(load("benchmark/results/heldout/heldout-run-1.jsonl")), "run2": run2_board,
      "closure": closure, "closureAudited": closure_audited, "verdicts": verdicts,
      "sources": ["benchmark/results/heldout/heldout-run-1.jsonl", "benchmark/results/run2/run-2.jsonl",
                  "benchmark/closure/results/heldout/heldout-run-1.jsonl", "benchmark/label_audit/audit.json"]}
(OUT / "scoreboard.json").write_text(json.dumps(sb, indent=1))
print(json.dumps(checks, indent=1)); print(sb)
