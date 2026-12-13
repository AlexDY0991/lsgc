"""Build v9 on top of the v5..v8 template surgery (v5_build.build_template, without its v8 auto-play).

Changes vs v8
  1. opening: the client's 年终特辑 cover (page 1) and 「让世界听见东方之潮」 preface (page 2, text verbatim) replace the old
     cover; page 2 runs into the old cover's canal, where the boat waits. Everything from x1 on moves down by DY.
  2. 汇迹正楷 (CooperZhengKai, SIL OFL) for all typeset text: cards, certificate, board, pills, rating tags, 2027.
  3. ending: after the big ship, closing words below it (draft for the client): a line of 王湾, the route, the nine 喜
     seals stamping in a row, 2027, then 「让世界听见东方之潮」 and the logo again, bookending page 2.
  4. timing: a station starts when the reader touches the scroll near the boat (touchstart, i.e. when they scroll on),
     or taps, or at the latest on a fixed schedule (first departure 35 s after opening). The boat still waits at each
     station until its scene is done + 3 s: the station's touch area stays on top until then.

Outputs dist/v9/ like v8.
"""
import sys, os, json, re, random
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image
import v5_build as B
import v9_open as O

VER = IMG_VER = "v9"
B.VER = B.IMG_VER = VER
OUT = B.OUT = A("dist", VER)
V9 = A("assets", "v9")
OLD_H = 17451
DY, E_EXT = O.DY, O.E_EXT
NEW_H = OLD_H + DY + E_EXT
HIDE = 20000
AUTO_START = 35.0        # fallback: first departure this long after opening if nobody has touched the boat's area yet
DWELL = 3.0
DOCK_Y = [1469, 2715, 4220, 5718, 7229, 8733, 10250, 11760, 13283, 14799]     # boat start + 9 docks (old coords)
TOUCH_ABOVE, TOUCH_H = 300, 4600     # a station's touch area: from 300 above the boat down 4600 (old ones: 1300 / 3800)
CLOSE_Y = 17470                      # closing words start (old coords); their touch area starts here too
HINT_Y2 = 1650 - O.SCENE_Y0 + O.P2_TOP          # cover hint on page 2, same place under the boat as before

# closing words: (image, top y in old coords, begin after the closing starts, rise)
SEAL_W, SEAL_GAP = 84, 14


