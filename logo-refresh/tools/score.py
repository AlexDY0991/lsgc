"""Original score + SFX for the 丽尚国潮 logo-refresh film, synthesised in code.
Reads the same events file as the picture (film/events.js), so every hit lands on its frame.
120 BPM, D minor pentatonic: guzheng-style plucks and glissandi, taiko, gong, 808 kit, sub bass,
pads, risers, whooshes, impacts.   usage: python3 score.py film/events.js out.wav"""
import json, re, sys
import numpy as np
from scipy import signal

SR = 48000
src = open(sys.argv[1], encoding='utf-8').read()
EV = json.loads(src[src.index('{'):src.rindex('}') + 1])
C = EV['c']; DUR = EV['duration']; BEAT = 60 / EV['bpm']
N = int(DUR * SR)
rng = np.random.default_rng(1992)

dry = np.zeros((2, N)); verb = np.zeros((2, N)); sc_bus = np.zeros((2, N))

def tt(d): return np.arange(int(d * SR)) / SR
def mf(m): return 440 * 2 ** ((m - 69) / 12)
def sos(kind, f, order=2):
    return signal.butter(order, f, btype=kind, fs=SR, output='sos')
def filt(x, kind, f, order=2): return signal.sosfilt(sos(kind, f, order), x)
def noise(d, seed=None):
    g = np.random.default_rng(seed) if seed is not None else rng
    return g.standard_normal(int(d * SR))

def place(sig, t, gain=1.0, pan=0.0, send=0.15, bus=None):
    """mono or stereo sig at time t (s) into the dry bus (+ reverb send)."""
    if bus is None: bus = dry
    i = int(round(t * SR))
    if sig.ndim == 1:
        a = (pan + 1) * np.pi / 4
        st = np.vstack([sig * np.cos(a), sig * np.sin(a)]) * np.sqrt(2)
    else:
        st = sig
    if i < 0: st = st[:, -i:]; i = 0
    n = min(st.shape[1], N - i)
    if n <= 0: return
    bus[:, i:i + n] += st[:, :n] * gain
    if send: verb[:, i:i + n] += st[:, :n] * gain * send

# ------------------------------------------------------------------ instruments
def pluck(m, dur=2.2, bright=1.0, bend=0.0, vib=0.0):
    """guzheng-like plucked string: decaying partials, pluck-position comb, optional slide-up."""
    f = mf(m); t = tt(dur)
    ratio = 2 ** (-bend / 12 * (1 - np.minimum(t / 0.09, 1)) ** 2) if bend else 1.0
    vibr = 1 + vib * 0.007 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.25) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * ratio * vibr) / SR
    y = np.zeros_like(t)
    for h in range(1, 18):
        if f * h > 16000: break
        inh = h * np.sqrt(1 + 0.00035 * h * h)
        amp = (1 / h ** (1.15 - 0.35 * bright)) * (abs(np.sin(np.pi * h * 0.17)) + 0.12)
        dec = 1.4 + 0.75 * h ** 1.35 * (1.3 - 0.3 * bright)
        y += amp * np.sin(inh * ph) * np.exp(-dec * t)
    y *= 1 - np.exp(-t / 0.0012)
    nz = filt(noise(dur), 'bandpass', [2000, 7000]) * np.exp(-t / 0.01) * 0.25 * bright
    return (y + nz) * 0.3

def gliss(t0, notes, step, gain=0.5, pan0=-0.5, pan1=0.5, bright=1.1):
    for j, m in enumerate(notes):
        place(pluck(m, 1.6, bright), t0 + j * step, gain * (0.7 + 0.3 * j / len(notes)), mix(pan0, pan1, j / max(1, len(notes) - 1)), 0.3)

def mix(a, b, k): return a + (b - a) * k

def taiko(f0=110, dur=1.4):
    t = tt(dur); f = f0 * (0.5 + 0.5 * np.exp(-t / 0.05)); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.32) + 0.35 * np.sin(2.02 * ph) * np.exp(-t / 0.1)
    skin = filt(noise(dur), 'lowpass', 1800) * np.exp(-t / 0.025) * 0.6
    return np.tanh(1.4 * (body + skin)) * 0.9

