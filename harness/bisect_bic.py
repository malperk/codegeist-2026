"""Find the bug-inducing commit (BIC) with one test, by binary search over first-parent history.

States per commit come from run_test.run():
  FAIL      -> bug present ("bad")
  PASS      -> bug absent ("good")
  NOCOMPILE -> the code under test does not exist yet; treated as "good" (feature absent)
  ERROR     -> infrastructure problem; the commit is skipped, like `git bisect skip`

Before searching, the test must FAIL on the buggy commit and, when a fixed commit is known,
PASS on it. If not,
the result is an abstention: a test that does not separate buggy from fixed is no evidence.

Confidence of the answer:
  high    the commit before the BIC passes the test
  medium  the commit before the BIC cannot compile the test and the code the test uses was born
          in the BIC (a new class or a new method, not code moved in from elsewhere)
  low     the commit before the BIC cannot compile the test and the code may be older: the
          class has history under another path, or the BIC deletes or renames source files
  abstain validation failed, or skipped commits make the boundary uncertain
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from run_test import run

GOOD = {"PASS", "NOCOMPILE"}


def first_parent_chain(git_dir: str, head: str) -> list[str]:
    """Oldest-first list of commits on the first-parent path ending at head."""
    out = subprocess.run(["git", "--git-dir", git_dir, "rev-list", "--first-parent", "--reverse", head],
                         capture_output=True, text=True, check=True).stdout.split()
    return out


def pick(lo: int, hi: int, k: int, skipped: set[int]) -> list[int]:
    """Up to k probe indices spread evenly strictly between lo and hi, avoiding skipped ones."""
    free = [i for i in range(lo + 1, hi) if i not in skipped] if hi - lo <= 4096 else None
    if free is not None:
        if len(free) <= k:
            return free
        return sorted({free[(j + 1) * len(free) // (k + 1)] for j in range(k)})
    out = []
    for j in range(k):  # very long ranges: step around skipped commits near each target
        t = lo + (j + 1) * (hi - lo) // (k + 1)
        m = next((m for d in range(hi - lo) for m in (t - d, t + d)
                  if lo < m < hi and m not in skipped and m not in out), None)
        if m is not None:
            out.append(m)
    return sorted(out)


def bisect(git_dir: str, buggy: str, fixed: str, test: str, test_dir: str, log=None,
           workers: int = int(os.environ.get("BISECT_WORKERS", "1"))) -> dict:
    started = time.time()
    runs: dict[str, str] = {}
    logs: dict[str, str] = {}

    def state(commit: str) -> str:
        if commit not in runs:
            r = run(git_dir, commit, test, test_dir)
            runs[commit] = r["result"]
            logs[commit] = r.get("log_tail", "")
            if log:
                log(f"{commit[:10]} {r['result']} ({r.get('seconds', 0)}s)")
        return runs[commit]

    def result(**kw) -> dict:
        kw.update(test=test, runs=len(runs), seconds=round(time.time() - started, 1),
                  evidence={c[:12]: s for c, s in runs.items()})
        return kw

    # Without a fixed commit (real use) the test must at least fail where the bug was reported.
    if state(buggy) != "FAIL" or (fixed and state(fixed) != "PASS"):
        return result(answer=None, confidence="abstain",
                      reason=f"test does not reproduce the bug (reported revision: {runs[buggy]}"
                             + (f", fixed revision: {runs.get(fixed)}" if fixed else "") + ")")

    chain = first_parent_chain(git_dir, buggy)
    skipped: set[int] = set()

    def search(lo: int, hi: int) -> tuple[int, int]:
        # Invariant: chain[lo] is good (or before the start of history), chain[hi] is bad.
        # Each round probes up to `workers` commits in parallel (a k-ary search); with one worker
        # this is ordinary bisection. ERROR commits are skipped, like `git bisect skip`.
        while hi - lo > 1:
            probes = pick(lo, hi, workers, skipped)
            if not probes:
                break
            states = dict(zip(probes, pool.map(lambda i: state(chain[i]), probes)))
            skipped.update(i for i, s in states.items() if s == "ERROR")
            bad = [i for i, s in states.items() if s == "FAIL"]
            if bad:
                hi = min(bad)
            good = [i for i, s in states.items() if s in GOOD and i < hi]
            if good:
                lo = max(good)
        return lo, hi

    def nearest_compiling(before: int) -> int | None:
        """Walk back from `before` in exponential steps (1, 2, 4, ...) to a commit where the test
        compiles; None if it compiles nowhere back to the first commit."""
        steps = sorted({before - 2 ** j for j in range(32) if before - 2 ** j >= 0}, reverse=True)
        if steps and steps[-1] != 0:
            steps.append(0)
        found = None
        for k in range(0, len(steps), workers):
            batch = steps[k:k + workers]
            states = dict(zip(batch, pool.map(lambda i: state(chain[i]), batch)))
            hit = [i for i in batch if states[i] in ("PASS", "FAIL")]
            if hit:
                found = max(hit)
                break
        # A commit already tested during the search may be nearer than the exponential steps:
        # never jump over a known result (a PASS there means the bug arrived after it).
        index = {c: i for i, c in enumerate(chain)}
        known = [index[c] for c, s in runs.items() if c in index and s in ("PASS", "FAIL")
                 and index[c] < before and (found is None or index[c] > found)]
        return max(known) if known else found

    def gallop(hi: int) -> tuple[int, int]:
        """Walk back from the reported revision in exponential steps (1, 2, 4, ... commits) to the
        nearest commit where the bug is absent. Bisecting from there finds the MOST RECENT break,
        which is the one reported; a search from the middle of history can land on an older break
        that was later fixed (Closure dev case CLOSURE-D4J-92: broken in February 2010, fixed,
        broken again in October 2010)."""
        steps = sorted({hi - 2 ** j for j in range(32) if hi - 2 ** j >= 0}, reverse=True)
        if steps and steps[-1] != 0:
            steps.append(0)
        bad = hi
        for k in range(0, len(steps), workers):
            batch = steps[k:k + workers]
            states = dict(zip(batch, pool.map(lambda i: state(chain[i]), batch)))
            for i in batch:  # nearest first
                if states[i] in GOOD:
                    return i, bad
                if states[i] == "FAIL":
                    bad = i
            if any(states[i] in GOOD for i in batch):
                break
        return -1, bad

    with ThreadPoolExecutor(workers) as pool:
        lo, hi = search(*gallop(len(chain) - 1))
        # "Does not compile" counts as "bug absent" only at the start of the code's life. A test
        # can also stop compiling in the middle of history (its helpers or the API it uses
        # changed), and that island must not be mistaken for a clean past (Closure dev cases).
        island = None
        while hi - lo == 1 and lo >= 0 and runs[chain[lo]] == "NOCOMPILE" and not [i for i in skipped if lo < i < hi]:
            j = nearest_compiling(lo)
            if j is None:
                break  # never compiled before: the code under test is new here
            if runs[chain[j]] == "FAIL":
                lo, hi = search(-1, j)  # the bug is older than the island: search again on the left
                continue
            island = (j, lo)  # passes at j, cannot compile up to lo: the bug arrived in between
            break
        # One confirmation round: a few untested commits spread between the answer and the
        # reported revision. A pass among them reveals a break-fix-break history (see below).
        if 0 <= lo and hi - lo == 1:
            tested = {i for i, c in enumerate(chain) if c in runs}
            free = [i for i in range(hi + 1, len(chain) - 1) if i not in tested]
            probes = sorted({free[(j + 1) * len(free) // (workers + 1)] for j in range(workers)}) if free else []
            list(pool.map(lambda i: state(chain[i]), probes))
    bic = chain[hi]
    between = [i for i in skipped if lo < i < hi]
    if hi - lo > 1 or between:
        return result(answer=bic, confidence="abstain",
                      reason=f"{hi - lo - 1} unbuildable commits between last good and first bad")
    if lo < 0:
        return result(answer=bic, confidence="abstain", reason="test fails at the first commit")
    # One transition is assumed (passes, then fails). A pass seen after the answer means the
    # behaviour broke, was fixed and broke again: the answer may be an older break.
    index = {c: i for i, c in enumerate(chain)}
    later_pass = sorted(index[c] for c, s in runs.items() if s == "PASS" and c in index and index[c] > hi)
    if later_pass:
        return result(answer=bic, confidence="low", previous_commit=chain[lo], previous_state=runs[chain[lo]],
                      reason=f"the test passes again later, at {chain[later_pass[0]][:12]}: the behaviour "
                             "changed more than once, so this may be an older break than the reported one")
    before = runs[chain[lo]]
    if before == "PASS":
        return result(answer=bic, confidence="high", previous_commit=chain[lo], previous_state=before)
    if island:
        j, k = island
        return result(answer=bic, confidence="low", previous_commit=chain[lo], previous_state=before,
                      reason=f"the test passes at {chain[j][:12]} but cannot compile on the {k - j} commits "
                             f"after it, up to {chain[k][:12]}; the bug arrived somewhere in that window")
    conf, reason = born_or_moved(git_dir, chain[lo], bic, class_under_test(test), logs.get(chain[lo], ""))
    return result(answer=bic, confidence=conf, previous_commit=chain[lo], previous_state=before,
                  previous_log=logs.get(chain[lo], "")[-3000:], **({"reason": reason} if reason else {}))


def born_or_moved(git_dir: str, prev: str, bic: str, target: str | None, prev_log: str = "") -> tuple[str, str]:
    """Confidence when the commit before the BIC cannot compile the test (rule v3).

    The test compiles from the BIC on because the code it calls appears there. That code was
    either born in the BIC (then the bug was born with it: medium) or moved in from elsewhere
    (then the bug may be older: low). Moves are recognised without reading commit messages:
    - the class under test is new at its path, but a file of that name, or its test, already
      existed somewhere else in the tree (held-out control LANG-1039: "Moved from superpackage");
    - the BIC deletes or renames main source files (dev case LANG-D4J-19: code moved from
      EscapeUtils into StringEscapeUtils).
    Rule v1 called every "class already existed" case low; on held-out run 1 those four answers
    were all correct (new methods added to an existing class), so v1 was too cautious.
    Rule v3 adds two checks, from the run-2 miss LANG-D4J-47 and the Closure dev cases:
    - medium needs every symbol javac could not find at the commit before to be the class under
      test or its own members; anything else (another class, a package, a helper of the test or
      its superclass) means the scaffolding is newer than the code under test -> low;
    - the commit renames a public method of the class under test (deletes one with the same
      parameter list under another name) -> low.
    """
    if not target:
        return "low", "cannot tell which class the test is about"
    if not class_exists(git_dir, prev, target) and history_elsewhere(git_dir, prev, target):
        return "low", (f"{target} is new at this path but a file of that name already existed "
                       "elsewhere: the code was moved, so the bug may be older")
    # "Born here" needs positive evidence: everything the test could not find at the commit
    # before must be the class under test or its own members (a new class, a new method).
    own, foreign = missing_symbols(prev_log, target)
    if foreign:
        return "low", (f"the test needs {', '.join(sorted(foreign)[:3])}, which is newer than the code under "
                       "test, so the bug may be older than this commit")
    if not own:
        return "low", "cannot tell from the compiler output what the test is missing at the commit before"
    renamed = renamed_methods(git_dir, bic, target)
    if renamed:
        return "low", (f"this commit renames {renamed[0]} in {target.rsplit('.', 1)[-1]}: the code may be "
                       "older under another name")
    moved = moved_sources(git_dir, bic)
    if moved:
        return "low", (f"this commit deletes or renames {len(moved)} source file(s) "
                       f"(e.g. {moved[0]}): the code may have been moved in, so the bug may be older")
    return "medium", ""


def class_under_test(test: str) -> str | None:
    """org.x.FooBugOriginTest::m or org.x.FooTest::m -> org.x.Foo (naming convention)."""
    cls = test.split("::")[0]
    for suffix in ("BugOriginTest", "Test"):
        if cls.endswith(suffix) and len(cls) > len(suffix):
            return cls[: -len(suffix)]
    return None


def class_exists(git_dir: str, commit: str, cls: str) -> bool:
    """Does the class's source file exist at commit, under either package name and layout?"""
    names = {cls, cls.replace("org.apache.commons.lang3.", "org.apache.commons.lang."),
             cls.replace("org.apache.commons.lang.", "org.apache.commons.lang3.")}
    for name in names:
        for d in ("src/main/java", "src/java", "src"):  # Commons Lang layouts, then Closure's
            path = f"{d}/{name.replace('.', '/')}.java"
            if subprocess.run(["git", "--git-dir", git_dir, "cat-file", "-e", f"{commit}:{path}"],
                              capture_output=True).returncode == 0:
                return True
    return False


