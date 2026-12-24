#!/usr/bin/env python3
"""《一线跨年》配乐 + 音效：全部由代码合成（120 BPM，D 宫五声）。python3 tools/score.py out/score.wav"""
import sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR, DUR = 48000, 29.0; N = int(SR * DUR); rng = np.random.default_rng(2027); TAU = 2 * np.pi
bus = {k: np.zeros((N + SR * 4, 2)) for k in ('dry', 'verb', 'drum', 'fx')}
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def hz(n):
    s = NOTE[n[0]] + (1 if '#' in n else 0); return 440 * 2 ** ((s + 12 * (int(n[-1]) + 1) - 69) / 12)
T = lambda d: np.arange(int(SR * d)) / SR
def filt(x, kind, f, q=2): return sosfilt(butter(q, np.array(f) / (SR / 2) if np.ndim(f) else f / (SR / 2), kind, output='sos'), x)
def add(x, t, g=1.0, pan=0.0, send=0.25, b='dry'):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    a = (pan + 1) * np.pi / 4; st = np.stack([x * np.cos(a), x * np.sin(a)], 1) * g * 1.2; e = min(len(bus[b]), i + len(st)); bus[b][i:e] += st[:e - i]; bus['verb'][i:e] += st[:e - i] * send
def env(n, a=0.004, r=0.02): e = np.ones(n); k = max(1, int(a * SR)); e[:k] = np.linspace(0, 1, k); m = min(n, max(1, int(r * SR))); e[-m:] *= np.linspace(1, 0, m); return e
# ---------- 乐器 ----------
_c = {}
def zheng(f, d=2.4, bright=1.0, bend=0.0):           # 古筝：拨弦泛音 + 上滑音
    k = (round(f, 1), d, bright, bend)
    if k in _c: return _c[k]
    t = T(d); fi = f * 2 ** (-(bend / 12) * np.exp(-t * 18)); ph = np.cumsum(fi) / SR * TAU; y = np.zeros_like(t)
    for h in range(1, 19):
        if f * h > 13000: break
        a = abs(np.sin(np.pi * h * 0.17)) / h ** (1.25 - 0.3 * bright); y += a * np.sin(ph * h * np.sqrt(1 + 0.00018 * h * h) + h) * np.exp(-t * (1.5 + f / 420 + 0.62 * h))
    n = filt(rng.standard_normal(len(t)), 'bandpass', [1800, 6500]) * np.exp(-t * 260) * 0.22 * bright; y = (y + n) * env(len(t), 0.0015, 0.1); _c[k] = y / np.max(np.abs(y)); return _c[k]
def pipa(f, d=0.6): t = T(d); y = sum(abs(np.sin(np.pi * h * 0.11)) / h ** 0.8 * np.sin(TAU * f * h * t * np.sqrt(1 + 0.0003 * h * h)) * np.exp(-t * (5 + 1.4 * h)) for h in range(1, 16) if f * h < 14000); y = filt(y, 'highpass', 260) * env(len(t), 0.001, 0.05); return y / np.max(np.abs(y))
def dizi(f, d, v=1.0):                                 # 笛子：气声 + 揉音 + 倚音
    t = T(d + 0.08); vib = 1 + 0.0065 * np.sin(TAU * 5.4 * t) * np.clip((t - 0.16) * 5, 0, 1); gl = 2 ** (-0.9 / 12 * np.exp(-t * 45)); ph = np.cumsum(f * vib * gl) / SR * TAU
    y = np.sin(ph) + 0.42 * np.sin(2 * ph + 0.3) + 0.24 * np.sin(3 * ph) + 0.09 * np.sin(4 * ph) + 0.05 * np.sin(5 * ph); br = filt(rng.standard_normal(len(t)), 'bandpass', [f * 0.9, min(f * 3.2, 12000)]) * (0.10 + 0.35 * np.exp(-t * 40)); return (y * 0.55 + br) * env(len(t), 0.022, 0.09) * v
