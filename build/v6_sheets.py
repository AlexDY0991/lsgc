"""Review sheets for v6: captioned landmark close-ups + v5/v6 station-by-station comparison."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import v5_landmarks as LM

FONT = A("assets", "fonts", "NotoSerifSC-VF.ttf")


def font(size):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name("Bold")
    return f


CROPS = [("雷峰塔 · 杭州（壹 智绘国潮）", (780, 1950, 1080, 2290)), ("三潭印月 · 杭州（贰 乔迁焕新）", (0, 3540, 330, 3880)),
         ("断桥 · 杭州（肆 锦绣云集）", (0, 6420, 320, 6720)), ("中华门城堡 · 南京（陆 金陵新裳）", (640, 9430, 1080, 9760)),
         ("白莲塔 · 乌镇（柒 戏韵同心）", (0, 10900, 380, 11420)), ("蓝印花布 · 乌镇（柒 戏韵同心）", (0, 11440, 340, 11720)),
         ("羊皮筏子 + 水车 · 兰州（捌 潮启新店）", (0, 12600, 480, 12900)), ("黄河母亲 · 兰州（捌 潮启新店）", (0, 13380, 330, 13620)),
         ("中山桥 · 兰州（玖 高阁聚商，小船从桥下穿过）", (420, 14000, 1080, 14420))]
STATIONS = [(1920, 1502), (3420, 1505), (4923, 1508), (6429, 1511), (7938, 1514), (9450, 1517), (10965, 1520), (12483, 1523), (14004, 1526)]


def main():
    v5 = Image.fromarray(np.load(A("work", "bg_v5.npy")))
    v6 = Image.fromarray(np.load(A("work", "bg_v6.npy")))
    br = Image.open(A("assets", "v5", "zhongshan_bridge.png"))
    v6.paste(br, (LM.BRIDGE["x"], LM.BRIDGE["y"]), br)

    tiles = []
    for cap, c in CROPS:
        im = v6.crop(c)
        im = im.resize((420, int(im.height * 420 / im.width)))
        t = Image.new("RGB", (420, im.height + 48), "white")
        t.paste(im, (0, 48))
        d = ImageDraw.Draw(t)
        f = font(30)
        while d.textlength(cap, font=f) > 410:
            f = font(f.size - 2)
        d.text((6, 8), cap, fill=(150, 40, 30), font=f)
        tiles.append(t)
    rows = [tiles[i:i + 3] for i in range(0, 9, 3)]
    sheet = Image.new("RGB", (1280, sum(max(t.height for t in r) + 10 for r in rows)), (240, 236, 228))
    y = 0
    for r in rows:
        for j, t in enumerate(r):
            sheet.paste(t, (j * 430, y))
        y += max(t.height for t in r) + 10
    sheet.save(A("dist", "地标一览_v6.jpg"), quality=88)

    cols = [[img.crop((0, y, 1080, y + h)).resize((270, h // 4)) for y, h in STATIONS] for img in (v5, v6)]
    hc = max(c.height for c in cols[0])
    out = Image.new("RGB", (270 * 9 + 8 * 8, hc * 2 + 70), "white")
    d = ImageDraw.Draw(out)
    for r, (col, lab) in enumerate(zip(cols, ("v5（之前）", "v6（加地标）"))):
        for i, c in enumerate(col):
            out.paste(c, (i * 278, 35 + r * (hc + 35)))
        d.text((6, 4 + r * (hc + 35)), lab, fill=(150, 40, 30), font=font(30))
    out.save(A("dist", "对比_v5vsv6.jpg"), quality=85)
    print("sheets ok", sheet.size, out.size)


if __name__ == "__main__":
    main()
