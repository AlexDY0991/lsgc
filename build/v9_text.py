"""v9 text pieces, all in 汇迹正楷 except the client's own calligraphy and logo.

From the client's 开头2页 (inbox_open2_*/开头2页, read only):
  年终特辑            calligraphy shape from 第一页封面文字.png, recoloured gold with a deep-red edge like 「马到成功」
  让世界听见东方之潮  calligraphy shape from 放在最前面两页的内容.png, kept red
  丽尚国潮 wordmark   lifted off the sky in 第一页.png (black + red), as the client placed it
Typeset here: CHRONICLE OF EVENTS, - 2026 -, 「东方之潮」 label, the preface (文字内容.txt, verbatim, same line breaks),
the two pills (cover hint, 「点击 · 扬帆起航」), the A / BB / BBB rating tags, and the closing words (ENDING, a draft
for the client to approve or replace)."""
import sys, os, glob
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import A
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import fonts_v9 as FT

SRC = glob.glob(A("inbox_open2_*", "开头2页"))[0]
OUT = A("assets", "v9")
INK = (58, 45, 35)
RED = (184, 42, 34)
GREY = (128, 108, 92)

PREFACE = open(os.path.join(SRC, "第二页", "文字内容.txt"), encoding="utf-8").read().strip().split("\n")

# closing words (draft) -- (text, size, colour, gap before)
ENDING = [
    ("潮平两岸阔，风正一帆悬。", 58, INK, 0),
    ("——〔唐〕王湾《次北固山下》", 32, GREY, 14),
    ("这一年，从西子湖畔出发，", 46, INK, 64),
    ("过金陵，经乌镇，抵金城，", 46, INK, 22),
    ("九段航程，九份欢喜，", 46, INK, 22),
    ("SEALS", 0, None, 26),
    ("每一程，都有你同行。", 46, INK, 26),
    ("2027，小舟汇成大船，", 46, INK, 64),
    ("愿与你乘风破浪，再赴山海。", 46, INK, 22),
    ("CALLI", 0, None, 70),
    ("LOGO", 0, None, 46),
]


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name + ".png"), optimize=True)
    return im


def line(text, size, fill, pad=(6, 4), track=0, extra_w=0):
    """One line of text on a transparent canvas, cropped to its ink plus pad (extra_w keeps sizes unique)."""
    f = FT.font(size)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    if track:
        widths = [FT.bbox(probe, (0, 0), ch, f)[2] for ch in text]
        w = sum(widths) + track * (len(text) - 1)
    else:
        l, t, r, b = FT.bbox(probe, (0, 0), text, f)
        w = r - l
    l, t, r, b = FT.bbox(probe, (0, 0), text, f)
    im = Image.new("RGBA", (w + 2 * pad[0] + extra_w, (b - t) + 2 * pad[1]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = pad[0] + extra_w // 2
    if track:
        for ch, cw in zip(text, widths):
            FT.text(d, (x, pad[1] - t), ch, f, fill)
            x += cw + track
    else:
        FT.text(d, (x - l, pad[1] - t), text, f, fill)
    return im


# ---------------------------------------------------------------- the client's calligraphy and logo
def _alpha_from_chroma(rgb, lo, hi):
    c = rgb[..., 0].astype(np.float32) - rgb[..., 2].astype(np.float32)
    return np.clip((c - lo) / (hi - lo), 0, 1)


def nianzhong(width=720):
    """年终特辑: keep the brush shape (and its 飞白), recolour: gold face shaded by the original, deep-red edge, soft shadow."""
    src = np.array(Image.open(os.path.join(SRC, "第一页", "第一页封面文字.png")).convert("RGB"))
    a = _alpha_from_chroma(src, 10, 34)
    ys, xs = np.nonzero(a > 0.05)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    a = a[y0:y1, x0:x1]
    lum = src[y0:y1, x0:x1].astype(np.float32).mean(-1) / 255
    s = width / a.shape[1]
    W, H = width, int(round(a.shape[0] * s))
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    lum = cv2.resize(lum, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    pad = 18
    A_ = np.zeros((H + 2 * pad, W + 2 * pad), np.float32)
    A_[pad:pad + H, pad:pad + W] = a
    L_ = np.ones_like(A_)
    L_[pad:pad + H, pad:pad + W] = lum
    edge = cv2.dilate(A_, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    edge = cv2.GaussianBlur(edge, (0, 0), 0.8)
    shadow = cv2.GaussianBlur(np.roll(edge, (5, 3), (0, 1)), (0, 0), 6) * 0.35
    t = np.clip((L_ - 0.55) / 0.45, 0, 1)[..., None]                    # original light -> highlight
    deep, light = np.array([196, 138, 52], np.float32), np.array([252, 232, 170], np.float32)
    face = deep * (1 - t) + light * t
    out = np.zeros(A_.shape + (4,), np.float32)
    for col, al in ((np.array([70, 30, 20], np.float32), shadow), (np.array([128, 30, 22], np.float32), edge)):
        out[..., :3] = out[..., :3] * (1 - al[..., None]) + col * al[..., None]
        out[..., 3] = out[..., 3] * (1 - al) + al
    out[..., :3] = out[..., :3] * (1 - A_[..., None]) + face * A_[..., None]
    out[..., 3] = out[..., 3] * (1 - A_) + A_
    rgb = out[..., :3] / np.maximum(out[..., 3:], 1e-4)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), out[..., 3:] * 255]).astype(np.uint8), "RGBA")


