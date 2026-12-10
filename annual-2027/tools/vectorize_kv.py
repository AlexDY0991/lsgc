"""Trace the red theme calligraphy 「丽耀山河 / 羊载鸿猷」 from the 2027 invitation key visual
into per-character SVG paths -> film/kv_title.js (window.KV).
usage: python3 vectorize_kv.py invitation.webp ../film/kv_title.js
Only the title lettering is kept; nothing else from the invitation is stored."""
import json, re, subprocess, sys, tempfile, os
import numpy as np
from PIL import Image
from scipy import ndimage

SRC, OUT = sys.argv[1], sys.argv[2]
CROP = (210, 205, 730, 485)            # title block in the 924x2000 invitation
UP = 6                                  # trace at 6x for smooth curves
GLYPHS = ['丽耀山河', '羊载鸿猷']

def trace(mask, turd=40, alphamax=1.15, opttol=0.4):
    h, w = mask.shape
    with tempfile.TemporaryDirectory() as td:
        pbm = os.path.join(td, 'm.pbm'); svg = os.path.join(td, 'm.svg')
        Image.fromarray(np.where(mask, 0, 255).astype(np.uint8)).convert('1').save(pbm)
        subprocess.run(['potrace', pbm, '-s', '-o', svg, '-t', str(turd), '-a', str(alphamax), '-O', str(opttol), '--flat'], check=True)
        txt = open(svg).read()
    return to_abs(' '.join(re.findall(r'<path d="([^"]+)"', txt, re.S)), h)

def to_abs(d, H):
    toks = re.findall(r'[MmCcLlZz]|-?\d+\.?\d*', d); out = []; i = 0; cmd = None; cx = cy = sx = sy = 0
    P = lambda x, y: f'{x*0.1:.1f} {H - y*0.1:.1f}'
    while i < len(toks):
        t = toks[i]
        if re.match(r'[A-Za-z]', t):
            cmd = t; i += 1
            if cmd in 'Zz': out.append('Z'); cx, cy = sx, sy
            continue
        if cmd in 'Mm':
            x, y = float(toks[i]), float(toks[i+1]); i += 2
            if cmd == 'm': x += cx; y += cy
            cx, cy = sx, sy = x, y; out.append('M' + P(x, y)); cmd = 'l' if cmd == 'm' else 'L'
        elif cmd in 'Ll':
            x, y = float(toks[i]), float(toks[i+1]); i += 2
            if cmd == 'l': x += cx; y += cy
            cx, cy = x, y; out.append('L' + P(x, y))
        elif cmd in 'Cc':
            v = [float(v) for v in toks[i:i+6]]; i += 6
            if cmd == 'c': v = [v[0]+cx, v[1]+cy, v[2]+cx, v[3]+cy, v[4]+cx, v[5]+cy]
            cx, cy = v[4], v[5]; out.append('C' + P(v[0], v[1]) + ' ' + P(v[2], v[3]) + ' ' + P(v[4], v[5]))
    return ''.join(out)

im = Image.open(SRC).convert('RGB').crop(CROP)
a = np.asarray(im).astype(float)
red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2]) - 40) / 90, 0, 1)
soft = np.asarray(Image.fromarray((red * 255).astype(np.uint8)).resize((im.width * UP, im.height * UP), Image.BICUBIC)).astype(float) / 255
soft = ndimage.gaussian_filter(soft, UP * 0.35)
ink = soft > 0.5
H, W = ink.shape
# rows: emptiest scanline in the middle band; columns: widest gaps of the vertical projection per row
hp = ink.sum(1); mid = H // 2; rs = mid - H // 6 + int(np.argmin(hp[mid - H // 6: mid + H // 6]))
lab, n = ndimage.label(ink)
objs = ndimage.find_objects(lab)
cents = ndimage.center_of_mass(ink, lab, range(1, n + 1))
chars = []
for row, (y0, y1) in enumerate([(0, rs), (rs, H)]):
    vp = ink[y0:y1].sum(0) > 0
    runs = []; x = 0
    while x < W:
        if not vp[x]:
            s = x
            while x < W and not vp[x]: x += 1
            if s > 0 and x < W: runs.append((x - s, (s + x) // 2))
        else: x += 1
    cuts = sorted(c for _, c in sorted(runs, reverse=True)[:3])
    edges = [0] + cuts + [W]
    for col in range(4):
        sel = np.zeros_like(ink)
        for k in range(n):
            cy, cx = cents[k]
            if y0 <= cy < y1 and edges[col] <= cx < edges[col + 1]: sel |= lab == k + 1
        ys, xs = np.nonzero(sel)
        bb = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        chars.append({'g': GLYPHS[row][col], 'row': row, 'bbox': bb, 'd': trace(sel)})
        print(GLYPHS[row][col], bb)
res = {'w': W, 'h': H, 'red': '#D3110C', 'chars': chars}
open(OUT, 'w', encoding='utf-8').write('window.KV=' + json.dumps(res, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
