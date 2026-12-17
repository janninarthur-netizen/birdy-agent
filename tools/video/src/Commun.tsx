import React from 'react';
import {AbsoluteFill, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {C, F} from './theme';

/** Ralentit toutes les apparitions (1 = rythme d'origine). */
export const RYTHME = 1.25;

/** Tempo de la musique : 120 BPM, un temps = 15 images à 30 i/s. */
export const TEMPS = 15;

/** Apparition douce : monte de 40 px et devient opaque, avec un retard en secondes. */
export const useEntree = (retard = 0, distance = 40) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - retard * RYTHME * fps, fps, config: {damping: 200, mass: 0.9}});
  return {opacity: p, transform: `translateY(${(1 - p) * distance}px)`};
};

/** Transition de scène : la nouvelle arrive en zoom avant, l'ancienne recule. */
export const Scene: React.FC<{duree: number; fondu?: number; children: React.ReactNode; fond?: string; sortie?: boolean}> = ({
  duree, fondu = 12, children, fond = C.nuit, sortie = true,
}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, fondu, duree - fondu, duree], [0, 1, 1, sortie ? 0 : 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const entree = interpolate(f, [0, fondu + 6], [1.12, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const recul = sortie ? interpolate(f, [duree - fondu, duree], [1, 0.92], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)}) : 1;
  return <AbsoluteFill style={{background: fond, opacity: o, overflow: 'hidden', transform: `scale(${fondu > 1 ? entree * recul : recul})`}}>{children}</AbsoluteFill>;
};

/** Petit battement sur chaque temps de la musique (0 à 1). */
export const useBattement = (decalage = 0) => {
  const f = useCurrentFrame();
  const x = ((f + decalage) % TEMPS + TEMPS) % TEMPS;
  return Math.exp(-x / 3.2);
};

/** Titre qui apparaît mot par mot, chaque mot monte derrière un masque. */
export const Titre: React.FC<{texte: string; retard?: number; style?: React.CSSProperties; pas?: number}> = ({texte, retard = 0, style, pas = 0.09}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const mots = texte.split(' ');
  return (
    <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: '0.26em', ...style}}>
      {mots.map((m, i) => {
        const p = spring({frame: f - (retard + i * pas) * RYTHME * fps, fps, config: {damping: 15, mass: 0.7}});
        return (
          <span key={i} style={{display: 'inline-block', overflow: 'hidden', padding: '0.08em 0.04em 0.14em', margin: '-0.08em -0.04em -0.14em'}}>
            <span style={{display: 'inline-block', transform: `translateY(${(1 - p) * 110}%) rotate(${(1 - p) * 6}deg)`, opacity: Math.min(1, p * 1.5)}}>{m}</span>
          </span>
        );
      })}
    </div>
  );
};

/** Particules lumineuses qui montent doucement. */
export const Lucioles: React.FC<{nombre?: number}> = ({nombre = 26}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: nombre}).map((_, i) => {
        const x = random('x' + i) * 1080;
        const v = 0.6 + random('v' + i) * 1.6;
        const y = 1980 - ((random('y' + i) * 2000 + f * v * 2.2) % 2100);
        const t = 6 + random('t' + i) * 16;
        const o = (0.25 + 0.55 * random('o' + i)) * (0.6 + 0.4 * Math.sin(f / 14 + i));
        return <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 40 + i) * 18, top: y, width: t, height: t, borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(215,231,222,.95) 0%, rgba(163,201,184,.35) 45%, transparent 70%)', opacity: o}} />;
      })}
    </AbsoluteFill>
  );
};

/** Photo plein écran avec léger zoom lent et voile vert foncé. */
export const Photo: React.FC<{src: string; duree: number; voile?: number; position?: string; zoom?: [number, number]}> = ({
  src, duree, voile = 0.55, position = 'center', zoom = [1.08, 1.24],
}) => {
  const f = useCurrentFrame();
  const s = interpolate(f, [0, duree], zoom, {easing: Easing.inOut(Easing.quad)});
  return (
    <AbsoluteFill>
      <Img src={staticFile('img/' + src)} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: position, transform: `scale(${s}) translateX(${interpolate(f, [0, duree], [-1.5, 1.5])}%)`}} />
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