def erhu(f, d):                                        # 弦乐声部（锯齿合奏）
    t = T(d + 0.15); y = 0
    for c in (-7, -2.5, 3, 8): ph = np.cumsum(f * 2 ** (c / 1200) * (1 + 0.004 * np.sin(TAU * (5.1 + c * 0.03) * t + c))) / SR; y = y + 2 * ((ph + c) % 1) - 1
    return filt(filt(y, 'lowpass', min(3400, f * 5 + 900)), 'highpass', 160) * env(len(t), 0.05, 0.15) * 0.25
def pad(fs, d, cut=1500, a=0.25, r=0.6):
    t = T(d + r); y = 0
    for f in fs:
        for c in (-9, 0, 8): y = y + 2 * ((f * 2 ** (c / 1200) * t + rng.random()) % 1) - 1
    return filt(y, 'lowpass', cut) * env(len(t), a, r) / (len(fs) * 3)
def bass(f, d, drive=1.6): t = T(d); y = np.sin(TAU * f * t) + 0.35 * np.sin(TAU * 2 * f * t) * np.exp(-t * 5) + 0.12 * np.sin(TAU * 3 * f * t) * np.exp(-t * 9); return np.tanh(y * drive) / 1.4 * env(len(t), 0.004, 0.05) * np.exp(-t * 0.9)
def taiko(f=62, d=1.0, hard=1.0): t = T(d); ph = np.cumsum(f * (1 + 1.5 * np.exp(-t * 38))) / SR * TAU; y = np.sin(ph) * np.exp(-t * 5.2) + 0.35 * np.sin(ph * 1.59) * np.exp(-t * 11) + filt(rng.standard_normal(len(t)), 'lowpass', 2600) * np.exp(-t * 55) * 0.5 * hard; return np.tanh(y * 1.5) * env(len(t), 0.0008, 0.05)
def wood(f, d=0.12): t = T(d); return (np.sin(TAU * f * t) * np.exp(-t * 62) + 0.55 * np.sin(TAU * f * 2.42 * t) * np.exp(-t * 90) + 0.18 * filt(rng.standard_normal(len(t)), 'bandpass', [1500, 5000]) * np.exp(-t * 200)) * env(len(t), 0.0008, 0.02)
def noise(d, lo, hi, dec): t = T(d); return filt(rng.standard_normal(len(t)), 'bandpass', [lo, hi]) * np.exp(-t * dec) * env(len(t), 0.0008, 0.02)
def clap(): x = noise(0.3, 900, 5200, 16); [x.__setitem__(slice(int(o * SR), None), x[int(o * SR):] + noise(0.3, 900, 5200, 90)[:len(x) - int(o * SR)] * 0.8) for o in (0.011, 0.022)]; return x
def cymbal(d=2.6, dec=1.7): t = T(d); y = filt(rng.standard_normal(len(t)), 'highpass', 4200); y += 0.5 * sum(np.sign(np.sin(TAU * f * t)) for f in (3170, 4230, 5410, 6790)) * 0.25; return filt(y, 'highpass', 3600) * np.exp(-t * dec) * env(len(t), 0.001, 0.2) * 0.4
def gong(f=92, d=5.0): t = T(d); y = sum(a * np.sin(TAU * f * r * t * (1 + 0.006 * np.exp(-t * 3)) + r) * np.exp(-t * k) * (1 - np.exp(-t * s)) for r, a, k, s in ((1, 1, .7, 300), (1.52, .7, .9, 60), (2.03, .6, 1.1, 40), (2.71, .5, 1.3, 20), (3.4, .42, 1.6, 14), (4.3, .35, 1.9, 10), (5.9, .25, 2.4, 9), (7.6, .16, 3, 8))); return y / 2.6
def bell(f, d=2.6): t = T(d); return sum(a * np.sin(TAU * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, 1.6), (2.76, .45, 3.2), (5.4, .22, 6), (8.93, .1, 11))) * env(len(t), 0.001, 0.2) / 1.6
def sweep(d, f0, f1, shape=2.0, q=0.55):              # 呼啸：扫频带通噪声
    n = int(d * SR); x = rng.standard_normal(n); out = np.zeros(n); B = 1024; w = np.hanning(B * 2)
    for i in range(0, n, B): u = min(1, i / n); f = f0 * (f1 / f0) ** u; seg = x[max(0, i - B):i + B]; S = np.fft.rfft(seg * np.hanning(len(seg)), B * 2); fr = np.fft.rfftfreq(B * 2, 1 / SR) + 1; S *= np.exp(-(np.log2(fr / f) / q) ** 2 / 2); y = np.fft.irfft(S)[:len(seg)]; s = max(0, i - B); out[s:s + len(seg)] += y
    u = np.arange(n) / n; return out / (np.max(np.abs(out)) + 1e-9) * np.sin(np.pi * u ** (1 / shape)) ** 1.5
