# Trying Bug Origin (about 10 minutes)

What you need: a Jira Cloud site where you can install apps and create issues in one project.
- **With Rovo** on the site, you can run the whole flow.
- **Without Rovo**, the sample reports can still replay the search with the test the agent wrote
  for them (step 3b).

Bug Origin runs its builds on its own server, so you install nothing else.

## 1. Install
1. Open the installation link from the Devpost submission and pick your site.
2. You must be signed in with an Atlassian account that administers the site: the installer only
   lists those sites.
3. If Jira asks you to allow access the first time you open a Bug Origin view, allow it. The app
   creates and reads issues as you, so Jira's own permissions apply.

## 2. Add the sample bug reports
1. Open any Jira project (space). The **Bug Origin** tab is usually already there. If it is not,
   click **+** at the end of the tabs, choose **Bug Origin** under *Apps*, then **Add to
   navigation**.
2. Open the **Bug Origin** tab and click **Add these 4 bug reports to this project**.

The four issues are real bug reports, copied from the projects' own trackers with only the
comments written before the fix:

| Report | Codebase | Expected answer | Typical time |
|---|---|---|---|
| LANG-788: SerializationUtils throws ClassNotFoundException when cloning primitive classes | Apache Commons Lang | commit `b82ab99340`, confidence high | ~2 min |
| LANG-857: StringIndexOutOfBoundsException in CharSequenceTranslator | Apache Commons Lang | commit `2c1b5be146`, confidence high | ~2 min |
| Closure Compiler #311: crash with a switch statement | Google Closure Compiler | commit `2581851be3`, confidence high | ~4 min |
| LANG-639: Compile error using ArrayUtils.add | Apache Commons Lang | **declines**: the maintainers closed it as not a bug | <1 min |

The expected answers are the benchmark's labels, shown on the Bug Origin page for you to compare.
The agent never sees them.

## 3. Ask the agent
1. Open one of the new issues.
2. Click **Ask Rovo** (top right), switch the agent to **Bug Origin**, and choose the starter
   **Find where this bug came from**.
3. The agent:
   - reads the report;
   - writes a JUnit test and checks it on the revision the bug was reported against (up to 3
     attempts, enforced by the app);
   - starts the bisection.

## 3b. No Rovo on your site?
1. Open one of the three sample bugs (not LANG-639).
2. In the Bug Origin panel, click **Run the search with the recorded test**.
   - This uses the test the agent wrote for the same report in a published benchmark run. The
     panel names the run.
   - The search, the confidence and the answer are computed live, on your issue.
   - You skip only the agent's reading and test writing.

## 4. Watch the result
- **On the issue:** open the **Bug Origin** panel with the app icon under the issue title
  ("View app actions", then Bug Origin). It shows:
  - the agent's test and its result on the reported revision;
  - the bisection while it runs;
  - the answer, with the commit before it as evidence.
  The panel refreshes itself while the bisection runs.
- **As a comment:** the same answer is posted on the issue when the bisection finishes.
- **For the whole project:** the Bug Origin tab lists every result.
- **When the agent declines** (LANG-639), it says why in the Rovo chat and starts no bisection.

## Good to know
- **The agent is a language model.** A run can produce a different test from the one in our
  benchmark, and it can abstain. Abstaining is a correct answer when the evidence is weak.
  Confidence never comes from the model: it follows the rule in
  [harness/bisect_bic.py](harness/bisect_bic.py).
- **Your own issue:** for an Apache Commons Lang bug, put a line `Revision: <commit sha>` in the
  description, using a commit of https://github.com/apache/commons-lang. Then ask the agent as
  above.
- **What we measured, misses included:** [CLAIMS.md](CLAIMS.md).
