"""Stronger seasons: per-row colour grading (春 pastel-pink / 夏 deep emerald + sun / 秋 gold / 冬 cool)."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np, cv2

# (season, centre-range start, end); blends of +-BL rows at the joins
SEASONS = [("spring", 1300, 4923), ("summer", 4923, 10880), ("autumn", 10880, 12560), ("winter", 12560, 15528)]
BL = 260
FADE_IN, FADE_OUT = 1300, 15300      # no grading on the cover title or the dawn ending


def smooth(x, a, b):
    t = np.clip((x - a) / float(b - a), 0, 1)
    return t * t * (3 - 2 * t)


def weights(y):
    w = {}
    for s, a, b in SEASONS:
        w[s] = smooth(y, a - BL, a + BL) * (1 - smooth(y, b - BL, b + BL))
    g = smooth(y, FADE_IN - 300, FADE_IN + 300) * (1 - smooth(y, FADE_OUT - 250, FADE_OUT + 250))
    for s in w:
        w[s] *= g
    return w


def hsv(img):
    return cv2.cvtColor(img, cv2.COLOR_RGB2HSV)          # float32: H 0..360, S, V 0..1


def rgb(h):
    h[..., 0] = np.mod(h[..., 0], 360)
    h[..., 1:] = np.clip(h[..., 1:], 0, 1)
    return np.clip(cv2.cvtColor(h, cv2.COLOR_HSV2RGB), 0, 1)


def band(H, lo, hi, soft=15):
    return np.clip(np.minimum(H - (lo - soft), (hi + soft) - H) / soft, 0, 1)


def greens(H, S):
    return band(H, 52, 150, 14) * np.clip((S - 0.08) * 5, 0, 1)


def pull(H, target, k):
    H += (target - H) * k


def spring(img):
    h = hsv(img)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    g = greens(H, S)
    pull(H, 80, 0.55 * g)                                  # fresh light lime (嫩绿)
    S *= 1 - 0.12 * g
    V *= 1 + 0.12 * g
    pink = (band(H, 300, 360) + band(H, -10, 15)) * np.clip(S * 3, 0, 1)
    S *= 1 + 0.6 * np.clip(pink, 0, 1)
    out = rgb(h) ** 0.88                                   # airy, high key
    haze = np.array([1.0, 0.88, 0.92], np.float32)          # soft pink spring haze
    return out * 0.86 + haze * 0.14


def summer(img):
    h = hsv(img)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    g = greens(H, S)
    pull(H, 116, 0.5 * g)                                  # deep emerald
    S *= 1 + 0.55 * g
    V *= 1 - 0.1 * g
    w = band(H, 165, 205) * np.clip(S * 4, 0, 1)
    S *= 1 + 0.4 * w                                       # turquoise water
    out = rgb(h)
    out = np.clip((out - 0.5) * 1.15 + 0.5, 0, 1)          # punchy midsummer contrast
    lum = out.mean(-1, keepdims=True)
    sun = np.array([1.0, 0.85, 0.5], np.float32)
    return out * (1 - 0.14 * lum) + sun * 0.14 * lum       # hot sunlight on highlights


def autumn(img):
    h = hsv(img)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    g = greens(H, S)
    pull(H, 36, 0.8 * g)                                   # greens turn gold / amber
    S *= 1 + 0.5 * g
    out = rgb(h)
    warm = np.array([1.0, 0.78, 0.5], np.float32)
    lum = out.mean(-1, keepdims=True)
    return out * (1 - 0.12 * lum) + warm * 0.12 * lum


def winter(img):
    h = hsv(img)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    S *= 0.6
    out = rgb(h) * np.array([0.92, 0.98, 1.07], np.float32)
    return np.clip(out * 1.04 + 0.02, 0, 1)


FN = dict(spring=spring, summer=summer, autumn=autumn, winter=winter)


def grade(bg, y0=0, y1=None, step=256):
    """bg: uint8 HxWx3 (whole scroll). Returns graded uint8 copy."""
    out = bg.copy()
    y1 = y1 or bg.shape[0]
    for a in range(y0, y1, step):
        b = min(y1, a + step)
        img = bg[a:b].astype(np.float32) / 255
        ys = np.arange(a, b, dtype=np.float32)
        w = weights(ys)
        acc = img.copy()
        for s, f in FN.items():
            ws = w[s]
            if ws.max() <= 0:
                continue
            acc = acc * (1 - ws[:, None, None]) + np.clip(f(img), 0, 1) * ws[:, None, None]
        out[a:b] = np.clip(acc * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


if __name__ == "__main__":
    from PIL import Image
    bg = np.load(A("work", "bg_clean.npy"))
    g = grade(bg)
    np.save(A("work", "bg_graded.npy"), g)
    cols = []
    for (a, b) in ((1900, 4900), (4900, 7900), (9900, 12900), (12400, 15400)):
        o = Image.fromarray(bg[a:b]).resize((240, 667))
        n = Image.fromarray(g[a:b]).resize((240, 667))
        cols += [o, n]
    sheet = Image.new("RGB", (8 * 250, 667), "white")
    for i, c in enumerate(cols):
        sheet.paste(c, (i * 250, 0))
    sheet.save(A("work", "season_cmp.jpg"), quality=86)