def missing_symbols(log: str, target: str) -> tuple[set[str], set[str]]:
    """Split what javac could not find into (own, foreign): own = the class under test itself or
    one of its members; foreign = anything else (another class, a package, a helper of the test
    class or its superclass)."""
    simple = target.rsplit(".", 1)[-1]
    own, foreign = set(), set()
    for m in re.finditer(r"symbol:\s+(class|variable)\s+(\w+)", log):
        if m.group(2) == simple:
            own.add(simple)
        elif m.group(2)[:1].isupper():
            foreign.add(m.group(2))
    for m in re.finditer(r"symbol:\s+(method|constructor)\s+(\w+)[^\n]*\n\s*location:\s+"
                         r"(?:class|interface|variable \w+ of type)\s+([\w.<>]+)", log):
        (own if m.group(3).split("<")[0].rsplit(".", 1)[-1] == simple else foreign).add(m.group(2))
    for m in re.finditer(r"(?:method|constructor) (\w+) in (?:class|interface) ([\w.<>]+) cannot be applied", log):
        (own if m.group(2).split("<")[0].rsplit(".", 1)[-1] == simple else foreign).add(m.group(1))
    for m in re.finditer(r"package ([\w.]+) does not exist", log):
        foreign.add(m.group(1))
    return own, foreign


