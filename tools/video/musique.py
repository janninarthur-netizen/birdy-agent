"""Musique originale de la vidéo Birdy Agent : épique, façon bande-annonce.

Libre de droits (générée ici). 120 BPM, une mesure = 2 s : chaque scène de
src/Video.tsx commence sur une mesure, les gros impacts tombent sur les scènes.

    python3 musique.py   ->  public/musique.mp3
"""
import subprocess
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
BEAT = 0.5
BAR = 2.0
FIN = 29.75 * BAR
N = int((FIN + 0.3) * SR)
rng = np.random.default_rng(11)

# Mesures où commencent les scènes : 0 3 8 11 16 19 22 26
IMPACTS = [0, 3, 8, 11, 19, 22, 26]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def vide():
    return np.zeros(N)


def poser(buf, sig, t, g=1.0):
    i = int(round(t * SR))
    if i >= N or i + len(sig) <= 0:
        return
    j = min(N, i + len(sig))
    buf[i:j] += sig[: j - i] * g


def temps(dur):
    return np.arange(int(dur * SR)) / SR


def scie(f, t, voix=1, ecart=0.0):
    out = np.zeros_like(t)
    for v in range(voix):
        d = 0 if voix == 1 else (v / (voix - 1) - 0.5) * 2 * ecart
        ph = rng.random()
        out += 2 * np.mod(f * (1 + d) * t + ph, 1.0) - 1
    return out / voix


def passe_bas(x, fc, ordre=2):
    return sosfilt(butter(ordre, min(fc, SR / 2 - 100) / (SR / 2), 'low', output='sos'), x)


def passe_haut(x, fc, ordre=2):
    return sosfilt(butter(ordre, fc / (SR / 2), 'high', output='sos'), x)


def passe_bande(x, lo, hi, ordre=2):
    return sosfilt(butter(ordre, [lo / (SR / 2), hi / (SR / 2)], 'band', output='sos'), x)


def env(t, a, d):
    """Attaque linéaire puis décroissance exponentielle."""
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def tenue(t, a, r, dur):
    return np.minimum(1, t / max(a, 1e-4)) * np.clip((dur - t) / r, 0, 1)


# ---------- grille : ré mineur, i VI III VII, puis montée d'un ton ----------
GRILLE = [(50, 'm'), (46, 'M'), (53, 'M'), (48, 'M')]   # Dm Bb F C (fondamentales)


def accord(b):
    base, q = GRILLE[(b - 3) % 4] if b >= 3 else GRILLE[0]
    if b >= 22:                       # modulation +2 demi-tons pour le final
        base += 2
    tierce = 3 if q == 'm' else 4
    return base, [base, base + tierce, base + 7]


# ---------- sons ----------
def braam(fond, dur=3.2):
    t = temps(dur)
    x = sum(scie(hz(fond + o), t, voix=5, ecart=0.012) * g for o, g in ((-12, 1.0), (0, 0.9), (7, 0.6), (12, 0.4)))
    sombre = passe_bas(x, 260)
    clair = passe_bas(x, 1800)
    ouv = np.exp(-t / 0.35)
    y = sombre * (1 - ouv) + clair * ouv
    y = np.tanh(y * 2.5) * tenue(t, 0.02, 1.4, dur) * np.exp(-t / 1.8)
    return y


def boom(dur=3.0):
    t = temps(dur)
    f = 30 + 70 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.9)
    n = passe_bas(rng.standard_normal(len(t)), 900) * np.exp(-t / 0.18) * 0.8
    c = passe_haut(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.6) * 0.25   # cymbale inversée courte
    return np.tanh((s * 1.4 + n + c) * 1.3)


def taiko(f0=70, dur=0.9):
    t = temps(dur)
    f = f0 * (1 + 0.6 * np.exp(-t * 30))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22)
    n = passe_bande(rng.standard_normal(len(t)), 150, 1200) * np.exp(-t / 0.05) * 0.7
    return np.tanh((s + n) * 1.6)


def caisse(dur=0.3):
    t = temps(dur)
    n = passe_bande(rng.standard_normal(len(t)), 900, 6000) * np.exp(-t / 0.07)
    b = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.6
    return n + b


def tic(dur=0.05):
    t = temps(dur)
    return passe_haut(rng.standard_normal(len(t)), 4000) * np.exp(-t / 0.008)


