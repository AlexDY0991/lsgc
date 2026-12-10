"""Original score + SFX for the 丽尚国潮 2027 annual-gala opener 「丽耀山河 · 羊载鸿猷」, synthesised in code.
Reads the same events file as the picture (film/events.js), so every hit lands on its frame.
120 BPM. D minor pentatonic (guzheng plucks / glissandi, flute, pipa tremolo, taiko, 808 kit, pads)
through the year; lifts to D major for the gala finale.   usage: python3 score.py film/events.js out.wav"""
import json, sys, wave
import numpy as np
from scipy import signal

SR = 48000
src = open(sys.argv[1], encoding='utf-8').read()
EV = json.loads(src[src.index('{'):src.rindex('}') + 1])
C = EV['c']; DUR = EV['duration']; BEAT = 60 / EV['bpm']
N = int(DUR * SR)
rng = np.random.default_rng(2027)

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

# ------------------------------------------------------------------ extra instruments
def drop():
    """water drop: fast upward glide + splash"""
    t = tt(0.35); f = 420 * (1 + 2.8 * (1 - np.exp(-t / 0.018)))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
    sp = filt(noise(0.35), 'bandpass', [1800, 8000]) * np.exp(-t / 0.035) * 0.5
    return (y + sp) * 0.6

def flute(m, dur, vib=1.0):
    f = mf(m); t = tt(dur + 0.25)
    v = 1 + vib * 0.006 * np.sin(2 * np.pi * 5.3 * t) * np.clip((t - 0.18) / 0.3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * v) / SR
    y = np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph)
    br = filt(noise(dur + 0.25), 'bandpass', [f * 1.2, min(f * 3.5, 16000)]) * 0.12
    env = np.minimum(t / 0.07, 1) * np.where(t > dur, np.exp(-(t - dur) / 0.08), 1)
    return (y + br) * env * 0.22

def tremolo(m, t0, dur, gain=0.4, pan=0.0, rate=0.055):
    k = 0
    while k * rate < dur:
        place(pluck(m, 0.3, 1.3), t0 + k * rate, gain * (0.75 + 0.25 * (k % 2)) * (1 - 0.35 * k * rate / dur), pan, 0.25); k += 1

def surge(dur=1.6, seed=5):
    y = whoosh(dur, 120, 2600, 0.55, -0.6, 0.6, seed)
    lo = filt(noise(dur, seed + 1), 'lowpass', 400) * np.sin(np.pi * np.minimum(tt(dur) / dur, 1)) * 0.6
    return y * 1.4 + np.vstack([lo, lo]) * 0.5

def crackle(dur=1.0, seed=1, dens=90):
    g = np.random.default_rng(seed); out = np.zeros((2, int(dur * SR)))
    n = int(dens * dur)
    for _ in range(n):
        tc = dur * g.random() ** 1.6; i = int(tc * SR); L = int(0.004 * SR)
        if i + L >= out.shape[1]: continue
        cl = filt(g.standard_normal(L), 'highpass', 2500) * np.exp(-np.arange(L) / (0.0009 * SR)) * (0.5 + g.random())
        p = g.uniform(-1, 1); a = (p + 1) * np.pi / 4
        out[0, i:i + L] += cl * np.cos(a); out[1, i:i + L] += cl * np.sin(a)
    return out * 0.35

def counter_ticks(t0, dur=0.9, n=18, gain=0.14, f0=3000):
    for i in range(n):
        u = (i / n); tc = t0 + dur * (1 - (1 - u) ** 0.35) * 0.98   # dense first, then thinning (expo-out counter)
        place(tick(f0 + 40 * i, 0.018), tc, gain, 0.4 * (-1) ** i, 0.03)

kicks = []
def K(t, g=1.0): place(kick(), t, 0.95 * g, 0, 0.04); kicks.append(t)
def hit(t, big=1.0, crash_seed=41):
    place(boom(1.6, 52), t, 0.8 * big, 0, 0.2); place(taiko(100, 1.4), t, 0.85 * big, 0, 0.3); place(crash(2.2, crash_seed), t, 0.6 * big, 0, 0.3)

