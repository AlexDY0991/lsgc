"""Typeset the 9 station cards (same look as v4) with room for the 喜 seal inside, top-right.

Output: assets/v5/card_xK.png (RGBA, unique sizes) + content/cards_v5.json (placement in the scroll)."""
import sys, json
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

F = A("assets", "fonts", "NotoSerifSC-VF.ttf")
CW = 567                      # card body width (v4)
PAD_L, PAD_T = 14, 10         # transparent margin around the body (shadow room)
TITLE, SUB, BODY = (52, 38, 28), (78, 62, 48), (51, 41, 32)
RED, BORDER, PAPER = (199, 55, 45), (186, 158, 118), (252, 248, 242)
SEAL_W, SEAL_X, SEAL_Y = 98, 449, 48          # seal box inside the card body
# v4 card body top-left in the scroll
POS = [(52, 2802), (442, 4302), (52, 5805), (442, 7311), (52, 8820), (442, 10332), (52, 11845), (442, 13365), (52, 14886)]


def font(size, w):
    f = ImageFont.truetype(F, size)
    f.set_variation_by_name(w)
    return f


def draw_ink(d, xy_ink_top_left, text, f, fill):
    """Place text so that its ink box starts at the given point."""
    x, y = xy_ink_top_left
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((x - l, y - t), text, font=f, fill=fill)


def card(c, k):
    n = len(c["body"])
    ch = 407 if n == 2 else 465
    iw, ih = CW + 2 * PAD_L + 3 * k, ch + PAD_T + 30 + 3 * k
    im = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    # soft drop shadow
    sh = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(sh).rounded_rectangle((PAD_L + 4, PAD_T + 8, PAD_L + CW - 4, PAD_T + ch + 6), 16, fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    im.paste((40, 28, 18, 255), (0, 0), sh)
    # paper body (slightly translucent, like v4) + border
    body = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle((PAD_L, PAD_T, PAD_L + CW - 1, PAD_T + ch - 1), 15, fill=PAPER + (242,), outline=BORDER + (255,), width=2)
    im = Image.alpha_composite(im, body)
    d = ImageDraw.Draw(im)
    ox, oy = PAD_L, PAD_T
    d.rectangle((ox - 2, oy + 30, ox + 7, oy + 146), fill=RED + (255,))
    draw_ink(d, (ox + 36, oy + 58), c["title"], font(100, "Black"), TITLE)
    draw_ink(d, (ox + 38, oy + 171), c["sub"], font(46, "Black"), SUB)
    d.rectangle((ox + 36, oy + 236, ox + 531, oy + 237), fill=(176, 152, 120, 255))
    fb = font(40, "Medium")
    for i, line in enumerate(c["body"]):
        draw_ink(d, (ox + 36, oy + 258 + 58 * i), line, fb, BODY)
    return im, ch


def main():
    cards = json.load(open(A("content", "cards.json")))
    place = []
    for k, c in enumerate(cards):
        im, ch = card(c, k)
        im.save(A("assets", "v5", "card_%s.png" % c["id"]))
        x, y = POS[k]
        seal = rec_img("seal%d" % (k + 1))
        sh = round(SEAL_W * seal.height / seal.width)
        place.append(dict(id=c["id"], img="card_" + c["id"], x=x - PAD_L, y=y - PAD_T, w=im.width, h=im.height,
                          body_h=ch, seal=dict(x=x + SEAL_X, y=y + SEAL_Y, w=SEAL_W, h=sh)))
    json.dump(place, open(A("content", "cards_v5.json"), "w"), ensure_ascii=False, indent=1)
    # preview: cards over the clean background with seals
    bg = Image.fromarray(np.load(A("work", "bg_clean.npy")))
    sheet = Image.new("RGB", (3 * 620, 3 * 520), "white")
    for k, p in enumerate(place):
        x0, y0 = (0 if p["x"] < 300 else 400), p["y"] - 20
        crop = bg.crop((x0, y0, x0 + 620, y0 + 520)).convert("RGBA")
        crop.alpha_composite(Image.open(A("assets", "v5", p["img"] + ".png")), (p["x"] - x0, p["y"] - y0))
        s = rec_img("seal%d" % (k + 1)).convert("RGBA").resize((p["seal"]["w"], p["seal"]["h"]), Image.LANCZOS)
        crop.alpha_composite(s, (p["seal"]["x"] - x0, p["seal"]["y"] - y0))
        sheet.paste(crop.convert("RGB"), ((k % 3) * 620, (k // 3) * 520))
    sheet.save(A("work", "cards_v5_sheet.jpg"), quality=88)
    print([(p["id"], p["w"], p["h"]) for p in place])


if __name__ == "__main__":
    main()