def kick(dur=0.6):
    t = tt(dur); f = 46 + 120 * np.exp(-t / 0.032); ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t / 0.34)
    click = filt(noise(dur), 'highpass', 3000) * np.exp(-t / 0.003) * 0.35
    return np.tanh(1.8 * (y + click)) * 0.85

def clap(dur=0.4):
    t = tt(dur); n = filt(noise(dur), 'bandpass', [900, 4200])
    e = sum(np.exp(-np.maximum(t - d, 0) / 0.006) * (t >= d) for d in (0, 0.011, 0.023)) * 0.5 + np.exp(-t / 0.09) * (t >= 0.03)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04) * 0.4
    return (n * e + tone) * 0.55

def snare(dur=0.25, bright=1.0):
    t = tt(dur)
    return (filt(noise(dur), 'bandpass', [1500, 9000]) * np.exp(-t / 0.07) * bright + np.sin(2 * np.pi * 200 * t) * np.exp(-t / 0.035) * 0.5) * 0.5

def hat(open_=False):
    d = 0.35 if open_ else 0.08; t = tt(d)
    return filt(noise(d), 'highpass', 7500, 4) * np.exp(-t / (0.2 if open_ else 0.028)) * 0.32

def crash(dur=2.4, seed=None):
    t = tt(dur)
    def ch(s):
        n = filt(np.random.default_rng(s).standard_normal(len(t)), 'highpass', 3500, 2)
        return n * (np.exp(-t / 0.9) * 0.8 + np.exp(-t / 0.08) * 0.5) * (1 - np.exp(-t / 0.002))
    s = 7 if seed is None else seed
    return np.vstack([ch(s), ch(s + 1)]) * 0.33

def gong(f0=78, dur=4.0):
    t = tt(dur); y = np.zeros_like(t)
    for r, a, d in [(1, 1, 3.0), (1.52, .6, 2.4), (2.03, .5, 2.0), (2.61, .4, 1.6), (3.09, .3, 1.3), (3.72, .25, 1.0), (4.41, .2, .8), (5.13, .15, .6)]:
        f = f0 * r * (1 + 0.012 * np.exp(-t / 0.4))
        y += a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / d)
    y *= 1 - np.exp(-t / 0.015)
    y += filt(noise(dur), 'bandpass', [300, 3000]) * np.exp(-t / 0.05) * 0.4
    return y * 0.35

def boom(dur=1.6, f0=58):
    t = tt(dur); f = f0 * (0.7 + 0.6 * np.exp(-t / 0.15)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(1.5 * np.sin(ph) * np.exp(-t / 0.55)) * 0.8 + filt(noise(dur), 'lowpass', 600) * np.exp(-t / 0.08) * 0.4

def bell(m, dur=2.5):
    f = mf(m); t = tt(dur); I = 3.5 * np.exp(-t / 0.25)
    y = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t / 1.1)
    y += 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.5)
    return y * (1 - np.exp(-t / 0.002)) * 0.3

def plink(m, dur=0.7):
    f = mf(m); t = tt(dur); fr = f * (1 + 0.6 * np.exp(-t / 0.012))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.18) * (1 - np.exp(-t / 0.001)) * 0.35

def tick(f=3200, dur=0.03):
    t = tt(dur)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.004) + filt(noise(dur), 'highpass', 4000) * np.exp(-t / 0.002) * 0.5) * 0.3

def woodblock(f=900, dur=0.12):
    t = tt(dur)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.3 * t)) * np.exp(-t / 0.025) * 0.4

def whoosh(dur=0.45, lo=300, hi=5000, peak=0.7, d0=-0.8, d1=0.8, seed=None):
    """noise through a band sweeping lo->hi; swell to 'peak' (fraction) then fade; pans d0->d1."""
    n = len(tt(dur)); t = np.arange(n) / n
    base = noise(dur, seed)
    bands = np.geomspace(lo, hi, 7); y = np.zeros(n)
    for j, fc in enumerate(bands):
        pos = j / (len(bands) - 1)
        g = np.exp(-((t - pos) / 0.28) ** 2)
        y += filt(base, 'bandpass', [fc / 1.5, min(fc * 1.5, 20000)]) * g
    env = np.where(t < peak, (t / peak) ** 2.2, ((1 - t) / (1 - peak)) ** 1.5)
    y *= env
    pan = mix(d0, d1, t); a = (pan + 1) * np.pi / 4
    return np.vstack([y * np.cos(a), y * np.sin(a)]) * np.sqrt(2) * 0.5

