"""Vectorize the brand assets extracted from the 2026 group-intro PDF into
per-part SVG path data (absolute coords) -> assets/logo_paths.json."""
import json, re, subprocess, sys, tempfile, os
import numpy as np
from PIL import Image
from scipy import ndimage

SRC = sys.argv[1]          # dir with extracted pdf images + oldlogo.png
OUT = sys.argv[2]          # assets dir

def trace(mask, turd=2, alphamax=1.0, opttol=0.2):
    """mask: bool HxW (True = ink). Returns absolute SVG path d in pixel coords."""
    h, w = mask.shape
    with tempfile.TemporaryDirectory() as td:
        pbm = os.path.join(td, 'm.pbm'); svg = os.path.join(td, 'm.svg')
        Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).convert('1').save(pbm)
        subprocess.run(['potrace', pbm, '-s', '-o', svg, '-t', str(turd), '-a', str(alphamax),
                        '-O', str(opttol), '--flat'], check=True)
        txt = open(svg).read()
    ds = re.findall(r'<path d="([^"]+)"', txt, re.S)
    return to_abs(' '.join(ds), h)

def to_abs(d, H):
    toks = re.findall(r'[MmCcLlZz]|-?\d+\.?\d*', d)
    out = []; i = 0; cmd = None; cx = cy = 0; sx = sy = 0
    def P(x, y): return f'{x*0.1:.1f} {H - y*0.1:.1f}'
    while i < len(toks):
        t = toks[i]
        if re.match(r'[A-Za-z]', t):
            cmd = t; i += 1
            if cmd in 'Zz':
                out.append('Z'); cx, cy = sx, sy
            continue
        if cmd in 'Mm':
            x, y = float(toks[i]), float(toks[i+1]); i += 2
            if cmd == 'm': x += cx; y += cy
            cx, cy = x, y; sx, sy = x, y
            out.append('M' + P(x, y)); cmd = 'l' if cmd == 'm' else 'L'
        elif cmd in 'Ll':
            x, y = float(toks[i]), float(toks[i+1]); i += 2
            if cmd == 'l': x += cx; y += cy
            cx, cy = x, y; out.append('L' + P(x, y))
        elif cmd in 'Cc':
            v = [float(v) for v in toks[i:i+6]]; i += 6
            if cmd == 'c':
                v = [v[0]+cx, v[1]+cy, v[2]+cx, v[3]+cy, v[4]+cx, v[5]+cy]
            cx, cy = v[4], v[5]
            out.append('C' + P(v[0], v[1]) + ' ' + P(v[2], v[3]) + ' ' + P(v[4], v[5]))
    return ''.join(out)

def bbox(mask):
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]

res = {}

# ---------- new emblem ----------
em = np.array(Image.open(f'{SRC}/f6-003.png').convert('L')) > 127
lab, n = ndimage.label(em)
parts = []
for k in range(1, n + 1):
    m = lab == k
    if m.sum() < 500: continue
    parts.append({'bbox': bbox(m), 'area': int(m.sum()), 'd': trace(m)})
parts.sort(key=lambda p: -p['area'])
ys, xs = np.nonzero(em)
res['emblem'] = {'w': em.shape[1], 'h': em.shape[0], 'bbox': bbox(em), 'parts': parts}
print('emblem parts', len(parts), [p['bbox'] for p in parts])

# ---------- new wordmark (dark + red flame) ----------
wm = np.array(Image.open(f'{SRC}/a-002.png').convert('L')) > 127
H, W = wm.shape
col = np.array(Image.open(f'{SRC}/a-001.png').convert('RGB').resize((W, H), Image.LANCZOS)).astype(int)
red = (col[..., 0] > 140) & (col[..., 0] - col[..., 1] > 80)
red = ndimage.binary_opening(red, iterations=2)
lab, n = ndimage.label(wm)
flame = np.zeros_like(wm); text = np.zeros_like(wm)
for k in range(1, n + 1):
    m = lab == k
    if (red & m).sum() > 0.5 * m.sum(): flame |= m
    else: text |= m
# split text into 4 characters by column gaps
colsum = text.sum(0)
xs_ink = np.nonzero(colsum)[0]
gaps = []
run_start = None
for x in range(xs_ink.min(), xs_ink.max() + 1):
    if colsum[x] == 0 and run_start is None: run_start = x
    if colsum[x] > 0 and run_start is not None:
        gaps.append((run_start, x)); run_start = None
