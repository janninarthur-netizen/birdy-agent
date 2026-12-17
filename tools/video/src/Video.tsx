import React from 'react';
import {AbsoluteFill, Sequence} from 'remotion';
import {FONTS_CSS} from './theme';
import {Scene} from './Commun';
import {Conversation, Cours, Debuter, Etapes, Fin, Ouverture, Parcours, Voyages} from './Scenes';

export const FPS = 30;
const FONDU = 12; // chevauchement entre deux scènes (images)

// Durée de chaque scène en secondes
const PLAN: [string, number][] = [
  ['ouverture', 5.0], ['conversation', 10.0], ['parcours', 7.0], ['voyages', 10.0],
  ['debuter', 7.0], ['cours', 7.0], ['etapes', 8.0], ['fin', 7.5],
];
const images = PLAN.map(([, d]) => Math.round(d * FPS));
const debuts = images.map((_, i) => images.slice(0, i).reduce((a, b) => a + b - FONDU, 0));
export const DUREE = debuts[debuts.length - 1] + images[images.length - 1];

const rendu = (id: string, duree: number) => {
  switch (id) {
    case 'ouverture': return <Ouverture />;
    case 'conversation': return <Conversation duree={duree} />;
    case 'parcours': return <Parcours duree={duree} />;
    case 'voyages': return <Voyages duree={duree} />;
    case 'debuter': return <Debuter />;
    case 'cours': return <Cours duree={duree} />;
    case 'etapes': return <Etapes />;
    default: return <Fin />;
  }
};

export const Video: React.FC = () => (
  <AbsoluteFill style={{background: '#08150F'}}>
    <style>{FONTS_CSS}</style>
    {PLAN.map(([id], i) => (
      <Sequence key={id} from={debuts[i]} durationInFrames={images[i]} name={id}>
        <Scene duree={images[i]} fondu={i === 0 ? 1 : FONDU} sortie={i < PLAN.length - 1}>{rendu(id, images[i])}</Scene>
      </Sequence>
    ))}
  </AbsoluteFill>
);
