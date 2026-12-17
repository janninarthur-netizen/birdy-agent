import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {C, F} from './theme';
import {Etiquette, Medaillon, Photo, useEntree} from './Commun';

const centre: React.CSSProperties = {display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', textAlign: 'center', padding: '0 90px'};
const s = (f: number, fps: number) => f / fps;

/* 1. Ouverture : logo, marque, slogan */
export const Ouverture: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - 6, fps, config: {damping: 14, mass: 0.8}});
  const halo = interpolate(f, [0, 90], [0.2, 0.55], {extrapolateRight: 'clamp'});
  const marque = 'BIRDY AGENT';
  return (
    <AbsoluteFill style={{...centre, background: `radial-gradient(circle at 50% 42%, rgba(47,122,85,${halo}) 0%, ${C.fonce} 40%, ${C.nuit} 80%)`}}>
      <Medaillon taille={330} style={{transform: `scale(${0.6 + 0.4 * p}) rotate(${(1 - p) * -25}deg)`, opacity: p}} />
      <div style={{marginTop: 70, font: `700 66px/1 ${F.brand}`, letterSpacing: '.32em', color: C.blanc, marginLeft: '.32em'}}>
        {marque.split('').map((ch, i) => {
          const o = interpolate(f, [24 + i * 2.5, 34 + i * 2.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return <span key={i} style={{opacity: o}}>{ch}</span>;
        })}
      </div>
      <div style={{...useEntree(1.6), marginTop: 46, font: `700 150px/1 ${F.display}`, color: C.blanc}}>Le golf</div>
      <div style={{...useEntree(1.95), marginTop: 6, font: `italic 700 150px/1 ${F.display}`, color: C.sauge}}>sur mesure.</div>
    </AbsoluteFill>
  );
};

/* 2. Écrire à Birdy : une conversation */
const Bulle: React.FC<{de: 'moi' | 'birdy'; children: React.ReactNode; style?: React.CSSProperties}> = ({de, children, style}) => (
  <div style={{alignSelf: de === 'moi' ? 'flex-end' : 'flex-start', maxWidth: '86%', padding: '26px 32px', borderRadius: 34,
    borderBottomRightRadius: de === 'moi' ? 10 : 34, borderBottomLeftRadius: de === 'birdy' ? 10 : 34,
    background: de === 'moi' ? C.sauge : C.blanc, color: de === 'moi' ? C.nuit : C.pine,
    font: `500 38px/1.35 ${F.body}`, textAlign: 'left', boxShadow: '0 18px 40px -22px rgba(0,0,0,.45)', ...style}}>{children}</div>
);

export const Conversation: React.FC<{duree: number}> = ({duree}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = s(f, fps);
  const question = 'Un 18 trous autour de Lyon dimanche matin ?';
  const nq = Math.floor(interpolate(t, [1.1, 2.6], [0, question.length], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const reponse = 'Je vous montre les golfs autour de Lyon et je prépare votre demande de départ.';
  const tape = t > 2.9 && t < 3.6;
  const nr = Math.floor(interpolate(t, [3.6, 5.0], [0, reponse.length], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const carte = useEntree(0.5, 60);
  return (
    <AbsoluteFill>
      <Photo src="green-coucher-soleil.webp" duree={duree} voile={0.55} />
      <AbsoluteFill style={{...centre, justifyContent: 'flex-start', paddingTop: 230}}>
        <div style={{...useEntree(0.1), font: `700 96px/1.02 ${F.display}`, color: C.blanc}}>Écrivez à Birdy,</div>
        <div style={{...useEntree(0.3), font: `italic 700 96px/1.02 ${F.display}`, color: C.sauge, marginTop: 8}}>comme à un ami golfeur.</div>
        <div style={{...carte, marginTop: 90, width: '100%', borderRadius: 44, background: 'rgba(8,21,15,.72)', border: '1.5px solid rgba(163,201,184,.3)', padding: 36, display: 'flex', flexDirection: 'column', gap: 26}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 20, paddingBottom: 22, borderBottom: '1.5px solid rgba(163,201,184,.2)'}}>
            <Img src={staticFile('img/logo.webp')} style={{width: 84, height: 84, borderRadius: '50%', border: '3px solid #fff'}} />
            <div style={{textAlign: 'left'}}>
              <div style={{font: `700 38px/1.1 ${F.body}`, color: C.blanc}}>Birdy</div>
              <div style={{font: `500 26px/1.3 ${F.body}`, color: C.sauge}}>● Répond tout de suite</div>
            </div>
          </div>
          {nq > 0 && <Bulle de="moi">{question.slice(0, nq)}</Bulle>}
          {tape && <Bulle de="birdy" style={{letterSpacing: '.3em'}}>{'•••'.slice(0, 1 + (Math.floor(f / 6) % 3))}</Bulle>}
          {nr > 0 && <Bulle de="birdy">{reponse.slice(0, nr)}</Bulle>}
        </div>
        <div style={{...useEntree(4.9), marginTop: 44, font: `500 36px/1.4 ${F.body}`, color: C.menthe}}>Un conseiller confirme l’horaire et le prix.</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* 3. Réserver un parcours : compteur */
export const Parcours: React.FC<{duree: number}> = ({duree}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const n = Math.round(interpolate(f, [0.5 * fps, 2.2 * fps], [0, 621], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)}));
  return (
    <AbsoluteFill>
      <Photo src="6573665-1600.webp" duree={duree} voile={0.5} />
      <AbsoluteFill style={centre}>
        <Etiquette>Réserver un parcours</Etiquette>
        <div style={{...useEntree(0.3), marginTop: 60, font: `700 300px/0.9 ${F.display}`, color: C.blanc, fontVariantNumeric: 'tabular-nums'}}>{n}</div>
        <div style={{...useEntree(0.5), font: `italic 700 92px/1 ${F.display}`, color: C.sauge}}>golfs en France</div>
        <div style={{...useEntree(1.4), marginTop: 50, font: `500 40px/1.45 ${F.body}`, color: C.menthe, maxWidth: 820}}>
          dont 413 avec un parcours 18 trous.<br />Vous choisissez, un conseiller réserve votre départ.
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* 4. Voyages : diaporama de destinations */
const DESTS: [string, string, string][] = [
  ['18141984-1600.webp', 'Algarve', 'Portugal'],
  ['30142699-1600.webp', 'Marrakech', 'Maroc'],
  ['17937827-1600.webp', 'Île Maurice', 'Océan Indien'],
  ['14504325-1600.webp', 'Côte d’Azur', 'France'],
];
export const Voyages: React.FC<{duree: number}> = ({duree}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pas = Math.floor((duree - 6) / DESTS.length);
  return (
    <AbsoluteFill>
      {DESTS.map(([img, nom, pays], i) => {
        const debut = i * pas;
        const o = interpolate(f, [debut - 10, debut + 4, debut + pas, debut + pas + 12], [0, 1, 1, 0],
          {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        const derniere = i === DESTS.length - 1;
        const op = derniere ? interpolate(f, [debut - 10, debut + 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : o;
        const lt = f - debut;
        const lo = interpolate(lt, [4, 16, pas - 4, pas + 6], [0, 1, 1, derniere ? 1 : 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        return (
          <AbsoluteFill key={nom} style={{opacity: op}}>
            <Photo src={img} duree={pas + 24} voile={0.42} zoom={[1.04, 1.14]} />
            <div style={{position: 'absolute', left: 90, bottom: 300, opacity: lo, transform: `translateX(${(1 - lo) * -30}px)`, textAlign: 'left'}}>
              <div style={{font: `600 30px/1 ${F.body}`, letterSpacing: '.24em', textTransform: 'uppercase', color: C.sauge}}>{pays}</div>
              <div style={{font: `700 120px/1 ${F.display}`, color: C.blanc, marginTop: 12}}>{nom}</div>
            </div>
          </AbsoluteFill>
        );
      })}
      <AbsoluteFill style={{...centre, justifyContent: 'flex-start', paddingTop: 230}}>
        <Etiquette>Voyages golf</Etiquette>
        <div style={{...useEntree(0.25), marginTop: 46, font: `700 150px/0.95 ${F.display}`, color: C.blanc}}>55 destinations</div>
        <div style={{...useEntree(0.5), marginTop: 18, font: `italic 700 74px/1.05 ${F.display}`, color: C.sauge}}>entre amis, en club ou en séminaire</div>
        <div style={{...useEntree(0.9), marginTop: 34, font: `500 38px/1.4 ${F.body}`, color: C.menthe}}>Un conseiller obtient les vrais tarifs.</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* 5. Débuter : liste qui se remplit */
const Liste: React.FC<{items: string[]; debut: number}> = ({items, debut}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: 26, marginTop: 70, width: '100%'}}>
    {items.map((x, i) => {
      const st = useEntree(debut + i * 0.35, 30);
      return (
        <div key={x} style={{...st, display: 'flex', alignItems: 'center', gap: 28, padding: '30px 38px', borderRadius: 30,
          background: 'rgba(255,255,255,.07)', border: '1.5px solid rgba(163,201,184,.28)', textAlign: 'left'}}>
          <div style={{flex: 'none', width: 64, height: 64, borderRadius: '50%', background: C.sauge, color: C.nuit, display: 'flex', alignItems: 'center', justifyContent: 'center', font: `700 32px/1 ${F.body}`}}>{i + 1}</div>
          <div style={{font: `600 42px/1.2 ${F.body}`, color: C.blanc}}>{x}</div>
        </div>
      );
    })}
  </div>
);

export const Debuter: React.FC = () => (
  <AbsoluteFill style={{...centre, background: `radial-gradient(circle at 50% 30%, ${C.green} 0%, ${C.fonce} 45%, ${C.nuit} 100%)`}}>
    <Etiquette>Débuter le golf</Etiquette>
    <div style={{...useEntree(0.25), marginTop: 50, font: `700 112px/1 ${F.display}`, color: C.blanc}}>Bien commencer,</div>
    <div style={{...useEntree(0.4), font: `italic 700 112px/1.05 ${F.display}`, color: C.sauge}}>sans jargon.</div>
    <Liste debut={0.9} items={['Les 5 étapes du débutant', 'Les bases du swing', 'Le lexique du golf', 'Le starter pack']} />
  </AbsoluteFill>
);

/* 6. Cours avec un pro : pastilles */
export const Cours: React.FC<{duree: number}> = ({duree}) => {
  const types = ['Initiation', 'Cours individuels', 'Stages', 'Parcours accompagné', 'Analyse vidéo', 'Trackman'];
  return (
    <AbsoluteFill>
      <Photo src="green-coucher-soleil.webp" duree={duree} voile={0.62} position="60% center" />
      <AbsoluteFill style={centre}>
        <Etiquette>Cours avec un pro</Etiquette>
        <div style={{...useEntree(0.25), marginTop: 50, font: `700 120px/1 ${F.display}`, color: C.blanc}}>Le bon pro,</div>
        <div style={{...useEntree(0.4), font: `italic 700 120px/1.05 ${F.display}`, color: C.sauge}}>pour chaque swing.</div>
        <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 20, marginTop: 70}}>
          {types.map((x, i) => (
            <div key={x} style={{...useEntree(0.9 + i * 0.22, 24), padding: '22px 34px', borderRadius: 999, background: C.blanc, color: C.pine, font: `600 38px/1 ${F.body}`}}>{x}</div>
          ))}
        </div>
        <div style={{...useEntree(2.4), marginTop: 60, font: `500 38px/1.4 ${F.body}`, color: C.menthe}}>Dans le golf de votre choix, partout en France.</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* 7. Comment ça marche */
export const Etapes: React.FC = () => {
  const items: [string, string][] = [
    ['Vous écrivez à Birdy', 'En une phrase, comme à un ami golfeur.'],
    ['Birdy prépare votre demande', 'Parcours, séjour ou cours : les bonnes pistes.'],
    ['Un conseiller confirme', 'L’horaire et le vrai prix. Rien n’est réservé sans votre accord.'],
  ];
  return (
    <AbsoluteFill style={{...centre, background: `linear-gradient(180deg, ${C.fonce} 0%, ${C.nuit} 100%)`}}>
      <Etiquette>Comment ça marche</Etiquette>
      <div style={{...useEntree(0.25), marginTop: 50, font: `700 116px/1 ${F.display}`, color: C.blanc}}>De la question</div>
      <div style={{...useEntree(0.4), font: `italic 700 116px/1.05 ${F.display}`, color: C.sauge}}>au départ.</div>
      <div style={{display: 'flex', flexDirection: 'column', gap: 30, marginTop: 80, width: '100%'}}>
        {items.map(([t, d], i) => (
          <div key={t} style={{...useEntree(0.9 + i * 0.55, 30), display: 'flex', gap: 30, alignItems: 'flex-start', textAlign: 'left', padding: '34px 38px', borderRadius: 32, background: 'rgba(255,255,255,.06)', border: '1.5px solid rgba(163,201,184,.25)'}}>
            <div style={{flex: 'none', font: `700 92px/0.8 ${F.display}`, color: C.sauge, width: 70}}>{i + 1}</div>
            <div>
              <div style={{font: `700 44px/1.2 ${F.body}`, color: C.blanc}}>{t}</div>
              <div style={{marginTop: 10, font: `400 34px/1.4 ${F.body}`, color: C.menthe}}>{d}</div>
            </div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* 8. Fin : adresse, QR code, contact */
export const Fin: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - 4, fps, config: {damping: 16}});
  const brille = interpolate(f, [1.2 * fps, 2.4 * fps], [-120, 220], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{...centre, background: `radial-gradient(circle at 50% 38%, rgba(47,122,85,.55) 0%, ${C.fonce} 42%, ${C.nuit} 85%)`}}>
      <Medaillon taille={220} style={{transform: `scale(${0.7 + 0.3 * p})`, opacity: p}} />
      <div style={{...useEntree(0.3), marginTop: 44, font: `700 52px/1 ${F.brand}`, letterSpacing: '.3em', marginLeft: '.3em', color: C.blanc}}>BIRDY AGENT</div>
      <div style={{...useEntree(0.45), marginTop: 22, font: `italic 700 84px/1 ${F.display}`, color: C.sauge}}>Le golf sur mesure.</div>
      <div style={{...useEntree(0.8, 30), marginTop: 70, position: 'relative', overflow: 'hidden', padding: '30px 64px', borderRadius: 999, background: C.blanc, color: C.pine, font: `700 66px/1 ${F.body}`, letterSpacing: '.01em'}}>
        birdyagent.com
        <div style={{position: 'absolute', top: 0, bottom: 0, width: 90, left: `${brille}%`, background: 'linear-gradient(90deg, transparent, rgba(163,201,184,.55), transparent)', transform: 'skewX(-20deg)'}} />
      </div>
      <div style={{...useEntree(1.1, 30), marginTop: 60, display: 'flex', alignItems: 'center', gap: 44, textAlign: 'left'}}>
        <div style={{width: 260, height: 260, background: C.blanc, borderRadius: 30, padding: 22}}>
          <Img src={staticFile('qr.svg')} style={{width: '100%', height: '100%', display: 'block'}} />
        </div>
        <div>
          <div style={{font: `600 26px/1 ${F.body}`, letterSpacing: '.26em', color: C.sauge, textTransform: 'uppercase'}}>Scannez-moi</div>
          <div style={{marginTop: 22, font: `700 50px/1.1 ${F.body}`, color: C.blanc}}>06 16 21 34 47</div>
          <div style={{marginTop: 10, font: `500 32px/1.3 ${F.body}`, color: C.menthe}}>appel ou WhatsApp</div>
        </div>
      </div>
      <div style={{...useEntree(1.5), marginTop: 70, font: `500 34px/1.4 ${F.body}`, color: C.menthe}}>Demande gratuite et sans engagement.</div>
    </AbsoluteFill>
  );
};