def corde(m, dur, eclat=2600):
    t = temps(dur)
    x = scie(hz(m), t, voix=3, ecart=0.006)
    return passe_bas(x, eclat) * env(t, 0.006, dur * 0.45)


def cuivres(notes, dur):
    t = temps(dur)
    x = sum(scie(hz(m), t, voix=3, ecart=0.005) for m in notes)
    sombre, clair = passe_bas(x, 500), passe_bas(x, 2600)
    o = np.exp(-t / 0.25)
    return np.tanh((sombre * (1 - o) + clair * o) * 1.4) * tenue(t, 0.015, 0.35, dur)


def choeur(notes, dur):
    t = temps(dur)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    x = np.zeros_like(t)
    for m in notes:
        for d in (-0.006, 0, 0.006):
            ph = 2 * np.pi * np.cumsum(hz(m) * (1 + d) * vib) / SR
            x += sum(np.sin(k * ph + rng.random() * 6) / k for k in range(1, 18))
    # formants de la voyelle « aah »
    y = passe_bande(x, 650, 1000) + 0.6 * passe_bande(x, 1050, 1300) + 0.25 * passe_bande(x, 2600, 3200)
    return y * tenue(t, 0.6, 0.8, dur)


def piano(m, dur=1.6):
    t = temps(dur)
    f = hz(m)
    x = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.6 + k * 0.9)) / k for k in range(1, 9))
    return x * np.minimum(1, t / 0.003)


def montee(dur):
    t = temps(dur)
    n = passe_haut(rng.standard_normal(len(t)), 1500) * (t / dur) ** 2.2 * 0.5
    f = 200 * 2 ** (3 * t / dur)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / dur) ** 2 * 0.25
    return n + s


# ---------- pistes ----------
P = {k: vide() for k in ('impact', 'perc', 'cordes', 'cuivres', 'choeur', 'basse', 'piano', 'fx', 'tic')}
NB = 30


def section(b):
    if b < 3:
        return 'intro'
    if b < 8:
        return 'monte'
    if b < 16:
        return 'plein'
    if b < 18:
        return 'souffle'
    if b == 18:
        return 'tension'
    if b < 26:
        return 'final'
    return 'fin'


for b in IMPACTS:
    poser(P['impact'], boom(), b * BAR, 1.0)
    fond, _ = accord(b)
    poser(P['impact'], braam(fond - 12 if fond > 45 else fond), b * BAR, 0.75)
# dernier coup sur la toute fin
poser(P['impact'], boom(2.5), 28 * BAR, 0.9)
poser(P['impact'], braam(accord(28)[0] - 12, 3.5), 28 * BAR, 0.8)

