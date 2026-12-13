"""Step 1 of v5: v4 scroll with the baked-in cards removed (raw tiles restored under them)."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from PIL import Image

# card boxes incl. shadow (y0, y1, x0, x1) found by diffing v4 against the raw tiles
BOX = [(2800, 3232, 49, 623), (4299, 4732, 439, 1019), (5803, 6285, 39, 623), (7309, 7796, 439, 1040),
       (8818, 9238, 49, 623), (10330, 10815, 439, 1018), (11845, 12278, 49, 623), (13363, 13796, 439, 1027),
       (14884, 15318, 49, 637)]


def polish(cv, sy, half=26):
    band = cv[sy - 60:sy + 60]
    g = np.abs(np.diff(band.mean(2), axis=0)).mean(1)
    j = sy - 60 + int(np.argmax(g[20:100])) + 21
    lo, hi = j - 3 * half, j + 3 * half
    blur = gaussian_filter1d(cv[lo:hi], sigma=half / 2.2, axis=0)
    y = np.arange(lo, hi)
    w = np.clip(1 - np.abs(y - j) / float(half), 0, 1)[:, None, None]
    cv[lo:hi] = cv[lo:hi] * (1 - w) + blur * w


def clean():
    old = np.asarray(old_full(), np.float32)
    raw = np.load(A("work", "world_raw.npy")).astype(np.float32)
    for t in "CDE":
        polish(raw, TILES[t] + OVER)
    m = np.zeros(old.shape[:2], np.float32)
    for y0, y1, x0, x1 in BOX:
        m[y0 - 6:y1 + 6, max(0, x0 - 6):min(W, x1 + 6)] = 1
    m = gaussian_filter(m, 3)[:, :, None]
    out = old * (1 - m) + raw * m
    return np.clip(out, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    bg = clean()
    np.save(A("work", "bg_clean.npy"), bg)
    im = Image.fromarray(bg)
    im.resize((360, H // 3)).save(A("work", "bg_clean_small.jpg"), quality=85)
    sheet = Image.new("RGB", (3 * 600, 3 * 500), "white")
    for k, (y0, y1, x0, x1) in enumerate(BOX):
        c = im.crop((max(0, x0 - 20), y0 - 30, min(W, x0 + 580), y0 + 470))
        sheet.paste(c, ((k % 3) * 600, (k // 3) * 500))
    sheet.resize((1350, 1125)).save(A("work", "bg_clean_cards.jpg"), quality=85)
    print("ok")