def rang(width=660, color=RED):
    """让世界听见东方之潮 (red brush lettering on white in the client's page 2)."""
    src = np.array(Image.open(os.path.join(SRC, "放在最前面两页的内容.png")).convert("RGB"))[2355:2465]
    a = _alpha_from_chroma(src, 25, 150)
    ys, xs = np.nonzero(a > 0.05)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = width / a.shape[1]
    W, H = width, int(round(a.shape[0] * s))
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    a = np.clip((a - 0.5) * 1.25 + 0.5, 0, 1)                         # firm up the upscaled edge
    pad = 6
    out = np.zeros((H + 2 * pad, W + 2 * pad, 4), np.uint8)
    out[pad:pad + H, pad:pad + W, :3] = color
    out[pad:pad + H, pad:pad + W, 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def logo(width=250):
    """丽尚国潮 wordmark: black strokes + one red brush stroke, unblended from the sky behind it."""
    src = np.array(Image.open(os.path.join(SRC, "第一页", "第一页.png")).convert("RGB")).astype(np.float32)
    crop = src[490:585, 300:700]
    lum = crop.mean(-1)
    red = crop[..., 0] - (crop[..., 1] + crop[..., 2]) / 2
    ink = (lum < 150) | (red > 40)
    m = cv2.dilate(ink.astype(np.uint8), np.ones((7, 7), np.uint8))
    bg = cv2.inpaint(crop.clip(0, 255).astype(np.uint8), m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    bl = bg.mean(-1)
    a_k = np.clip((bl - lum) / np.maximum(bl - 24, 1), 0, 1)
    a_r = np.clip((bg[..., 1] - crop[..., 1]) / np.maximum(bg[..., 1] - 30, 1), 0, 1)
    isred = red > 25
    a = np.where(isred, a_r, a_k)
    a[a < 0.06] = 0
    ys, xs = np.nonzero(a > 0.1)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    a, isred = a[y0:y1, x0:x1], isred[y0:y1, x0:x1]
    s = width / a.shape[1]
    W, H = width, int(round(a.shape[0] * s))
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    rr = cv2.resize(isred.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    col = np.array([28, 26, 26], np.float32) * (1 - rr) + np.array([214, 32, 30], np.float32) * rr
    pad = 4
    out = np.zeros((H + 2 * pad, W + 2 * pad, 4), np.uint8)
    out[pad:pad + H, pad:pad + W, :3] = col.astype(np.uint8)
    out[pad:pad + H, pad:pad + W, 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- small pieces
def pill(lines, W, H, R=46, M=10):
    """Cream pill like the v4 one (same colours and shadow); lines = [(text, size, colour, centre_y)]."""
    s = 4
    sh = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([M * s, (M + 2) * s, (W - M) * s, (H - M + 2) * s], R * s, fill=(20, 13, 10, 70))
    sh = sh.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))
    body = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle([M * s, M * s, (W - M) * s - 1, (H - M) * s - 1], R * s, fill=(190, 150, 110, 200))
    d.rounded_rectangle([(M + 2) * s, (M + 2) * s, (W - M - 2) * s - 1, (H - M - 2) * s - 1], (R - 2) * s, fill=(252, 249, 242, 235))
    im = sh.copy()
    im.alpha_composite(body.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(im)
    for text, size, col, cy in lines:
        f = FT.font(size)
        x0, y0, x1, y1 = FT.bbox(d, (0, 0), text, f)
        FT.text(d, ((W - (x1 - x0)) / 2 - x0, cy - (y0 + y1) / 2), text, f, col)
    return im


def tag(text, W, H):
    """Red rating tag (A / BB / BBB) like the v4 ones, letters in 汇迹正楷."""
    s = 4
    im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, W * s - 1, H * s - 1], 9 * s, fill=(200, 55, 45, 245))
    im = im.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = FT.font(58, "Bold")
    x0, y0, x1, y1 = FT.bbox(d, (0, 0), text, f)
    FT.text(d, ((W - (x1 - x0)) / 2 - x0, (H - (y1 - y0)) / 2 - y0), text, f, (255, 235, 189))
    return im


def gold_year(text="2027", size=150):
    """The ending's 2027 in 汇迹正楷 (was a serif in the v4 art): gold face, darker rim, soft light halo like the original."""
    f = FT.font(size, "Bold")
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    l, t, r, b = FT.bbox(probe, (0, 0), text, f)
    pad = 34
    W, H = (r - l) + 2 * pad, (b - t) + 2 * pad
    m = Image.new("L", (W, H), 0)
    FT.text(ImageDraw.Draw(m), (pad - l, pad - t), text, f, 255)
    a = np.array(m).astype(np.float32) / 255
    rim = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), (0, 0), 0.7)
    halo = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 11) * 0.85
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    face = np.array([252, 226, 150], np.float32) * (1 - yy) + np.array([196, 132, 48], np.float32) * yy
    out = np.zeros((H, W, 4), np.float32)
    for col, al in ((np.array([255, 248, 232], np.float32), halo), (np.array([150, 92, 30], np.float32), rim)):
        out[..., :3] = out[..., :3] * (1 - al[..., None]) + col * al[..., None]
        out[..., 3] = out[..., 3] * (1 - al) + al
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + face * a[..., None]
    out[..., 3] = out[..., 3] * (1 - a) + a
    rgb = out[..., :3] / np.maximum(out[..., 3:], 1e-4)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), out[..., 3:] * 255]).astype(np.uint8), "RGBA")


