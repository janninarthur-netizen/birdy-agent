import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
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
// Gros impacts de la musique (en mesures) : flash et secousse de l'image
const IMPACTS = [0, 3, 8, 11, 19, 22, 26, 28].map((m) => m * MESURE);

const useImpact = () => {
  const f = useCurrentFrame();
  let force = 0;
  for (const d of IMPACTS) {
    if (f >= d && f < d + 24) force = Math.max(force, Math.exp(-(f - d) / 4));
  }
  return force;
};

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

export const Video: React.FC = () => {
  const f = useCurrentFrame();
  const k = useImpact();
  const dx = Math.sin(f * 2.7) * 14 * k;
  const dy = Math.cos(f * 3.3) * 10 * k;
  return (
    <AbsoluteFill style={{background: '#08150F'}}>
      <style>{FONTS_CSS}</style>
      <Audio src={staticFile('musique.mp3')} />
      <AbsoluteFill style={{transform: `translate(${dx}px, ${dy}px) scale(${1 + 0.025 * k})`}}>
        {PLAN.map(([id], i) => (
          <Sequence key={id} from={debuts[i]} durationInFrames={images[i]} name={id}>
            <Scene duree={images[i]} fondu={i === 0 ? 1 : FONDU} sortie={i < PLAN.length - 1}>{rendu(id, images[i])}</Scene>
          </Sequence>
        ))}
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 45%, rgba(255,255,255,.9), rgba(215,231,222,.5) 60%)', opacity: 0.32 * k, mixBlendMode: 'screen'}} />
    </AbsoluteFill>
  );
};