def riser(dur, lo=200, hi=9000, m0=50, m1=86):
    n = len(tt(dur)); u = np.arange(n) / n
    y = whoosh(dur, lo, hi, 0.97, -0.3, 0.3)[0] * 0.9
    f = mf(m0) * (mf(m1) / mf(m0)) ** (u ** 1.6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3.01 * ph)) * (0.6 + 0.4 * np.sin(2 * np.pi * (4 + 20 * u ** 2) * u * dur))
    y = y + tone * 0.12 * u ** 1.5
    return y * (u ** 1.8)

def reverse_swell(dur, seed=3):
    c = crash(dur + 0.2, seed)[:, :int(dur * SR)][:, ::-1]
    return c * 1.2

def stutter(m, t0, reps=4, step=0.03):
    p = pluck(m, 0.2, 1.4)[:int(0.03 * SR)]
    for r in range(reps):
        q = np.round(p * 6) / 6
        place(q * (1 - 0.15 * r), t0 + r * step, 0.7, (-1) ** r * 0.6, 0.05)
    t = tt(0.06)
    sq = np.sign(np.sin(2 * np.pi * (1600 - 9000 * t) * t)) * np.exp(-t / 0.02) * 0.12
    place(sq, t0, 1.0, 0, 0.05)

def supersaw(m, dur, att=0.25, rel=0.6, cut=2600):
    t = tt(dur + rel); y = np.zeros_like(t)
    for dt in (-0.12, -0.06, 0, 0.06, 0.12):
        f = mf(m) * 2 ** (dt / 12)
        y += 2 * ((f * t + rng.random()) % 1) - 1
    env = np.minimum(t / att, 1) * np.where(t > dur, np.exp(-(t - dur) / (rel / 3)), 1)
    return filt(y * env, 'lowpass', cut) * 0.06

def sub(m, dur, rel=0.15):
    t = tt(dur + rel); f = mf(m)
    y = np.sin(2 * np.pi * f * t); y = np.tanh(2.2 * y) * 0.6 + 0.4 * y
    env = np.minimum(t / 0.01, 1) * np.where(t > dur, np.exp(-(t - dur) / 0.05), 1)
    return y * env * 0.42

def stamp():
    t = tt(1.2)
    thud = np.sin(2 * np.pi * np.cumsum(70 * (1 + 0.8 * np.exp(-t / 0.02))) / SR) * np.exp(-t / 0.14)
    paper = filt(noise(1.2), 'bandpass', [350, 2200]) * np.exp(-t / 0.045) * 0.7
    return (thud + paper) * 0.9

def strum(notes, t0, gap=0.018, gain=0.5, bright=1.0):
    for j, m in enumerate(notes):
        place(pluck(m, 2.6, bright), t0 + j * gap, gain, -0.4 + 0.8 * j / max(1, len(notes) - 1), 0.35)

def chord_pad(ms, t0, dur, gain=1.0, cut=2600):
    for m in ms:
        place(supersaw(m, dur, cut=cut), t0, gain, 0, 0.4, bus=sc_bus)

# ------------------------------------------------------------------ arrangement
D = {'D': 62, 'F': 65, 'G': 67, 'A': 69, 'C': 72}
CH = {'Dm': [62, 65, 69, 74], 'Bb': [58, 62, 65, 70], 'C': [60, 64, 67, 72], 'A': [57, 61, 64, 69], 'Am': [57, 60, 64, 69]}
BASS = {'Dm': 38, 'Bb': 34, 'C': 36, 'A': 33, 'Am': 33}
OST = {
    'Dm': [74, 69, 74, 77, 81, 77, 74, 69, 74, 69, 74, 77, 79, 77, 74, 72],
    'Bb': [74, 70, 74, 77, 82, 77, 74, 70, 74, 70, 74, 77, 79, 77, 74, 72],
    'C':  [72, 67, 72, 76, 79, 76, 72, 67, 72, 67, 72, 76, 79, 77, 76, 74],
    'A':  [73, 69, 73, 76, 81, 76, 73, 69, 73, 69, 73, 76, 81, 76, 73, 69]}

