/** The whole video: one Series entry per narrated scene; each lasts as long as its narration. */
import { AbsoluteFill, Audio, Series, staticFile } from 'remotion';
import { Bisection } from './Bisection';
import { Captions } from './Captions';
import { Card } from './Card';
import { Checks } from './Checks';
import { Closing } from './Closing';
import { Scoreboard } from './Scoreboard';
import { Audit } from './Audit';
import { ShotScene } from './ShotScene';
import { Live, liveFrames } from './Live';
import scenes from './data/scenes.json';
import lang788 from '../public/shots/lang-788.json';
import commit from '../public/shots/commit-b82ab99.json';

export const FPS = 30;
const PAD = 0.7; // seconds of breathing room after each narration
const LEAD = 0.3; // seconds before the voice starts
export const frames = (i: number) => Math.round((scenes[i].seconds + PAD + LEAD) * FPS);
export const totalFrames = scenes.reduce((n, _, i) => n + frames(i), 0);

const Split = ({ parts }: { parts: [number, React.ReactNode][] }) => (
  <Series>{parts.map(([f, node], i) => <Series.Sequence key={i} durationInFrames={f}>{node}</Series.Sequence>)}</Series>
);

const visuals = (i: number): React.ReactNode => {
  const f = frames(i);
  const part = (x: number) => Math.round(f * x);
  switch (i) {
    case 0: return <ShotScene image="shots/lang-788.png" shot={lang788} keys={[
      { at: 0, target: 'full' }, { at: 3.5, target: 'summary', pad: 120, highlight: true },
      { at: 8.5, target: 'test', pad: 60, highlight: true }, { at: 15, target: 'created', pad: 260, highlight: true }]} />;
    case 1: return <Bisection mode="intro" />;
    case 2: return <Split parts={[
      [part(0.3), <Card image="shots/bod1-rovo-chat.png" width={660} label="Rovo chat: the Bug Origin agent on the issue" />],
      [part(0.2), <Card image="shots/automation-rule.png" width={640} label="Or Jira Automation: on every new bug" />],
      [f - part(0.5), <Card image="shots/bod1-panel-test.png" width={1080} label="The agent's test, checked on the reported revision" />]]} />;
    case 3: return <Split parts={[
      [part(0.6), <Checks />],
      [f - part(0.6), <Card image="shots/bod3-panel-checks.png" width={1150} label="The same loop on a Closure Compiler bug" />]]} />;
    case 4: return <Bisection mode="search" />;
    case 5: return <Split parts={[
      [part(0.55), <ShotScene image="shots/commit-b82ab99.png" shot={commit} keys={[
        { at: 0, target: 'title', pad: 300 }, { at: 2.5, target: 'message', pad: 80, highlight: true }, { at: 7, target: 'date', pad: 400, highlight: true }]} />],
      [f - part(0.55), <Card image="shots/bod1-panel-result.png" width={1150} label="On the issue: the answer and its evidence (live run, 30 Nov 2026)" />]]} />;
    case 6: return <Scoreboard />;
    case 7: return <Audit />;
    case 8: return <Card image="shots/bod-project-page.png" width={1600} label="Try it: four real bugs, one click, expected answers beside them" />;
    default: return <Closing />;
  }
};

/** One narrated scene: its visuals, its narration and its captions. */
export const Scene = ({ i }: { i: number }) => (
  <>
    {visuals(i)}
    <Series>
      <Series.Sequence offset={Math.round(LEAD * FPS)} durationInFrames={frames(i) - Math.round(LEAD * FPS)}>
        <Audio src={staticFile(scenes[i].audio)} />
        <Captions sentences={scenes[i].captions} seconds={scenes[i].seconds} />
      </Series.Sequence>
    </Series>
  </>
);

export const Main = () => (
  <AbsoluteFill style={{ background: '#0b1020' }}>
    <Series>
      {scenes.map((s, i) => (
        <Series.Sequence key={s.id} durationInFrames={frames(i)}><Scene i={i} /></Series.Sequence>
      ))}
    </Series>
  </AbsoluteFill>
);

/**
 * The submitted video: the story (scenes 1-2), the live screen recording in Jira, then the
 * measured results, the label audit and the closing card (scenes 7, 8, 10).
 */
const BEFORE = [0, 1];
const AFTER = [6, 7, 9];
export const finalFrames = [...BEFORE, ...AFTER].reduce((n, i) => n + frames(i), 0) + liveFrames;

export const Final = () => (
  <AbsoluteFill style={{ background: '#0b1020' }}>
    <Series>
      {BEFORE.map((i) => <Series.Sequence key={i} durationInFrames={frames(i)}><Scene i={i} /></Series.Sequence>)}
      <Series.Sequence durationInFrames={liveFrames}><Live /></Series.Sequence>
      {AFTER.map((i) => <Series.Sequence key={i} durationInFrames={frames(i)}><Scene i={i} /></Series.Sequence>)}
    </Series>
  </AbsoluteFill>
);