def label(text="东方之潮"):
    f = FT.font(30)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    l, t, r, b = FT.bbox(probe, (0, 0), text, f)
    W, H = (r - l) + 44, (b - t) + 24
    s = 4
    im = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([s, s, W * s - s - 1, H * s - s - 1], 8 * s, outline=RED + (255,), width=2 * s,
                                         fill=(252, 246, 238, 200))
    im = im.resize((W, H), Image.LANCZOS)
    FT.text(ImageDraw.Draw(im), (22 - l, 12 - t), text, f, RED)
    return im


def preface_block(width=1080, size=46, lh=80, gap=46):
    """The client's preface, verbatim, centred, same line breaks (a blank line = paragraph gap)."""
    f = FT.font(size)
    rows = []
    for ln in PREFACE:
        rows.append(None if not ln.strip() else ln.strip())
    H = sum(gap if r is None else lh for r in rows) + 20
    im = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 0
    for r in rows:
        if r is None:
            y += gap
            continue
        l, t, rr, b = FT.bbox(d, (0, 0), r, f)
        FT.text(d, ((width - (rr - l)) / 2 - l, y + (lh - (b - t)) / 2 - t), r, f, INK)
        y += lh
    return im


def main():
    save(nianzhong(), "nianzhong")
    save(rang(), "rang_title")                       # page 2 heading, and the ending's last line
    save(logo(), "logo_word")
    save(line("CHRONICLE OF", 62, (150, 40, 32), track=10), "en_1")
    save(line("EVENTS", 62, (150, 40, 32), track=10), "en_2")
    save(line("- 2026 -", 44, GREY, track=6), "y2026")
    save(label(), "label_dfzc")
    save(gold_year(), "end_year9")
    save(preface_block(), "preface")
    save(pill([("跟随小船 · 开启 2026 航程", 46, (59, 42, 32, 255), 56), ("请慢慢往下滑", 40, (172, 56, 44, 255), 118)], 644, 170),
         "cover_auto")
    save(pill([("点击 · 扬帆起航", 46, (59, 42, 32, 255), 58)], 451, 116), "sail_tip")
    for name, t, w, h in (("t_a", "A", 92, 98), ("t_bb", "BB", 121, 88), ("t_bbb", "BBB", 160, 88)):
        save(tag(t, w, h), name)
    k = 0
    for i, (text, size, col, gap) in enumerate(ENDING):
        if size:
            save(line(text, size, col, extra_w=4 * k), "end_l%d" % k)
            k += 1
    print("v9 text pieces ->", OUT)


if __name__ == "__main__":
    main()
