/**
 * Scene 8: the label audit (post hoc), from src/data/scoreboard.json (derived from
 * benchmark/label_audit/audit.json), then the headline score next to the audited one, then the
 * real weakness (valid tests written).
 */
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import sb from './data/scoreboard.json';
import { Row } from './Scoreboard';

const LOOK: Record<string, [string, string]> = {
  'label wrong': ['#22c55e', 'published answer cannot be right'],
  undecided: ['#64748b', 'both answers defensible: scored as our miss'],
  'label right': ['#ef4444', 'published answer right: our miss'],
};

const Verdict = ({ id, v, at }: { id: string; v: string; at: number }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - at, fps, config: { damping: 18 } });
  const [col, text] = LOOK[v];
  return (
    <div style={{ opacity: p, transform: `scale(${0.9 + 0.1 * p})`, width: 300, padding: '18px 20px', borderRadius: 16,
      background: '#111827', borderTop: `8px solid ${col}` }}>
      <div style={{ fontSize: 26, fontWeight: 700, fontFamily: 'Menlo, monospace' }}>{id.replace('-D4J-', ' ')}</div>
      <div style={{ fontSize: 23, color: '#cbd5e1', marginTop: 8, lineHeight: 1.3 }}>{text}</div>
    </div>
  );
};

export const Audit = () => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  const s = (sec: number) => Math.round(sec * fps);
  const { closure, closureAudited, verdicts } = sb as typeof sb & { verdicts: Record<string, string> };
  const order = ['CLOSURE-D4J-33', 'CLOSURE-D4J-74', 'CLOSURE-D4J-80', 'CLOSURE-D4J-120', 'LANG-D4J-47'];
  const at = [s(4), s(5), s(6), s(9), s(12)];
  const last = spring({ frame: frame - s(23), fps, config: { damping: 18 } });
  return (
    <AbsoluteFill style={{ background: '#0b1020', fontFamily: 'Inter, Helvetica, Arial', color: 'white', padding: '60px 140px' }}>
      <div style={{ fontSize: 52, fontWeight: 800 }}>Checking the answer key</div>
      <div style={{ fontSize: 28, color: '#94a3b8', marginTop: 6 }}>
        Every confident answer that disagreed with its published label, tested the same way (after the runs)
      </div>
      <div style={{ display: 'flex', gap: 22, marginTop: 36, flexWrap: 'wrap' }}>
        {order.map((id, i) => <Verdict key={id} id={id} v={verdicts[id]} at={at[i]} />)}
      </div>
      <div style={{ marginTop: 44, fontSize: 30, color: '#cbd5e1' }}>Closure: right when confident</div>
      <Row name="pre-registered" v={closure.exact} of={closure.confident} at={s(16)} color="#f59e0b" note="headline" />
      <Row name="after the audit" v={closureAudited.exact} of={closureAudited.confident} at={s(18)} color="#22c55e" note="post hoc, published beside it" />
      <div style={{ marginTop: 40, opacity: last, fontSize: 32, padding: '20px 26px', borderRadius: 16, background: '#1f2937',
        borderLeft: '10px solid #f59e0b', width: 1100 }}>
        The real weakness: a valid test was written for only {closure.validTests} of {closure.cases} Closure bugs.
      </div>
    </AbsoluteFill>
  );
};
