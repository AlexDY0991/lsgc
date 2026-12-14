"""Build v10 = v9 + the client's notes of 2026-12-14.

  1. spring more saturated: fresh 嫩绿 greens and stronger cherry pinks (v10_look.spring); more cherry trees (即梦 edits)
  2. right-bank willow rows by 乔迁焕新 / 校企合作: benches, flower beds, mixed planting (即梦 edits)
  3. the tile join right of 校企合作, above 锦绣云集 (row 6240) and the two milder ones (即梦 edits)
  4. every station's effect is one flat yellow firework ring (v10_fx) instead of gradient glows (whose dark fringe read
     as grey), pulse rings and the x9 sunburst; the ending's orb / ship glows keep their shape with the fringe removed
  5. closing words = the client's copy (v10_text), no seal row
Edits 1-3 are blended in by v10_patch.apply() when their results exist in assets/v10/edits/; otherwise the build runs
without them.
"""
import sys, os, json, re, random
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image
import v5_build as B
import v9_open as O
import v9_build as V
import v10_look, v10_fx

VER = IMG_VER = "v10"
B.VER = B.IMG_VER = V.VER = V.IMG_VER = VER
OUT = B.OUT = V.OUT = A("dist", VER)
V10 = A("assets", "v10")
GLOWS = ("glow_warm", "glow_big", "glow_blue")


