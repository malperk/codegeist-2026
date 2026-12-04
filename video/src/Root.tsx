import { Composition } from 'remotion';
import { Bisection, bisectionFrames } from './Bisection';
import { Final, finalFrames, FPS, Main, totalFrames } from './Main';
import { Live, liveFrames } from './Live';

export const Root = () => (
  <>
    <Composition id="Main" component={Main} durationInFrames={totalFrames} fps={FPS} width={1920} height={1080} />
    <Composition id="Final" component={Final} durationInFrames={finalFrames} fps={FPS} width={1920} height={1080} />
    <Composition id="Live" component={Live} durationInFrames={liveFrames} fps={FPS} width={1920} height={1080} />
    <Composition id="Bisection" component={Bisection} durationInFrames={bisectionFrames} fps={30} width={1920} height={1080} />
  </>
);
