"""v10: remove the double exposure ("叠加") at the nine tile joins of the scroll.

The scroll was composited from tiles A-J with a 360-row alpha cross-fade in each 480-row overlap (recover_common.world_raw,
rows top+60 .. top+420). Wherever the two tiles drew different things there, both show through at half strength: two
half-transparent trees, a willow inside a cherry, a wall over grass.

Here each cross-fade band is re-cut instead of faded: a horizontal path through the band along which the two tiles agree
best (dynamic programming over their blurred difference, one row of slope per column), the upper tile above it and the
lower tile below it, with a 4-row feather. Whatever was added on top of the raw composite afterwards (the landmark
cut-outs) is kept: pixels where the stored scroll differs from the plain cross-fade stay as they are.
Rows outside the bands are untouched, so nothing moves."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recover_common import tile, TILES, NAMES, TILE_H, OVER
import numpy as np, cv2

B0, B1 = 60, 420          # cross-fade rows within each overlap (world_raw)
FEATHER = 4


def _path(cost):
    """Min-cost left-to-right path, one row per column, |step| <= 1."""
    h, w = cost.shape
    M = cost.copy(); back = np.zeros((h, w), np.int8)
    for x in range(1, w):
        p = M[:, x - 1]
        st = np.stack([np.r_[np.inf, p[:-1]], p, np.r_[p[1:], np.inf]])
        k = st.argmin(0)
        M[:, x] += st[k, np.arange(h)]; back[:, x] = k - 1
    y = np.empty(w, np.int64); y[-1] = int(M[:, -1].argmin())
    for x in range(w - 1, 0, -1):
        y[x - 1] = y[x] + back[y[x], x]
    return y


def recut(bg, report=None):
    bg = bg.copy()
    for i in range(1, len(NAMES)):
        up, lo = NAMES[i - 1], NAMES[i]
        top = TILES[lo]
        U = np.asarray(tile(up), np.float32)[TILE_H - OVER + B0:TILE_H - OVER + B1]
        L = np.asarray(tile(lo), np.float32)[B0:B1]
        n = B1 - B0
        a = np.clip(np.arange(n, dtype=np.float32) / (n - 1), 0, 1)[:, None, None]
        fade = U * (1 - a) + L * a
        cur = bg[top + B0:top + B1].astype(np.float32)
        # added on top of the raw composite (landmarks): keep
        extra = cv2.GaussianBlur(np.abs(cur - fade).mean(-1), (0, 0), 1.5) > 10
        extra = cv2.dilate(extra.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        D = cv2.GaussianBlur(np.abs(U - L).mean(-1), (0, 0), 3)
        cost = D + 0.02 * np.abs(np.arange(n) - n / 2)[:, None]          # mild pull towards the middle of the band
        y = _path(cost)
        r = np.arange(n)[:, None]
        w = np.clip((r - y[None, :]) / (2.0 * FEATHER) + 0.5, 0, 1)[..., None]   # 0 above the path, 1 below
        cut = U * (1 - w) + L * w
        out = np.where(extra[..., None], cur, cut)
        bg[top + B0:top + B1] = out.clip(0, 255).astype(np.uint8)
        if report is not None:
            report["%s/%s" % (up, lo)] = dict(rows=[top + B0, top + B1], path=[int(y.min()) + top + B0, int(y.max()) + top + B0],
                                              diff_on_path=round(float(D[y, np.arange(len(y))].mean()), 1),
                                              kept_extra=round(float(extra.mean()), 3))
    return bg