def closing_layout():
    items = []

    def add(name, y, t, dy=24, d=V10):
        im = Image.open(os.path.join(d, name + ".png"))
        items.append(dict(name=name, x=(1080 - im.width) // 2, y=y, w=im.width, h=im.height, t=t, dy=dy))
        return y + im.height
    import v10_text as T
    y = V.CLOSE_Y + 40
    times = [0.3, 0.9, 1.7, 2.2, 2.7, 3.2, 4.0, 4.6, 5.2]
    for k, (text, size, gap) in enumerate(T.LINES):
        y = add("end2_l%d" % k, y + gap, times[k])
    y = add("rang_title", y + 76, 6.0, dy=0, d=V.V9)
    y = add("logo_word", y + 44, 6.7, dy=0, d=V.V9)
    return items, y


V.closing_layout = closing_layout


# ---------------------------------------------------------------- 4. firework rings
def rings(root):
    pm = B.parent_map(root)
    n_glow = n_pulse = n_rays = 0
    for name in GLOWS:
        for s in B.find_img_svg(root, name):
            f = pm[s]
            wrap = pm[f]
            par = pm[wrap]
            x, y, w, h = (float(f.get(k)) for k in ("x", "y", "width", "height"))
            cx, cy, r = x + w / 2, y + h / 2, round(min(w, h) * 0.36)
            if name == "glow_blue":                          # x1: it sat on the red building; the ring goes on the trophy
                t = pm[B.find_img_svg(root, "trophy")[0]]
                cx, cy, r = float(t.get("x")) + float(t.get("width")) / 2, float(t.get("y")) + float(t.get("height")) / 2, 80
            tags = [B.img_name(n) for n in pm[par].iter("svg") if (B.img_name(n) or "").startswith("t_")]
            if tags in (["t_bb"], ["t_bbb"]):                # x5: three glows stacked by the steps -> one ring, at the A tag
                par.remove(wrap)
                for an in par.findall("animate"):
                    par.remove(an)
                n_glow += 1
                continue
            if tags == ["t_a"]:
                t = pm[B.find_img_svg(root, "t_a")[0]]
                cx, cy, r = float(t.get("x")) + float(t.get("width")) / 2, float(t.get("y")) + float(t.get("height")) / 2, 64
            fw = ET.fromstring(v10_fx.firework(cx, cy, r, phase=random.Random(n_glow).uniform(0, 1.8)))
            par.insert(list(par).index(wrap), fw)
            par.remove(wrap)
            for a in par.findall("animate"):                 # its opacity pulse belonged to the glow
                if a.get("attributeName") == "opacity" and a.get("repeatCount") == "indefinite":
                    par.remove(a)
            n_glow += 1
    pm = B.parent_map(root)
    for g in list(root.iter("g")):
        at = g.find("animateTransform")
        if at is None or at.get("type") != "scale" or at.get("values") != "0.2;1.3":
            continue
        assert all(c.get("stroke") in ("#E3B04B", "#C8372D") for c in g.findall("circle"))      # gold and red ones: all yellow now
        outer = pm[g]
        m = re.fullmatch(r"translate\((-?[\d.]+) (-?[\d.]+)\)", outer.get("transform"))
        ph = -float(at.get("begin").rstrip("s"))
        par = pm[outer]
        par.insert(list(par).index(outer), ET.fromstring(v10_fx.firework(float(m.group(1)), float(m.group(2)), 72, phase=ph)))
        par.remove(outer)
        n_pulse += 1
    pm = B.parent_map(root)
    for g in list(root.iter("g")):
        paths = g.findall("path")
        if len(paths) == 12 and all(p.get("opacity") == "0.45" and p.get("fill") == "#FFE3A8" for p in paths):
            outer = pm[g]                                    # g translate(334 -14): the x9 sunburst, now a ring
            pm[outer].remove(outer)
            n_rays += 1
    # x4 had no effect at all: a ring round the hall's glass entrance, popping with the gift bag
    pm = B.parent_map(root)
    gb = pm[pm[B.find_img_svg(root, "giftbag")[0]]]
    frame = pm[gb]
    assert frame.get("transform") == "translate(0 6429)"
    frame.insert(0, ET.fromstring(v10_fx.firework(780, 430, 95, phase=0.5)))
    print("firework rings: %d glows, %d pulse rings replaced, %d sunburst removed, +1 at x4" % (n_glow, n_pulse, n_rays))
    assert n_glow and n_pulse and n_rays == 1


def defringe(im):
    """Soft glow with its dark edge removed: every pixel takes the colour of the glow's core, alpha unchanged."""
    a = np.array(im.convert("RGBA")).astype(np.float32)
    core = a[..., 3] >= a[..., 3].max() * 0.8
    col = a[..., :3][core].mean(0)
    a[..., :3] = col
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def build_template(cards):
    root = ET.fromstring(V.build_template(cards))
    rings(root)
    return ET.tostring(root, encoding="unicode", short_empty_elements=True)


def images(bg, cards, p1, p2, e2):
    imgs = V.images(bg, cards, p1, p2, e2)
    for k in range(9):
        imgs["end2_l%d" % k] = Image.open(os.path.join(V10, "end2_l%d.png" % k))
    for n in ("glow_gold", "glow_ship"):
        imgs[n] = defringe(imgs[n])
    return imgs


def background():
    import v5_cert, v5_season, v10_patch, v10_seam
    v10_look.use()
    bg = np.load(A("work", "bg_landmarks.npy"))
    rep = {}
    bg = v10_patch.apply(bg, report=rep)               # 即梦 edits: cherries (C1, C2), right bank (C1-C3)
    bg = v10_seam.apply(bg, report=rep)                # the blurred tile join at 6240
    print("background edits:", json.dumps(rep, ensure_ascii=False))
    v5_cert.board(bg)
    return v5_season.grade(bg)


def main():
    os.makedirs(OUT, exist_ok=True)
    cards = json.load(open(A("content", "cards_v5.json")))
    bg = background()
    np.save(A("work", "bg_%s.npy" % VER), bg)
    p1 = O.page1().clip(0, 255).astype(np.uint8)
    p2, V.PREFACE_Y = O.page2(bg)
    p2 = p2.clip(0, 255).astype(np.uint8)
    e2 = O.end2(bg).clip(0, 255).astype(np.uint8)
    full = np.concatenate([p1, p2[:-2], bg[1920:], e2])
    assert full.shape[0] == V.NEW_H, full.shape
    Image.fromarray(full).save(A("dist", "full_scroll_%s_bg.png" % VER))
    tpl = build_template(cards)
    used = sorted(set(re.findall(r"__IMG:([A-Za-z0-9_]+)__", tpl)))
    imgs = images(bg, cards, p1, p2, e2)
    missing = [u for u in used if u not in imgs]
    assert not missing, missing
    imgs = {k: v for k, v in imgs.items() if k in used}
    B.check_sizes(imgs)
    files = B.save_images(imgs, used)
    open(A("content", "template_%s.html" % VER), "w", encoding="utf-8").write(tpl)
    import v5_pack
    v5_pack.pack(tpl, {n: imgs[n].size for n in used}, files, OUT, VER, key_ver=IMG_VER)
    tot = sum(os.path.getsize(os.path.join(OUT, "图床图片", f)) for f in files.values())
    print("images", len(files), "total %.1f MB" % (tot / 1e6),
          "max %d KB" % (max(os.path.getsize(os.path.join(OUT, "图床图片", f)) for f in files.values()) // 1024),
          "template %.1f KB" % (len(tpl.encode()) / 1024))


if __name__ == "__main__":
    main()