kicks = []
def K(t, g=1.0): place(kick(), t, 0.95 * g, 0, 0.04); kicks.append(t)

# 0.0–0.5 swell into the stamp
place(reverse_swell(0.5), 0.0, 0.5, 0, 0.1)
place(whoosh(0.5, 150, 2500, 0.95, 0, 0, 11), 0.0, 0.5, 0, 0.1)
st = C['stamp']
place(stamp(), st, 1.0, 0, 0.35); place(taiko(95, 1.6), st, 0.9, 0, 0.4); place(boom(1.8, 50), st, 0.55, 0, 0.2)
# drone (D + A), opening up through the build
t = tt(3.3); drone = (np.sin(2 * np.pi * mf(38) * t) * 0.5 + supersaw(50, 3.2, att=0.8, rel=0.1, cut=900)[:len(t)] * 3 + supersaw(57, 3.2, att=0.8, rel=0.1, cut=900)[:len(t)] * 2)
drone *= np.minimum(t / 0.4, 1) * np.where(t > 3.2, np.exp(-(t - 3.2) / 0.02), 1)
place(drone * 0.5, st, 1.0, 0, 0.25)
# motif
for tm, m, b in [(1.0, 69, 0), (1.25, 72, 0), (1.5, 74, 0), (1.75, 77, 2), (1.875, 74, 0)]:
    place(pluck(m, 2.4, 1.0, b, vib=1.0), tm, 0.62, (-0.25 if m < 74 else 0.25), 0.35)
place(taiko(70, 1.0), 1.0, 0.35, 0, 0.2); place(taiko(70, 1.0), 1.5, 0.4, 0, 0.2)
for i in range(36): place(tick(2600 + i * 40, 0.02), C['since'] + i * 0.5 / 36, 0.12, -0.5 + i / 36, 0.05)
# 2.0–3.75 build
for h in C['glitch']:
    stutter(81, h); place(clap(), h, 0.45, 0, 0.1)
place(whoosh(0.9, 800, 6000, 0.5, -0.6, 0.6, 21), 2.0, 0.25, 0, 0.05)        # scan sweep
roll = [2.0 + i * 0.25 for i in range(2)] + [2.5 + i * 0.125 for i in range(4)] + [3.0 + i * 0.0625 for i in range(8)] + [3.5 + i * 0.03125 for i in range(8)]
for j, tr in enumerate(roll): place(snare(0.2, 0.8 + 0.4 * j / len(roll)), tr, 0.18 + 0.4 * (j / len(roll)) ** 1.5, 0, 0.1)
place(riser(1.75), 2.0, 0.55, 0, 0.2)
for j, h in enumerate(C['charDrop']): place(taiko(150 - j * 18, 0.8), h, 0.55, (-0.4, 0.4, -0.2, 0.2)[j], 0.2)
place(boom(0.8, 90), C['explode'], 0.35, 0, 0.1)
place(whoosh(0.25, 4000, 300, 0.9, 0.6, -0.6, 31), C['implode'], 0.45, 0, 0.1)

# 4.0 DROP
d0 = C['drop']
place(crash(2.6, 41), d0, 0.9, 0, 0.3); place(gong(78, 4.0), d0, 0.8, 0, 0.4); place(taiko(100, 1.5), d0, 0.9, 0, 0.3)
place(boom(1.8, 52), d0, 0.8, 0, 0.2); strum([50, 57, 62, 65, 69, 74], d0, 0.016, 0.45)
for j, h in enumerate(C['strokes']):
    place(pluck([86, 89, 93][j], 2.4, 1.3, 2 if j == 2 else 0, vib=1), h, 0.55, (-0.5, 0.5, 0)[j], 0.4)
