"""v8 cover hint: the boat now sails by itself, so 「点击小船 · 开启 2026 航程」 becomes a two-line label
in the same pill style (Noto Serif SC Medium 46 px, same colours, same shadow), saved as assets/v8/cover_auto.png.

    跟随小船 · 开启 2026 航程
        请慢慢往下滑
"""
import sys, os
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import A
from PIL import Image, ImageDraw, ImageFont, ImageFilter

F = A("assets", "fonts", "NotoSerifSC-VF.ttf")
LINE1 = "跟随小船 · 开启 2026 航程"
LINE2 = "请慢慢往下滑"
W, H = 644, 170           # must stay unique (±1 px) among the scroll's images: the 图床 script matches by size
M = 10                    # shadow margin, as in the v4 pill
R = 46                    # corner radius, as in the v4 pill
FILL = (252, 249, 242, 235)
EDGE = (190, 150, 110, 200)
INK = (59, 42, 32, 255)
RED = (172, 56, 44, 255)
OUT = A("assets", "v8", "cover_auto.png")


def font(size, w=b"Medium"):
    f = ImageFont.truetype(F, size)
    f.set_variation_by_name(w)
    return f


def make():
    s = 4                                            # shapes drawn at 4x, then downsampled
    sh = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([M * s, (M + 2) * s, (W - M) * s, (H - M + 2) * s], R * s, fill=(20, 13, 10, 70))
    sh = sh.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5))
    body = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    d.rounded_rectangle([M * s, M * s, (W - M) * s - 1, (H - M) * s - 1], R * s, fill=EDGE)
    d.rounded_rectangle([(M + 2) * s, (M + 2) * s, (W - M - 2) * s - 1, (H - M - 2) * s - 1], (R - 2) * s, fill=FILL)
    body = body.resize((W, H), Image.LANCZOS)
    im = sh.copy()
    im.alpha_composite(body)
    d = ImageDraw.Draw(im)
    f1, f2 = font(46), font(40)
    # line 1 centred like the v4 pill; line 2 below it, in the seal red
    for text, f, col, cy in ((LINE1, f1, INK, M + 46), (LINE2, f2, RED, M + 108)):
        x0, y0, x1, y1 = f.getbbox(text)
        d.text(((W - (x1 - x0)) / 2 - x0, cy - (y0 + y1) / 2), text, font=f, fill=col)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    im.save(OUT, optimize=True)
    return im


if __name__ == "__main__":
    im = make()
    print(OUT, im.size)
