import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {C, F} from './theme';

/** Ralentit toutes les apparitions (1 = rythme d'origine). */
export const RYTHME = 1.3;

/** Apparition douce : monte de 40 px et devient opaque, avec un retard en secondes. */
export const useEntree = (retard = 0, distance = 40) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - retard * RYTHME * fps, fps, config: {damping: 200, mass: 0.9}});
  return {opacity: p, transform: `translateY(${(1 - p) * distance}px)`};
};

/** Fondu d'entrée et de sortie d'une scène (en images). */
export const Scene: React.FC<{duree: number; fondu?: number; children: React.ReactNode; fond?: string; sortie?: boolean}> = ({
  duree, fondu = 12, children, fond = C.nuit, sortie = true,
}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, fondu, duree - fondu, duree], [0, 1, 1, sortie ? 0 : 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <AbsoluteFill style={{background: fond, opacity: o, overflow: 'hidden'}}>{children}</AbsoluteFill>;
};

/** Photo plein écran avec léger zoom lent et voile vert foncé. */
export const Photo: React.FC<{src: string; duree: number; voile?: number; position?: string; zoom?: [number, number]}> = ({
  src, duree, voile = 0.55, position = 'center', zoom = [1.06, 1.16],
}) => {
  const f = useCurrentFrame();
  const s = interpolate(f, [0, duree], zoom, {easing: Easing.inOut(Easing.quad)});
  return (
    <AbsoluteFill>
      <Img src={staticFile('img/' + src)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: position, transform: `scale(${s})`}} />
      <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(8,21,15,${voile + 0.25}) 0%, rgba(11,42,30,${voile * 0.6}) 38%, rgba(8,21,15,${voile + 0.35}) 100%)`}} />
    </AbsoluteFill>
  );
};

export const Etiquette: React.FC<{children: React.ReactNode; retard?: number}> = ({children, retard = 0}) => {
  const st = useEntree(retard, 20);
  return (
    <div style={{...st, display: 'inline-flex', alignItems: 'center', gap: 14, padding: '14px 28px', borderRadius: 999,
      border: `1.5px solid rgba(163,201,184,.55)`, background: 'rgba(8,21,15,.35)', color: C.sauge,
      font: `600 28px/1 ${F.body}`, letterSpacing: '.22em', textTransform: 'uppercase'}}>
      {children}
    </div>
  );
};

export const Medaillon: React.FC<{taille: number; style?: React.CSSProperties}> = ({taille, style}) => (
  <div style={{width: taille, height: taille, borderRadius: '50%', padding: taille * 0.04, background: C.blanc,
    boxShadow: '0 30px 60px -20px rgba(0,0,0,.6)', ...style}}>
    <Img src={staticFile('img/logo.webp')} style={{width: '100%', height: '100%', borderRadius: '50%', display: 'block'}} />
  </div>
);