def formant(src, F, d): return sum(g * filt(src, 'bandpass', [f * (1 - bw), f * (1 + bw)], 1) for f, bw, g in F)
def voice(d, f0, f1, trem, F, nasal=0.0, br=0.05):    # 动物叫声：声源 + 共振峰
    t = T(d); u = t / d; f = f0 + (f1 - f0) * u ** 1.3; f = f * (1 + (0.035 * np.sin(TAU * trem * t) if trem else 0)); ph = np.cumsum(f) / SR; s = 2 * (ph % 1) - 1 + br * rng.standard_normal(len(t)) * 3; y = formant(s, F, d)
    if trem: y *= 0.62 + 0.38 * np.sin(TAU * trem * t + 1)
    if nasal: m = np.clip((t - nasal) / 0.04, 0, 1); y = filt(s, 'lowpass', 600) * 0.5 * (1 - m) + y * m
    return y / np.max(np.abs(y)) * env(len(t), 0.018, 0.07)
honk = lambda f=330, d=0.17: voice(d, f * 1.12, f * 0.86, 0, [(820, .22, 1), (1750, .15, .8), (2900, .12, .35)], br=0.1)
baa = lambda d=0.36, f=455: voice(d, f, f * 0.84, 11.5, [(760, .2, 1), (1680, .13, .75), (2700, .12, .4), (3700, .1, .15)], nasal=0.055, br=0.07)
# ---------- 和声与旋律（拍为单位，1 拍 = 0.5 s） ----------
def tune(t0, seq, inst, g, pan=0.0, send=0.35, oct=1.0):
    for b, n, d in seq: x = inst(hz(n) * oct, d * 0.5); add(x, t0 + b * 0.5, g, pan, send)
def zh(t, n, g=0.3, pan=0.0, d=2.4, bend=0.0, br=1.0, send=0.32): add(zheng(hz(n), d, br, bend), t, g, pan, send)
CH = {'D': ('D2', ['D3', 'A3', 'D4', 'F#4']), 'G': ('G1', ['G3', 'B3', 'D4', 'G4']), 'A': ('A1', ['A3', 'C#4', 'E4', 'A4']), 'Bm': ('B1', ['B2', 'F#3', 'B3', 'D4'])}
PENT = ['D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6', 'A6']
def gliss(t, a, b, d, g=0.16, pan=0.0):
    idx = list(range(a, b)) if b > a else list(range(a, b, -1))
    for i, k in enumerate(idx): zh(t + d * (i / len(idx)) ** 0.85, PENT[k], g * (0.7 + 0.3 * i / len(idx)), pan + 0.4 * (i / len(idx) - 0.5), 1.6)
def drum(t, g=0.8, f=62, hard=1.0): add(taiko(f, 1.0, hard), t, g, 0, 0.16, 'drum')
def gallop(t0, t1, g=0.2):
    b = t0
    while b < t1 - 1e-6:
        for o, f, k in ((0, 640, 1.0), (1 / 6, 820, .55), (1 / 3, 720, .8)): add(wood(f * (1 + 0.02 * rng.standard_normal())), b + o * 0.5, g * k, -0.12 + 0.2 * rng.random(), 0.1, 'drum')
        b += 0.5