CHM = {'Dm': [62, 65, 69, 74], 'Bb': [58, 62, 65, 70], 'C': [60, 64, 67, 72], 'A': [57, 61, 64, 69], 'F': [60, 65, 69, 72], 'Gm': [58, 62, 67, 70]}
BSM = {'Dm': 38, 'Bb': 34, 'C': 36, 'A': 33, 'F': 41, 'Gm': 43}
CHJ = {'D': [62, 66, 69, 74], 'G': [62, 67, 71, 74], 'A': [61, 64, 69, 73], 'Bm': [62, 66, 71, 74]}
BSJ = {'D': 38, 'G': 43, 'A': 45, 'Bm': 47}
OSTM = {'Dm': [74, 69, 74, 77, 81, 77, 74, 69, 74, 69, 74, 77, 79, 77, 74, 72], 'Bb': [74, 70, 74, 77, 82, 77, 74, 70, 74, 70, 74, 77, 79, 77, 74, 72],
        'C': [72, 67, 72, 76, 79, 76, 72, 67, 72, 67, 72, 76, 79, 77, 76, 74], 'A': [73, 69, 73, 76, 81, 76, 73, 69, 73, 69, 73, 76, 81, 76, 73, 69]}
OSTJ = {'D': [74, 69, 74, 78, 81, 78, 74, 69, 74, 69, 74, 76, 78, 76, 74, 71], 'G': [74, 71, 74, 79, 83, 79, 74, 71, 74, 71, 74, 76, 79, 76, 74, 71],
        'A': [76, 73, 76, 81, 85, 81, 76, 73, 76, 73, 76, 78, 81, 78, 76, 73]}
def ost(pat, t0, gain=0.2):
    for i, m in enumerate(pat): place(pluck(m, 0.6, 0.9), t0 + i * BEAT / 4, gain * (1.0 if i % 4 == 0 else 0.7), 0.35 if i % 2 else -0.35, 0.2)
def harmony(chords, basses, prog, gain=1.0, bass=True, cut=2600):
    for ch, t0, du in prog:
        chord_pad(chords[ch], t0, du, gain, cut)
        if bass:
            for bb in np.arange(t0, t0 + du - 1e-6, BEAT): place(sub(basses[ch], BEAT * 0.9), bb, 1.0, 0, 0.0, bus=sc_bus)
def groove(t0, t1, clap_on=True, hats=True, skip=()):
    b = t0
    while b < t1 - 1e-6:
        if all(abs(b - s) > 0.01 for s in skip): K(b)
        if clap_on and int(round((b - t0) / BEAT)) % 2 == 1: place(clap(), b, 0.5, 0, 0.15)
        b += BEAT
    if hats:
        for i in range(int(round((t1 - t0) / (BEAT / 4)))):
            th = t0 + i * BEAT / 4; place(hat(i % 4 == 2), th, 0.42 if i % 2 == 0 else 0.24, 0.25 if i % 2 else -0.15, 0.03)

