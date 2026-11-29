# Closure Compiler dev rounds (12 dev cases only; held-out cases never looked at)

Raw records: one `devN-*.jsonl` per round; per case the agent's checked tests with their outputs,
the bisection evidence and timings. All runs are zero-touch through the demo site.

| Round | Cases | Exact | Confident wrong | Low | What it showed | What changed after it |
|---|---|---|---|---|---|---|
| 1 | 2 | 0 | 1 (D4J-10) | 0 | The agent's test used `SourceFile` (2012 API); the search answered the commit where that API arrived ("SourceFile is OK") | Confidence rule v3: a missing symbol outside the class under test means low; conventions prescribe the 2009-2013 compiler API |
| Oracle (developer tests) | 12 | 2 | 8 | - | Test helpers change mid-history: "does not compile" islands after the bug were read as a clean past | Bisection walks back over NOCOMPILE islands; property test on simulated histories (old algorithm: 14 confident wrong in 500, new: 0) |
| 2 | 12 | 2 | 0 | 2 | Rovo redacts "*/" in test source; JUnit 3 on 2009-2010 commits made 27 commits "unbuildable"; two silent Rovo platform failures | Prompt escapes slashes; JUnit 4 first on the classpath; one automatic retry of silent platform failures (scored as abstention if it fails twice) |
| 3 | 3 | 0 | 0 | 0 | Interrupted by a local network outage; output compared with spaces ("? 1 : 2") while Closure prints none | Compare without whitespace; batch runner survives network outages |
| 4 | 12 | 2 | 1 (D4J-92) | 2 | Rovo also mangles backslashes ("\\s" became "https://s"); a test required a fragment that older revisions print differently | Agent writes [[SLASH]]/[[BACKSLASH]], restored in code; conventions: check only the symptom |
| 5 | 12 | 2 | 1 (D4J-92) | 2 | D4J-92 history breaks in Feb 2010, is fixed, breaks again in Oct 2010; the search found the older break | Search walks back from the reported revision (finds the latest break); later-pass check and a confirmation round downgrade break-fix-break histories |
| 6 | 12 | 1 | 1 (D4J-92) | 2 | D4J-92's fix window is 1-3 commits wide and is stepped over; agents invent more tokens ([[QUOT]]) | Not tuned further on D4J-92 (known limitation: a fix window narrower than the search step cannot be seen); fixed table of accepted tokens |

Oracle after the bisection changes: 2/12 exact, 0 confident wrong (it was 8). Developer tests use
helpers newer than the code under test, so most answers are correctly downgraded to low.

Remaining dev abstentions are mostly reports that are hard to turn into a failing test through the
public compiler API (side-effect analysis, evaluation order in ADVANCED mode, JSDoc parser internals,
a typo in a bundled externs file).
