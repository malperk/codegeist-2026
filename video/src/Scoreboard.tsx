/**
 * Scene 7: both codebases from src/data/scoreboard.json (pre-registered labels only).
 * Commons Lang run 1, its re-run, then Google Closure Compiler.
 */
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import sb from './data/scoreboard.json';

export const Row = ({ name, v, of, at, color, note }:
  { name: string; v: number; of: number; at: number; color: string; note?: string }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - at, fps, config: { damping: 20 } });
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 18, marginTop: 10, opacity: p }}>
      <div style={{ width: 210, fontSize: 28, color: '#94a3b8' }}>{name}</div>
      <div style={{ width: 560, height: 36, background: '#1e293b', borderRadius: 8 }}>
        <div style={{ height: 36, width: (560 * v / of) * p, background: color, borderRadius: 8, minWidth: 4 }} />
      </div>
      <div style={{ fontSize: 34, fontWeight: 700, width: 110 }}>{Math.round(v * p)}/{of}</div>
      {note && <div style={{ fontSize: 24, color: '#94a3b8' }}>{note}</div>}
    </div>
  );
};

const Block = ({ title, sub, children, at }: { title: string; sub: string; children: React.ReactNode; at: number }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - at, fps, config: { damping: 18 } });
  return (
    <div style={{ marginTop: 34, opacity: p, transform: `translateY(${(1 - p) * 30}px)` }}>
      <div style={{ fontSize: 40, fontWeight: 800 }}>{title}</div>
      <div style={{ fontSize: 26, color: '#94a3b8', marginBottom: 6 }}>{sub}</div>
      {children}
    </div>
  );
};

export const Scoreboard = () => {
  const { fps } = useVideoConfig();
  const { run1, run2, closure } = sb;
  const s = (sec: number) => Math.round(sec * fps);
  return (
    <AbsoluteFill style={{ background: '#0b1020', fontFamily: 'Inter, Helvetica, Arial', color: 'white', padding: '60px 140px' }}>
      <div style={{ fontSize: 52, fontWeight: 800 }}>Measured before believed</div>
      <div style={{ fontSize: 28, color: '#94a3b8', marginTop: 6 }}>Cases, expected answers and scoring committed before any run</div>
      <Block title="Apache Commons Lang" sub={`${run1.cases} real bugs with published origins`} at={s(4)}>
        <div style={{ fontSize: 26, color: '#cbd5e1', marginTop: 8 }}>Exact commit found</div>
        <Row name="run 1" v={run1.exact} of={run1.cases} at={s(6)} color="#38bdf8" />
        <Row name="run 2 (re-run)" v={run2.exact} of={run2.cases} at={s(14)} color="#22c55e" note="after fixing published misses" />
        <div style={{ fontSize: 26, color: '#cbd5e1', marginTop: 14 }}>Right when confident</div>
        <Row name="run 1" v={run1.exact} of={run1.confident} at={s(8)} color="#38bdf8" />
        <Row name="run 2 (re-run)" v={run2.exact} of={run2.confident} at={s(15)} color="#22c55e" />
      </Block>
      <Block title="Google Closure Compiler" sub={`second, unrelated codebase · ${closure.cases} real bugs`} at={s(18)}>
        <Row name="exact commit" v={closure.exact} of={closure.cases} at={s(20)} color="#f59e0b" />
        <Row name="right when confident" v={closure.exact} of={closure.confident} at={s(22)} color="#f59e0b" />
      </Block>
    </AbsoluteFill>
  );
};
