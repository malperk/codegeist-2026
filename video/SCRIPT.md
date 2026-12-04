# Bug Origin demo video: script and shot list

## Submitted version (4:06): `Final` composition
The submitted video (https://youtu.be/UIikLBClhDk) is the `Final` composition in `src/Main.tsx`:
scenes 1-2 below, then a live screen recording in Jira, then scenes 7, 8 and 10.

- **Why:** the organisers asked for footage of the app running in the Atlassian product, not only
  slides and screenshots (draft 3 was built from screenshots).
- **The recording:** one continuous screen recording, 4 Dec 2026, on the Jira Cloud demo site with
  the production build (2.0.0) in a new, empty project.
  - It covers: adding the four sample reports, the Rovo agent on LANG-788, the issue panel, the
    bisection and its answer (b82ab99340, high, 29 runs in 136 s), the commit on GitHub, the decline
    on LANG-639, the project results, and Closure Compiler #311 (2581851be3, high, 29 runs in 218 s).
- **Editing:** `live/segments.json` lists the raw time ranges and the narration of each segment.
  - `live/build_live.py` narrates each one, speeds it up to fit (at most x3; the two waits are
    time-lapses) and blurs the presenter's name (macOS Vision OCR) and the GitHub avatar.
  - Every frame carries a "LIVE RECORDING" badge with the speed.
  - The raw recording (`video/raw/`) and the clips (`public/live/`) are not in git.

Render: `uv run video/live/build_live.py`, then `npx remotion render Final out/bug-origin-live.mp4`.

## Draft 3 (Main composition)

Target length: about 3:10 (draft 3: 3:10) (rules: under 5 minutes, YouTube). Narration: Kokoro `af_heart`, one
audio file per scene; each scene lasts as long as its narration plus a short pause. Captions are
burned in. No music, or royalty-free only.

Every number and screen comes from a recorded run in this repository. The "Source" line under each
scene names the file a judge can check. Figures marked **(update)** change if a later run replaces
them (the second codebase is not run yet).

---

### 1. The bug
**Screen:** Apache Jira issue LANG-788, as filed in February 2012. Zoom on the summary, then on the
four-line test in the description.
**Narration:**
> February 2012. A developer clones an object with Apache Commons Lang, and it crashes. The object
> only holds int dot class. The report even includes the test that fails. The maintainer can fix
> it. But every maintainer also wants to know: which change broke this, and when?

**Source:** https://issues.apache.org/jira/browse/LANG-788

### 2. The question nobody has time for
**Screen:** Bisection scene title card: "3,274 commits. Which one broke it?" over a history line.
**Narration:**
> By then the project had more than three thousand commits. Finding the culprit by hand means
> building old versions, one by one, and running a test on each. So usually nobody does it, and
> the same kind of mistake comes back.

**Source:** `benchmark/results/run2/run-2.jsonl` (LANG-D4J-13, total commits on the history).

### 3. Bug Origin in Jira
**Screen:** Rovo chat with the Bug Origin agent on BOD-1, the Automation rule, then the issue panel
with the agent's checked test.
**Narration:**
> Bug Origin is a Rovo agent that lives in Jira. Open a bug and ask it where the bug came from, or let an Automation rule start it on every new bug. The agent reads the whole report, including who said what, and decides whether it is a bug at all. Then it writes a small test that reproduces the bug, and runs it on the reported version, to make sure the test really fails there.

**Source:** BOD-1 on the demo site (live run, 2026-11-30), Automation rule "Bug Origin on new bug".

### 4. The test repairs itself
**Screen:** Animated card sequence from a real check log: first attempt "does not compile" with
the compiler line, the API list, second attempt "fails as reported".
**Narration:**
> If the test does not compile, the agent sees the error and the real API of that version, and
> fixes it. It gets three tries, enforced in code. A test that never failed is never trusted.

**Source:** `run-2.jsonl`, LANG-D4J-45 checks: NOCOMPILE, NOCOMPILE, FAIL.

### 5. The search
**Screen:** The bisection animation (prototype scene), replayed from the recorded run: 5 rounds,
4 builds in parallel, ending on commit b82ab99.
**Narration:**
> Then the runner on Google Cloud searches the history with that test. Four old versions at a
> time, built and tested in parallel. Pass, fail, pass. Five rounds, twenty-two test runs, a
> hundred seconds. The test passes on the commit before, and fails from this one on.

**Source:** `video/src/data/bisect-lang-788.json`, replayed by `harness/bisect_bic.py pick()`.

### 6. The answer, and the twist
**Screen:** GitHub commit page of b82ab99, then the issue panel's answer card from the live run.
**Narration:**
> The answer: a patch from August 2011, six months before the report. It was itself a fix, for another user's class loading problem. One fix quietly caused the next bug. The panel on the issue shows the test, the search and the evidence, and the answer is posted as a comment.

**Source:** commit b82ab9934 (2011-08-02); BOD-1 panel (29 test runs in 132 s, live run).

### 7. How often is it right?
**Screen:** Scoreboard from `src/data/scoreboard.json`: Commons Lang run 1 and its re-run, then
Closure Compiler against the pre-registered labels.
**Narration:**
> We measured it before we believed it, with the test cases fixed in advance. On Apache Commons Lang, the first run found the exact commit for six bugs out of eighteen, and it was right every time it was confident. We published every miss, fixed the causes, and ran the same bugs again: twelve out of eighteen. Then a second, unrelated codebase: Google's Closure Compiler. Against the published answers, it was right only three times out of seven when it was confident.

**Source:** the three results files; `build_data.py`.

### 8. Checking the answer key
**Screen:** One card per audited disagreement (verdicts derived from `audit.json`), the headline
score next to the audited one, then the real weakness (valid tests written).
**Narration:**
> So we checked those four disagreements, the same way for each. In three of them, the published answer could not be right: at that commit the bug was not there yet, or it was already there before it. We checked one of our Commons Lang misses too, and there the published answer was right. We kept the pre-registered score as the headline, and published the audit next to it: six out of seven. The real weakness on Closure is writing the test. For fifteen of its twenty-four bugs, the agent did not produce a valid one.

**Source:** `benchmark/label_audit/` (post hoc, one-sided; stated on screen).

### 9. Try it
**Screen:** The project page: four sample reports with expected answers, and the results.
**Narration:**
> You can try it yourself. Install the app, add four real bug reports with one click, and compare Bug Origin's answers with the expected ones.

### 10. Close
**Screen:** Closing card with the repository and CLAIMS.md.
**Narration:**
> Bug Origin. File a bug, and get its origin, with the evidence attached. Every number in this video links to the run that produced it.

## Production plan
- **Scenes 2, 4, 5 and 7** are Remotion animations generated from the JSON files named above.
- **Scenes 1, 3 and 6** are real pages:
  - Playwright records them at 1920x1080 with the browser zoomed to 150%.
  - It also saves the bounding box of each element we talk about.
  - Remotion uses those boxes to zoom on exactly that element, the same way on every render.
- **Scene 3** is a fresh live run, recorded while it happens. The wait times are cut, and a
  timer on screen shows the real elapsed time.
- **Narration:** Kokoro `af_heart`, one file per scene; scene lengths come from the audio
  durations.
- **Output:** 1920x1080 H.264 for YouTube; an AV1 copy if an upload must stay under 10 MB.