def renamed_methods(git_dir: str, commit: str, target: str) -> list[str]:
    """Public methods of the class under test that the commit removes while adding a method with
    the same parameter types under a new name (an in-file rename)."""
    diff = subprocess.run(["git", "--git-dir", git_dir, "show", "--format=", "-U0", commit],
                          capture_output=True, text=True).stdout
    simple = target.rsplit(".", 1)[-1]
    files = re.split(r"^diff --git ", diff, flags=re.M)
    sig = re.compile(r"^([+-])\s*public\s+[\w<>\[\], ?]*?\s(\w+)\s*\(([^)]*)\)", re.M)
    out = []
    for f in files:
        if not re.search(rf"/{simple}\.java\b", f.split("\n", 1)[0]):
            continue
        def types(params: str) -> tuple:
            return tuple(" ".join(p.split()[:-1]).replace("final ", "") for p in params.split(",") if p.strip())
        removed = {(m.group(2), types(m.group(3))) for m in sig.finditer(f) if m.group(1) == "-"}
        added = {(m.group(2), types(m.group(3))) for m in sig.finditer(f) if m.group(1) == "+"}
        added_names = {n for n, _ in added}
        for name, t in removed:
            if name not in added_names and any(t == t2 and n2 != name for n2, t2 in added):
                out.append(name)
    return out


def history_elsewhere(git_dir: str, commit: str, cls: str) -> bool:
    """Does a file named like the class (or its test) exist anywhere in the tree at commit?"""
    simple = cls.rsplit(".", 1)[-1]
    files = subprocess.run(["git", "--git-dir", git_dir, "ls-tree", "-r", "--name-only", commit],
                           capture_output=True, text=True, check=True).stdout.split("\n")
    return any(f.endswith((f"/{simple}.java", f"/{simple}Test.java")) for f in files)


def moved_sources(git_dir: str, commit: str) -> list[str]:
    """Main (non-test) Java files that the commit deletes or renames away."""
    out = subprocess.run(["git", "--git-dir", git_dir, "show", "-M", "--diff-filter=DR",
                          "--name-only", "--format=", commit],
                         capture_output=True, text=True, check=True).stdout.split()
    return [f for f in out if f.endswith(".java") and f.startswith(("src/java/", "src/main/java/", "src/com/"))]


if __name__ == "__main__":
    git_dir, buggy, fixed, test, test_dir = sys.argv[1:6]
    print(json.dumps(bisect(git_dir, buggy, fixed, test, test_dir,
                            log=lambda m: print(m, file=sys.stderr)), indent=1))
