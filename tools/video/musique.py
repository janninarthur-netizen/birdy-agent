"""Musique originale de la vidéo Birdy Agent (libre de droits, générée ici).

120 BPM, sol majeur, grille G D Em C. Les changements de scène tombent sur
les mesures : la structure suit PLAN dans src/Video.tsx.

    python3 musique.py   ->  public/musique.mp3
"""
import subprocess
import numpy as np
from scipy.signal import fftconvolve, lfilter

SR = 44100
BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
FIN = 29.75 * BAR          # durée de la vidéo
TOTAL = FIN + 0.2
N = int(TOTAL * SR)
rng = np.random.default_rng(7)

def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def piste():
    return np.zeros(N)

def poser(buf, sig, t):
    i = int(t * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    buf[i:j] += sig[: j - i]

def scie(f, dur, harm=14, detune=0.0, clarte=1.0):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for d in ([0.0] if detune == 0 else [-detune, detune]):
        ff = f * (1 + d)
        for k in range(1, harm + 1):
            if ff * k > 15000:
                break
            out += np.sin(2 * np.pi * ff * k * t + k) / (k ** (1.0 + 0.6 / clarte))
    return out, t

def enveloppe(t, a, r, dur):
    e = np.minimum(1, t / max(a, 1e-4))
    e *= np.clip((dur - t) / r, 0, 1)
    return e

# ---------- grille ----------
G = [55, 59, 62, 67]; D = [54, 57, 62, 66]; Em = [55, 59, 64, 67]; Cm = [55, 60, 64, 67]
ACC = {'G': G, 'D': D, 'Em': Em, 'C': Cm}
BASSE = {'G': 43, 'D': 38, 'Em': 40, 'C': 36}
BOUCLE = ['G', 'D', 'Em', 'C']
def accord(b):            # la boucle démarre au drop (mesure 3)
    return BOUCLE[(b - 3) % 4]

NB = int(np.ceil(29.75))

# sections
def plein(b):  return (3 <= b <= 15) or (19 <= b <= 27)
def pause(b):  return b in (16, 17)
def montee(b): return b in (2, 18)
def melodie(b): return (11 <= b <= 15) or (19 <= b <= 27)

kick, clap, hat, bass, pad, arp, lead, fx = [piste() for _ in range(8)]
pompe = np.ones(N)

# ---------- batterie ----------
def son_kick():
    t = np.arange(int(0.38 * SR)) / SR
    f = 46 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7.5) + 0.25 * np.exp(-t * 300) * rng.standard_normal(len(t))

def son_clap():
    t = np.arange(int(0.25 * SR)) / SR
    n = rng.standard_normal(len(t))
    n = lfilter([1, -1], [1, -0.55], n)
    e = np.exp(-t * 18) + sum(np.exp(-(t - d) * 160) * (t >= d) for d in (0, 0.011, 0.022))
    return n * e * 0.5

def son_hat(dec=55):
    t = np.arange(int(0.12 * SR)) / SR
    n = lfilter([1, -1], [1, 0.2], rng.standard_normal(len(t)))
    return n * np.exp(-t * dec) * 0.35

K, CL = son_kick(), son_clap()
for b in range(NB):
    t0 = b * BAR
    if t0 >= FIN:
        break
    for q in range(4):
        tb = t0 + q * BEAT
        if tb >= FIN - 0.05:
            continue
        if plein(b):
            poser(kick, K, tb)
            i = int(tb * SR)
            L = int(0.32 * SR)
            env = 1 - 0.75 * np.exp(-np.arange(L) / SR * 9)
            j = min(N, i + L)
            pompe[i:j] = np.minimum(pompe[i:j], env[: j - i])
        if (plein(b) or pause(b)) and q in (1, 3):
            poser(clap, CL, tb)
        if plein(b) or pause(b) or montee(b):
            poser(hat, son_hat(40), tb + BEAT / 2)
            if plein(b):
                for s in (0.25, 0.75):
                    poser(hat, son_hat(90) * 0.45, tb + s * BEAT)
    if montee(b):          # roulement de caisse claire
        for k in range(16):
            tk = t0 + k * BAR / 16
            poser(clap, CL * (0.15 + 0.6 * k / 16), tk)

# ---------- basse (contretemps) ----------
for b in range(NB):
    if not (plein(b) or b == 28):
        continue
    if b * BAR >= FIN:
        break
    m = BASSE[accord(b)]
    for q in range(4):
        tb = b * BAR + q * BEAT + BEAT / 2
        dur = BEAT * 0.45
        sig, t = scie(hz(m), dur, harm=8, clarte=0.6)
        sig += 0.6 * np.sin(2 * np.pi * hz(m - 12) * t)
        poser(bass, sig * enveloppe(t, 0.005, 0.05, dur) * np.exp(-t * 3), tb)