def shaker(t0, t1, g=0.06):
    for i in range(int(round((t1 - t0) / 0.125))): add(noise(0.07, 5500, 14000, 60), t0 + i * 0.125, g * (1.0 if i % 4 == 2 else 0.5 if i % 2 == 0 else 0.32), 0.3, 0.05, 'drum')
def comp(t, ch, d, g=0.11, cut=1500): r, fs = CH[ch]; add(pad([hz(x) for x in fs], d, cut), t, g, -0.25, 0.3); add(pad([hz(x) for x in fs], d, cut), t, g, 0.25, 0.3)
# ① 0–2.7 开场：四个字四锤
add(cymbal(2.4, 2.0), 0, 0.22, 0.2, 0.3, 'drum'); drum(0, 0.95, 56); add(sweep(0.6, 300, 3000), 0.0, 0.16, -0.3, 0.2, 'fx')
for i, n in enumerate(['A4', 'B4', 'D5', 'F#5']): t = 0.25 + 0.25 * i; drum(t, 0.62 + 0.06 * i, 70 + 5 * i); zh(t, n, 0.36, -0.1, bend=1.5 if i == 3 else 0); add(pipa(hz(n) * 2), t, 0.11, 0.25, 0.25)
drum(1.5, 0.7, 60); drum(1.75, 0.45, 80); drum(1.875, 0.4, 88); drum(2.0, 0.85, 58); gliss(2.25, 2, 13, 0.45, 0.17); add(sweep(0.7, 500, 5000), 2.2, 0.22, 0, 0.2, 'fx')
comp(0, 'D', 2.0); comp(2, 'G', 1.9)
# ② 兰州：主题 A
for t, c, d in ((4, 'D', 2), (6, 'A', 1), (7, 'G', 1)): comp(t, c, d - 0.1)
TH = [(0, 'A5', 1), (1, 'F#5', .5), (1.5, 'E5', .5), (2, 'D5', 1), (3, 'E5', .5), (3.5, 'F#5', .5), (4, 'E5', 1), (5, 'B4', .5), (5.5, 'D5', .5), (6, 'A4', .75), (7, 'B4', .5), (7.5, 'D5', .5)]
for b, n, d in [(0, 'D5', 0), (.5, 'E5', 0), (1, 'F#5', 0), (1.5, 'D5', 0)]: zh(3.0 + b * .5, n, 0.3, 0.12)
for b, n, d in TH: zh(4.0 + b * .5, n, 0.36, 0.1, bend=2.0 if b in (0, 4) else 0); zh(4.0 + b * .5, n, 0.13, -0.3, send=0.5, d=1.4, br=1.3)
for i in range(26): t = 1.5 + i * 0.25; ch = 'D' if t < 2 else 'G' if t < 4 else 'D' if t < 6 else 'A' if t < 7 else 'G'; fs = CH[ch][1]; add(pipa(hz(fs[[0, 2, 1, 3][i % 4]])), t, 0.085, -0.35, 0.18)
gallop(0.5, 8.0, 0.24); shaker(2.0, 8.0)
for b in range(4, 16): t = b * 0.5; drum(t, 0.62 if b % 2 == 0 else 0.3, 58 if b % 2 == 0 else 84); (b % 4 == 3) and drum(t + 0.25, 0.32, 92)
for t, c in ((2, 'G'), (3, 'G'), (4, 'D'), (5, 'D'), (6, 'A'), (7, 'G')): f = hz(CH[c][0]); [add(bass(f * m, d), t + o, 0.34, 0, 0.02) for o, d, m in ((0, .42, 1), (.5, .2, 1), (.75, .2, 1.5))]
for t, p, g in ((3.35, .7, .07), (3.6, .5, .06), (4.55, .6, .07), (5.2, .4, .09), (5.42, .3, .09)): add(honk(300 + 60 * p), t, g, p, 0.45, 'fx')
add(honk(345, 0.2), 6.02, 0.36, 0.05, 0.2, 'fx'); add(honk(300, 0.14), 6.27, 0.24, 0.05, 0.2, 'fx'); add(honk(380, 0.16), 8.02, 0.2, -0.1, 0.35, 'fx')
# ③ 南京：国潮走秀
add(sweep(0.95, 4000, 300, 1.2), 7.85, 0.2, 0, 0.2, 'fx'); add(sweep(0.3, 900, 6000), 8.72, 0.18, 0, 0.1, 'fx'); add(bell(2349, 1.4), 9.0, 0.17, 0.15, 0.4, 'fx'); add(bell(3520, 1.0), 9.03, 0.1, 0.2, 0.4, 'fx'); add(clap(), 9.0, 0.4, 0, 0.2, 'drum')
for b0 in (8.0, 9.0, 10.0, 11.0):
    for o, g in ((0, .82), (.375, .5), (.625, .35)): drum(b0 + o, g, 54, 0.6)
    b0 != 8.0 and add(clap(), b0 + 0.5, 0.36, 0.05, 0.18, 'drum')
