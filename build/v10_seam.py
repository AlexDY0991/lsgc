"""v10: repair the blurred tile join at row 6240 (ungraded old coords: right of 校企合作, above 锦绣云集).

Each tile was outpainted from the bottom 480 rows of the tile above; where the copied part meets the new part the
generator left a hard line plus a strip of defocus (a blurred ghost of the content next to it). 即梦 i2i reproduces the
strip faithfully, so it is repaired here instead:
  1. cut out the blurred strip: K rows per column from top[x] (a constant K so every column moves by the same amount);
  2. regrow K rows by seam insertion (duplicating the lowest-energy horizontal paths: grass, water) in a region
     next to the strip, so the content beyond that region keeps its exact rows (overlays stay registered);
  3. at the new junction: align the two sides horizontally (walls, paths) and match colours per column, both
     fading out over `reach` rows."""
import numpy as np, cv2

W = 1080
_x = np.arange(W)
SEAMS = [
    # 6240 (right of 校企合作, above 锦绣云集): blur below the line, to 6347 (left) / 6330 (right); regrow above
    dict(name=6240, top=np.where(_x < 700, 6228, np.where(_x > 760, 6211, np.round(6228 - (_x - 700) / 60 * 17))).astype(int),
         K=119, grow=(5640, None)),
]
# The joins at 4800 (below 乔迁焕新) and 7680 (below 锦绣云集) were tried the same way and came out worse (the regrow
# region there is houses and lotus leaves, and the cut lands on hard edges), so they are left as they were.


def _energy(a):
    g = cv2.GaussianBlur(a.astype(np.float32).mean(2), (0, 0), 1.2)
    return np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1))


def _seams(e, k):
    """k horizontal seams (row index per column, original coords), found by repeated removal."""
    H, Wd = e.shape
    idx = np.tile(np.arange(H)[:, None], (1, Wd))
    e = e.copy(); out = []
    for _ in range(k):
        h = e.shape[0]
        M = e.copy(); back = np.zeros((h, Wd), np.int8)
        for x in range(1, Wd):
            prev = M[:, x - 1]
            st = np.stack([np.r_[np.inf, prev[:-1]], prev, np.r_[prev[1:], np.inf]])
            j = st.argmin(0)
            M[:, x] += st[j, np.arange(h)]; back[:, x] = j - 1
        r = np.empty(Wd, np.int64); r[-1] = int(M[:, -1].argmin())
        for x in range(Wd - 1, 0, -1):
            r[x - 1] = r[x] + back[r[x], x]
        out.append(idx[r, np.arange(Wd)])
        keep = np.ones((h, Wd), bool); keep[r, np.arange(Wd)] = False
        e = e.T[keep.T].reshape(Wd, h - 1).T; idx = idx.T[keep.T].reshape(Wd, h - 1).T
    return out


def _insert(region, seams):
    H, Wd, _ = region.shape
    cnt = np.zeros((H, Wd), np.int32)
    for s in seams:
        cnt[s, np.arange(Wd)] += 1
    out = np.empty((H + len(seams), Wd, 3), np.float32)
    for x in range(Wd):
        col = region[:, x].astype(np.float32)
        dup = (col + np.r_[col[1:], col[-1:]]) / 2
        rep = 1 + cnt[:, x]
        src = np.repeat(np.arange(H), rep)
        first = np.r_[True, src[1:] != src[:-1]]
        out[:, x] = np.where(first[:, None], col[src], dup[src])
    return out


def _profile(strip):
    g = cv2.GaussianBlur(strip.astype(np.float32).mean(2), (0, 0), 1.5)
    p = np.abs(np.diff(g, axis=1)).mean(0)
    return np.r_[p, p[-1]]


def _dx(up, lo, win=200, step=40, search=40):
    pu, pl = _profile(up), _profile(lo); Wd = len(pu)
    xs, ds = [], []
    for c in range(win // 2, Wd - win // 2, step):
        a = pu[c - win // 2:c + win // 2]; a = a - a.mean()
        if a.std() < 1.5:
            continue
        best, bd = -1.0, 0
        for d in range(-search, search + 1):
            l0 = c - win // 2 - d
            if l0 < 0 or l0 + win > Wd:
                continue
            b = pl[l0:l0 + win]; b = b - b.mean()
            r = float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6))
            if r > best:
                best, bd = r, d
        if best > 0.45:
            xs.append(c); ds.append(bd)
    if not xs:
        return np.zeros(Wd, np.float32), []
    dx = np.interp(np.arange(Wd), xs, ds).astype(np.float32)
    return cv2.GaussianBlur(dx[None], (0, 0), 25)[0], list(zip(xs, ds))


def _junction(img, J, reach=70, cband=6, xsig=3):
    """img float; J (W,) first row of the lower side per column."""
    j0 = int(J.min()); sh = (J - j0).astype(int); mx = int(sh.max())
    m = reach + 30
    R0, R1 = j0 - m, j0 + m
    win = np.stack([img[R0 + sh[x]:R1 + sh[x], x] for x in range(W)], 1)
    dx, pts = _dx(win[m - 24:m], win[m:m + 24])
    U = cv2.GaussianBlur(win[m - cband:m].mean(0)[None], (0, 0), xsig)[0]
    L = cv2.GaussianBlur(win[m:m + cband].mean(0)[None], (0, 0), xsig)[0]
    D = U - L
    out = win.copy(); xs = np.arange(W, dtype=np.float32)
    for j in range(reach):
        w = 0.5 * (1 + np.cos(np.pi * j / reach))
        for row, sgn in ((m + j, 1), (m - 1 - j, -1)):
            mapx = (xs + sgn * dx * w / 2)[None].astype(np.float32)
            line = cv2.remap(win[row][None], mapx, np.zeros_like(mapx), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)[0]
            out[row] = line + sgn * D * w / 2
    for x in range(W):
        img[R0 + sh[x]:R1 + sh[x], x] = out[:, x]
    return pts


def fix_one(bg, top, K, grow):
    g0 = grow[0]; t0 = int(top.min())
    reg = bg[g0:t0]
    grown = _insert(reg, _seams(_energy(reg), K))
    H = bg.shape[0]
    img = bg.astype(np.float32)
    end = int(top.max()) + K + 200
    for x in range(W):
        tx = int(top[x])
        col = np.concatenate([grown[:, x], img[t0:tx, x], img[tx + K:end, x]])
        img[g0:end, x] = col[:end - g0]
    pts = _junction(img, top + K)
    return np.clip(img, 0, 255).astype(np.uint8), pts


def apply(bg, report=None):
    for s in SEAMS:
        bg, pts = fix_one(bg, s["top"], s["K"], s["grow"])
        if report is not None:
            report["seam_%d" % s["name"]] = dict(K=s["K"], align=[[int(a), int(b)] for a, b in pts])
    return bg
