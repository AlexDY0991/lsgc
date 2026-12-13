"""City landmarks (即梦 seedream 5.5 sprites, cut out on the canvas) composited onto the clean background.

Writes work/bg_landmarks.npy (pre-grade; v5_build.background() picks it up) and the 中山桥 overlay
assets/v5/zhongshan_bridge.png, which sits above the boat layer so the boat sails under the bridge.
"""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np, cv2
from PIL import Image

CUT = A("assets", "landmarks", "cut")

# key: (target width, centre x, bottom y) of the sprite's opaque bounding box, in scroll pixels
PLACE = {
    "leifeng":  (260, 952, 2250),     # x1 杭州 雷峰塔, east bank
    "santan":   (300, 105, 3815),      # x2 杭州 三潭印月, in the lotus pond
    "duanqiao": (260, 125, 6655),     # x4 杭州 断桥, on the small pond
    "zhonghua": (380, 880, 9725),     # x6 南京 中华门, joins the existing city wall
    "bailian":  (360, 153, 11368),    # x7 乌镇 白莲塔, replaces the generic pagoda (same axis)
    "lanyin":   (290, 160, 11690),    # x7 乌镇 蓝印花布晾晒场
    "muqin":    (290, 125, 13590),    # x8 兰州 黄河母亲
    "fazi":     (150, 362, 12800),    # x8 兰州 羊皮筏子, on the water by the waterwheels
}
BRIDGE = dict(w=560, x=470, y=14190)  # x9 兰州 中山桥 (overlay)
OLD_PAGODA = (90, 990, 216, 1356)     # x7 generic pagoda in the tile (x0, y0-10000, x1, y1-10000) -> erased


def sprite(key, w):
    im = np.array(Image.open("%s/%s.png" % (CUT, key)).convert("RGBA"))
    a = im[..., 3]
    ys, xs = np.where(a > 8)
    im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h = int(round(im.shape[0] * w / im.shape[1]))
    rgb = cv2.resize(im[..., :3], (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    al = cv2.resize(im[..., 3], (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return rgb, al


def fix(key, rgb, al):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if key == "lanyin":                      # 粉墙 means whitewash: turn the pink cottage wall white
        pink = ((H > 320) | (H < 20)) & (S > 0.12) & (V > 0.45)
        pink = cv2.GaussianBlur(pink.astype(np.float32), (0, 0), 1.2)
        S *= 1 - 0.85 * pink
        V += (0.92 - V) * 0.5 * pink
    if key == "santan":                      # keep the three stone towers + lily pads; drop the sprite's water disc
        h, w = al.shape
        water = (H > 140) & (H < 230) & (S > 0.14)
        pad = (H > 60) & (H < 140) & (S > 0.30) & (V > 0.45)
        towers = np.zeros((h, w), bool)
        for x0, x1, y0, y1 in ((0.17, 0.38, 0.25, 0.79), (0.40, 0.60, 0.0, 0.50), (0.62, 0.83, 0.26, 0.79)):
            towers[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
        keep = ((towers & ~water) | pad).astype(np.float32)
        keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        keep = cv2.GaussianBlur(keep, (0, 0), 0.8)
        al *= 0.12 + 0.88 * keep             # a faint trace of the ripples stays around the towers
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB), al


def shadow(al, dx=-14, dy=6, blur=9, k=0.38):
    """Soft contact shadow toward the lower-left (light comes from the upper right)."""
    h, w = al.shape
    pad = 40
    s = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    s[pad + dy:pad + dy + h, pad + dx:pad + dx + w] = al
    s = cv2.GaussianBlur(s, (0, 0), blur) * k
    return s, pad


def paste(bg, rgb, al, x0, y0, with_shadow=True):
    H, W = bg.shape[:2]
    if with_shadow:
        s, pad = shadow(al)
        sy0, sx0 = y0 - pad, x0 - pad
        ya, yb = max(0, sy0), min(H, sy0 + s.shape[0])
        xa, xb = max(0, sx0), min(W, sx0 + s.shape[1])
        reg = bg[ya:yb, xa:xb].astype(np.float32)
        reg *= 1 - s[ya - sy0:yb - sy0, xa - sx0:xb - sx0, None]
        bg[ya:yb, xa:xb] = np.clip(reg, 0, 255).astype(np.uint8)
    h, w = al.shape
    ya, yb = max(0, y0), min(H, y0 + h)
    xa, xb = max(0, x0), min(W, x0 + w)
    a = al[ya - y0:yb - y0, xa - x0:xb - x0, None]
    c = rgb[ya - y0:yb - y0, xa - x0:xb - x0] * 255
    reg = bg[ya:yb, xa:xb].astype(np.float32)
    bg[ya:yb, xa:xb] = np.clip(reg * (1 - a) + c * a + 0.5, 0, 255).astype(np.uint8)


def erase_old_pagoda(bg):
    """Inpaint only the old pagoda's own outline (thin spire + body), so no wide smear shows past the new one."""
    x0, y0, x1, y1 = OLD_PAGODA
    y0 += 10000; y1 += 10000
    pad = 24
    reg = bg[y0 - pad:y1 + pad, x0 - pad:x1 + pad].copy()
    m = np.zeros(reg.shape[:2], np.uint8)
    sx0, sx1, sy1 = 136 - x0 + pad, 168 - x0 + pad, 11048 - y0 + pad      # spire column
    m[pad:sy1, sx0:sx1] = 255
    m[sy1 - 4:-pad, pad:-pad] = 255                                       # roofs + body
    out = cv2.inpaint(reg, m, 5, cv2.INPAINT_TELEA)
    bg[y0 - pad:y1 + pad, x0 - pad:x1 + pad] = out


def compose(bg):
    bg = bg.copy()
    erase_old_pagoda(bg)
    for key, (w, cx, by) in PLACE.items():
        rgb, al = sprite(key, w)
        rgb, al = fix(key, rgb, al)
        paste(bg, rgb, al, int(cx - w / 2), int(by - al.shape[0]))
    return bg


def bridge():
    """RGBA overlay graded like the winter rows it sits on."""
    import v5_season
    rgb, al = sprite("zhongshan", BRIDGE["w"])
    h, w = al.shape
    y0 = BRIDGE["y"]
    img = (rgb * 255 + 0.5).astype(np.uint8)
    full = np.zeros((y0 + h, w, 3), np.uint8)
    full[y0:] = img
    g = v5_season.grade(full, y0=y0 - y0 % 256)[y0:]
    out = np.dstack([g, (al * 255 + 0.5).astype(np.uint8)])
    return out


def main():
    bg = np.load(A("work", "bg_clean.npy"))
    lm = compose(bg)
    np.save(A("work", "bg_landmarks.npy"), lm)
    br = bridge()
    Image.fromarray(br, "RGBA").save(A("assets", "v5", "zhongshan_bridge.png"))
    print("landmarks ok; bridge", br.shape)


if __name__ == "__main__":
    main()
