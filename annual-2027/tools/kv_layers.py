#!/usr/bin/env python3
"""Split the 1920x1080 horizontal KV into animatable layers for the opener's finale.

usage: python3 tools/kv_layers.py <kv image> <film dir>

Writes into <film dir>/img/:
  kv_final.jpg   the KV itself (the film's last 2 s show exactly this)
  kv_plate.jpg   the KV with the red title, subtitle, HAPPY NEW YEAR and wordmark removed (inpainted)
  kvt_0..7.png   the eight title characters (RGBA, colour un-mixed against the plate)
  kv_sub.png, kv_en.png, kv_logo.png
and <film dir>/kv_layers.js with every layer's position (window.KVL).
"""
import json, sys
import numpy as np, cv2
from PIL import Image

src, film = sys.argv[1], sys.argv[2]
kv = np.asarray(Image.open(src).convert('RGB'))
assert kv.shape[:2] == (1080, 1920), kv.shape
f = kv.astype(np.float32)
r, g, b = f[..., 0], f[..., 1], f[..., 2]
redness = r - np.maximum(g, b)
lum = .3 * r + .59 * g + .11 * b
H, W = lum.shape

def box(x0, y0, x1, y1):
    m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; return m

TITLE = box(60, 225, 890, 668)
SUB, EN, LOGO = box(228, 662, 722, 722), box(332, 726, 614, 764), box(372, 918, 568, 982)

m_title = TITLE & (redness > 75)
m_sub, m_en = SUB & (lum < 192), EN & (lum < 196)
m_logo = LOGO & ((lum < 170) | (redness > 80))
holes = m_title | m_sub | m_en | m_logo
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
hole = cv2.dilate(holes.astype(np.uint8), k)
plate = cv2.inpaint(kv, hole * 255, 9, cv2.INPAINT_TELEA)
# soften the inpaint inside the hole so it reads as the KV's soft gradient, keep the outside untouched
soft = cv2.GaussianBlur(plate, (0, 0), 6)
w = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 3)[..., None]
plate = (plate * (1 - w) + soft * w).astype(np.uint8)
# re-grain the filled area so it matches the KV's texture
rs = np.random.default_rng(7).normal(0, 1.6, plate.shape).astype(np.float32)
plate = np.clip(plate + rs * w, 0, 255).astype(np.uint8)
B = plate.astype(np.float32)

def unmix(mask, fg, grow=4):
    """alpha + straight colour for pixels that are fg over the plate."""
    reg = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2)) > 0
    F = np.array(fg, np.float32)
    d = F - B; den = (d * d).sum(-1) + 1e-3
    a = ((f - B) * d).sum(-1) / den
    a = np.clip(a, 0, 1) * reg
    a[a < .04] = 0
    col = (f - (1 - a[..., None]) * B) / np.maximum(a[..., None], 1e-3)
    col = np.where(a[..., None] > .97, f, col)
    return a, np.clip(col, 0, 255)

def layer(a, col, bbox, name):
    x0, y0, x1, y1 = bbox
    rgba = np.dstack([col[y0:y1, x0:x1], a[y0:y1, x0:x1] * 255]).round().astype(np.uint8)
    Image.fromarray(rgba, 'RGBA').save(f'{film}/img/{name}.png', optimize=True)
    return {'src': f'img/{name}.png', 'x': int(x0), 'y': int(y0), 'w': int(x1 - x0), 'h': int(y1 - y0)}

def bbox_of(a, pad=3):
    ys, xs = np.where(a > 0)
    return max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + 1 + pad, W), min(ys.max() + 1 + pad, H)

out = {}
# ---- title: eight characters, two rows split at the projection minimum near y 440
red_fg = f[m_title & (redness > 180)].mean(0)
a_t, c_t = unmix(m_title, red_fg)
a_t *= TITLE
row_split = 440
n, lab = cv2.connectedComponents((a_t > 0).astype(np.uint8), connectivity=8)
chars = []
for row in range(2):
    ys = slice(225, row_split) if row == 0 else slice(row_split, 668)
    rowmask = np.zeros((H, W), bool); rowmask[ys] = True
    proj = (a_t * rowmask).sum(0)
    xs = np.where(proj > 0)[0]
    # three column gaps: lowest projection valleys between characters
    lo, hi = xs.min(), xs.max(); span = hi - lo
    cuts = []
    for q in (1, 2, 3):
        c0 = lo + span * q / 4; win = np.arange(int(c0 - span * .09), int(c0 + span * .09))
        cuts.append(int(win[np.argmin(proj[win])]))
    edges = [lo - 1] + cuts + [hi + 2]
    for j in range(4):
        cm = np.zeros((H, W), bool); cm[ys, edges[j]:edges[j + 1]] = True
        chars.append(cm)
# assign whole connected components to the character whose cell holds most of them (strokes can cross a cut)
owner = np.full(n, -1)
for lbl in range(1, n):
    comp = lab == lbl
    owner[lbl] = int(np.argmax([(comp & cm).sum() for cm in chars]))
out['chars'] = []
for i in range(8):
    ai = a_t * np.isin(lab, np.where(owner == i)[0])
    bb = bbox_of(ai)
    L = layer(ai, c_t, bb, f'kvt_{i}')
    ys_, xs_ = np.where(ai > .5); L['cx'], L['cy'] = float(xs_.mean()), float(ys_.mean())
    out['chars'].append(L)

# ---- subtitle, HAPPY NEW YEAR, wordmark
def dark_layer(mask, region, name, extra_red=False):
    fg = f[mask & (lum < np.percentile(lum[mask], 20))].mean(0)
    a, col = unmix(mask, fg, 3)
    if extra_red:
        rm = mask & (redness > 80)
        if rm.any():
            a2, col2 = unmix(rm, f[rm & (redness > 150)].mean(0), 3)
            pick = a2 > a
            a = np.where(pick, a2, a); col = np.where(pick[..., None], col2, col)
    a *= region
    return layer(a, col, bbox_of(a), name)
out['sub'] = dark_layer(m_sub, SUB, 'kv_sub')
out['en'] = dark_layer(m_en, EN, 'kv_en')
out['logo'] = dark_layer(m_logo, LOGO, 'kv_logo', extra_red=True)

Image.fromarray(plate).save(f'{film}/img/kv_plate.jpg', quality=93, subsampling=0)
Image.fromarray(kv).save(f'{film}/img/kv_final.jpg', quality=97, subsampling=0)
out['plate'], out['full'] = 'img/kv_plate.jpg', 'img/kv_final.jpg'
with open(f'{film}/kv_layers.js', 'w') as fh:
    fh.write('// generated by tools/kv_layers.py from the client KV (1920x1080)\nwindow.KVL = ' + json.dumps(out) + ';\n')

# self-check: plate + layers re-composited should match the KV
comp = B.copy()
for L in out['chars'] + [out['sub'], out['en'], out['logo']]:
    im = np.asarray(Image.open(f"{film}/{L['src']}")).astype(np.float32)
    al = im[..., 3:] / 255; sl = (slice(L['y'], L['y'] + L['h']), slice(L['x'], L['x'] + L['w']))
    comp[sl] = comp[sl] * (1 - al) + im[..., :3] * al
err = np.abs(comp - f).mean(-1)
print('recomposite mean abs err', err.mean().round(3), ' p99.9', np.percentile(err, 99.9).round(2), ' max', err.max().round(1))
print('chars', [(c['x'], c['y'], c['w'], c['h']) for c in out['chars']])
