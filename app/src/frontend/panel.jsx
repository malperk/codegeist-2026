/**
 * Issue panel: what Bug Origin did on this issue, in order.
 *   1. the tests the Rovo agent wrote and checked on the reported revision;
 *   2. the bisection job;
 *   3. the answer, with the evidence behind its confidence.
 * Data comes from the `issueStatus` resolver in src/ui.js. The panel refreshes itself every
 * 20 seconds while a job runs, so someone watching sees the result arrive.
 */
import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  Box, CodeBlock, Heading, Inline, Link, LoadingButton, Lozenge, SectionMessage, Spinner, Stack, Strong, Text, Button,
} from '@forge/react';
import { invoke } from '@forge/bridge';

const RESULT_LOOK = { PASS: 'success', FAIL: 'removed', NOCOMPILE: 'moved', ERROR: 'default' };
const CONFIDENCE_LOOK = { high: 'success', medium: 'inprogress', low: 'moved', abstain: 'default' };

/** One sentence per confidence level, the same definitions as the published confidence rule. */
const CONFIDENCE_MEANS = {
  high: 'The test passes on the commit before this one and fails from this commit on.',
  medium: 'The code under test did not exist before this commit, so the bug was born with it.',
  low: 'A lower bound only: the bug may be older than this commit.',
  abstain: 'No answer: the evidence does not point to a single commit.',
};

const short = (sha) => (sha ? sha.slice(0, 10) : '');

function Checks({ checks }) {
  if (!checks.length) {
    return <Text>No test yet. Open Rovo chat, choose the Bug Origin agent and ask: "Find where this bug came from".</Text>;
  }
  const last = checks[checks.length - 1];
  return (
    <Stack space="space.100">
      {checks.map((c) => (
        <Inline key={c.n} space="space.100" alignBlock="center">
          <Text>Test {c.n}</Text>
          <Lozenge appearance={RESULT_LOOK[c.result] || 'default'}>{c.result}</Lozenge>
          <Text>on the reported revision{c.seconds ? ` (${Math.round(c.seconds)} s)` : ''}</Text>
        </Inline>
      ))}
      {last.source && <CodeBlock language="java" text={last.source} />}
    </Stack>
  );
}

function Outcome({ data }) {
  const { job, commitUrl } = data;
  if (!job) return null;
  if (job.status === 'queued' || job.status === 'running') {
    return (
      <Inline space="space.100" alignBlock="center">
        <Spinner size="small" />
        <Text>Bisecting the history with the agent's test (started {job.startedAt?.slice(11, 16)} UTC). This usually takes 2 to 10 minutes.</Text>
      </Inline>
    );
  }
  if (job.status === 'error') {
    return <SectionMessage appearance="error"><Text>The bisection could not finish: {job.error}</Text></SectionMessage>;
  }
  const r = job.result || {};
  const confident = r.confidence === 'high' || r.confidence === 'medium';
  return (
    <SectionMessage appearance={confident ? 'success' : 'information'} title={confident ? 'Bug-inducing commit found' : 'No confident answer'}>
      <Stack space="space.100">
        {r.answer && (
          <Inline space="space.100" alignBlock="center">
            <Link href={commitUrl + r.answer} openNewTab>{short(r.answer)}</Link>
            <Lozenge appearance={CONFIDENCE_LOOK[r.confidence] || 'default'}>{r.confidence}</Lozenge>
          </Inline>
        )}
        <Text>{CONFIDENCE_MEANS[r.confidence] || ''}</Text>
        {r.reason && <Text>Why: {r.reason}.</Text>}
        {r.previous && r.confidence === 'high' && (
          <Text>Commit before: <Link href={commitUrl + r.previous} openNewTab>{short(r.previous)}</Link> (test passes there).</Text>
        )}
        {r.runs ? <Text>{r.runs} test runs in {Math.round(r.seconds)} s.</Text> : null}
      </Stack>
    </SectionMessage>
  );
}

/** The agent's test from a recorded benchmark run, replayed on a site without Rovo. */
function Recorded({ recorded }) {
  return (
    <Stack space="space.100">
      <Text>
        Replayed without Rovo: this is the test the Bug Origin agent wrote for the same report in a
        published benchmark run ({recorded.from}). It was not written on this site.
      </Text>
      <CodeBlock language="java" text={recorded.source} />
    </Stack>
  );
}

/** Offered on sample issues before any search, for sites where Rovo is not available. */
function Replay({ onStarted }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const start = async () => {
    setBusy(true);
    const r = await invoke('replayRecorded');
    setBusy(false);
    if (r.error) setError(r.error); else onStarted();
  };
  return (
    <SectionMessage appearance="information" title="No Rovo on this site?">
      <Stack space="space.100">
        <Text>
          You can still watch the search: replay it with the test the agent wrote for this report in a
          published benchmark run. The search, the confidence and the answer are computed live.
        </Text>
        <Inline><LoadingButton appearance="primary" isLoading={busy} onClick={start}>Run the search with the recorded test</LoadingButton></Inline>
        {error && <Text>{error}</Text>}
      </Stack>
    </SectionMessage>
  );
}

function App() {
  const [data, setData] = useState(null);
  const load = () => invoke('issueStatus').then(setData);
  useEffect(() => { load(); }, []);
  // Poll while a job runs, so the answer appears without a page reload.
  useEffect(() => {
    const running = data?.job && ['queued', 'running'].includes(data.job.status);
    if (!running) return undefined;
    const t = setTimeout(load, 20000);
    return () => clearTimeout(t);
  }, [data]);

  if (!data) return <Spinner />;
  if (data.error) return <Text>{data.error}</Text>;
  return (
    <Stack space="space.200">
      <Box>
        <Text>
          <Strong>{data.codebase}</Strong>
          {data.revision
            ? <> at <Link href={data.commitUrl + data.revision} openNewTab>{short(data.revision)}</Link> (the revision the bug was reported against)</>
            : ' - no revision yet: add a line "Revision: <commit sha>" to the description.'}
        </Text>
      </Box>
      <Heading size="small">1. Failing test written by the agent</Heading>
      {data.recorded ? <Recorded recorded={data.recorded} /> : <Checks checks={data.checks} />}
      {data.replayable && !data.checks.length && <Replay onStarted={load} />}
      {data.job && <Heading size="small">2. Bisection</Heading>}
      <Outcome data={data} />
      <Inline><Button appearance="subtle" onClick={load}>Refresh</Button></Inline>
    </Stack>
  );
}

ForgeReconciler.render(<React.StrictMode><App /></React.StrictMode>);