def closing_layout():
    items = []
    y = CLOSE_Y + 40
    def add(name, y, t, dy=24, x=None):
        im = Image.open(os.path.join(V9, name + ".png"))
        items.append(dict(name=name, x=(1080 - im.width) // 2 if x is None else x, y=y, w=im.width, h=im.height, t=t, dy=dy))
        return y + im.height
    y = add("end_l0", y, 0.3)
    y = add("end_l1", y + 14, 0.9)
    y = add("end_l2", y + 64, 1.6)
    y = add("end_l3", y + 22, 2.2)
    y = add("end_l4", y + 22, 2.8)
    y += 30
    x0 = (1080 - (9 * SEAL_W + 8 * SEAL_GAP)) // 2
    hmax = 0
    for k in range(1, 10):
        s = rec_img("seal%d" % k)
        h = int(round(s.height * SEAL_W / s.width))
        items.append(dict(name="seal%d" % k, x=x0 + (k - 1) * (SEAL_W + SEAL_GAP), y=y, w=SEAL_W, h=h, t=round(3.4 + 0.26 * (k - 1), 2),
                          dy=-46, dur=0.3))
        hmax = max(hmax, h)
    y += hmax
    y = add("end_l5", y + 30, 6.0)
    y = add("end_l6", y + 64, 6.8)
    y = add("end_l7", y + 22, 7.4)
    y = add("rang_title", y + 76, 8.2, dy=0)
    y = add("logo_word", y + 44, 8.9, dy=0)
    return items, y


# ---------------------------------------------------------------- template
def _anc(n, stop, pm):
    out = []
    while n is not stop:
        n = pm[n]
        out.append(n)
    return out


def _is_reveal(g):
    return g.tag == "g" and g.get("transform") == "translate(-%d 0)" % HIDE and any(
        a.get("values", "").endswith(";0 0") and "click" in (a.get("begin") or "") for a in g.findall("animateTransform"))


def _off(a):
    m = re.fullmatch(r"click(?:\+([\d.]+)s)?", a.get("begin") or "")
    assert m, a.attrib
    return float(m.group(1) or 0)


def build_template(cards):
    B.autoplay = lambda root: None                       # v8 auto-play replaced by autoplay() below
    root = ET.fromstring(B.build_template(cards))
    svg = root.find("svg")
    pm = B.parent_map(root)

    # v8 leftovers: the boat's 「点我·下一站」 and the old cover hint
    tag = B.find_img_svg(root, "boat_tag")[0]
    bob = pm[pm[pm[tag]]]
    pm[bob].remove(bob)
    tip = pm[pm[B.find_img_svg(root, "cover_tip")[0]]]
    pm[tip].remove(tip)

    # old cover out (page 2 carries its canal)
    cover = svg[0]
    assert cover.get("transform") == "translate(0 0)" and "__IMG:slice_cover__" in ET.tostring(cover, encoding="unicode")
    svg.remove(cover)

    # 2027 in 汇迹正楷, same centre
    pm = B.parent_map(root)
    ys = B.find_img_svg(root, "end_year")[0]
    f = pm[ys]
    cx, cy = float(f.get("x")) + float(f.get("width")) / 2, float(f.get("y")) + float(f.get("height")) / 2
    im = Image.open(os.path.join(V9, "end_year9.png"))
    f.set("x", "%d" % round(cx - im.width / 2)); f.set("y", "%d" % round(cy - im.height / 2))
    f.set("width", str(im.width)); f.set("height", str(im.height))
    ys.set("viewBox", "0 0 %d %d" % im.size)
    ys.set("style", ys.get("style").replace("__IMG:end_year__", "__IMG:end_year9__"))

    # closing words: a new tap (11) inside the sail tap's last reveal (2.2 s), so it only exists once the ship has sailed
    j = next(c for c in svg if c.tag == "g" and c.get("transform") is None and "__IMG:boat__" in ET.tostring(c, encoding="unicode"))
    r10 = [r for r in j.iter("rect") if "pointer-events:painted" in (r.get("style") or "")
           and pm[r].find("animateTransform").get("begin") == "click"]
    assert len(r10) == 1
    r10 = r10[0]
    comp10 = next(a for a in _anc(r10, j, pm) if (a.get("transform") or "").startswith("translate(80000"))
    rev22 = pm[comp10]
    assert _is_reveal(rev22) and _off(rev22.find("animateTransform")) == 2.2
    items, bottom = closing_layout()
    assert bottom + 60 <= OLD_H + E_EXT, (bottom, OLD_H + E_EXT)
    inner = ('<g transform="translate(%d 0)"><g><animateTransform attributeName="transform" type="translate" values="%d 0" '
             'begin="click" dur="0.001s" fill="freeze" restart="never"/><rect x="-2500" y="%d" width="6080" height="%d" '
             'fill="red" opacity="0" style="pointer-events:painted;"/></g></g>'
             % (HIDE * len(items), HIDE, CLOSE_Y, OLD_H + E_EXT - CLOSE_Y + 400))
    for it in reversed(items):
        inner = B.reveal(it["t"], it["dy"], it.get("dur", 0.5), B.fo(it["name"], it["x"], it["y"], it["w"], it["h"]) + inner)
    rev22.insert(list(rev22).index(comp10), ET.fromstring(inner))          # before R10's branch: R10 stays on top

    # everything moves down by DY; the two opening pages go in front, the paper below the ending after the ending slice
    body = ET.Element("g", {"transform": "translate(0 %d)" % DY})
    for c in list(svg):
        svg.remove(c)
        body.append(c)
    kids = list(body)
    end_i = next(i for i, c in enumerate(kids) if c.get("transform") == "translate(0 15528)")
    body.insert(end_i + 1, B.el('<g transform="translate(0 %d)">%s</g>' % (OLD_H, B.fo("slice_end2", 0, 0, 1080, E_EXT))))
    rng = random.Random(9)
    p1 = '<g transform="translate(0 0)">%s<g transform="translate(0 330)">%s</g></g>' % (
        B.fo("slice_p1", 0, 0, 1080, O.H1),
        "".join(B.petal(rng, rng.uniform(60, 1020), O.H1 - 330, rng.choice(["rgb(243,190,202)", "rgb(248,210,220)"])) for _ in range(4)))
    pre = Image.open(os.path.join(V9, "preface.png"))
    hint = Image.open(os.path.join(V9, "cover_auto.png"))
    cy = HINT_Y2 + hint.height + 6
    chev = ''.join('<path d="M{a},{y} L540,{b} L{c},{y}" fill="none" stroke="{s}" stroke-width="{w}" stroke-linecap="round" '
                   'stroke-linejoin="round" opacity="{o}"/>'.format(a=504, c=576, y=cy + dy, b=cy + dy + 24, s=s, w=w, o=o)
                   for dy, o in ((0, 1), (24, 0.55)) for s, w in (("#BE966E", 11), ("#FCF9F2", 6)))
    p2 = ('<g transform="translate(0 %d)">%s%s<g transform="translate(0 %d)">%s</g>%s'
          '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 12;0 0" dur="1.6s" begin="0s" '
          'repeatCount="indefinite"/>%s</g></g>') % (
        O.H1, B.fo("slice_p2", 0, 0, 1080, O.H2), B.fo("preface", 0, PREFACE_Y, pre.width, pre.height), O.P2_TOP + 200,
        "".join(B.petal(rng, rng.uniform(60, 1020), O.H2 - O.P2_TOP - 200,
                        rng.choice(["rgb(243,190,202)", "rgb(248,210,220)", "rgb(236,160,182)"])) for _ in range(5)),
        B.fo("cover_auto", (1080 - hint.width) // 2, HINT_Y2, hint.width, hint.height), chev)
    svg.append(B.el(p1))
    svg.append(B.el(p2))
    svg.append(body)
    svg.set("viewBox", "0 0 1080 %d" % NEW_H)

    autoplay(root)
    return ET.tostring(root, encoding="unicode", short_empty_elements=True)


# ---------------------------------------------------------------- timing
def autoplay(root):
    """begin="click+N;touchstart+N;T": a tap, or a touch (the reader starting a scroll) on the station's hit area, or the
    fallback schedule T = A[c] + N, whichever comes first (all restart="never").

    Hit area c (tap c) is drawn above c+1. In v8 it went away at its chain's first reveal (~2.7 s), exposing c+1: fine for
    taps, but a scrolling finger would then start the next leg at once. Here its switch-off group runs a discrete
    counter-animation that undoes each reveal's +20000 as it happens and only lets go at E[c] + DWELL."""
    svg = root.find("svg")
    pm = B.parent_map(root)
    body = next(g for g in svg if g.get("transform") == "translate(0 %d)" % DY)
    j = next(n for n in body if n.tag == "g" and n.get("transform") is None and "__IMG:boat__" in ET.tostring(n, encoding="unicode"))
    boat = B.find_img_svg(root, "boat")[0]
    G = [n for n in _anc(boat, j, pm) if B._leg_end(n)][::-1]
    assert len(G) == 10, len(G)

    hits = [r for r in j.iter("rect") if "pointer-events:painted" in (r.get("style") or "")]
    tap_of = {}
    for r in hits:
        off = pm[r].find("animateTransform")
        assert off.get("values") == "%d 0" % HIDE, off.attrib
        if int(r.get("y")) == CLOSE_Y:
            tap_of[r] = 11
            continue
        c = max(G.index(a) for a in _anc(r, j, pm) if a in G)
        if off.get("begin") == "click":
            c += 1
        tap_of[r] = c
    assert sorted(tap_of.values()) == list(range(12)), sorted(tap_of.values())

    info = []
    for a in j.iter():
        if a.tag not in ("animate", "animateTransform", "set") or "click" not in (a.get("begin") or ""):
            continue
        assert a.get("restart") == "never", a.attrib
        taps = [tap_of[r] for r in pm[a].iter("rect") if r in tap_of]
        assert taps, a.attrib
        info.append((a, min(taps), _off(a)))
    E = [0.0] * 12
    for a, c, off in info:
        v = (a.get("values") or "").split(";")
        if len(v) >= 30 or a.get("values") == "%d 0" % HIDE:
            continue
        E[c] = max(E[c], off + float(a.get("dur").rstrip("s")))

    # touch areas + hold the hit area on top until the scene is done and the dwell is over
    for r, c in tap_of.items():
        if c <= 10:
            d = DOCK_Y[min(c, 9)]
            assert c == 10 or abs(int(r.get("y")) + 1300 - d) <= 2, (c, r.get("y"))
            r.set("x", "-2500"); r.set("y", str(d - TOUCH_ABOVE)); r.set("width", "6080"); r.set("height", str(TOUCH_H))
        if c >= 10:
            continue
        sw = pm[r].find("animateTransform")
        steps = {}
        for g in _anc(r, j, pm):
            if _is_reveal(g):
                at = g.find("animateTransform")
                assert min(tap_of[x] for x in g.iter("rect") if x in tap_of) == c
                steps[_off(at)] = steps.get(_off(at), 0) + 1
        D = round(E[c] + DWELL, 2)
        assert steps and max(steps) < D, (c, steps, D)
        n, vals, kts = 0, [], []
        for t in sorted(steps):
            n += steps[t]
            if t == 0:
                vals, kts = ["%d 0" % (-HIDE * n)], ["0"]
                continue
            if not vals:
                vals, kts = ["0 0"], ["0"]
            vals.append("%d 0" % (-HIDE * n)); kts.append("%.4f" % (t / D))
        vals.append("%d 0" % (-HIDE * n + HIDE)); kts.append("%.4f" % ((D - 0.02) / D))
        sw.attrib.clear()
        sw.attrib.update({"attributeName": "transform", "type": "translate", "values": ";".join(vals), "keyTimes": ";".join(kts),
                          "calcMode": "discrete", "begin": "click", "dur": "%gs" % D, "fill": "freeze", "restart": "never"})
        info.append((sw, c, 0.0))

    At = [AUTO_START]
    for c in range(1, 12):
        At.append(round(At[-1] + E[c - 1] + DWELL, 2))
    for a, c, off in info:
        o = "+%gs" % off if off else ""
        a.set("begin", "click%s;touchstart%s;%gs" % (o, o, round(At[c] + off, 3)))
    assert not [a for a in root.iter() if "click" in (a.get("begin") or "") and "touchstart" not in a.get("begin")]
    print("auto-play: fallback departures (s)", At, "\n           scene ends", [round(e, 2) for e in E],
          "\n           %d animations; closing done at %.1f s at the latest" % (len(info), At[11] + E[11]))
    return At, E


# ---------------------------------------------------------------- images
PREFACE_Y = None


def images(bg, cards, p1, p2, e2):
    imgs = B.images(bg, cards)
    imgs["slice_p1"] = Image.fromarray(p1)
    imgs["slice_p2"] = Image.fromarray(p2)
    imgs["slice_end2"] = Image.fromarray(e2)
    for n in ["cover_auto", "sail_tip", "t_a", "t_bb", "t_bbb", "end_year9", "preface", "rang_title", "logo_word"] + \
             ["end_l%d" % k for k in range(8)]:
        imgs[n] = Image.open(os.path.join(V9, n + ".png"))
    kn = np.array(rec_img("knoll").convert("RGBA")).astype(np.float32)   # its cut-off bottom shows now: fade it out
    ramp = np.ones(kn.shape[0], np.float32)
    ramp[-70:] = np.linspace(1, 0, 70) ** 1.4
    kn[..., 3] *= ramp[:, None]
    imgs["knoll"] = Image.fromarray(kn.clip(0, 255).astype(np.uint8), "RGBA")
    return imgs


def main():
    global PREFACE_Y
    os.makedirs(OUT, exist_ok=True)
    cards = json.load(open(A("content", "cards_v5.json")))
    bg = B.background()
    np.save(A("work", "bg_%s.npy" % VER), bg)
    p1 = O.page1().clip(0, 255).astype(np.uint8)
    p2, PREFACE_Y = O.page2(bg)
    p2 = p2.clip(0, 255).astype(np.uint8)
    e2 = O.end2(bg).clip(0, 255).astype(np.uint8)
    full = np.concatenate([p1, p2[:-2], bg[1920:], e2])
    assert full.shape[0] == NEW_H, full.shape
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