shaker(8.5, 12.0, 0.085)
for i in range(16): t = 8.0 + i * 0.25; add(noise(0.05, 7000, 15000, 80), t + 0.125, 0.06, -0.3, 0.02, 'drum')
for b0, r in ((8.0, 'B1'), (9.0, 'B1'), (10.0, 'G1'), (11.0, 'A1')):
    for o, d, m in ((0, .22, 1), (.375, .12, 1), (.5, .12, 2), (.625, .12, 1.5), (.875, .1, 1.7818)): add(bass(hz(r) * m, d, 2.4), b0 + o, 0.4, 0, 0.02)
comp(8, 'Bm', 1.9, 0.09, 1000); comp(10, 'G', 0.9, 0.09, 1000); comp(11, 'A', 0.9, 0.09, 1100)
for o, n in ((9.25, 'B4'), (9.375, 'D5'), (9.625, 'F#5'), (9.75, 'E5'), (10.0, 'D5'), (10.375, 'B4'), (10.5, 'D5'), (10.75, 'E5'), (11.0, 'E5'), (11.25, 'F#5'), (11.5, 'A5')): add(pipa(hz(n), 0.45), o, 0.27, 0.1, 0.25); add(pipa(hz(n) * 0.5, 0.45), o, 0.13, -0.2, 0.2)
for i in range(6): add(pipa(hz('B5'), 0.2), 11.5 + i * 0.0625, 0.07 + 0.012 * i, 0.2, 0.3)
# ④ 杭州：笛子与古筝
add(sweep(0.8, 400, 4500), 11.75, 0.2, 0, 0.25, 'fx'); add(cymbal(2.0, 2.4), 12.0, 0.14, -0.2, 0.3, 'drum')
tune(12.5, [(0, 'F#5', 1), (1, 'A5', 1), (2, 'B5', .5), (2.5, 'D6', 1.3), (4, 'A5', .5), (4.5, 'B5', .5), (5, 'A5', .5), (5.5, 'F#5', .5), (6, 'E5', .5), (6.5, 'F#5', .5), (7, 'A5', .7)], dizi, 0.2, 0.05, 0.5)
for i in range(32): t = 12.0 + i * 0.125; fs = {0: ['D4', 'F#4', 'A4', 'D5'], 1: ['G4', 'B4', 'D5', 'G5'], 2: ['A4', 'E5', 'A5', 'B4'], 3: ['B4', 'D5', 'F#5', 'A4']}[min(3, i // 8)]; zh(t, fs[[0, 1, 2, 3, 2, 1, 2, 1][i % 8]], 0.115 if i % 4 else 0.16, -0.3 + 0.6 * (i % 8) / 8, 1.3)
for t, c in ((12, 'D'), (13, 'G'), (14, 'A'), (15, 'Bm')): comp(t, c, 0.95, 0.085, 1300); f = hz(CH[c][0]); add(bass(f, .45), t, .3, 0, .02); add(bass(f * 1.5, .3), t + .5, .22, 0, .02)
gallop(12.0, 13.5, 0.2); gallop(14.5, 16.25, 0.22); shaker(12, 13.5, 0.05); shaker(14.5, 16.25, 0.06)
for t, g, f in ((12, .7, 58), (12.5, .3, 84), (13, .55, 58), (14.4, .95, 52), (15, .55, 60), (15.5, .4, 84), (15.75, .35, 92), (16, .7, 58)): drum(t, g, f)
gliss(13.5, 3, 13, 0.7, 0.13); add(sweep(0.9, 600, 2600, 2.0), 13.45, 0.13, 0, 0.3, 'fx')
# ⑤ 子夜：急刹 → 小羊进场 → 三下拉扯
t = T(0.9); u = t / 0.9; sk = np.sin(np.cumsum(1500 - 900 * u + 60 * np.sin(TAU * 34 * t)) / SR * TAU) * 0.35 + filt(rng.standard_normal(len(t)), 'bandpass', [900, 3600]) * 0.8; add(sk * np.exp(-u * 2.6) * env(len(t), 0.02, 0.2), 16.4, 0.2, -0.1, 0.25, 'fx'); add(sweep(0.8, 2500, 250, 1.3), 16.4, 0.2, -0.2, 0.2, 'fx'); drum(16.75, 0.5, 50); add(gong(74, 5.0), 16.8, 0.12, 0, 0.5)
dn = pad([hz('D2'), hz('A2')], 4.6, 420, 0.9, 0.35); add(dn, 17.0, 0.17, 0, 0.2)
for i in range(3): add(wood([980, 1100, 1240][i]), 17.333 + i / 3, 0.3, 0.55 - 0.12 * i, 0.25, 'fx'); add(zheng(hz(['A5', 'B5', 'D6'][i]), 0.8), 17.333 + i / 3, 0.17, 0.45 - 0.1 * i, 0.4)
add(sweep(0.4, 500, 3200), 17.72, 0.17, 0.3, 0.15, 'fx'); add(sweep(0.4, 3200, 500), 18.6, 0.17, 0, 0.15, 'fx')
add(baa(0.36), 18.1, 0.42, 0.35, 0.3, 'fx'); add(noise(0.09, 600, 2600, 45), 18.52, 0.3, 0.3, 0.1, 'fx'); add(wood(420), 18.52, 0.25, 0.3, 0.1, 'fx')
for i in range(8): t0 = 17.0 + i * 0.5; t0 >= 18.5 and add(wood(1900, 0.06), t0 + 0.25, 0.07, -0.4, 0.4, 'fx'); add(wood(2300, 0.05), t0, 0.07, -0.4, 0.4, 'fx')
def creak(d, f0, f1): t = T(d); f = f0 * (f1 / f0) ** (t / d); g = (np.cumsum(f) / SR % 1 < 0.08).astype(float); return formant(g, [(700, .3, 1), (1500, .2, .7), (2600, .15, .4)], d) * (t / d) ** 1.5 * env(len(t), 0.05, 0.02) * 2.2
for i, (q, n) in enumerate(((19.0, 'D4'), (20.0, 'F#4'), (21.0, 'A4'))):
    add(creak(0.4, 28, 75 + 20 * i), q - 0.42, 0.2 + 0.03 * i, 0.3, 0.2, 'fx'); drum(q, 0.95, 48 - i); drum(q, 0.4, 96); add(gong(110 * 2 ** (i * 2 / 12), 2.0), q, 0.12, 0, 0.5); add(bell(hz(n) * 2, 1.8), q, 0.2, -0.05, 0.5); d = 0.55; tt = T(d); wob = np.sin(np.cumsum(150 * (1 + .25 * i) * (1 + 0.25 * np.exp(-tt * 7) * np.sin(TAU * 13 * tt))) / SR * TAU); add(np.tanh(wob * 2) * np.exp(-tt * 7) * env(len(tt), 0.002, 0.05), q + 0.02, 0.16, 0.25, 0.2, 'fx')
    for o, g in ((0.5, .2 + .06 * i), (0.625, .13 + .06 * i)): i < 2 and drum(q + o, g, 58, 0.3)
for i in range(13): add(taiko(100 + 5 * i, 0.3), 21.25 + 0.58 * (i / 13) ** 0.8, 0.07 + 0.028 * i, 0, 0.1, 'drum')
add(sweep(0.75, 250, 5200, 4.0), 21.1, 0.2, 0, 0.1, 'fx'); add(sweep(0.28, 1200, 9000, 2.0), 21.84, 0.42, 0.3, 0.1, 'fx'); add(noise(0.05, 2500, 12000, 70), 21.97, 0.3, 0.2, 0.2, 'fx')
# ⑥ 零点：羊帆起潮（主题全奏）
t = T(2.2); add(np.tanh(np.sin(np.cumsum(34 + 90 * np.exp(-t * 7)) / SR * TAU) * 1.8) * np.exp(-t * 1.9) * env(len(t), 0.002, 0.3), 22.0, 0.62, 0, 0.05, 'drum'); drum(22.0, 1.0, 50); add(gong(88, 6), 22.0, 0.3, 0, 0.5); add(cymbal(3.4, 1.2), 22.0, 0.34, -0.3, 0.35, 'drum'); add(cymbal(3.4, 1.3), 22.0, 0.34, 0.3, 0.35, 'drum')
FN = [(0, 'A5', 1), (1, 'F#5', .5), (1.5, 'A5', .5), (2, 'B5', 1), (3, 'A5', .5), (3.5, 'F#5', .5), (4, 'E5', .5), (4.5, 'F#5', .5), (5, 'A5', .5), (5.5, 'B5', .5), (6, 'A5', .5), (6.5, 'B5', .5), (7, 'D6', 3.4)]
tune(22.0, FN, dizi, 0.24, 0.08, 0.45); tune(22.0, FN, erhu, 0.34, -0.2, 0.4, 0.5); tune(22.0, FN, erhu, 0.17, 0.3, 0.4)
for b, n, d in FN: zh(22.0 + b * .5, n, 0.27, 0.15, bend=1.2 if d >= 1 else 0)
for t, c, d in ((22, 'D', 1), (23, 'G', 1), (24, 'A', .5), (24.5, 'Bm', .5), (25, 'A', .5), (25.5, 'D', 2.2)): comp(t, c, d, 0.17, 2600); [add(bass(hz(CH[c][0]), min(d, 1.4) * 0.95, 1.8), t, 0.42, 0, 0.03)]
for i in range(14): t = 22.0 + i * 0.25; drum(t, (0.85 if i % 4 == 0 else 0.5 if i % 2 == 0 else 0.3), 56 if i % 4 == 0 else 74 if i % 2 == 0 else 95)
for i in range(3): add(clap(), 22.5 + i, 0.32, 0, 0.25, 'drum')
gallop(22.5, 25.5, 0.16); shaker(22.0, 25.5, 0.09)
for i in range(28): t = 22.0 + i * 0.125; c = 'D' if t < 23 else 'G' if t < 24 else 'A'; add(pipa(hz(CH[c][1][[3, 2, 1, 2][i % 4]]) * 2, 0.3), t, 0.055, -0.4, 0.25)
for tf, x in ((22.05, -.6), (22.3, .55), (22.75, -.2), (23.0, .8), (23.25, -.8), (23.6, .3), (23.9, -.4)):    # 烟花
    add(taiko(70, 0.7) * 0.7, tf, 0.3, x, 0.5, 'fx'); n = int(1.0 * SR); ck = np.zeros(n); ix = (rng.random(110) ** 1.6 * n * 0.95).astype(int); ck[ix] = rng.random(110) * 2 - 1; ck = filt(ck, 'bandpass', [2200, 9000]) * np.exp(-np.arange(n) / SR * 2.2); add(ck, tf + 0.1, 0.55, x, 0.35, 'fx')
def sea(d, g, t0, a, r):
    for p in (-.6, .6): x = filt(rng.standard_normal(int(d * SR)), 'bandpass', [180, 2400], 1); t = T(d)[:len(x)]; add(x * (0.65 + 0.35 * np.sin(TAU * 0.42 * t + p * 2)) * env(len(x), a, r), t0, g, p, 0.15, 'fx')
sea(3.6, 0.12, 22.0, 0.9, 1.4); sea(4.6, 0.05, 24.6, 1.0, 1.0)
# ⑦ 片尾：标志落定
add(sweep(0.95, 5000, 500, 2.5), 24.6, 0.16, 0, 0.3, 'fx'); drum(25.5, 1.0, 50); add(gong(98, 5), 25.5, 0.24, 0, 0.5); add(cymbal(3.2, 1.5), 25.5, 0.24, 0.1, 0.4, 'drum'); [zh(25.5, n, 0.22, p, 3.4) for n, p in (('D3', -.3), ('A3', -.1), ('F#4', .1), ('D5', .3))]
gliss(25.95, 3, 13, 0.85, 0.13); [add(bell(hz(n), 2.6), t, 0.13, p, 0.55) for t, n, p in ((26.6, 'A5', -.2), (26.75, 'D6', .2))]
add(baa(0.5, 440), 26.95, 0.36, 0.5, 0.35, 'fx'); [add(wood(f), t, 0.2, 0, 0.3, 'fx') for t, f in ((27.5, 760), (27.625, 980))]; zh(27.75, 'D5', 0.2, 0, 1.6); zh(27.75, 'D6', 0.13, 0.1, 1.6); drum(27.75, 0.45, 60, 0.4)
# ---------- 混响与母带 ----------
L = int(2.0 * SR); tt = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 'bandpass', [220, 6200], 1) * np.exp(-tt * 3.4) for _ in range(2)], 1); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([fftconvolve(bus['verb'][:, c], ir[:, c])[:len(bus['verb'])] for c in range(2)], 1)
# 鼓点侧链，给低频让位
k = np.abs(bus['drum']).max(1); k = sosfilt(butter(1, 9 / (SR / 2), output='sos'), k); duck = 1 / (1 + 0.9 * np.clip(k, 0, 1)); g = np.ones(len(k)); i0, i1 = int(21.88 * SR), int(21.995 * SR); g[i0:i1] = 0.06; g[i0 - 960:i0] = np.linspace(1, 0.06, 960); g = g[:, None]   # 零点前屏住一口气
def eq(x, lo, hi, air):                              # 三段搁架均衡（dB）
    y = x.T; L_ = filt(y, 'lowpass', 160, 1); H_ = filt(y, 'highpass', 2600, 1); A_ = filt(y, 'highpass', 7000, 1); return (y + L_ * (10 ** (lo / 20) - 1) + H_ * (10 ** (hi / 20) - 1) + A_ * (10 ** (air / 20) - 1)).T
mix = (eq(bus['dry'], -4, 5, 3) * duck[:, None] * 1.35 + eq(bus['drum'], -7.5, 7, 3) * 0.8 + eq(wet, -8, 2, 0) * 0.55) * g + eq(bus['fx'], -4, 3, 1)
mix = filt(filt(mix.T, 'highpass', 32), 'lowpass', 17500).T[:N]; mix = np.tanh(mix * 1.15); f = int(0.9 * SR); mix[-f:] *= (np.cos(np.linspace(0, np.pi, f)) * 0.5 + 0.5)[:, None]
mix = mix / np.max(np.abs(mix)) * 0.89; wavfile.write(sys.argv[1], SR, (mix * 32767).astype(np.int16)); print('ok', mix.shape, 'rms', np.sqrt((mix ** 2).mean()))