# ---------- nappe ----------
for b in range(NB):
    t0 = b * BAR
    if t0 >= FIN:
        break
    dur = min(BAR + 0.15, FIN + 0.2 - t0)
    if b >= 28:
        dur = FIN + 0.2 - t0
    notes = ACC['G'] if b >= 28 else ACC[accord(b)]
    clar = 0.35 + 0.65 * min(1, b / 3) if b < 3 else (0.6 if pause(b) else 1.0)
    for m in notes:
        sig, t = scie(hz(m), dur, harm=12, detune=0.004, clarte=clar)
        poser(pad, sig * enveloppe(t, 0.12, 0.25, dur) * 0.13, t0)
    if b >= 28:
        break

# ---------- arpège ----------
MOTIF = [0, 2, 1, 3, 2, 1, 3, 2]
for b in range(1, NB):
    t0 = b * BAR
    if t0 >= FIN - 0.1:
        break
    notes = [m + 12 for m in (ACC['G'] if b >= 28 else ACC[accord(b)])]
    for k, idx in enumerate(MOTIF):
        tk = t0 + k * BEAT / 2
        if tk >= FIN - 0.1:
            break
        dur = 0.42
        sig, t = scie(hz(notes[idx]), dur, harm=10, clarte=0.8)
        sig = sig * np.exp(-t * 9) * enveloppe(t, 0.003, 0.04, dur)
        vol = 0.13 if b < 3 else 0.17
        poser(arp, sig * vol * (1.0 if k % 2 == 0 else 0.8), tk)

# ---------- mélodie (cloche douce) ----------
# (croche de départ, note, durée en croches) pour 4 mesures G D Em C
PHRASE = [
    (0, 71, 2), (2, 74, 2), (4, 79, 3), (7, 78, 1),
    (8, 76, 2), (10, 74, 2), (12, 78, 3), (15, 74, 1),
    (16, 76, 2), (18, 79, 2), (20, 83, 3), (23, 81, 1),
    (24, 79, 2), (26, 76, 2), (28, 74, 4),
]
def cloche(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6)
         + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 10))
    return s * np.exp(-t * 2.8) * enveloppe(t, 0.004, 0.08, dur)

debut_phrase = 3
for b in range(NB):
    if not melodie(b):
        continue
    pos = (b - debut_phrase) % 4
    t0 = b * BAR
    for c, m, l in PHRASE:
        if c // 8 != pos:
            continue
        tc = t0 + (c % 8) * BEAT / 2
        if tc >= FIN - 0.1:
            continue
        poser(lead, cloche(hz(m), l * BEAT / 2 + 0.35) * 0.22, tc)

# ---------- effets : montées et crash ----------
def montee_bruit(dur):
    t = np.arange(int(dur * SR)) / SR
    n = rng.standard_normal(len(t))
    a = 0.2 + 0.75 * (t / dur)
    n = lfilter([1 - 0.9], [1, -0.9], n) * 0 + n
    return lfilter([1, -1], [1, -0.3], n) * (t / dur) ** 2 * 0.22 * a

def crash():
    t = np.arange(int(2.2 * SR)) / SR
    n = lfilter([1, -1], [1, 0.1], rng.standard_normal(len(t)))
    return n * np.exp(-t * 2.2) * 0.22

for b in (2, 18):
    poser(fx, montee_bruit(BAR), b * BAR)
for b in (3, 11, 19, 26):
    poser(fx, crash(), b * BAR)

# ---------- mixage ----------
def reverb(x, dur=1.8, seed=0):
    r = np.random.default_rng(seed)
    t = np.arange(int(dur * SR)) / SR
    ir = r.standard_normal(len(t)) * np.exp(-t * 3.2)
    ir = lfilter([0.3], [1, -0.7], ir)
    y = fftconvolve(x, ir)[:N]
    return y / (np.max(np.abs(ir)) * 40)

sec = pad * pompe * 0.9 + bass * pompe * 0.55
amb = pad * pompe + arp * 0.8 + lead * 0.9 + clap * 0.4
G_ = sec + kick * 0.95 + clap * 0.45 + hat * 0.5 + arp * pompe * 0.9 + lead + fx
D_ = G_.copy()
# un peu de largeur : arpège et charleston légèrement décalés
dec = int(0.012 * SR)
D_ += np.concatenate([np.zeros(dec), (arp * 0.25 + hat * 0.15)[:-dec]]) - (arp * 0.25 + hat * 0.15)
G_ += reverb(amb, seed=1) * 1.0
D_ += reverb(amb, seed=2) * 1.0

st = np.stack([G_, D_], axis=1)
st = np.tanh(st / np.max(np.abs(st)) * 1.3)
# fondu de fin
fin_i = int(FIN * SR)
fo = int(2.5 * SR)
env = np.ones(N)
env[fin_i - fo:fin_i] = np.linspace(1, 0, fo) ** 1.5
env[fin_i:] = 0
st *= env[:, None]
fi = int(0.05 * SR)
st[:fi] *= np.linspace(0, 1, fi)[:, None]
st = st / np.max(np.abs(st)) * 0.89

pcm = (st * 32767).astype('<i2').tobytes()
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                '-c:a', 'libmp3lame', '-b:a', '192k', 'public/musique.mp3'], input=pcm, check=True)
print('public/musique.mp3', round(FIN, 2), 's')