# ================================================================== 0–8 序「一滴水」
t = tt(7.9); drone = np.sin(2 * np.pi * mf(38) * t) * 0.45 + supersaw(50, 7.8, att=2.0, rel=0.1, cut=700)[:len(t)] * 3 + supersaw(57, 7.8, att=2.5, rel=0.1, cut=800)[:len(t)] * 2
drone *= np.minimum(t / 1.6, 1) * (1 + 0.6 * np.clip((t - 4) / 3, 0, 1)) * np.exp(-np.maximum(t - 7.85, 0) / 0.01)
place(drone * 0.45, 0.0, 1.0, 0, 0.3)
place(bell(98, 2.5), C['glint'], 0.18, 0, 0.7); place(bell(105, 2.0), C['glint'] + 0.12, 0.08, 0.3, 0.7)
place(whoosh(1.0, 300, 3000, 0.95, 0, 0, 3), C['fall'], 0.18, 0, 0.2)
im = C['impact']
place(drop(), im, 0.9, 0, 0.6); place(boom(2.0, 46), im, 0.75, 0, 0.3); place(taiko(78, 1.6), im, 0.5, 0, 0.4)
place(pluck(62, 3.0, 0.9, 2, vib=1.0), im + 0.02, 0.5, 0, 0.5)
for j, m in enumerate([69, 72, 74, 77, 79, 81, 84]): place(pluck(m, 2.0, 1.0), C['emblem'] + j * 0.16, 0.3, -0.5 + j / 6, 0.5)
place(pluck(74, 2.6, 1.1, 2, vib=1), C['text1'], 0.5, -0.2, 0.45)
place(pluck(77, 2.6, 1.1, 2, vib=1), C['text2'], 0.5, 0.2, 0.45); place(taiko(70, 1.2), C['text2'], 0.4, 0, 0.3)
place(riser(2.0, 150, 3000, 50, 74), C['fill'], 0.3, 0, 0.3)
for j in range(4): place(taiko(70, 0.8), C['fill'] + j * 0.5, 0.2 + 0.08 * j, 0, 0.2)
fu = C['full']
place(taiko(100, 1.5), fu, 0.85, 0, 0.35); place(gong(78, 3.5), fu, 0.6, 0, 0.45); place(crash(2.0, 43), fu, 0.35, 0, 0.3); strum([50, 57, 62, 65, 69, 74], fu, 0.016, 0.42)
place(bell(86, 2.5), fu, 0.3, 0, 0.5)
place(riser(0.9, 300, 10000, 62, 98), C['dive'], 0.75, 0, 0.2)
roll = [C['dive'] + i * 0.125 for i in range(4)] + [C['dive'] + 0.5 + i * 0.0625 for i in range(6)]
for j, tr in enumerate(roll): place(snare(0.2, 0.9 + 0.3 * j / len(roll)), tr, 0.18 + 0.4 * (j / len(roll)) ** 1.5, 0, 0.1)
place(reverse_swell(0.5, 5), C['vac1'] - 0.5, 0.5, 0, 0.0)

# ================================================================== 8–22 丽耀山河
cs = C['cities']
hit(cs[0], 1.1); place(gong(73, 3.0), cs[0], 0.5, 0, 0.4); strum([50, 57, 62, 65, 69], cs[0], 0.014, 0.45)
for j, f0 in enumerate((90, 120, 80)): place(taiko(f0, 1.2), cs[0] + 0.25 * j, 0.55, (-0.4, 0.4, 0)[j], 0.3)   # 兰州: drums
for i in (1, 2, 3):
    place(whoosh(0.42, 300, 7000, 0.85, 0.8, -0.8, 60 + i), cs[i] - 0.4, 0.75, 0, 0.05)
    place(taiko(110, 1.2), cs[i], 0.8, 0, 0.3); place(crash(1.6, 44 + i), cs[i], 0.35, 0, 0.25)
for j, (m, d) in enumerate([(81, .35), (79, .35), (77, .7), (74, .5)]): place(flute(m, d), cs[1] + 0.08 + sum(x[1] for x in [(81, .35), (79, .35), (77, .7), (74, .5)][:j]), 0.75, 0.1, 0.45)  # 丽水: flute
place(surge(1.8, 7), cs[2] - 0.1, 0.6, 0, 0.2)                                                             # 杭州: tide
tremolo(76, cs[3] + 0.05, 0.5, 0.33, 0.2); tremolo(74, cs[3] + 0.6, 0.5, 0.3, -0.2); tremolo(69, cs[3] + 1.15, 0.7, 0.28, 0)   # 南京: pipa
for i, ch in enumerate(['Dm', 'Bb', 'C', 'A']): ost(OSTM[ch], cs[0] + 2 * i, 0.17)
harmony(CHM, BSM, [('Dm', 8, 2), ('Bb', 10, 2), ('C', 12, 2), ('A', 14, 2)])
groove(8.0, 16.0)
fa = C['fan']
place(whoosh(0.8, 200, 5000, 0.4, -0.5, 0.5, 71), fa - 0.1, 0.7, 0, 0.1); K(fa); place(taiko(95, 1.2), fa, 0.6, 0, 0.3)
for j, m in enumerate([74, 77, 79, 81, 84, 86, 89, 91, 93]): place(pluck(m, 1.5, 1.1), C['river'] + j * 0.06, 0.28, -0.6 + 1.2 * j / 8, 0.4)
harmony(CHM, BSM, [('Dm', 16, 2), ('Bb', 18, 2), ('Gm', 20, 1.25)], 0.9)
groove(16.0, 18.0, hats=False)
t1 = C['title1']
place(crash(2.6, 49), t1[0], 0.8, 0, 0.35); place(boom(1.6, 50), t1[0], 0.7, 0, 0.2)
for j, h in enumerate(t1): place(taiko(140 - j * 15, 1.2), h, 0.7 + 0.1 * j, (-0.4, 0.4, -0.2, 0.2)[j], 0.3); K(h, 0.6)
place(boom(2.0, 46), t1[3], 0.8, 0, 0.3); strum([50, 57, 62, 65, 69, 74, 77], t1[3], 0.014, 0.5); place(gong(82, 3.0), t1[3], 0.45, 0, 0.45)
place(bell(86, 2.0), C['sub1'], 0.3, 0, 0.5); place(bell(93, 2.0), C['sub1'] + 0.05, 0.15, 0.3, 0.6)
groove(19.0, 21.25, clap_on=True)
for i, ch in enumerate(['Bb', 'Gm']): ost(OSTM['Bb'], 18.0 + 2 * i, 0.12)
place(reverse_swell(0.75, 9), C['out1'], 0.55, 0, 0.0); place(riser(0.7, 400, 9000, 62, 93), C['out1'] + 0.05, 0.5, 0, 0.2)