gliss(C['fill'], [74, 77, 79, 81, 84, 86, 89, 91, 93, 96], 0.025, 0.5)               # guzheng 刮奏 into 5.0
place(taiko(120, 1.2), C['formed'], 0.8, 0, 0.3); place(crash(1.6, 43), C['formed'], 0.4, 0, 0.2); place(bell(86), C['formed'], 0.35, 0, 0.4)
place(reverse_swell(0.5, 5), C['breathOut'], 0.6, 0, 0.1)
place(boom(1.4, 60), C['snap'], 0.8, 0, 0.2); place(taiko(105, 1.2), C['snap'], 0.8, 0, 0.3); place(clap(), C['snap'], 0.6, 0, 0.2); place(crash(1.8, 45), C['snap'], 0.55, 0, 0.25)
for j, m in enumerate([98, 93, 101, 96, 105]): place(bell(m, 1.2), C['sheen1'] + j * 0.04, 0.12, -0.6 + 0.3 * j, 0.6)
place(whoosh(0.5, 200, 4000, 0.4, 0.5, -0.5, 51), C['pullback'] - 0.05, 0.6, 0, 0.1)
for dd in range(5): place(woodblock(1300 - dd * 110), C['flipBase'] + 0.05 + 0.09 * dd, 0.35, (-1) ** dd * 0.4, 0.15)
for j in range(4): place(taiko(160 - j * 22, 0.6), C['shrink'] + j * 0.0625, 0.4, 0.5 - j * 0.33, 0.15)
place(whoosh(0.32, 300, 6000, 0.75, 0.8, -0.8, 61), C['whip'], 0.8, 0, 0.05)

# groove 4.0–8.0
for b in range(8): K(d0 + b * BEAT)
for h in (4.5, 5.5, 6.5, 7.5): place(clap(), h, 0.55, 0, 0.15)
for i in range(32):
    th = d0 + i * BEAT / 4
    if abs(th - C['snap']) < 0.01 or abs(th - C['formed']) < 0.01: continue
    place(hat(i % 4 == 2), th, 0.5 if i % 2 == 0 else 0.3, 0.25 if i % 2 else -0.15, 0.03)
def ost(chord, t0, gain=0.22, bars=1):
    for b in range(bars):
        for i, m in enumerate(OST[chord]):
            place(pluck(m, 0.6, 0.9), t0 + b * 2 + i * BEAT / 4, gain * (1.0 if i % 4 == 0 else 0.7), 0.35 if i % 2 else -0.35, 0.2)
ost('Dm', 4.0); ost('Bb', 6.0)
for ch, t0, du in [('Dm', 4.0, 2.0), ('Bb', 6.0, 2.0), ('C', 8.0, 2.0), ('Dm', 10.0, 2.0), ('Bb', 12.0, 2.0), ('C', 14.0, 0.5), ('A', 14.5, 1.25)]:
    chord_pad(CH[ch], t0, du, 1.0)
    for bb in np.arange(t0, t0 + du - 1e-6, BEAT):
        place(sub(BASS[ch], BEAT * 0.9), bb, 1.0, 0, 0.0, bus=sc_bus)

# 8.0–10.0 swaps: groove change
for j, h in enumerate(C['swaps']):
    K(h); place(whoosh(0.22, 2000, 9000, 0.3, -0.7, 0.7, 70 + j), h - 0.02, 0.45, 0, 0.05)
    place(pluck([74, 77, 79, 81][j], 2.2, 1.35, 2 if j == 3 else 0, vib=1), h, 0.6, (-0.3, 0.3, -0.3, 0.3)[j], 0.35)
    place(taiko(130, 0.6), h, 0.35, 0, 0.1)
