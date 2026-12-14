"""v10: repair the blurred tile join at row 6240 (ungraded old coords: right of 校企合作, above 锦绣云集).

Each tile was outpainted from the bottom 480 rows of the tile above; where the copied part meets the new part the
generator left a hard line plus a strip of defocus (a blurred ghost of the content next to it). 即梦 i2i reproduces the
strip faithfully, so it is repaired here instead:
  1. cut out the blurred strip: K rows from `top` (constant per cut, so every column moves by the same amount; the left
     and right halves get their own cut and are joined in open water);
  2. regrow K rows by seam insertion (duplicating the lowest-energy horizontal paths: grass, water) in a region
     next to the strip, so the content beyond that region keeps its exact rows (overlays stay registered);
  3. at the new junction: align the two sides horizontally (walls, paths) and match colours per column, both
     fading out over `reach` rows."""
import numpy as np, cv2

W = 1080
_x = np.arange(W)
SEAMS = [
    # 6240 (right of 校企合作, above 锦绣云集). Hard line at 6232, ghost blur below it to ~6347 (one straight cut; cutting
    # the two banks separately moved the step into the water). What is left at the junction (soft lawn above, sharp
    # below, a few soft bushes cut flat) is then repainted by the 即梦 strip fill (FILL below), when it exists.
    dict(name=6240, grow=5640, split=(700, 760), cuts=[dict(top=6228, K=119), dict(top=6228, K=119)]),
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


def _junction(img, J, reach=90, cband=10, xsig=4, soft=(1.6, 45)):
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
    # the upper side is the defocused bottom of one tile, the lower side the sharp top of the next:
    # soften the lower side near the junction, fading to nothing, so the sharpness changes gradually
    s0, n = soft
    for j in range(n):
        sg = s0 * (1 - j / n)
        if sg > 0.3:
            out[m + j] = cv2.GaussianBlur(out[m + j - 3:m + j + 4], (0, 0), sg)[3]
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
        outs, info = [], []
        for c in s["cuts"]:
            o, pts = fix_one(bg, np.full(W, c["top"]), c["K"], (s["grow"], None))
            outs.append(o.astype(np.float32)); info.append(dict(K=c["K"], align=[[int(a), int(b)] for a, b in pts]))
        x0, x1 = s["split"]
        w = np.clip((_x - x0) / float(x1 - x0), 0, 1)[None, :, None]      # 0: left cut, 1: right cut
        bg = (outs[0] * (1 - w) + outs[1] * w).clip(0, 255).astype(np.uint8)
        if report is not None:
            report["seam_%d" % s["name"]] = info
    return bg


# ---- 即梦 strip fill -----------------------------------------------------------------------------------------------
# work/v10ref/S6240.png is the repaired scroll rows 5775-6855 with rows 6240-6390 painted grey; 即梦 repaints the grey
# strip (build/v10_gen.py, job S1). The chosen result goes to assets/v10/edits/S6240.png; rows 6180-6450 of it are
# blended in (feathered over 30 rows at both ends, where the result still matches the scroll).
FILL = dict(name="S6240", rows=(5775, 6855), hole=(6240, 6390), blend=(6180, 6450), feather=30)


def fill(bg, report=None):
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from recover_common import A
    p = A("assets", "v10", "edits", FILL["name"] + ".png")
    if not os.path.exists(p):
        return bg
    r0, r1 = FILL["rows"]; h0, h1 = FILL["hole"]; b0, b1 = FILL["blend"]; f = FILL["feather"]
    orig = bg[r0:r1].astype(np.float32)
    ed = cv2.resize(cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB), (W, r1 - r0),
                    interpolation=cv2.INTER_AREA).astype(np.float32)
    # align on everything but the strip
    keep = np.ones(orig.shape[:2], np.uint8); keep[h0 - r0 - 20:h1 - r0 + 20] = 0
    g1 = cv2.cvtColor(orig.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    g2 = cv2.cvtColor(ed.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        _, warp = cv2.findTransformECC(g1, g2, warp, cv2.MOTION_AFFINE,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5), keep, 5)
    except cv2.error:
        pass
    ed = cv2.warpAffine(ed, warp, (W, r1 - r0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    # colour: per-channel linear fit on the unchanged parts
    k = keep.astype(bool) & (np.abs(ed - orig).mean(-1) < 30)
    for c in range(3):
        a_, b_ = np.polyfit(ed[..., c][k].astype(np.float64), orig[..., c][k].astype(np.float64), 1)
        ed[..., c] = ed[..., c] * a_ + b_
    r = np.arange(r0, r1, dtype=np.float32)
    m = np.clip(np.minimum(r - b0, b1 - r) / f, 0, 1)[:, None, None]
    bg[r0:r1] = (orig * (1 - m) + ed * m).clip(0, 255).astype(np.uint8)
    if report is not None:
        report[FILL["name"]] = dict(warp=warp.round(3).tolist())
    return bg
