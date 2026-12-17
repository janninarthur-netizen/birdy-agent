import React from 'react';
import {Composition} from 'remotion';
import {Video, DUREE, FPS} from './Video';

export const Root: React.FC = () => (
  <Composition id="Lancement" component={Video} durationInFrames={DUREE} fps={FPS} width={1080} height={1920} />
);
