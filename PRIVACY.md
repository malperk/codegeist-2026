# Bug Origin privacy policy

Bug Origin is a hackathon project (Atlassian Codegeist 2026), shared through a Forge installation
link for evaluation. This page describes what it reads, stores and sends.

## What it reads from your Jira site
- **The issue you ask about:** its summary, description, issue type and comments. The Rovo agent
  reads them to write a test.
- **Comment authors:** their display names, and whether each author may resolve issues in the
  project, read through Jira's permission API. The agent uses this to weigh maintainers'
  comments. Neither is stored.
- **The issue property `bug-origin`:** the revision and the codebase.

## What it stores (Forge app storage, on Atlassian's infrastructure)
- **For each issue the agent works on:**
  - the tests it checked, with their output;
  - the revision;
  - the bisection result: commits, confidence, timings.
- **For each project where sample reports were added:** the keys of those issues.
- **No personal data:** no account IDs, names, e-mail addresses or other personal data are
  stored.

## What it sends outside Atlassian
- **What is sent:** the test class, the test source, a commit hash and the codebase name.
- **Where it goes:** a runner on Google Cloud Run (`europe-west2`), operated by the author. The
  runner builds a public open-source repository (Apache Commons Lang or Google Closure Compiler)
  at that commit and runs the test in a container without network access.
- **What the runner keeps:** jobs live in memory and are lost when the service restarts. Request
  logs contain paths and status codes, not test sources.
- **No Jira content goes to the runner** beyond the test, which the agent writes from the report.

## Deleting data
- Uninstalling the app removes its Forge storage.
- Issues created by the sample button are ordinary Jira issues: delete them like any other.

Questions: open an issue at https://github.com/malperk/codegeist-2026/issues.