for h in (8.5, 9.5): place(clap(), h, 0.5, 0, 0.15)
for i in range(8): place(hat(True), 8.0 + BEAT / 2 + i * BEAT / 2 - BEAT / 2 + BEAT / 2, 0.22, 0.3, 0.05) if i % 2 else None
for i in range(13): place(hat(False), 8.0 + i * BEAT / 4 + BEAT / 8, 0.18, -0.2, 0.02)
place(whoosh(0.5, 200, 3000, 0.5, -0.3, 0.3, 81), C['reveal'], 0.5, 0, 0.1)
place(whoosh(0.16, 400, 9000, 0.95, 0.9, -0.2, 82), C['flameIn'] - 0.02, 0.9, 0, 0.1)
fh = C['flameHit']
place(boom(2.0, 48), fh, 1.0, 0, 0.3); place(crash(2.2, 47), fh, 0.75, 0, 0.3); place(taiko(90, 1.4), fh, 0.85, 0, 0.3); place(gong(98, 2.5), fh, 0.35, 0, 0.3)
place(riser(0.48, 600, 7000, 74, 98), fh + 0.02, 0.35, 0, 0.3)
fl = C['flameLand']
place(bell(86, 3.0), fl, 0.75, 0, 0.5); place(bell(93, 2.0), fl + 0.01, 0.3, 0.2, 0.5); place(boom(1.2, 44), fl, 0.6, 0, 0.1); K(fl, 0.8)
for j, h in enumerate(C['ripples']): place(plink([93, 89, 86, 84][j]), h, 0.5, (-0.6, 0.6, -0.4, 0.4)[j], 0.55)
for b in range(1, 3): K(fl + b * BEAT)
place(clap(), 11.5, 0.5, 0, 0.15)
for i in range(8): place(hat(i % 4 == 2), 10.5 + i * BEAT / 4, 0.3, 0.2, 0.03)
ost('Dm', 10.5, 0.16)
for j, m in enumerate([93, 96, 98, 101, 105]): place(bell(m, 1.0), C['sheen2'] + j * 0.05, 0.1, -0.5 + 0.25 * j, 0.6)
# dive
place(riser(0.5, 300, 10000, 62, 98), C['dive'], 0.7, 0, 0.2)
for j in range(12): place(snare(0.15, 1.0), C['dive'] + j * 0.5 / 12, 0.15 + 0.35 * j / 12, 0, 0.1)

# 12.0–14.0 slogan melody (one note per character)
place(crash(2.0, 49), 12.0, 0.7, 0, 0.3)
mel = [74, 77, 79, 81, 79, 77, 74, 72, 74]
for j, h in enumerate(C['slogan']):
    place(pluck(mel[j], 2.0 if j < 8 else 3.0, 1.2, 2 if j in (3, 8) else 0, vib=1), h, 0.62, -0.5 + j / 8, 0.4)
for b in range(4): K(12.0 + b * BEAT)
for h in (12.5, 13.5): place(clap(), h, 0.5, 0, 0.15)
for i in range(16): place(hat(i % 4 == 2), 12.0 + i * BEAT / 4, 0.3 if i % 2 == 0 else 0.18, 0.2, 0.03)
ost('Bb', 12.0, 0.12)
K(14.0); place(whoosh(0.5, 300, 4000, 0.4, -0.4, 0.4, 91), C['sloganPull'], 0.45, 0, 0.1)
for h in (14.25,): K(h, 0.7)

# 14.5–16.0 1992 -> 2026
sl = C['slam']
place(boom(1.2, 56), sl, 0.85, 0, 0.2); place(taiko(110, 1.0), sl, 0.8, 0, 0.3); place(clap(), sl, 0.6, 0, 0.2); place(crash(1.4, 51), sl, 0.45, 0, 0.2); K(sl)
for i in range(35): place(tick(2200 + i * 30, 0.02), sl + 0.008 * i, 0.16, -0.6 + 1.2 * i / 34, 0.03)
rl = C['roll']; K(rl)
tr = 0.0
for i in range(18):
    tr += 0.008 + 0.0022 * i
    place(tick(3600 - i * 60, 0.015), rl + tr, 0.2, 0.3 * (-1) ** i, 0.03)
