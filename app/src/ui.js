/**
 * Backend for the two UI Kit views:
 *   - the issue panel ("Bug Origin" on an issue): the agent's checked tests, the bisection
 *     status and the result, read from app storage;
 *   - the project page ("Bug Origin" in a project): adds real sample bug reports, so someone
 *     who has just installed the app can try it in minutes, and lists recent results.
 *
 * Every resolver first asks Jira, as the signed-in user, whether that user can see the issue or
 * project; only then does it read app storage, which is not tied to Jira permissions.
 */
import Resolver from '@forge/resolver';
import api, { route } from '@forge/api';
import { kvs, WhereConditions } from '@forge/kvs';
import { Queue } from '@forge/events';
import { CODEBASES, DEFAULT_REPO } from './codebases';
import SAMPLES from './samples.json';

const resolver = new Resolver();
const queue = new Queue({ key: 'bisect-jobs' }); // the same queue the Rovo action uses

/** The user can open this issue (Jira answers 404 otherwise). */
async function canSeeIssue(issueKey) {
  const res = await api.asUser().requestJira(route`/rest/api/3/issue/${issueKey}?fields=summary`);
  return res.ok;
}

/** The user can browse this project. */
async function canSeeProject(projectKey) {
  const res = await api.asUser().requestJira(route`/rest/api/3/project/${projectKey}`);
  return res.ok;
}

/** Codebase and revision stored on the issue by the sample button or the benchmark. */
async function issueSetup(issueKey) {
  const res = await api.asApp().requestJira(route`/rest/api/3/issue/${issueKey}/properties/bug-origin`);
  if (!res.ok) return { repo: DEFAULT_REPO, revision: null };
  const { value } = await res.json();
  return {
    repo: value?.repo in CODEBASES ? value.repo : DEFAULT_REPO, revision: value?.revision || null,
    sample: SAMPLES.find((x) => x.id === value?.sample) || null,
  };
}

/** Only what the panel shows: no raw logs, at most the last checked test's source. */
function summariseChecks(checks) {
  return checks.map((c, i) => ({
    n: i + 1, at: c.at, result: c.result, seconds: c.seconds, test: `${c.testClass}::${c.testMethod}`,
    output: (c.output || '').split('\n').filter((l) => /FAILURE|RESULT|error:/.test(l)).slice(0, 3).join('\n'),
    source: i === checks.length - 1 ? c.testSource : undefined,
  }));
}

resolver.define('issueStatus', async ({ context }) => {
  const issueKey = context.extension.issue?.key;
  if (!issueKey || !(await canSeeIssue(issueKey))) return { error: 'This issue is not visible to you.' };
  const setup = await issueSetup(issueKey);
  const checks = (await kvs.get(`checks:${issueKey}`)) || [];
  const job = await kvs.get(`job:${issueKey}`);
  const cb = CODEBASES[setup.repo];
  const recorded = await kvs.get(`recorded:${issueKey}`);
  return {
    issueKey,
    // A sample issue on a site without Rovo can replay the search with the test the agent wrote for
    // the same report in a published benchmark run (offered only before any search has started).
    replayable: Boolean(setup.sample?.recorded && !job),
    recorded: recorded && { from: recorded.from, source: recorded.testSource },
    codebase: cb.name,
    commitUrl: cb.commitUrl,
    revision: setup.revision,
    checks: summariseChecks(checks),
    job: job && {
      status: job.status, startedAt: job.startedAt, finishedAt: job.finishedAt, error: job.error,
      result: job.result && {
        answer: job.result.answer, confidence: job.result.confidence, reason: job.result.reason,
        previous: job.result.previous_commit, runs: job.result.runs, seconds: job.result.seconds,
        test: job.result.test,
      },
    },
  };
});

/**
 * Without Rovo: start the search on a sample issue with the agent's recorded test. Only once per
 * issue, only for the app's own sample reports, and the panel says where the test came from.
 */
