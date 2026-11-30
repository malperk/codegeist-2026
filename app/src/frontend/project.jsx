/**
 * Project page: how to try Bug Origin, a button that adds four real bug reports to this project,
 * and the recent results in the project. Data comes from the `projectOverview` and `addSamples`
 * resolvers in src/ui.js.
 */
import React, { useEffect, useState } from 'react';
import ForgeReconciler, {
  DynamicTable, Heading, Link, List, ListItem, LoadingButton, Lozenge, SectionMessage, Spinner, Stack, Text,
} from '@forge/react';
import { invoke } from '@forge/bridge';

const CONFIDENCE_LOOK = { high: 'success', medium: 'inprogress', low: 'moved', abstain: 'default' };

function Samples({ data, onAdded }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const add = async () => {
    setBusy(true);
    const r = await invoke('addSamples');
    setBusy(false);
    if (r.error) setError(r.error);
    onAdded();
  };
  const rows = data.samples.map((s, i) => {
    const issue = data.added[i];
    const expected = /^[0-9a-f]{40}$/.test(s.expected)
      ? <Link href={s.commitUrl + s.expected} openNewTab>{s.expected.slice(0, 10)}</Link>
      : <Text>{s.expected}</Text>;
    return {
      key: s.id,
      cells: [
        { key: 'issue', content: issue ? <Link href={`/browse/${issue.issueKey}`}>{issue.issueKey}</Link> : <Text>-</Text> },
        { key: 'summary', content: <Link href={s.source} openNewTab>{s.summary}</Link> },
        { key: 'codebase', content: <Text>{s.codebase}</Text> },
        { key: 'expected', content: expected },
      ],
    };
  });
  return (
    <Stack space="space.150">
      <Text>
        Four real bug reports from the projects' own trackers. Comments written after the fix are left
        out, so nothing reveals the answer. The last column is the benchmark's answer, for you to
        compare; the agent never sees it.
      </Text>
      <DynamicTable
        head={{ cells: [{ key: 'issue', content: 'Issue' }, { key: 'summary', content: 'Original report' },
          { key: 'codebase', content: 'Codebase' }, { key: 'expected', content: 'Expected answer' }] }}
        rows={rows}
      />
      {!data.added.length && (
        <LoadingButton appearance="primary" isLoading={busy} onClick={add}>Add these 4 bug reports to this project</LoadingButton>
      )}
      {error && <SectionMessage appearance="error"><Text>{error}</Text></SectionMessage>}
    </Stack>
  );
}

function Results({ results }) {
  if (!results.length) return <Text>No results yet in this project.</Text>;
  return (
    <DynamicTable
      head={{ cells: [{ key: 'issue', content: 'Issue' }, { key: 'answer', content: 'Bug-inducing commit' },
        { key: 'confidence', content: 'Confidence' }, { key: 'when', content: 'Finished' }] }}
      rows={results.map((r) => ({
        key: r.issueKey,
        cells: [
          { key: 'issue', content: <Link href={`/browse/${r.issueKey}`}>{r.issueKey}</Link> },
          { key: 'answer', content: r.answer ? <Link href={r.commitUrl + r.answer} openNewTab>{r.answer.slice(0, 10)}</Link> : <Text>-</Text> },
          { key: 'confidence', content: r.confidence
            ? <Lozenge appearance={CONFIDENCE_LOOK[r.confidence] || 'default'}>{r.confidence}</Lozenge>
            : <Text>{r.status}</Text> },
          { key: 'when', content: <Text>{(r.finishedAt || '').slice(0, 16).replace('T', ' ')}</Text> },
        ],
      }))}
    />
  );
}

function App() {
  const [data, setData] = useState(null);
  const load = () => invoke('projectOverview').then(setData);
  useEffect(() => { load(); }, []);
  if (!data) return <Spinner />;
  if (data.error) return <Text>{data.error}</Text>;
  return (
    <Stack space="space.300">
      <Text>
        Bug Origin reads a bug report, writes a failing JUnit test for it, and runs that test across
        the project's history to find the commit that introduced the bug. When the evidence is not
        clear, it says so instead of guessing.
      </Text>
      <Heading size="medium">Try it in three steps</Heading>
      <List type="ordered">
        <ListItem><Text>Add the sample bug reports below (or use your own issue: put "Revision: &lt;commit sha&gt;" of Apache Commons Lang in its description).</Text></ListItem>
        <ListItem><Text>Open one of them, open Rovo chat, choose the Bug Origin agent and ask: "Find where this bug came from".</Text></ListItem>
        <ListItem><Text>Watch the Bug Origin panel on the issue: the agent's test, then the bisection, then the answer with its evidence (2 to 10 minutes).</Text></ListItem>
      </List>
      <Heading size="medium">Sample bug reports</Heading>
      <Samples data={data} onAdded={load} />
      <Heading size="medium">Results in this project</Heading>
      <Results results={data.results} />
    </Stack>
  );
}

ForgeReconciler.render(<React.StrictMode><App /></React.StrictMode>);