for b in range(NB):
    t0 = b * BAR
    if t0 >= FIN:
        break
    sec = section(b)
    fond, notes = accord(b)

    # tic-tac de tension
    if sec in ('intro', 'monte', 'tension'):
        for k in range(8):
            poser(P['tic'], tic(), t0 + k * BEAT / 2, 0.5 if k % 2 == 0 else 0.3)

    # cordes en ostinato (doubles croches)
    if sec in ('monte', 'plein', 'final', 'tension') or (sec == 'intro' and b == 2):
        motif = [0, 0, 12, 0, 7, 0, 12, 7, 0, 0, 12, 0, 7, 12, 15 if notes[1] - fond == 3 else 16, 12]
        vol = {'intro': 0.25, 'monte': 0.35 + 0.08 * (b - 3), 'plein': 0.75, 'tension': 0.6, 'final': 0.85}[sec]
        for k, o in enumerate(motif):
            poser(P['cordes'], corde(fond + o, 0.16, 1800 if sec == 'monte' else 3200), t0 + k * BEAT / 4,
                  vol * (1.0 if k % 4 == 0 else 0.7))

    # basse tenue
    if sec in ('monte', 'plein', 'final', 'fin', 'tension'):
        t = temps(BAR + 0.1)
        x = passe_bas(scie(hz(fond - 24), t, voix=2, ecart=0.004), 220) + 0.7 * np.sin(2 * np.pi * hz(fond - 24) * t)
        poser(P['basse'], x * tenue(t, 0.03, 0.15, BAR + 0.1), t0, 0.7)

    # percussions épiques
    if sec in ('plein', 'final'):
        motif_t = [(0, 70, 1.0), (1.5, 90, 0.6), (2, 70, 0.9), (3, 110, 0.6), (3.5, 110, 0.7)]
        for q, f0, g in motif_t:
            poser(P['perc'], taiko(f0), t0 + q * BEAT, g)
        for q in (1, 3):
            poser(P['perc'], caisse(), t0 + q * BEAT, 0.45)
    elif sec == 'monte':
        poser(P['perc'], taiko(65), t0, 0.7)
        poser(P['perc'], taiko(65), t0 + 2 * BEAT, 0.55)
        if b >= 6:
            for q in (1, 3):
                poser(P['perc'], taiko(100), t0 + q * BEAT, 0.4)
    elif sec == 'tension':     # roulement qui accélère vers le drop
        n = 0
        tk = 0.0
        while tk < BAR - 0.02:
            poser(P['perc'], caisse(0.12), t0 + tk, 0.2 + 0.7 * tk / BAR)
            pas = 0.25 if tk < 0.5 else (0.125 if tk < 1.2 else 0.0625)
            tk += pas
            n += 1

    # cuivres sur les temps forts
    if sec in ('plein', 'final'):
        for q, d in ((0, 0.7), (1.5, 0.25), (2, 0.9)):
            poser(P['cuivres'], cuivres([fond - 12, fond - 5, fond], d), t0 + q * BEAT, 0.42)

    # chœur
    if sec in ('plein', 'final', 'fin') or b == 2:
        poser(P['choeur'], choeur([n + 12 for n in notes], BAR + 0.4), t0, 0.5 if sec != 'fin' else 0.6)

    # piano dans la respiration et au tout début
    if sec in ('souffle', 'intro') and b > 0:
        for k, o in enumerate([12, 19, 24, 19, 15 if notes[1] - fond == 3 else 16, 19, 24, 31]):
            poser(P['piano'], piano(fond + o), t0 + k * BEAT / 2, 0.45)

    # montées avant les gros impacts
    if b + 1 in IMPACTS and b + 1 not in (0,):
        poser(P['fx'], montee(BAR), t0, 0.7 if b + 1 in (11, 19, 26) else 0.4)

# accord final tenu
fond, notes = accord(28)
poser(P['choeur'], choeur([n + 12 for n in notes], 3.8), 28 * BAR, 0.6)


# ---------- mixage ----------
def reverb(x, dur=2.8, seed=0, couleur=0.6):
    r = np.random.default_rng(seed)
    t = temps(dur)
    ir = passe_bas(r.standard_normal(len(t)), 5000) * np.exp(-t * 2.2)
    ir[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    y = fftconvolve(x, ir)[:N]
    return y / np.sqrt(np.sum(ir ** 2)) * 0.06 * couleur


def norm(x):
    m = np.max(np.abs(x))
    return x / m if m else x


mix = {
    'impact': 0.95, 'perc': 0.8, 'cordes': 0.45, 'cuivres': 0.55, 'choeur': 0.32,
    'basse': 0.5, 'piano': 0.35, 'fx': 0.45, 'tic': 0.18,
}
pistes = {k: norm(v) * g for k, v in P.items() for g in [mix[k]]}
sec_ = sum(pistes.values())
envoi = pistes['perc'] * 0.6 + pistes['cordes'] * 0.8 + pistes['cuivres'] * 0.7 + pistes['choeur'] * 1.2 + pistes['piano'] + pistes['impact'] * 0.5
gauche = sec_ + reverb(envoi, seed=3) + pistes['cordes'] * 0.15 - pistes['piano'] * 0.1
droite = sec_ + reverb(envoi, seed=4) - pistes['cordes'] * 0.15 + pistes['piano'] * 0.1

st = np.stack([gauche, droite], axis=1)
st = np.tanh(norm(st) * 1.5)
fin_i = int(FIN * SR)
fo = int(1.8 * SR)
e = np.ones(N)
e[fin_i - fo:fin_i] = np.linspace(1, 0, fo) ** 1.3
e[fin_i:] = 0
st *= e[:, None]
st = norm(st) * 0.89

pcm = (st * 32767).astype('<i2').tobytes()
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                '-c:a', 'libmp3lame', '-b:a', '192k', 'public/musique.mp3'], input=pcm, check=True)
print('public/musique.mp3', round(FIN, 2), 's')
