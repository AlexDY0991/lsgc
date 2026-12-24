#!/usr/bin/env python3
"""《年兽买新袄》配乐 + 音效：全部由代码合成（120 BPM，G 宫，老式轻音乐）。python3 tools/score.py out/score.wav
吼之前是窄频、单声道感的老收音机声；年兽吼出来以后，声音全频打开——“让世界听见”。时间点从 src/film.json 里取。"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(HERE + '/../src/film.json')); TOT = sum(n for _, n in F['shots']) / 12
exec(open(HERE + '/../../newyear2027/tools/score.py').read().split('# ① ')[0].replace('DUR = 48000, 29.0', f'DUR = 48000, {TOT}'))   # 复用上一条片子写好的乐器
S, _t = {}, 0
for s, n in F['shots']: S[s] = _t / 12; _t += n
at = lambda s, k: S[s] + k / 12
bus['old'] = np.zeros((N + SR * 4, 2)); bus['oldfx'] = np.zeros((N + SR * 4, 2)); O = S['roar']
norm = lambda y: y / (np.max(np.abs(y)) + 1e-9)
# ---------- 新乐器 ----------
def xylo(f, d=0.45): t = T(d); return (np.sin(TAU * f * t) * np.exp(-t * 11) + .32 * np.sin(TAU * f * 3 * t) * np.exp(-t * 24) + .12 * np.sin(TAU * f * 6.2 * t) * np.exp(-t * 60) + .1 * filt(rng.standard_normal(len(t)), 'bandpass', [1500, 5000]) * np.exp(-t * 220)) * env(len(t), .0008, .03)
def tuba(f, d): t = T(d); ph = np.cumsum(f * (1 - .03 * np.exp(-t * 40))) / SR; y = filt(2 * (ph % 1) - 1, 'lowpass', 420) + .7 * np.sin(TAU * ph) + .25 * np.sin(TAU * 2 * ph); return np.tanh(y) * env(len(t), .018, .06) * np.exp(-t * 1.6)
def accord(f, d):   # 手风琴：三排簧片，略微走音
    t = T(d + .05); y = 0
    for c, a in ((-9, .8), (0, 1), (11, .8), (1200, .35)): ph = f * 2 ** (c / 1200) * t + rng.random(); y = y + a * (2 * (ph % 1) - 1) + a * .5 * np.sign(np.sin(TAU * ph))
    return filt(filt(y, 'lowpass', 3000), 'highpass', 200) * env(len(t), .02, .05) * .16
def clar(f, d): t = T(d + .04); vib = 1 + .004 * np.sin(TAU * 5 * t) * np.clip((t - .15) * 5, 0, 1); ph = np.cumsum(f * vib) / SR * TAU; return (np.sin(ph) + .42 * np.sin(3 * ph) + .2 * np.sin(5 * ph) + .08 * np.sin(7 * ph) + .06 * np.sin(2 * ph)) * env(len(t), .02, .05) * .6
def suona(f, d):   # 唢呐：窄脉冲 + 鼻音共振峰
    t = T(d + .05); f1 = f * (1 + .009 * np.sin(TAU * 5.8 * t) * np.clip((t - .1) * 6, 0, 1)) * 2 ** (-1.2 / 12 * np.exp(-t * 38)); ph = np.cumsum(f1) / SR; s = (ph % 1 < .16).astype(float) - .16; y = .35 * filt(s, 'lowpass', 2400) + formant(s, [(1150, .3, .9), (2500, .22, .6), (3600, .16, .22)], d); return norm(y) * env(len(t), .014, .05)
def pizz(f, d=.4): return zheng(f, d, .35) * np.exp(-T(d) * 5)
def slap(d=.12): return noise(d, 300, 2400, 40)
def rustle(d, n, lo=2500, hi=9000): m = int(d * SR); x = np.zeros(m); ix = (rng.random(n) * m * .97).astype(int); x[ix] = rng.standard_normal(n); return norm(filt(x, 'bandpass', [lo, hi])) * env(m, .02, .08)
def thump(t, g=1.0): add(taiko(44, 1.1, .5), t, .95 * g, .3, .22, 'drum'); add(noise(.25, 60, 420, 14), t, .5 * g, .3, .15, 'drum'); add(noise(.22, 260, 1500, 20), t, .85 * g, .2, .2, 'fx'); add(wood(330, .16), t, .55 * g, .2, .25, 'fx'); add(wood(215, .2), t + .012, .5 * g, .1, .2, 'fx')   # 中频木板声：手机外放也听得见
def rattle(t, g=1.0, d=.5):   # 柜台上瓶瓶罐罐一起跳
    for i in range(16): u = rng.random() ** 1.4 * d; add(bell(rng.uniform(1900, 5200), .22) * np.exp(-T(.22) * 16), t + .02 + u, .085 * g * (1 - u / d * .7), rng.uniform(-.7, .7), .2, 'fx')
    add(rustle(d, 60), t + .02, .10 * g, 0, .15, 'fx')
def click(t, g=.3): [add(wood(f * rng.uniform(.96, 1.04), .05), t + o, g * k, -.15, .12, 'fx') for f, o, k in ((2100, 0, 1), (2700, .028, .6), (1750, .055, .7))]
def beast(t, d, f0, f1, g, F=((420, .3, 1), (900, .2, .55), (2300, .15, .16)), pan=.05): add(voice(d, f0, f1, 0, list(F), br=.05), t, g, pan, .22, 'fx')
def firework(t, x, g=1.0):
    add(taiko(66, .8) * .8, t, .42 * g, x, .5, 'fx'); n = int(1.2 * SR); ck = np.zeros(n); ix = (rng.random(130) ** 1.6 * n * .95).astype(int); ck[ix] = rng.random(130) * 2 - 1; add(filt(ck, 'bandpass', [2200, 10000]) * np.exp(-np.arange(n) / SR * 2.1), t + .1, .62 * g, x, .35, 'fx')
B = .5   # 一拍
def oom(t, chs, g=1.0):   # 大号“嘣”+ 手风琴“恰”，一个和弦两拍
    for i, (r, fs) in enumerate(chs):
        for b, n in ((0, r[0]), (1, r[1])): add(tuba(hz(n), .3), t + (i * 2 + b) * B, .34 * g, -.12, .12); [add(accord(hz(x), .11), t + (i * 2 + b + .5) * B, .36 * g, .22, .18) for x in fs]; add(noise(.05, 5000, 12000, 70), t + (i * 2 + b + .5) * B, .07 * g, .3, .05, 'drum')
G_, C_, D_, E_, A_ = (('G2', 'D2'), ['B3', 'D4', 'G4']), (('C3', 'G2'), ['C4', 'E4', 'G4']), (('D2', 'A2'), ['A3', 'D4', 'F#4']), (('E2', 'B2'), ['B3', 'E4', 'G4']), (('A2', 'E2'), ['A3', 'C4', 'E4'])
def mel(t, seq, inst, g, pan=0., send=.25, k=1.0): [add(inst(hz(n) * k, max(.12, d * B * .92)), t + b * B, g, pan, send) for b, n, d in seq]
xy = lambda f, d: xylo(f, .5); pz = lambda f, d: pizz(f, .45)
A1 = [(0, 'G4', .5), (.5, 'B4', .5), (1, 'D5', .5), (1.5, 'E5', .5), (2, 'D5', 1), (3, 'B4', .5), (3.5, 'A4', .5), (4, 'G4', .5), (4.5, 'A4', .5), (5, 'B4', .5), (5.5, 'G4', .5), (6, 'E4', 1), (7, 'D4', 1)]
A2 = [(0, 'E4', .5), (.5, 'G4', .5), (1, 'A4', .5), (1.5, 'B4', .5), (2, 'D5', 1), (3, 'E5', .5), (3.5, 'D5', .5), (4, 'B4', .5), (4.5, 'A4', .5), (5, 'G4', 1)]
# ---------- ① 片头：五个字五声木琴 ----------
add(noise(.5, 80, 5000, 7), 0, .10, 0, .1, 'fx')
for i, n in enumerate(['G4', 'A4', 'B4', 'D5', 'G5']): t = at('title', 3 + 3 * i); add(xylo(hz(n)), t, .42, 0, .25); add(pizz(hz(n) / 2), t, .26, -.1, .2); add(slap(.08), t, .22, 0, .1, 'fx')
add(cymbal(1.0, 5), at('title', 18), .10, .2, .2, 'drum'); mel(at('title', 18), [(0, 'E5', .5), (.5, 'D5', .5), (1, 'G4', 1)], xy, .34); oom(at('title', 18), [G_], .7); add(baa(.24, 330), at('title', 25), .20, .4, .2, 'fx')
# ---------- ② 百货大楼 ----------
t = S['shop']; oom(t, [G_, E_], .85); mel(t, A1[:3] + [(1.5, 'E5', .5), (2, 'D5', 1)], xy, .34); mel(t, A1[:3] + [(1.5, 'E5', .5), (2, 'D5', 1)], clar, .13, -.2)
for i, k in enumerate((18, 27, 36, 45)): q = at('shop', k); thump(q, .7 + .1 * i); rattle(q, .7 + .15 * i)
add(sweep(1.2, 180, 700), at('shop', 22), .10, .5, .1, 'fx')
for i, n in enumerate(['G3', 'F#3', 'F3', 'E3']): add(pizz(hz(n), .6), at('shop', 24 + i * 6), .30, -.2, .25)          # 头一起转过去
add(rustle(.7, 240, 900, 5000), at('shop', 40), .16, .6, .15, 'fx')                                                  # 毛挤进门
beast(at('shop', 51), .34, 120, 104, .20, pan=.55); add(wood(700), at('shop', 65), .22, -.3, .2, 'fx'); add(xylo(hz('D5')), at('shop', 67), .22, 0, .3); add(xylo(hz('G4')), at('shop', 69), .2, 0, .3)
# ---------- ③ 算盘 ----------
for k in range(0, 15, 3): click(at('abacus', k)); add(pizz(hz(['G3', 'D3', 'G3', 'B3', 'D3'][k // 3]), .4), at('abacus', k), .24, -.2, .2)
thump(at('abacus', 14), .55); rattle(at('abacus', 14), .5, .35); thump(at('abacus', 20), .45); rattle(at('abacus', 20), .35, .3)
for i, n in enumerate(['E3', 'G3', 'A#3', 'D4']): add(clar(hz(n), .16), at('abacus', 21) + i * .09, .16, -.1, .25)        # 慢慢抬头
[add(wood(1250, .05), at('abacus', 28) + o, .24, -.1, .15, 'fx') for o in (0, .17)]; add(rustle(.45, 170), at('abacus', 26), .26, .4, .12, 'fx')
# ---------- ④ 年兽开口 ----------
t = S['ask']; oom(t, [E_, A_, D_], .55); [beast(at('ask', k), .15, f, f * .93, .30) for k, f in ((8, 165), (11, 185), (14, 158))]; mel(t, [(3.5, 'B4', .5), (4, 'D5', .5), (4.5, 'E5', 1)], xy, .20)
add(baa(.22, 330), at('ask', 27), .24, -.5, .2, 'fx')
# ---------- ⑤ 挑布 ----------
t = S['silk']; oom(t, [G_, C_], .8); oom(t + 2, [D_], .8)
for i, (k, n) in enumerate(((3, 'B4'), (14, 'D5'), (23, 'E5'))): q = at('silk', k); add(sweep(.22, 500, 3600), q - .1, .22, -.35, .12, 'fx'); add(xylo(hz(n)), q, .38, -.2, .25); add(pizz(hz(n) / 2), q, .2, -.2, .2); h = at('silk', k + 3); [add(accord(hz(m), .14), h + j * .16, .55, .3, .2) for j, m in enumerate(('A#4', 'A4'))]; beast(h, .3, 118, 100, .16, pan=.4)
q = at('silk', 32); add(sweep(.22, 500, 4200), q - .1, .25, -.35, .12, 'fx'); q = at('silk', 33); [add(accord(hz(n), .7), q, .7, p, .35) for n, p in (('G#3', -.4), ('D4', -.1), ('F4', .1), ('B4', .4))]; add(cymbal(1.0, 4), q, .22, 0, .3, 'drum'); beast(q, .5, 250, 420, .42, ((700, .25, 1), (1300, .2, .7), (2600, .15, .3)), .4)
thump(at('silk', 37), .85); rattle(at('silk', 37), .8, .5); mel(at('silk', 43), [(0, 'G3', .5), (.5, 'A3', .5), (1, 'B3', .5)], pz, .28)
# ---------- ⑥ 量身 ----------
t = S['measure']; oom(t, [G_, E_], .75); mel(t, A2[:5], clar, .17, -.15); mel(t, A2[:5], xy, .22); add(rustle(.5, 120, 1500, 7000), t + .1, .12, .3, .1, 'fx'); add(sweep(.3, 900, 3800), at('measure', 12), .16, .2, .1, 'fx')
for i in range(5): beast(at('measure', 15) + i * .17, .11, 205 + 18 * (i % 2), 180, .30)                                      # 怕痒，笑
# ---------- ⑦ 穿上 ----------
t = S['wear']; add(slap(.15), t, .3, 0, .2, 'fx'); add(cymbal(1.6, 2.6), t, .2, 0, .3, 'drum'); [add(xylo(hz(n)), t + i * .045, .3, -.2 + .13 * i, .35) for i, n in enumerate(('G4', 'B4', 'D5', 'G5'))]; oom(t + .5, [G_, C_, G_][:2], .7)
[beast(at('wear', k), .15, f, f * .95, .28) for k, f in ((13, 160), (16, 175), (20, 170), (23, 200))]; mel(t + 2, [(0, 'E5', .5), (.5, 'D5', .5), (1, 'G5', .6)], xy, .24)
q = at('wear', 35); add(wood(900, .09), q, .5, 0, .2, 'fx'); tt = T(.3); add(np.sin(np.cumsum(600 + 1500 * tt / .3) / SR * TAU) * np.exp(-tt * 7) * env(len(tt), .002, .05), q, .16, .3, .2, 'fx'); add(bell(2350, .9), q + .42, .16, .7, .4, 'fx'); add(wood(520, .1), q + .42, .16, .7, .3, 'fx')
# ---------- ⑧ 价钱 ----------
t = S['price']; [beast(at('price', k), .14, f, f * 1.12, .24, pan=.5) for k, f in ((2, 150), (5, 165), (8, 185))]; [click(at('price', k), .3) for k in (14, 17)]; [add(pizz(hz(n), .5), t + b * B, .25, -.2, .25) for b, n in ((0, 'E3'), (1, 'B2'), (2, 'E3'), (3, 'B2'))]
q = at('price', 21); add(slap(.1), q, .32, 0, .15, 'fx'); add(xylo(hz('B4')), q, .3, 0, .3); add(xylo(hz('E4')), q + .17, .28, 0, .3); add(baa(.42, 300), at('price', 24), .30, -.1, .2, 'fx')
q = at('price', 27); add(wood(1500, .08), q, .34, .4, .2, 'fx'); add(rustle(.3, 130), q, .28, .4, .1, 'fx'); add(accord(hz('A#3'), .5), at('price', 30), .5, 0, .3); add(accord(hz('E4'), .5), at('price', 30), .4, 0, .3)
# ---------- ⑨ 零点 ----------
for k in (0, 6): add(wood(1750, .07), at('clock', k), .42, 0, .4, 'fx'); add(wood(820, .07), at('clock', k), .2, 0, .4, 'fx')
q = at('clock', 12); add(wood(820, .1), q, .4, 0, .4, 'fx'); add(gong(130, 4.0), q, .5, 0, .5, 'fx'); add(bell(392, 3.5), q, .34, 0, .55, 'fx')
# ---------- ⑩ 憋气 ----------
wind = filt(rng.standard_normal(int(4.4 * SR)), 'bandpass', [250, 900], 1); add(wind * (.6 + .4 * np.sin(TAU * .3 * T(4.4)[:len(wind)])) * env(len(wind), .6, .2), S['breath'], .05, 0, .1, 'fx')
def inhale(t, d, g): x = filt(rng.standard_normal(int(d * SR)), 'bandpass', [500, 3200], 1); u = np.arange(len(x)) / len(x); add(x * u ** 1.4 * env(len(x), .05, .03), t, g, 0, .1, 'fx')
inhale(at('breath', 15), .75, .38); beast(at('breath', 25), .24, 330, 250, .30, ((800, .2, 1), (1300, .2, .7), (2700, .15, .3)), 0); add(wood(1250, .05), at('breath', 29), .2, .3, .2, 'fx'); add(wood(1250, .05), at('breath', 31), .16, -.3, .2, 'fx')
[add(baa(.2, f), at('breath', k), .27, p, .25, 'fx') for k, f, p in ((33, 290, -.6), (36, 340, -.35), (39, 405, .5))]; inhale(at('breath', 42), .98, .62)
for i in range(10): add(taiko(70 + 2 * i, .3, .3), at('breath', 44) + i * .083, .06 + .025 * i, 0, .2, 'drum')
# ---------- ⑪ 新年第一声 ----------
def roar(d=2.15):
    t = T(d); u = t / d; f = 78 + 74 * np.clip(u * 6, 0, 1) - 46 * np.clip((u - .55) / .45, 0, 1) ** 1.4; f = f * (1 + .05 * np.sin(TAU * 27 * t) + .02 * filt(rng.standard_normal(len(t)), 'lowpass', 40) * 6); ph = np.cumsum(f) / SR; s = 2 * (ph % 1) - 1 + .6 * (2 * ((ph * .5) % 1) - 1) + .35 * rng.standard_normal(len(t)); op = np.clip(u * 7, 0, 1)
    y = formant(s, [(560, .35, 1), (1050, .25, .8), (2300, .2, .4), (3500, .15, .2)], d) * op + filt(s, 'lowpass', 300) * .8; y *= .7 + .3 * np.sin(TAU * 27 * t); y = np.tanh(norm(y) * 2.6); return y * np.clip(u * 22, 0, 1) * np.clip((1 - u) / .28, 0, 1) ** 1.2
r1 = roar(); add(r1, O, .62, -.25, .5, 'fx'); add(r1[int(.011 * SR):], O, .62, .25, .5, 'fx'); add(np.sin(TAU * 46 * T(1.8)) * np.exp(-T(1.8) * 1.3) * env(int(1.8 * SR), .01, .2), O, .5, 0, .1, 'drum'); drum(O, 1.0, 46); add(filt(rng.standard_normal(int(2.1 * SR)), 'bandpass', [300, 4000], 1) * env(int(2.1 * SR), .05, 1.0), O, .10, 0, .3, 'fx')
for i, n in enumerate(['G4', 'B4', 'D5', 'E5', 'G5']): q = at('roar', 2 + 3 * i); drum(q, .55 + .08 * i, 62 + 5 * i); add(zheng(hz(n), 2.0, 1.0, 1.5), q, .42, -.3 + .15 * i, .4); add(bell(hz(n) * 2, 1.6), q, .16, -.3 + .15 * i, .5); d_ = .3; bz = np.sign(np.sin(TAU * 100 * T(d_))) * (rng.random(len(T(d_))) < .75) * np.exp(-T(d_) * 9); add(filt(bz, 'bandpass', [900, 5000]), q, .16, -.3 + .15 * i, .1, 'fx')
for k, x in ((14, -.7), (17, .75), (20, -.4), (23, .45), (28, -.8), (32, -.5), (35, .8), (40, .6), (44, -.7), (47, .4)): firework(at('roar', k), x, .8)
add(sweep(.55, 400, 3000), at('roar', 17), .22, 0, .2, 'fx'); H = at('roar', 18)   # 锣鼓唢呐进来（36.0 s）
FS = [(0, 'G5', .5), (.5, 'A5', .5), (1, 'B5', 1), (2, 'D6', .5), (2.5, 'B5', .5), (3, 'A5', .5), (3.5, 'G5', .5), (4, 'E5', .5), (4.5, 'G5', .5), (5, 'A5', .5), (5.5, 'B5', .5), (6, 'G5', .85)]
mel(H, FS, suona, .20, -.12, .35); mel(H, FS, xy, .2, .3, .3); [add(zheng(hz(n) / 2, 1.2, .9), H + b * B, .26, .15, .35) for b, n, _ in FS]
for i, (r, fs) in enumerate((G_, C_, D_)):
    add(cymbal(1.6, 2.4), H + i, .22, .25, .3, 'drum'); add(pad([hz(x) for x in fs], .95, 2600, .03, .25), H + i, .34, -.3, .3); add(pad([hz(x) for x in fs], .95, 2600, .03, .25), H + i, .34, .3, .3)
    for b, n in ((0, r[0]), (1, r[1])): add(tuba(hz(n), .34), H + i + b * B, .36, 0, .1); drum(H + i + b * B, .8 if b == 0 else .55, 58 if b == 0 else 76); drum(H + i + b * B + .25, .3, 92); add(wood(980), H + i + b * B + .25, .22, .4, .2, 'drum'); [add(noise(.12, 3500, 11000, 24), H + i + b * B + o, g, -.35, .15, 'drum') for o, g in ((0, .22), (.25, .13), (.375, .10))]
add(gong(98, 3.0), H + 3, .3, 0, .4); drum(H + 3, .95, 52); mel(H + 3, [(0, 'G5', .6)], suona, .20, -.12, .4)
# ---------- ⑫ 收讫 ----------
q = at('paid', 9); add(taiko(105, .35, 1), q, .85, 0, .2, 'drum'); add(slap(.12), q, .5, 0, .2, 'fx'); add(wood(300, .16), q, .8, 0, .2, 'fx'); add(noise(.16, 300, 2200, 26), q, .8, 0, .2, 'fx'); add(baa(.4, 300), at('paid', 13), .46, -.05, .25, 'fx'); [add(wood(1250, .05), at('paid', 18) + o, .2, 0, .2, 'fx') for o in (0, .17)]
for k, x in ((3, .7), (15, -.7)): firework(at('paid', k), x, .22)
# ---------- ⑬ 落版 ----------
t = S['end']; drum(t, .9, 52); add(gong(98, 4), t, .28, 0, .5); add(cymbal(2.6, 1.6), t, .2, .1, .4, 'drum'); [add(zheng(hz(n), 3.2), t, .26, p, .4) for n, p in (('G2', -.3), ('D3', -.1), ('B3', .1), ('G4', .3))]
mel(t, [(0, 'G5', .5), (.5, 'A5', .5), (1, 'B5', .5), (1.5, 'D6', .5), (2, 'B5', .5), (2.5, 'A5', .5), (3, 'G5', 1.2)], xy, .34, .1, .4); mel(t, [(1, 'B4', 1), (2, 'D5', 1), (3, 'G4', 2)], erhu, .32, -.2, .5); oom(t + .5, [C_], .5); [add(zheng(hz(n), 2.6), t + 1.5, .22, p, .45) for n, p in (('G2', -.2), ('D4', 0), ('B4', .2))]
[add(sweep(.2, 400, 2400), at('end', k) - .05, .15, p, .15, 'fx') for k, p in ((11, -.6), (15, -.2), (17, .15), (19, .5))]; add(baa(.4, 340), at('end', 23), .32, .5, .35, 'fx'); beast(at('end', 27), .22, 150, 170, .2, pan=-.5); q = at('end', 32); [add(wood(f), q + o, .3, 0, .3, 'fx') for o, f in ((0, 760), (.125, 980))]; q += .25; add(xylo(hz('G4'), .9), q, .4, 0, .4); add(xylo(hz('G5'), .9), q, .3, 0, .4); add(tuba(hz('G2'), .4), q, .34, 0, .2); drum(q, .5, 60, .4)
# ---------- 混音 ----------
L = int(1.8 * SR); tt = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 'bandpass', [220, 6500], 1) * np.exp(-tt * 3.8) for _ in range(2)], 1); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([fftconvolve(bus['verb'][:, c], ir[:, c])[:len(bus['verb'])] for c in range(2)], 1)
def eq(x, lo, hi, air): y = x.T; return (y + filt(y, 'lowpass', 160, 1) * (10 ** (lo / 20) - 1) + filt(y, 'highpass', 2600, 1) * (10 ** (hi / 20) - 1) + filt(y, 'highpass', 7000, 1) * (10 ** (air / 20) - 1)).T
k = np.abs(bus['drum']).max(1); k = sosfilt(butter(1, 9 / (SR / 2), output='sos'), k); duck = (1 / (1 + .7 * np.clip(k, 0, 1)))[:, None]; music = eq(bus['dry'], -2, 3, 2) * duck * 1.3 + eq(wet, -8, 1, 0) * .5; perc = eq(bus['drum'], -5, 5, 3) * .8; fx = eq(bus['fx'], -3, 2, 1)
def old(x):   # 老收音机：窄频、几乎单声道、轻微走速
    m = x.mean(1); y = filt(filt(m, 'highpass', 150), 'lowpass', 4300, 2); y = y + .8 * filt(m, 'bandpass', [900, 2400], 1); n = np.arange(len(y)); w = n + SR * (.00055 * np.sin(TAU * .8 * n / SR) + .00012 * np.sin(TAU * 6.1 * n / SR)); y = np.interp(w, n, y); return np.stack([y, np.roll(y, int(.0004 * SR))], 1) * .92
n = np.arange(len(music)); w = np.clip((n / SR - O + .01) / .02, 0, 1)[:, None]; pre = old(music) + old(perc) * .5 + np.stack([filt(perc[:, c], 'lowpass', 300) for c in range(2)], 1) * .75 + old(fx) * .35 + fx * .6
cr = np.zeros(len(n)); ix = rng.integers(0, len(n), int(TOT * 14)); cr[ix] = rng.standard_normal(len(ix)) ** 3; cr = filt(cr, 'bandpass', [900, 6000]) * .10 + filt(rng.standard_normal(len(n)), 'bandpass', [300, 5000], 1) * .0035; crk = (cr * np.where(n / SR < O, 1, 0))[:, None]   # 胶片底噪，吼完就没了
mix = np.tanh(pre * 1.75) * .92 * (1 - w) + (music + perc + fx) * w * 1.0; i0, i1 = int((O - .085) * SR), int((O - .005) * SR); g = np.ones(len(n)); g[i0:i1] = .03; g[i0 - 1200:i0] = np.linspace(1, .03, 1200); mix = mix * g[:, None] + crk; ip = int(S['paid'] * SR); mix[ip:ip + int(.7 * SR)] *= np.linspace(.75, 1, int(.7 * SR))[:, None]
mix = filt(filt(mix.T, 'highpass', 32), 'lowpass', 17500).T[:N]; mix = np.tanh(mix * 1.1); f = int(.35 * SR); mix[-f:] *= (np.cos(np.linspace(0, np.pi, f)) * .5 + .5)[:, None]; mix = mix / np.max(np.abs(mix)) * .89; wavfile.write(sys.argv[1], SR, (mix * 32767).astype(np.int16)); print('ok', mix.shape)
