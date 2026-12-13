"""Shared geometry for the v5 rebuild (recovered from the v4 package)."""
import os
import numpy as np
from PIL import Image

ROOT = "/home/user/lishang-dashiji"
A = lambda *p: os.path.join(ROOT, *p)
REC = A("recover_v4_zip", "图床图片")
W, H = 1080, 17451
NAMES = "ABCDEFGHIJ"
TILES = {n: 1440 + i * 1440 for i, n in enumerate(NAMES)}
TILE_H, OVER = 1920, 480
PICK = dict(A="b", B="b", C="b", D="b", E="b", F="a", G="b", H="b", I="b", J="a")
# section tops (slice placement in the v4 template)
SEC = [("cover", 0, 1922), ("x1", 1920, 1502), ("x2", 3420, 1505), ("x3", 4923, 1508),
       ("x4", 6429, 1511), ("x5", 7938, 1514), ("x6", 9450, 1517), ("x7", 10965, 1520),
       ("x8", 12483, 1523), ("x9", 14004, 1526), ("ending", 15528, 1923)]


def rec_img(name):
    for f in os.listdir(REC):
        if f.split("_", 1)[1].rsplit(".", 1)[0] == name:
            return Image.open(os.path.join(REC, f))
    raise KeyError(name)


def old_full():
    cv = Image.new("RGB", (W, H))
    for sid, y, h in SEC:
        cv.paste(rec_img("slice_" + sid).convert("RGB"), (0, y))
    return cv


def tile(n, pick=None):
    p = A("assets", "world", "raw", "%s_v1_%s.png" % (n, pick or PICK[n]))
    return Image.open(p).convert("RGB").resize((W, TILE_H), Image.LANCZOS)


def world_raw(pick=None):
    """Tiles A–J composited with the v4 crossfade (rows 60–420 of each overlap)."""
    cv = np.zeros((H, W, 3), np.float32)
    for i, n in enumerate(NAMES):
        t = np.asarray(tile(n, (pick or {}).get(n)), np.float32)
        top = TILES[n]
        h = min(TILE_H, H - top)
        t = t[:h]
        if i == 0:
            cv[top:top + h] = t
            continue
        a = np.ones((h, 1, 1), np.float32)
        r = np.arange(h, dtype=np.float32)
        a[:, 0, 0] = np.clip((r - 60) / 360.0, 0, 1)
        a[OVER:] = 1
        cv[top:top + h] = cv[top:top + h] * (1 - a) + t * a
    return cv
