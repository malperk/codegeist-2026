"""Run one JUnit test against one commit of an old checkout (Apache Commons Lang or Closure Compiler).

The commit is exported with `git archive` from a local clone, optional test files are laid on
top (for example the developer's test from the fixed commit, or an agent-written test), and
everything is compiled and run with JDK 8 inside Docker without network access.

Result is one of PASS, FAIL (the test ran and failed), NOCOMPILE (the test does not compile
against this commit, e.g. the code under test does not exist yet) or ERROR (infrastructure).
Only PASS and FAIL count as evidence; ERROR is never read as "the bug is present".

Usage:
  python3 run_test.py --git-dir REPO.git --commit SHA --test pkg.Class::method \
      [--overlay-from SHA_OR_DIR] [--json]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = Path(os.environ.get("RUNNER_LIB", HERE.parent / ".cache" / "lib"))
IMAGE = "eclipse-temurin:8-jdk"
MAIN_DIRS = ["src/main/java", "src/java"]
TEST_DIRS = ["src/test/java", "src/test"]


def git(git_dir: str, *args: str, binary: bool = False):
    out = subprocess.run(["git", "--git-dir", git_dir, *args], capture_output=True, check=True)
    return out.stdout if binary else out.stdout.decode()


def export(git_dir: str, commit: str, dest: Path) -> None:
    tar = git(git_dir, "archive", "--format=tar", commit, binary=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=tar, check=True)


def first_existing(root: Path, candidates: list[str]) -> str | None:
    return next((c for c in candidates if (root / c).is_dir()), None)


def test_file(test_dir: str, cls: str) -> str:
    return f"{test_dir}/{cls.replace('.', '/')}.java"


def read_test_source(git_dir: str, source: str, cls: str) -> bytes:
    """Read a test class from another commit (any known layout or package name) or a directory."""
    base = cls.replace("org.apache.commons.lang3.", "org.apache.commons.lang.")
    names = [base, base.replace("org.apache.commons.lang.", "org.apache.commons.lang3.", 1)]
    for d, cls in [(d, n) for n in names for d in TEST_DIRS]:
        rel = test_file(d, cls)
        if os.path.isdir(source):
            if (Path(source) / rel).is_file():
                return (Path(source) / rel).read_bytes()
        else:
            try:
                return git(git_dir, "show", f"{source}:{rel}", binary=True)
            except subprocess.CalledProcessError:
                continue
    raise FileNotFoundError(cls)


def is_closure(git_dir: str) -> bool:
    return "closure-compiler" in os.path.basename(os.path.normpath(git_dir))


CLOSURE_SCRIPT = r"""
set -e
cd {wdir}/src
# JUnit 4.12 (it also carries the JUnit 3 API) goes first: commits before 2011 bundle JUnit 3,
# which lacks the runner SingleTest uses.
JUNIT=$(ls {deps}/junit-*.jar {deps}/hamcrest-*.jar | tr '\n' ':')
CP=$(ls lib/*.jar 2>/dev/null | tr '\n' ':')
: > ../srcs.txt
for d in src gen lib/rhino/src lib/rhino/toolsrc; do [ -d $d ] && find $d -name '*.java' >> ../srcs.txt || true; done
# Rhino's E4X and debugger parts need jars that are not bundled; the compiler does not use them.
grep -v -e '/xmlimpl/' -e 'lib/rhino/toolsrc/org/mozilla/javascript/tools/debugger' ../srcs.txt > ../main.txt || true
mkdir -p ../out/main ../out/test ../out/h
if javac -nowarn -encoding UTF-8 -source 1.6 -target 1.6 -cp "$CP" -d ../out/main @../main.txt 2> ../main.err; then
  MAIN=../out/main
else
  # Newer commits repackage Rhino with jarjar inside the Ant build; use the repository's own build.
  # Its version-stamp step needs an Ant jar that is not bundled and does not touch any class.
  perl -0pi -e 's{{<propertyfile.*?</propertyfile>}}{{}}gs' build.xml
  if [ -f lib/ant.jar ] && java -cp lib/ant.jar:lib/ant-launcher.jar:$JAVA_HOME/lib/tools.jar \
       org.apache.tools.ant.Main compile > ../ant.log 2>&1; then
    MAIN=build/classes; CP="$CP$(ls build/lib/*.jar 2>/dev/null | tr '\n' ':')"
  else
    echo 'RESULT ERROR main build'; tail -5 ../main.err; tail -5 ../ant.log 2>/dev/null; exit 2
  fi
fi
# Resources the Ant build would package: Rhino's messages under rhino_ast/java/..., externs.zip.
mkdir -p ../out/res/rhino_ast/java/com/google/javascript/rhino
[ -f src/com/google/javascript/rhino/Messages.properties ] && \
  cp src/com/google/javascript/rhino/Messages.properties ../out/res/rhino_ast/java/com/google/javascript/rhino/
[ -d externs ] && (cd externs && jar cfM ../../out/res/externs.zip *.js) || true
RES="../out/res:src:lib/rhino/src"
javac -nowarn -encoding UTF-8 -source 1.6 -target 1.6 -cp "$JUNIT$MAIN:$CP" -sourcepath test:src -d ../out/test {rel} 2> ../test.err || \
  {{ echo 'RESULT NOCOMPILE test compile'; tail -30 ../test.err; exit 2; }}
javac -nowarn -cp "$JUNIT" -d ../out/h ../SingleTest.java
timeout {timeout} java -cp "$JUNIT../out/test:$MAIN:$RES:test:$CP:../out/h" SingleTest '{test}'
"""


def run_closure(git_dir: str, commit: str, test: str, overlay_from: str | None, timeout: int) -> dict:
    started = time.time()
    cls = test.split("::")[0]
    with tempfile.TemporaryDirectory(prefix="closure-") as tmp:
        work = Path(tmp)
        src = work / "src"
        src.mkdir()
        export(git_dir, commit, src)
        if not (src / "src").is_dir():
            return {"result": "ERROR", "reason": "no source tree at this commit", "seconds": 0}
        rel = test_file("test", cls)
        if overlay_from:
            body = None
            for cand in (test_file("src/test/java", cls), rel):  # agent dir layout, or another commit
                if os.path.isdir(overlay_from) and (Path(overlay_from) / cand).is_file():
                    body = (Path(overlay_from) / cand).read_bytes()
                elif not os.path.isdir(overlay_from):
                    try:
                        body = git(git_dir, "show", f"{overlay_from}:{cand}", binary=True)
                    except subprocess.CalledProcessError:
                        pass
                if body is not None:
                    break
            if body is None:
                return {"result": "ERROR", "reason": f"test class {cls} not in {overlay_from}"}
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_bytes(body)
        if not (src / rel).exists():
            return {"result": "ERROR", "reason": f"test file {rel} missing at {commit[:10]}"}
        shutil.copy(HERE / "SingleTest.java", work / "SingleTest.java")
        local = os.environ.get("RUNNER_MODE") == "local"
        wdir, deps = (str(work), str(LIB)) if local else ("/w", "/deps")
        script = CLOSURE_SCRIPT.format(wdir=wdir, deps=deps, rel=rel, test=test, timeout=timeout)
        cmd = (["bash", "-c", script] if local else
               ["docker", "run", "--rm", "--network", "none", "-v", f"{work}:/w", "-v", f"{LIB}:/deps:ro",
                IMAGE, "bash", "-c", script])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        line = next((l for l in out.splitlines() if l.startswith("RESULT ")), "RESULT ERROR no result")
        return {"result": line.split()[1], "commit": commit, "test": test,
                "seconds": round(time.time() - started, 1), "detail": line,
                "log_tail": "\n".join(out.splitlines()[-40:])}


def run(git_dir: str, commit: str, test: str, overlay_from: str | None, timeout: int = 300) -> dict:
    if is_closure(git_dir):
        return run_closure(git_dir, commit, test, overlay_from, timeout)
    started = time.time()
    cls = test.split("::")[0]
    with tempfile.TemporaryDirectory(prefix="lang-") as tmp:
        work = Path(tmp)
        src = work / "src"
        src.mkdir()
        export(git_dir, commit, src)
        main_dir, test_dir = first_existing(src, MAIN_DIRS), first_existing(src, TEST_DIRS)
        if not main_dir or not test_dir:
            return {"result": "ERROR", "reason": "unknown source layout", "seconds": 0}
        # Commons Lang 3 renamed the package org.apache.commons.lang -> lang3. Older commits
        # get the test translated back so one test can be bisected across the rename.
        old_pkg = (not (src / main_dir / "org/apache/commons/lang3").is_dir()
                   and (src / main_dir / "org/apache/commons/lang").is_dir())
        if old_pkg:
            cls = cls.replace("org.apache.commons.lang3.", "org.apache.commons.lang.")
            test = test.replace("org.apache.commons.lang3.", "org.apache.commons.lang.")
        rel = test_file(test_dir, cls)
        if overlay_from:
            try:
                body = read_test_source(git_dir, overlay_from, cls)
            except FileNotFoundError:
                return {"result": "ERROR", "reason": f"test class {cls} not in {overlay_from}"}
            if old_pkg:
                body = body.replace(b"org.apache.commons.lang3", b"org.apache.commons.lang")
            else:
                body = body.replace(b"org.apache.commons.lang.", b"org.apache.commons.lang3.")
                cls = cls.replace("org.apache.commons.lang.", "org.apache.commons.lang3.")
                test = test.replace("org.apache.commons.lang.", "org.apache.commons.lang3.")
                rel = test_file(test_dir, cls)
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_bytes(body)
        if not (src / rel).exists():
            return {"result": "ERROR", "reason": f"test file {rel} missing at {commit[:10]}"}
        # Lang 2.x has a package named `enum`, which is a keyword from Java 5 on.
        source = "1.4" if (src / main_dir / "org/apache/commons/lang/enum").is_dir() else "1.6"
        shutil.copy(HERE / "SingleTest.java", work / "SingleTest.java")
        local = os.environ.get("RUNNER_MODE") == "local"  # already inside the JDK 8 image
        wdir, deps = (str(work), str(LIB)) if local else ("/w", "/deps")
        script = f"""
set -e
cd {wdir}
mkdir -p out/main out/test out/h
find src/{main_dir} -name '*.java' > main.txt
DEPS=$(ls {deps}/*.jar | tr '\\n' ':')
for enc in UTF-8 ISO-8859-1; do
  if javac -nowarn -source {source} -target {source} -encoding $enc -cp "$DEPS" -d out/main @main.txt 2> main.err; then ok=1; break; fi
done
[ -n "$ok" ] || {{ echo 'RESULT ERROR main compile'; tail -20 main.err; exit 2; }}
CP=out/main:$(ls {deps}/*.jar | tr '\\n' ':')
javac -nowarn -encoding UTF-8 -source 1.6 -target 1.6 -cp "$CP" -sourcepath src/{test_dir} \
   -d out/test src/{rel} 2> test.err || javac -nowarn -encoding ISO-8859-1 -source 1.6 -target 1.6 \
   -cp "$CP" -sourcepath src/{test_dir} -d out/test src/{rel} 2> test.err || \
   {{ echo 'RESULT NOCOMPILE test compile'; tail -30 test.err; exit 2; }}
javac -nowarn -cp "$CP" -d out/h SingleTest.java
cd src && timeout {timeout} java -cp "../out/test:../out/main:{test_dir}:$(echo $CP | sed 's#out/main#../out/main#'):../out/h" SingleTest '{test}'
"""
        cmd = (["bash", "-c", script] if local else
               ["docker", "run", "--rm", "--network", "none", "-v", f"{work}:/w", "-v", f"{LIB}:/deps:ro",
                IMAGE, "bash", "-c", script])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        out = proc.stdout + proc.stderr
        line = next((l for l in out.splitlines() if l.startswith("RESULT ")), "RESULT ERROR no result")
        verdict = line.split()[1]
        return {"result": verdict, "commit": commit, "test": test, "source_level": source,
                "seconds": round(time.time() - started, 1), "detail": line,
                "log_tail": "\n".join(out.splitlines()[-40:])}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--git-dir", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--test", required=True)
    p.add_argument("--overlay-from")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    r = run(a.git_dir, a.commit, a.test, a.overlay_from)
    print(json.dumps(r, indent=1) if a.json else f"{r['result']} {r.get('detail', r.get('reason'))}")
    sys.exit({"PASS": 0, "FAIL": 1}.get(r["result"], 2))


if __name__ == "__main__":
    main()
