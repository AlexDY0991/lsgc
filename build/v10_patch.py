"""v10 background patches from the 即梦 crop edits (build/v10_gen.py), applied to the ungraded scroll before grading.

For each crop that has a chosen result in assets/v10/edits/<key>.png:
  1. resize to the crop (1080x1920), match its colours to the original (per-channel linear fit), align with ECC (affine)
  2. take only what was meant to change:
       cherry  new pink blossom that was not pink before (C1, C2), grown a little and feathered
       bank    pixels that changed noticeably inside the right-bank strip of the crop (all but C4)
       seam    a band across the old tile join (C2: row 4800, C3: 6240, C4: 7680), full width
  3. blend into the scroll; everything else stays pixel-identical.
(The joins cannot be fixed by re-blending: the lower tile itself is blurred for ~90 rows below each join.)"""
import sys, os
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np, cv2

EDITS = A("assets", "v10", "edits")
CROPS = {"C1": 1300, "C2": 3060, "C3": 4980, "C4": 6900}
SEAMS = {"C2": 4800, "C3": 6240, "C4": 7680}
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
        x, y = ed[..., c][keep], orig[..., c][keep]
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
        parts["cherry"] = np.clip(_soft(keep[lab], 9, 4) * 1.3, 0, 1)
    if key in BANK:
        x0, x1 = BANK[key]
        d = cv2.GaussianBlur(np.abs(ed - orig).mean(-1), (0, 0), 4)
        ch = np.zeros(d.shape, bool)
        ch[:, x0:x1] = d[:, x0:x1] > 22
        n, lab, st, _ = cv2.connectedComponentsWithStats(ch.astype(np.uint8), 8)
        keep = np.zeros(n, bool)
        keep[1:] = st[1:, cv2.CC_STAT_AREA] >= 400
        m = _soft(keep[lab], 14, 7)
        ramp = np.clip((np.arange(d.shape[1]) - x0) / 40.0, 0, 1)[None]
        parts["bank"] = np.clip(m * 1.2, 0, 1) * ramp
    if key in SEAMS:
        s = SEAMS[key] - CROPS[key]
        r = np.arange(HC, dtype=np.float32)
        band = np.clip(np.minimum(r - (s - 90), (s + 140) - r) / 35.0, 0, 1)
        parts["seam"] = np.repeat(band[:, None], orig.shape[1], 1)
    return parts


def blend(bg, key, ed_img=None, report=None):
    a = CROPS[key]
    p = os.path.join(EDITS, key + ".png")
    if ed_img is None:
        if not os.path.exists(p):
            return bg
        ed_img = cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    orig = bg[a:a + HC].astype(np.float32)
    ed = cv2.resize(ed_img, (orig.shape[1], HC), interpolation=cv2.INTER_AREA).astype(np.float32)
    ed, warp = _align(ed, orig)
    parts = masks(key, orig, ed)
    m = np.zeros(orig.shape[:2], np.float32)
    for v in parts.values():
        m = np.maximum(m, v)
    ed = _colour_match(ed, orig, (m < 0.05) & (np.abs(ed - orig).mean(-1) < 30))
    m = m[..., None]
    bg[a:a + HC] = (orig * (1 - m) + ed * m).clip(0, 255).astype(np.uint8)
    if report is not None:
        report[key] = dict(warp=warp.round(3).tolist(), **{k: float(v.mean()) for k, v in parts.items()})
    return bg


def apply(bg, report=None):
    for key in CROPS:
        bg = blend(bg, key, report=report)
    return bg
