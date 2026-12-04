/**
 * The live part of the video: one continuous screen recording of Bug Origin in Jira Cloud
 * (production build, 4 Dec 2026), cut into narrated segments by video/live/build_live.py.
 * A badge on every frame says it is a live recording and how much that segment is sped up.
 */
import { AbsoluteFill, Audio, OffthreadVideo, Series, staticFile } from 'remotion';
import { Captions } from './Captions';
import live from './data/live.json';

export const LIVE_FPS = 30;
const LEAD = 0.3;
export const liveFrames = live.reduce((n, s) => n + s.frames, 0);

const Badge = ({ speed, timelapse }: { speed: number; timelapse: boolean }) => (
  <div style={{ position: 'absolute', top: 56, left: 14, display: 'flex', gap: 10, fontFamily: 'Inter, Helvetica, Arial' }}>
    <div style={{ padding: '8px 16px', borderRadius: 10, background: 'rgba(220,38,38,0.92)', color: 'white', fontSize: 24, fontWeight: 700 }}>
      ● LIVE RECORDING · Jira Cloud · 4 Dec 2026
    </div>
    {speed > 1.05 && (
      <div style={{ padding: '8px 16px', borderRadius: 10, background: 'rgba(2,6,23,0.85)', color: 'white', fontSize: 24, fontWeight: 700 }}>
        {timelapse ? `time-lapse ×${Math.round(speed)}` : `×${speed.toFixed(1)} speed`}
      </div>
    )}
  </div>
);

export const Live = () => (
  <AbsoluteFill style={{ background: '#0b1020' }}>
    <Series>
      {live.map((s) => (
        <Series.Sequence key={s.id} durationInFrames={s.frames}>
          <OffthreadVideo src={staticFile(s.clip)} muted />
          <Badge speed={s.speed} timelapse={s.timelapse} />
          <Series>
            <Series.Sequence offset={Math.round(LEAD * LIVE_FPS)} durationInFrames={s.frames - Math.round(LEAD * LIVE_FPS)}>
              <Audio src={staticFile(s.audio)} />
              <Captions sentences={s.captions} seconds={s.seconds} />
            </Series.Sequence>
          </Series>
        </Series.Sequence>
      ))}
    </Series>
  </AbsoluteFill>
);