gaps.sort(key=lambda g: -(g[1] - g[0]))
cuts = sorted([(a + b) // 2 for a, b in gaps[:3]])
print('wordmark gaps', gaps[:5], 'cuts', cuts)
edges = [0] + cuts + [W]
chars = []
for i in range(4):
    m = text.copy(); m[:, :edges[i]] = False; m[:, edges[i+1]:] = False
    chars.append({'bbox': bbox(m), 'd': trace(m)})
res['wordmark'] = {'w': W, 'h': H, 'bbox': bbox(wm), 'chars': chars,
                   'flame': {'bbox': bbox(flame), 'd': trace(flame)},
                   'ink': '#231815', 'red': '#D7000F'}
rc = col[red & flame]; dc = col[text & ~ndimage.binary_dilation(red, iterations=4)]
print('flame rgb', rc.mean(0).round(), 'ink rgb', np.median(dc, 0))

# ---------- slogan (calligraphy, 9 chars) ----------
order = ['a-004', 'a-020', 'a-006', 'a-008', 'a-016', 'a-010', 'a-012', 'a-018', 'a-014']
glyphs = '让世界聽見东方之潮'
sl = []
for g, f in zip(glyphs, order):
    im = Image.open(f'{SRC}/{f}.png').convert('L')
    big = im.resize((im.width * 5, im.height * 5), Image.LANCZOS)
    a = np.array(big).astype(float)
    a = ndimage.gaussian_filter(a, 2.0) > 127
    sl.append({'g': g, 'w': a.shape[1], 'h': a.shape[0], 'bbox': bbox(a), 'd': trace(a, turd=8)})
res['slogan'] = {'chars': sl, 'red': '#C8161D'}

# ---------- old logo (user image) ----------
im = Image.open(f'{SRC}/oldlogo.png').convert('RGB')
S = 8
big = np.array(im.resize((im.width * S, im.height * S), Image.LANCZOS)).astype(float)
r, g_, b = big[..., 0], big[..., 1], big[..., 2]
redness = ndimage.gaussian_filter(r - (g_ + b) / 2, 3)
dark = ndimage.gaussian_filter(255 - (r + g_ + b) / 3, 3)
redm = redness > 60
darkm = (dark > 110) & ~ndimage.binary_dilation(redm, iterations=6)
# seal = red; wordmark = dark ink below the seal
seal_bb = bbox(redm)
dk = darkm.copy(); dk[:seal_bb[3] + 10 * S // 8, :] = False
lab, n = ndimage.label(dk)
rows = dk.sum(1); yr = np.nonzero(rows)[0]
# split chinese wordmark vs pinyin row by the largest vertical gap
gap_best = (0, 0, 0)
prev = None
for y in yr:
    if prev is not None and y - prev > gap_best[0]: gap_best = (y - prev, prev, y)
    prev = y
split = (gap_best[1] + gap_best[2]) // 2
cn = dk.copy(); cn[split:, :] = False
py = dk.copy(); py[:split, :] = False
cs = cn.sum(0); xs_ = np.nonzero(cs)[0]; gaps_ = []; rs = None
for x in range(xs_.min(), xs_.max() + 1):
    if cs[x] == 0 and rs is None: rs = x
    if cs[x] > 0 and rs is not None: gaps_.append((rs, x)); rs = None
gaps_.sort(key=lambda g: -(g[1] - g[0]))
cuts_ = sorted([(a + b) // 2 for a, b in gaps_[:3]]); print('old cuts', cuts_, gaps_[:4])
ed = [0] + cuts_ + [cn.shape[1]]; ochars = []
for i in range(4):
    m = cn.copy(); m[:, :ed[i]] = False; m[:, ed[i+1]:] = False
    ochars.append({'bbox': bbox(m), 'd': trace(m, turd=20)})
res['oldlogo'] = {'w': big.shape[1], 'h': big.shape[0], 'chars': ochars,
                  'seal': {'bbox': seal_bb, 'd': trace(redm, turd=20)},
                  'cn': {'bbox': bbox(cn), 'd': trace(cn, turd=20)},
                  'py': {'bbox': bbox(py), 'd': trace(py, turd=10)},
                  'red': '#C9242B', 'ink': '#1A1A1A'}
oc = np.array(im).astype(int)
print('old red', np.array(im.resize((im.width*S, im.height*S)))[redm].mean(0).round())

json.dump(res, open(f'{OUT}/logo_paths.json', 'w'))
print('sizes', {k: len(json.dumps(v)) for k, v in res.items()})
