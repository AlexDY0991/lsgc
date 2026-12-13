"""x5 伍喜: write the rating onto the blank certificate (and the blank board on the platform).
Words come straight from the client copy: 「Wind ESG评级」「A级」."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

F = A("assets", "fonts", "NotoSerifSC-VF.ttf")
CERT_W = 260                       # displayed width in the 1080 scroll (v4: 170)


def font(size, w):
    f = ImageFont.truetype(F, size)
    f.set_variation_by_name(w)
    return f


def center(d, cx, top, text, f, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (l + r) / 2, top - t), text, font=f, fill=fill)
    return top + (b - t)


def warp_onto(base, flat, quad):
    """Perspective-map a flat RGBA panel onto quad (TL, TR, BR, BL) of base (both RGBA numpy)."""
    h, w = flat.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(quad))
    out = cv2.warpPerspective(flat, M, (base.shape[1], base.shape[0]), flags=cv2.INTER_AREA)
    a = out[:, :, 3:4].astype(np.float32) / 255
    base[:, :, :3] = (base[:, :, :3] * (1 - a) + out[:, :, :3] * a).astype(np.uint8)
    return base


def certificate():
    src = Image.open(A("assets", "sprites_src", "certificate_cutout.png")).convert("RGBA")
    src = src.crop(src.getchannel("A").getbbox())
    base = np.array(src)
    # inner blank panel (found from the paper-coloured region): TL, TR, BR, BL
    quad = [[147, 314], [661, 154], [855, 1013], [351, 1178]]
    S = 2
    fw, fh = 540 * S, 890 * S
    flat = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(flat)
    gold, red = (150, 108, 46, 255), (196, 48, 38, 255)
    y = center(d, fw / 2, 120 * S, "Wind ESG评级", font(74 * S, "Bold"), gold)
    d.rectangle((fw / 2 - 150 * S, y + 34 * S, fw / 2 + 150 * S, y + 37 * S), fill=gold)
    center(d, fw / 2, y + 96 * S, "A级", font(250 * S, "Black"), red)
    # small gold rosette ribbons (no text)
    cx, cy = fw / 2, 735 * S
    d.polygon([(cx - 40 * S, cy), (cx - 70 * S, cy + 110 * S), (cx - 40 * S, cy + 92 * S), (cx - 16 * S, cy + 118 * S), (cx, cy)], fill=red)
    d.polygon([(cx + 40 * S, cy), (cx + 70 * S, cy + 110 * S), (cx + 40 * S, cy + 92 * S), (cx + 16 * S, cy + 118 * S), (cx, cy)], fill=red)
    d.ellipse((cx - 62 * S, cy - 62 * S, cx + 62 * S, cy + 62 * S), fill=(212, 166, 72, 255))
    d.ellipse((cx - 46 * S, cy - 46 * S, cx + 46 * S, cy + 46 * S), outline=(255, 236, 180, 255), width=5 * S)
    flat = np.array(flat.resize((540, 890), Image.LANCZOS))
    base = warp_onto(base, flat, quad)
    im = Image.fromarray(base)
    ch = round(CERT_W * im.height / im.width)
    im = im.resize((CERT_W, ch), Image.LANCZOS)
    im.save(A("assets", "v5", "certificate.png"))
    return im.size


def board(bg):
    """Paint 「ESG / 评级」 on the blank wooden board standing on the x5 platform (in place, numpy RGB)."""
    quad = [[289, 8171], [345, 8153], [346, 8210], [289, 8228]]
    x0, y0 = 280, 8140
    patch = np.dstack([bg[y0:y0 + 100, x0:x0 + 80], np.full((100, 80, 1), 255, np.uint8)])
    S = 8
    flat = Image.new("RGBA", (56 * S, 56 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(flat)
    ink = (122, 40, 30, 235)
    y = center(d, 28 * S, 7 * S, "ESG", font(19 * S, "Black"), ink)
    center(d, 28 * S, y + 4 * S, "评级", font(17 * S, "Black"), ink)
    flat = np.array(flat.resize((112, 112), Image.LANCZOS))
    q = [[px - x0, py - y0] for px, py in quad]
    patch = warp_onto(patch, flat, q)
    bg[y0:y0 + 100, x0:x0 + 80] = patch[:, :, :3]


if __name__ == "__main__":
    print(certificate())
    bg = np.load(A("work", "bg_clean.npy"))
    board(bg)
    Image.fromarray(bg).crop((0, 8040, 560, 8560)).save(A("work", "x5_board.jpg"), quality=90)
    c = Image.open(A("assets", "v5", "certificate.png"))
    sheet = Image.fromarray(bg).crop((0, 8040, 560, 8560)).convert("RGBA")
    sheet.alpha_composite(c, (0, 8085 - 8040))
    sheet.convert("RGB").save(A("work", "x5_cert_preview.jpg"), quality=90)