resolver.define('replayRecorded', async ({ context }) => {
  const issueKey = context.extension.issue?.key;
  if (!issueKey || !(await canSeeIssue(issueKey))) return { error: 'This issue is not visible to you.' };
  const setup = await issueSetup(issueKey);
  const rec = setup.sample?.recorded;
  if (!rec || !setup.revision) return { error: 'Only the sample bug reports have a recorded test.' };
  if (await kvs.get(`job:${issueKey}`)) return { error: 'A search has already run on this issue.' };
  const startedAt = new Date().toISOString();
  await kvs.set(`recorded:${issueKey}`, { from: rec.from, testSource: rec.testSource, startedAt });
  await kvs.set(`job:${issueKey}`, {
    status: 'queued', startedAt, testClass: rec.testClass, testMethod: rec.testMethod, revision: setup.revision, repo: setup.repo,
  });
  await queue.push({ body: {
    issueKey, revision: setup.revision, repo: setup.repo, testClass: rec.testClass, testMethod: rec.testMethod,
    testSource: rec.testSource, startedAt,
  } });
  return { ok: true };
});

resolver.define('projectOverview', async ({ context }) => {
  const projectKey = context.extension.project?.key;
  if (!projectKey || !(await canSeeProject(projectKey))) return { error: 'This project is not visible to you.' };
  const added = (await kvs.get(`samples:${projectKey}`)) || [];
  // Recent Bug Origin results in this project (newest first; issue keys start with the project key).
  const page = await kvs.query().where('key', WhereConditions.beginsWith(`job:${projectKey}-`)).limit(50).getMany();
  const results = page.results
    .map(({ key, value }) => ({
      issueKey: key.slice(4), status: value.status, finishedAt: value.finishedAt || value.startedAt,
      confidence: value.result?.confidence, answer: value.result?.answer,
      commitUrl: CODEBASES[value.repo in CODEBASES ? value.repo : DEFAULT_REPO].commitUrl,
    }))
    .sort((a, b) => String(b.finishedAt).localeCompare(String(a.finishedAt)))
    .slice(0, 20);
  return {
    projectKey,
    samples: SAMPLES.map((s) => ({
      id: s.id, summary: s.summary, codebase: CODEBASES[s.repo].name, source: s.source,
      expected: s.expected, commitUrl: CODEBASES[s.repo].commitUrl,
    })),
    added,
    results,
  };
});

/** Bug if the project has it, otherwise the first standard (non-subtask) issue type. */
async function issueTypeFor(projectKey) {
  const res = await api.asUser().requestJira(route`/rest/api/3/issue/createmeta/${projectKey}/issuetypes`);
  if (!res.ok) throw new Error(`cannot read issue types of ${projectKey}: ${res.status}`);
  const body = await res.json();
  const types = (body.issueTypes || body.values || []).filter((t) => !t.subtask);
  const bug = types.find((t) => t.name === 'Bug');
  if (!bug && !types.length) throw new Error(`no issue type in ${projectKey} can be created`);
  return (bug || types[0]).id;
}

resolver.define('addSamples', async ({ context }) => {
  const projectKey = context.extension.project?.key;
  if (!projectKey || !(await canSeeProject(projectKey))) return { error: 'This project is not visible to you.' };
  const already = (await kvs.get(`samples:${projectKey}`)) || [];
  if (already.length) return { added: already };
  const issueTypeId = await issueTypeFor(projectKey);
  const added = [];
  for (const s of SAMPLES) {
    // Created as the signed-in user, so Jira's own create permission applies.
    const res = await api.asUser().requestJira(route`/rest/api/2/issue`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({
        fields: {
          project: { key: projectKey }, issuetype: { id: issueTypeId }, summary: s.summary,
          description: `${s.description}\n\nRevision: ${s.revision}\nCodebase: ${CODEBASES[s.repo].name}\n`
            + `(Sample bug report added by Bug Origin, copied from ${s.source}.)`,
        },
      }),
    });
    const created = await res.json();
    if (!res.ok) return { error: `Jira refused to create an issue: ${JSON.stringify(created.errors || created).slice(0, 300)}`, added };
    await api.asUser().requestJira(route`/rest/api/3/issue/${created.key}/properties/bug-origin`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ revision: s.revision, repo: s.repo, sample: s.id }),
    });
    added.push({ issueKey: created.key, summary: s.summary });
  }
  await kvs.set(`samples:${projectKey}`, added);
  return { added };
});

export const handler = resolver.getDefinitions();
