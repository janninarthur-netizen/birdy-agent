import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {FONTS_CSS} from './theme';
import {Scene} from './Commun';
import {Conversation, Cours, Debuter, Etapes, Fin, Ouverture, Parcours, Voyages} from './Scenes';

export const FPS = 30;
const FONDU = 12; // chevauchement entre deux scènes (images)

// Durée de chaque scène en mesures de musique (120 BPM : 1 mesure = 2 s = 60 images).
// Chaque scène commence pile sur une mesure.
const MESURE = 60;
const PLAN: [string, number][] = [
  ['ouverture', 3], ['conversation', 5], ['parcours', 3], ['voyages', 5],
  ['debuter', 3], ['cours', 3], ['etapes', 4], ['fin', 3.75],
];
const debuts = PLAN.map((_, i) => PLAN.slice(0, i).reduce((a, [, m]) => a + m * MESURE, 0));
const images = PLAN.map(([, m], i) => Math.round(m * MESURE) + (i < PLAN.length - 1 ? FONDU : 0));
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
    <Audio src={staticFile('musique.mp3')} />
    {PLAN.map(([id], i) => (
      <Sequence key={id} from={debuts[i]} durationInFrames={images[i]} name={id}>
        <Scene duree={images[i]} fondu={i === 0 ? 1 : FONDU} sortie={i < PLAN.length - 1}>{rendu(id, images[i])}</Scene>
      </Sequence>
    ))}
  </AbsoluteFill>
);