# ================================================================== 22–39 2026
yr = C['year']
hit(yr, 1.1); K(yr)
for j in range(4): place(plink([86, 89, 93, 98][j]), yr + j * 0.06, 0.4, -0.45 + 0.3 * j, 0.4)
place(pluck(74, 2.0, 1.1, 2, vib=1), C['yearSub'], 0.45, 0, 0.4)
harmony(CHM, BSM, [('Dm', 22, 2), ('Bb', 24, 2), ('C', 26, 2), ('A', 28, 2), ('Dm', 30, 2), ('Bb', 32, 2), ('C', 34, 1), ('A', 35, 1)])
groove(22.0, 34.0)
for i, ch in enumerate(['Dm', 'Bb', 'C', 'A', 'Dm', 'Bb']): ost(OSTM[ch], 22 + 2 * i, 0.16)
for i in range(12): place(hat(True), 22.25 + i * 1.0, 0.18, 0.3, 0.05)
for j, T in enumerate(C['cards']):
    place(whoosh(0.3, 600, 8000, 0.8, -0.7, 0.7, 80 + j), T - 0.28, 0.5, 0, 0.05)
    place(taiko(120, 1.0), T, 0.7, 0, 0.25); place(clap(), T, 0.45, 0, 0.15); place(crash(1.2, 50 + j), T, 0.25, 0, 0.2)
    counter_ticks(T + 0.15, 0.9)
    place(pluck([81, 79, 77, 81, 84][j], 1.6, 1.3, 2 if j == 4 else 0, vib=1), T + 0.02, 0.4, (-0.3, 0.3, -0.3, 0.3, 0)[j], 0.35)