place(whoosh(0.4, 500, 7000, 0.3, -0.5, 0.5, 92), rl - 0.02, 0.45, 0, 0.1)
tl = C['title']; place(taiko(95, 1.2), tl, 0.75, 0, 0.3); strum([57, 64, 69, 73, 76], tl, 0.015, 0.4)
K(15.5)
place(riser(0.26, 500, 9000, 69, 93), C['push'], 0.75, 0, 0.2)
for j in range(8): place(snare(0.12, 1.1), C['push'] + j * 0.25 / 8, 0.2 + 0.4 * j / 8, 0, 0.1)
place(reverse_swell(0.24, 9), C['vacuum2'] + 0.01, 0.35, 0, 0.0)

# 16.0 final lockup
fn = C['final']
place(gong(73, 4.0), fn, 1.0, 0, 0.5); place(boom(2.2, 46), fn, 1.0, 0, 0.3); place(crash(3.0, 53), fn, 0.85, 0, 0.4)
for j, f0 in enumerate((95, 120, 80)): place(taiko(f0, 1.6), fn + j * 0.018, 0.75, (-0.4, 0.4, 0)[j], 0.35)
strum([50, 57, 62, 64, 65, 69, 74], fn, 0.014, 0.5)
place(bell(86, 3.5), fn, 0.45, 0, 0.6)
chord_pad([50, 57, 62, 64, 69], fn, 3.2, 1.1, cut=2000)
place(sub(38, 2.6, rel=1.0), fn, 1.0, 0, 0.0, bus=sc_bus); K(fn)
place(pluck(81, 2.5, 0.9), C['endWordmark'], 0.3, 0.3, 0.5)
place(bell(93, 2.5), C['endFlame'], 0.35, 0.2, 0.6)
gliss(C['endSlogan'], [74, 77, 79, 81, 84, 86, 89, 91, 93], 0.05, 0.28, -0.5, 0.5, 0.8)
place(pluck(50, 3.0, 0.6), C['footer'], 0.35, -0.2, 0.4); place(pluck(57, 3.0, 0.6), C['footer'] + 0.02, 0.3, 0.2, 0.4)
for j, m in enumerate([98, 101, 105, 110]): place(bell(m, 1.4), C['sheen3'] + j * 0.08, 0.1, -0.4 + 0.27 * j, 0.7)

# ------------------------------------------------------------------ sidechain, reverb, master
t = np.arange(N) / SR
duck = np.ones(N)
for kt in kicks:
    m = (t >= kt)
    u = t[m] - kt
    duck[m] = np.minimum(duck[m], 1 - 0.65 * np.exp(-u / 0.13) * np.minimum(u / 0.004, 1))
sc_mix = sc_bus * duck
verb += sc_mix * 0.35
ir_len = int(2.4 * SR); ti = np.arange(ir_len) / SR
ir = np.vstack([np.random.default_rng(s).standard_normal(ir_len) for s in (101, 102)]) * np.exp(-ti / 0.55)
ir = signal.sosfilt(sos('lowpass', 5500), ir, axis=1); ir[:, :int(0.018 * SR)] = 0
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.vstack([signal.fftconvolve(verb[i], ir[i])[:N] for i in range(2)])
mixb = dry + sc_mix + wet * 0.55
# vacuums: true silence before the drop; near-silence before the final
def gate(t0, t1, floor=0.0, f=0.006):
    g = np.ones(N); a = (t >= t0) & (t < t1); g[a] = floor
    fade_in = (t >= t1) & (t < t1 + f); g[fade_in] = floor + (1 - floor) * (t[fade_in] - t1) / f
    fade_out = (t >= t0 - f) & (t < t0); g[fade_out] = 1 - (1 - floor) * (t[fade_out] - (t0 - f)) / f
    return g
g1 = gate(C['vacuum1'] + 0.005, C['drop'] - 0.004)
mixb *= g1
# tail fade
fo = np.clip((DUR - t) / 0.8, 0, 1) ** 1.5
mixb *= fo
mixb = signal.sosfilt(sos('highpass', 28), mixb, axis=1)
# soft clip / limiter-ish
pk = np.max(np.abs(mixb)); mixb = mixb / pk * 1.6
mixb = np.tanh(mixb) * 0.95
out = (np.clip(mixb, -1, 1) * 32767).astype(np.int16).T
import wave
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print('wrote', sys.argv[2], out.shape[0] / SR, 's')
