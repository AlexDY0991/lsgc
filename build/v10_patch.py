"""v10 background patches from the 即梦 crop edits (build/v10_gen.py), applied to the ungraded scroll before grading.

For each crop that has a chosen result in assets/v10/edits/<key>.png:
  1. resize to the crop (1080x1920), match its colours to the original (per-channel linear fit), align with ECC (affine)
  2. take only what was meant to change:
       cherry  each new cherry tree whole: the changed areas that contain new pink blossom (C1, C2), feathered
       bank    pixels that changed noticeably inside the right-bank strip of the crop (C1-C3)
  3. grow the mask to whole objects (no half-and-half blends) and lay the edit onto the (de-ghosted) scroll;
     everything else stays as it was.
Chosen results (assets/v10/gen_1042/): C1a, C2b, C3b. The edits kept the blurred tile joins as they were (C4 was only
for a join and is not used), so the joins are repaired separately by build/v10_seam.py."""
import sys, os
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np, cv2

EDITS = A("assets", "v10", "edits")
CROPS = {"C1": 1300, "C2": 3060, "C3": 4980}
CHERRY = ("C1", "C2")
BANK = {"C1": (560, 1080), "C2": (560, 1080), "C3": (620, 1080)}    # x range of the right-bank strip in the crop
HC = 1920


def _pink(rgb):
    h = cv2.cvtColor((rgb / 255).astype(np.float32), cv2.COLOR_RGB2HSV)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    return ((H >= 300) | (H <= 15)) & (S > 0.12) & (S < 0.75) & (V > 0.55)


def _colour_match(ed, orig, keep):
    out = ed.copy()
    for c in range(3):
        x, y = ed[..., c][keep].astype(np.float64), orig[..., c][keep].astype(np.float64)   # float32 fit is unstable
        k, b = np.polyfit(x, y, 1)
        out[..., c] = ed[..., c] * k + b
    return out.clip(0, 255)


def _align(ed, orig):
    s = 0.5
    g1 = cv2.resize(cv2.cvtColor(orig.astype(np.uint8), cv2.COLOR_RGB2GRAY), None, fx=s, fy=s).astype(np.float32)
    g2 = cv2.resize(cv2.cvtColor(ed.astype(np.uint8), cv2.COLOR_RGB2GRAY), None, fx=s, fy=s).astype(np.float32)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        _, warp = cv2.findTransformECC(g1, g2, warp, cv2.MOTION_AFFINE,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5), None, 5)
    except cv2.error:
        pass
    warp[:, 2] /= s
    al = cv2.warpAffine(ed, warp, (orig.shape[1], orig.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                        borderMode=cv2.BORDER_REFLECT)
    return al, warp


def _soft(m, grow, blur):
    m = m.astype(np.uint8)
    if grow:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), blur) if blur else m.astype(np.float32)


def masks(key, orig, ed):
    parts = {}
    if key in CHERRY:
        new = _pink(ed) & ~cv2.dilate(_pink(orig).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        n, lab, st, _ = cv2.connectedComponentsWithStats(new.astype(np.uint8), 8)
        keep = np.zeros(n, bool)
        keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 120
        bloom = keep[lab]
        # the whole changed area around each new blossom (trunk, shadow, the old green crown it replaces)
        d = cv2.GaussianBlur(np.abs(ed - orig).mean(-1), (0, 0), 3)
        ch = cv2.dilate((d > 16).astype(np.uint8), np.ones((5, 5), np.uint8))
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats(ch, 8)
        hit = np.zeros(n2, bool)
        hit[np.unique(lab2[bloom])] = True
        hit[0] = False
        hit[st2[:, cv2.CC_STAT_AREA] > 60000] = False                   # not a tree: a big re-rendered patch
        parts["cherry"] = (hit[lab2] | bloom).astype(np.float32)
    if key in BANK:
        x0, x1 = BANK[key]
        d = cv2.GaussianBlur(np.abs(ed - orig).mean(-1), (0, 0), 4)
        ch = np.zeros(d.shape, bool)
        ch[:, x0:x1] = d[:, x0:x1] > 22
        n, lab, st, _ = cv2.connectedComponentsWithStats(ch.astype(np.uint8), 8)
        keep = np.zeros(n, bool)
        keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 400
        parts["bank"] = keep[lab].astype(np.float32)        # hard; made object-complete and feathered in _whole()
    return parts


def _whole(seed, orig, ed, reach=30, thr=16):
    """Hard mask grown to whole objects: from the seed, add every pixel within `reach` px where the edit still differs
    from the original, so no changed object ends up half-and-half (that was the double exposure). Then a 2-px feather,
    which only falls where the two images agree."""
    d = cv2.GaussianBlur(np.abs(ed - orig).mean(-1), (0, 0), 2) > thr
    r = seed.astype(bool)
    k = np.ones((3, 3), np.uint8)
    for _ in range(reach):
        r2 = r | (cv2.dilate(r.astype(np.uint8), k).astype(bool) & d)
        if (r2 == r).all():
            break
        r = r2
    r = cv2.dilate(r.astype(np.uint8), k, iterations=2)
    return cv2.GaussianBlur(r.astype(np.float32), (0, 0), 1.2)


def blend(bg, key, ref, ed_img=None, report=None):
    """ref: the scroll the crops were cut from (bg_landmarks); bg: the scroll to lay the edits onto (de-ghosted)."""
    a = CROPS[key]
    p = os.path.join(EDITS, key + ".png")
    if ed_img is None:
        if not os.path.exists(p):
            return bg
        ed_img = cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    orig = ref[a:a + HC].astype(np.float32)
    ed = cv2.resize(ed_img, (orig.shape[1], HC), interpolation=cv2.INTER_AREA).astype(np.float32)
    ed, warp = _align(ed, orig)
    parts = masks(key, orig, ed)
    seed = np.zeros(orig.shape[:2], bool)
    for v in parts.values():
        seed |= v > 0.5
    ed = _colour_match(ed, orig, ~cv2.dilate(seed.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
                       & (np.abs(ed - orig).mean(-1) < 30))
    m = _whole(seed, orig, ed)[..., None]
    base = bg[a:a + HC].astype(np.float32)
    bg[a:a + HC] = (base * (1 - m) + ed * m).clip(0, 255).astype(np.uint8)
    if report is not None:
        report[key] = dict(warp=warp.round(3).tolist(), seed=round(float(seed.mean()), 3), mask=round(float((m > 0.5).mean()), 3))
    return bg


def apply(bg, ref=None, report=None):
    ref = bg.copy() if ref is None else ref
    for key in CROPS:
        bg = blend(bg, key, ref, report=report)
    return bg