wl = C['wall']
for i in range(12): place(plink(81 + [0, 2, 5, 7, 9, 12, 14, 17, 19, 21, 24, 26][i] // 1), wl + i * 0.083, 0.3, -0.6 + 1.2 * (i % 4) / 3, 0.3); place(tick(3000 + 80 * i, 0.02), wl + i * 0.083, 0.15, 0, 0.02)
groove(34.0, 35.5)
place(riser(1.0, 300, 10000, 62, 98), C['wallPush'] - 0.5, 0.6, 0, 0.2)
for j in range(12): place(snare(0.15, 1.0), C['wallPush'] + j * 0.5 / 12, 0.15 + 0.35 * j / 12, 0, 0.1)
pp = C['people']
place(boom(2.4, 44), pp, 0.6, 0, 0.4); place(gong(70, 3.5), pp, 0.35, 0, 0.5); place(bell(86, 3.0), pp, 0.35, 0, 0.6)
for ch, t0, du in [('Dm', 36.0, 1.0), ('Bb', 37.0, 1.0), ('F', 38.0, 1.0)]:
    chord_pad(CHM[ch], t0, du, 0.8, 1600)
    for j, m in enumerate(CHM[ch]): place(bell(m + 12, 2.2), t0 + j * 0.03, 0.1, -0.3 + 0.2 * j, 0.6)
    place(sub(BSM[ch], du * 0.95), t0, 0.7, 0, 0.0, bus=sc_bus)
for tm, m, b in [(36.3, 74, 0), (36.75, 77, 0), (37.0, 79, 2), (37.5, 81, 0), (38.0, 77, 0), (38.25, 79, 0)]:
    place(pluck(m, 2.6, 1.0, b, vib=1.0), tm, 0.5, 0.1, 0.5)
place(riser(0.6, 400, 10000, 69, 98), C['burn'], 0.7, 0, 0.2); place(reverse_swell(0.6, 11), C['burn'], 0.6, 0, 0.0)

# ================================================================== 39–48 羊载鸿猷 + countdown
hr = C['horns']
place(gong(76, 4.0), hr, 0.8, 0, 0.5); place(boom(2.0, 48), hr, 0.85, 0, 0.3); place(crash(2.6, 61), hr, 0.6, 0, 0.35); K(hr)
gliss(hr + 0.05, [62, 65, 67, 69, 72, 74, 77, 79, 81, 84, 86, 89, 91, 93], 0.07, 0.45)
for j, h in enumerate(C['digits']): place(taiko(120 + j * 15, 1.0), h, 0.6, (-0.3, 0.3, -0.3, 0.3)[j], 0.3); place(plink([86, 89, 91, 93][j]), h, 0.35, 0, 0.4)
harmony(CHM, BSM, [('Dm', 39, 2), ('Bb', 41, 2)], 0.9)
for b in np.arange(40.0, 42.0, BEAT): K(b, 0.8)
for i in range(16): place(hat(i % 4 == 2), 40.0 + i * BEAT / 4, 0.25, 0.2, 0.03)
t2 = C['title2']
for j, h in enumerate(t2): place(taiko(150 - j * 14, 1.0), h, 0.75, (-0.4, 0.4, -0.2, 0.2)[j], 0.3)
place(crash(2.4, 63), t2[3], 0.75, 0, 0.35); place(boom(1.8, 50), t2[3], 0.8, 0, 0.3); strum([50, 57, 62, 65, 69, 74], t2[3], 0.014, 0.5); place(bell(86, 2.5), t2[3], 0.35, 0, 0.6)
place(whoosh(0.4, 400, 6000, 0.6, -0.4, 0.4, 91), C['out2'], 0.5, 0, 0.1)
cnts = C['count']
for j, T in enumerate(cnts):
    place(taiko(95 - j * 4, 1.6), T, 0.95, 0, 0.35); place(boom(1.2, 56 - j * 2), T, 0.75, 0, 0.25); K(T); place(tick(2400, 0.03), T, 0.25, 0, 0.05)
    chord_pad([50 + j, 57 + j, 62 + j], T, 0.95, 0.5 + 0.12 * j, 1800 + 500 * j)
    if j < 4: place(taiko(140, 0.6), T + 0.5, 0.35, 0.3 * (-1) ** j, 0.15)
place(riser(1.75, 200, 12000, 50, 98), cnts[3], 0.8, 0, 0.25)
roll = [cnts[3] + i * 0.125 for i in range(8)] + [cnts[4] + i * 0.0625 for i in range(12)]
for j, tr in enumerate(roll): place(snare(0.18, 0.9 + 0.4 * j / len(roll)), tr, 0.15 + 0.5 * (j / len(roll)) ** 1.4, 0, 0.1)
place(reverse_swell(0.5, 13), C['vac2'] - 0.5, 0.6, 0, 0.0)

# ================================================================== 48–60 盛典 (D major)
bo = C['boom']
place(gong(73, 5.0), bo, 1.0, 0, 0.5); place(boom(2.6, 44), bo, 1.0, 0, 0.3); place(crash(3.2, 71), bo, 0.9, 0, 0.4); place(crash(2.4, 73), bo + 0.02, 0.5, 0.4, 0.3)
for j, f0 in enumerate((95, 125, 78)): place(taiko(f0, 1.8), bo + j * 0.018, 0.8, (-0.4, 0.4, 0)[j], 0.35)
strum([50, 57, 62, 66, 69, 74, 78], bo, 0.014, 0.55); place(bell(86, 3.5), bo, 0.45, 0, 0.6)
for j, T in enumerate(C['kv1']): place(pluck([78, 81, 83, 86][j], 1.8, 1.3), T, 0.35, -0.4 + 0.27 * j, 0.4)
for j, T in enumerate(C['kv2']): place(pluck([81, 83, 86, 90][j], 1.8, 1.3), T, 0.35, -0.4 + 0.27 * j, 0.4)
place(taiko(105, 1.4), C['kv2'][0], 0.8, 0, 0.3); place(crash(2.0, 75), C['kv2'][0], 0.55, 0, 0.3); strum([50, 57, 62, 66, 69, 74], C['kv2'][0], 0.016, 0.42)
place(bell(90, 2.5), C['gala'], 0.35, 0, 0.6); place(pluck(74, 2.5, 0.9), C['logo'], 0.35, 0, 0.5); place(bell(97, 2.0), C['logo'], 0.15, 0.3, 0.6)
for T in C['sheen']:
    for j, m in enumerate([98, 102, 105, 110]): place(bell(m, 1.4), T + j * 0.08, 0.1, -0.4 + 0.27 * j, 0.7)
for j, (T, x, y) in enumerate(C['fireworks']):
    pan = (x - 960) / 960 * 0.8
    place(boom(0.7, 72), T, 0.25, pan, 0.2); place(crackle(1.4, 100 + j), T + 0.12, 0.55, 0, 0.35)
harmony(CHJ, BSJ, [('D', 48, 2), ('G', 50, 2), ('A', 52, 2), ('Bm', 54, 1), ('A', 55, 1), ('D', 56, 3.6)], 1.0)
groove(49.0, 56.0)
for i, ch in enumerate(['D', 'G', 'A', 'A']): ost(OSTJ[ch], 48 + 2 * i, 0.15)
fin = 56.0
place(taiko(100, 1.6), fin, 0.85, 0, 0.35); place(crash(3.0, 77), fin, 0.6, 0, 0.4); K(fin); place(boom(2.4, 46), fin, 0.7, 0, 0.3)
strum([50, 57, 62, 66, 69, 74, 78, 81], fin, 0.02, 0.5)
gliss(fin + 0.5, [74, 76, 78, 81, 83, 86, 88, 90, 93], 0.06, 0.3, -0.5, 0.5, 0.8)
place(flute(81, 2.4), fin + 1.2, 0.5, 0, 0.6)

# ------------------------------------------------------------------ sidechain, reverb, master
t = np.arange(N) / SR
duck = np.ones(N)
for kt in kicks:
    m = (t >= kt); u = t[m] - kt
    duck[m] = np.minimum(duck[m], 1 - 0.6 * np.exp(-u / 0.13) * np.minimum(u / 0.004, 1))
sc_mix = sc_bus * duck
verb += sc_mix * 0.35
ir_len = int(2.6 * SR); ti = np.arange(ir_len) / SR
ir = np.vstack([np.random.default_rng(s).standard_normal(ir_len) for s in (101, 102)]) * np.exp(-ti / 0.6)
ir = signal.sosfilt(sos('lowpass', 5500), ir, axis=1); ir[:, :int(0.018 * SR)] = 0
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.vstack([signal.fftconvolve(verb[i], ir[i])[:N] for i in range(2)])
mixb = dry + sc_mix + wet * 0.55
def gate(t0, t1, floor=0.0, f=0.006):
    g = np.ones(N); a = (t >= t0) & (t < t1); g[a] = floor
    fi = (t >= t1) & (t < t1 + f); g[fi] = floor + (1 - floor) * (t[fi] - t1) / f
    fo_ = (t >= t0 - f) & (t < t0); g[fo_] = 1 - (1 - floor) * (t[fo_] - (t0 - f)) / f
    return g
mixb = signal.sosfilt(sos('highpass', 28), mixb, axis=1)
mixb *= gate(C['vac1'] + 0.005, C['cities'][0] - 0.004)
mixb *= gate(C['vac2'] + 0.005, C['boom'] - 0.004, 0.0)
fo = np.clip((DUR - t) / 1.6, 0, 1) ** 1.5
mixb *= fo
pk = np.max(np.abs(mixb)); mixb = mixb / pk * 1.6
mixb = np.tanh(mixb) * 0.95
out = (np.clip(mixb, -1, 1) * 32767).astype(np.int16).T
with wave.open(sys.argv[2], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
print('wrote', sys.argv[2], out.shape[0] / SR, 's')
