"""Build v5 from the recovered v4 template.

Changes vs v4
  1. cards are no longer painted into the background: each card pops up when the boat docks
     (wrapped around that station's tap chain, so the tap still reaches it)
  2. the 喜 seal stamps onto the card, inside it (no longer half on the background)
  3. x5 certificate carries 「Wind ESG评级 / A级」 and is bigger; the blank board says 「ESG 评级」
  4. stronger seasons: colour grading + spring petals / summer dragonflies / autumn leaves / winter snow
  6. v7: 「点我·下一站」 hides on each tap and returns once the boat has docked and the scene's animations are done
  7. v8: auto-play. The boat leaves the cover 2 s after the article opens; at each station it waits until the text and
     animations are done, then 3 s more, and sails on (the ending's big ship too). A tap still works and can only make it
     sooner. 「点我·下一站」 is gone; the cover hint now reads 「跟随小船 · 开启 2026 航程 / 请慢慢往下滑」 and stays.
  5. v6: city landmarks baked into the background by v5_landmarks.py (雷峰塔 三潭印月 断桥 中华门 白莲塔
     蓝印花布 黄河母亲 羊皮筏子) + 中山桥 as an overlay above the boat layer, so the boat sails under it

Outputs dist/<VER>/: 图床图片/, 1_登记图片.txt, 2_插入正文.txt, preview.html, _sample.wechat.html
"""
import sys, os, json, re, random, shutil
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import *
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image

VER = "v8"
IMG_VER = "v8"        # v8 drops boat_tag and cover_tip and adds cover_auto: a new registration (60 images)
OUT = A("dist", VER)
SEC_Y = {sid: y for sid, y, h in SEC}
ENDING_H = 1926
CARD_T = 2.7          # card pops as the boat docks (legs last 3 s)
SEAL_T = 3.2          # then the seal stamps onto it


# ---------------------------------------------------------------- background
def background():
    import v5_cert, v5_season
    bg = np.load(A("work", "bg_clean.npy"))
    v5_cert.board(bg)
    lm = A("work", "bg_landmarks.npy")
    if os.path.exists(lm):                       # optional: landmarks composited onto the clean bg
        bg = np.load(lm)
        v5_cert.board(bg)
    return v5_season.grade(bg)


# ---------------------------------------------------------------- helpers
def el(xml):
    return ET.fromstring(xml)


def fo(name, x, y, w, h):
    return ('<g><foreignObject x="%s" y="%s" width="%d" height="%d"><svg viewBox="0 0 %d %d" style="display:block;width:100%%;'
            'background-image:url(__IMG:%s__);background-size:100%% 100%%;background-repeat:no-repeat;pointer-events:none;">'
            '</svg></foreignObject></g>' % (x, y, w, h, w, h, name))


def reveal(begin, dy, dur, inner):
    return ('<g transform="translate(-20000 0)">'
            '<animateTransform attributeName="transform" type="translate" values="0 %d;0 0" begin="click+%ss" dur="%ss" '
            'fill="freeze" restart="never" calcMode="spline" keyTimes="0;1" keySplines="0.2 0.8 0.3 1"/>'
            '<animate attributeName="opacity" values="0;1" begin="click+%ss" dur="%ss" fill="freeze" restart="never"/>'
            '%s</g>' % (dy, begin, dur, begin, round(dur * 0.6, 2), inner))


def parent_map(root):
    return {c: p for p in root.iter() for c in p}


def img_name(node):
    st = node.get("style", "")
    m = re.search(r"__IMG:([A-Za-z0-9_]+)__", st)
    return m.group(1) if m else None


def find_img_svg(root, name):
    return [n for n in root.iter("svg") if img_name(n) == name]


# ---------------------------------------------------------------- particles
def petal(rng, x, h, col):
    dur = rng.uniform(9, 13)
    sway = [(0, -40)] + [(rng.uniform(-60, 60), h * f) for f in (0.33, 0.66)] + [(rng.uniform(-90, 40), h + 40)]
    vals = ";".join("%d %d" % (a, b) for a, b in sway)
    rx = rng.uniform(12, 17)
    return ('<g><animateTransform attributeName="transform" type="translate" values="%s" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.88;1" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<ellipse cx="%d" cy="0" rx="%.0f" ry="%.0f" fill="%s" opacity="0.92" transform="rotate(%d %d 0)"/></g>'
            % (vals, dur, rng.uniform(0, dur), dur, rng.uniform(0, dur), x, rx, rx * 0.55, col, rng.uniform(0, 180), x))


def leaf(rng, x, h, col):
    dur = rng.uniform(9, 12)
    pts = [(0, -40)] + [(rng.uniform(-80, 80), h * f) for f in (0.3, 0.6)] + [(rng.uniform(-60, 60), h + 40)]
    vals = ";".join("%d %d" % (a, b) for a, b in pts)
    s = rng.uniform(0.9, 1.3)
    path = ("M0,-18 L4,-8 L13,-12 L10,-2 L18,2 L8,5 L10,14 L2,9 L0,18 L-2,9 L-10,14 L-8,5 L-18,2 L-10,-2 L-13,-12 L-4,-8 Z")
    return ('<g><animateTransform attributeName="transform" type="translate" values="%s" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.88;1" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<g transform="translate(%d 0) scale(%.2f)"><g><animateTransform attributeName="transform" type="rotate" values="0;360" dur="%.1fs" repeatCount="indefinite"/>'
            '<path d="%s" fill="%s" opacity="0.95"/></g></g></g>'
            % (vals, dur, rng.uniform(0, dur), dur, rng.uniform(0, dur), x, s, rng.uniform(4, 7), path, col))


def snow(rng, x, h):
    dur = rng.uniform(9, 14)
    r = rng.choice([5, 6, 7, 8, 10])
    pts = [(0, -40), (rng.uniform(-40, 40), h * 0.5), (rng.uniform(-80, 20), h + 40)]
    vals = ";".join("%d %d" % (a, b) for a, b in pts)
    return ('<g><animateTransform attributeName="transform" type="translate" values="%s" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.88;1" dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/>'
            '<g transform="translate(%d 0)"><circle cx="0" cy="0" r="%d" fill="#FFFFFF" opacity="0.95" stroke="#C9D3DA" stroke-width="1"/></g></g>'
            % (vals, dur, rng.uniform(0, dur), dur, rng.uniform(0, dur), x, r))


def dragonfly(rng, x, y, span):
    """Hovering dragonfly: darts between a few points, wings flutter (one animation for all four)."""
    pts = [(x, y)] + [(x + rng.uniform(-span, span), y + rng.uniform(-span * 0.7, span * 0.7)) for _ in range(4)] + [(x, y)]
    vals = ";".join("%d %d" % p for p in pts)
    n = len(pts) - 1
    kt = ";".join("%.2f" % (i / n) for i in range(n + 1))
    ks = ";".join(["0.5 0 0.3 1"] * n)
    dur = rng.uniform(8, 11)
    body = rng.choice(["#1F6F78", "#B23A2E", "#2C5E9E"])
    wing = '<ellipse cx="%d" cy="%d" rx="15" ry="5" fill="#EAF6FF" opacity="0.8" stroke="#9CC3D5" stroke-width="1"/>'
    return ('<g><animateTransform attributeName="transform" type="translate" values="%s" keyTimes="%s" calcMode="spline" keySplines="%s" '
            'dur="%.1fs" begin="-%.1fs" repeatCount="indefinite"/><g transform="rotate(%d)">'
            '<g><animateTransform attributeName="transform" type="scale" values="1 1;1 0.3;1 1" dur="0.16s" repeatCount="indefinite"/>%s%s%s%s</g>'
            '<rect x="-3" y="-4" width="6" height="34" rx="3" fill="%s"/><circle cx="0" cy="-7" r="5" fill="%s"/></g></g>'
            % (vals, kt, ks, dur, rng.uniform(0, dur), rng.uniform(-35, 35),
               wing % (-15, 0), wing % (15, 0), wing % (-13, 8), wing % (13, 8), body, body))


SEASON_OF = dict(cover="spring", x1="spring", x2="spring", x3="summer", x4="summer", x5="summer", x6="summer",
                 x7="autumn", x8="winter", x9="winter")
# dragonfly hover spots (section-relative) – over water / grass, away from cards and docks
DF = dict(x3=[(700, 260), (180, 1150)], x4=[(260, 300), (820, 1250)], x5=[(860, 250), (200, 1200)],
          x6=[(250, 260), (760, 1180)])


def particles(sid, h, rng):
    s = SEASON_OF.get(sid)
    out = []
    if s == "spring":
        for _ in range(6):
            out.append(petal(rng, rng.uniform(60, 1020), h, rng.choice(["rgb(243,190,202)", "rgb(248,210,220)", "rgb(236,160,182)"])))
    elif s == "summer":
        for (x, y) in DF[sid]:
            out.append(dragonfly(rng, x, y, 120))
    elif s == "autumn":
        for _ in range(8):
            out.append(leaf(rng, rng.uniform(60, 1020), h, rng.choice(["#D9772B", "#C8452E", "#E3A63A", "#B5532A"])))
    elif s == "winter":
        for _ in range(8):
            out.append(snow(rng, rng.uniform(40, 1040), h))
    return out


# ---------------------------------------------------------------- template surgery
def build_template(cards):
    T = open(A("content", "template_v4.html"), encoding="utf-8").read()
    root = ET.fromstring(T)
    svg = root.find("svg")
    pm = parent_map(root)

    # (a) static layer: replace particles in each section group
    rng = random.Random(2026)
    sec_groups = [g for g in svg if g.tag == "g" and re.match(r"translate\(0 (\d+)\)", g.get("transform", ""))]
    assert len(sec_groups) == 11, len(sec_groups)
    for (sid, y, h), g in zip(SEC, sec_groups):
        assert g.get("transform") == "translate(0 %d)" % y
        for ch in list(g):
            at = ch.find("animateTransform")
            if at is not None and at.get("repeatCount") == "indefinite" and at.get("type") == "translate" and \
               (ch.find(".//ellipse") is not None or ch.find(".//circle") is not None):
                g.remove(ch)
        for p in particles(sid, h, rng):
            g.append(el(p))

    # ending slice: 1923 -> ENDING_H (clipped by the outer viewBox)
    for n in find_img_svg(root, "slice_ending"):
        f = parent_map(root)[n]
        f.set("height", str(ENDING_H)); n.set("viewBox", "0 0 1080 %d" % ENDING_H)

    # (b) drop the v4 card patches (cards were painted into the slices)
    pm = parent_map(root)
    for k in range(1, 10):
        for n in find_img_svg(root, "patch_x%d" % k):
            fo_ = pm[n]; gwrap = pm[fo_]
            pm[gwrap].remove(gwrap)

    # (c) certificate: bigger, with the rating written on it
    pm = parent_map(root)
    for n in find_img_svg(root, "certificate"):
        f = pm[n]
        f.set("x", "0"); f.set("y", "147"); f.set("width", "260"); f.set("height", "420")
        n.set("viewBox", "0 0 260 420")

    # (d) cards + seals
    pm = parent_map(root)
    for k, c in enumerate(cards, start=1):
        sv = find_img_svg(root, "seal%d" % k)
        assert len(sv) == 1
        f = pm[sv[0]]
        sec_g = pm[pm[f]]                                     # g transform="translate(0 SECY)"
        secy = int(re.match(r"translate\(0 (\d+)\)", sec_g.get("transform")).group(1))
        assert secy == SEC_Y[c["id"]], (secy, c["id"])
        s = c["seal"]
        f.set("x", str(s["x"])); f.set("y", str(s["y"] - secy)); f.set("width", str(s["w"])); f.set("height", str(s["h"]))
        # the seal group = the -20000 reveal group that holds this seal
        node = f
        while not (node.tag == "g" and node.get("transform") == "translate(-20000 0)"):
            node = pm[node]
        seal_g = node
        for a in seal_g.findall("animateTransform") + seal_g.findall("animate"):
            if a.get("begin", "").startswith("click+"):
                a.set("begin", "click+%ss" % SEAL_T)
        # compensator for the hit rect inside this chain: + 20000 for the new wrapper
        hits = [r for r in seal_g.iter("rect") if "pointer-events:painted" in r.get("style", "")]
        assert len(hits) == 1, (k, len(hits))
        n = hits[0]
        comp = None
        while n is not seal_g:
            n = pm[n]
            m = re.match(r"translate\((\d+) 0\)", n.get("transform", "") or "")
            if m and int(m.group(1)) >= 20000:
                comp = n
                break
        assert comp is not None, k
        comp.set("transform", "translate(%d 0)" % (int(re.match(r"translate\((\d+) 0\)", comp.get("transform")).group(1)) + 20000))
        # wrap: card reveal group around [card, seal chain]
        parent = pm[seal_g]
        idx = list(parent).index(seal_g)
        wrap = el(reveal(CARD_T, 26, 0.45, '<g transform="translate(0 %d)">%s</g>' % (secy, fo(c["img"], c["x"], c["y"] - secy, c["w"], c["h"]))))
        parent.remove(seal_g)
        wrap.append(seal_g)
        parent.insert(idx, wrap)
        pm = parent_map(root)

    # (e) 中山桥 above the journey layer (boat + effects), below the ending's knoll and sheep
    import v5_landmarks as LM
    br = Image.open(A("assets", "v5", "zhongshan_bridge.png"))
    kids = list(svg)
    jidx = next(i for i, c in enumerate(kids) if c.tag == "g" and c.get("transform") is None)
    assert "__IMG:boat__" in ET.tostring(kids[jidx], encoding="unicode")
    svg.insert(jidx + 1, el(fo("bridge", LM.BRIDGE["x"], LM.BRIDGE["y"], br.width, br.height)))

    # (f) v8: auto-play (v7's tag relay is superseded: no 「点我·下一站」 at all)
    autoplay(root)

    s = ET.tostring(root, encoding="unicode", short_empty_elements=True)
    return s


# ---------------------------------------------------------------- v7 tag relay
TAG_PAUSE = 0.3       # tag returns this long after the scene's last one-shot animation ends
TAG_SLIDE = 0.35      # and slides up into place over this long
HIDE = 20000


def _leg_end(g):
    """Final offset of a leg group's boat-move animation (begin=click, long values list), else None."""
    for a in g.findall("animateTransform"):
        v = (a.get("values") or "").split(";")
        if a.get("begin") == "click" and len(v) >= 30:
            return v[-1].strip()
    return None


def _static_xy(node, stop, pm):
    """Sum of static translate() offsets from node up to (not including) stop."""
    x = y = 0.0
    while node is not stop:
        t = node.get("transform")
        if t:
            m = re.fullmatch(r"translate\(\s*(-?[\d.]+)[ ,]+(-?[\d.]+)\s*\)", t.strip())
            assert m, t
            x += float(m.group(1)); y += float(m.group(2))
        node = pm[node]
    return x, y


def _scene_end(branch):
    """Latest end time (s after the tap) of the one-shot animations in a station's tap chain."""
    end = 0.0
    for a in branch.iter():
        if a.tag not in ("animate", "animateTransform", "set") or a.get("repeatCount") == "indefinite":
            continue
        m = re.fullmatch(r"click(?:\+([\d.]+)s)?", a.get("begin") or "")
        v = (a.get("values") or "").split(";")
        if not m or len(v) >= 30 or a.get("values", "").strip() == "%d 0" % HIDE:   # boat legs / hit-area switch-off
            continue
        end = max(end, float(m.group(1) or 0) + float((a.get("dur") or "0s").rstrip("s")))
    return end


def tag_relay(root):
    """Each tap reaches only the groups that contain the tapped hit area. Leg group G[c-1] contains the hit areas of
    tap c-1 (arrival at station c) and of tap c (leaving it), so the station-c tag hangs there in K, and the rest of
    G[c-1] is wrapped in C, which mirrors every offset of K so the boat and the scene effects never move:
      A2/B2  begin=click (restart whenNotActive, 3 s)  -> hidden; a later tap restarts it and, being newer, wins
      A1/B1  begin=click+0.02s (restart never)          -> stays hidden until the scene is done, then slides in
    Stray taps during the 3 s leg hit the previous hit area, which is still in place; A2 is active then and ignores them."""
    svg = root.find("svg")
    j = next(c for c in svg if c.tag == "g" and c.get("transform") is None)
    pm = parent_map(root)
    boat = find_img_svg(root, "boat")[0]
    G = []
    n = boat
    while n is not j:
        n = pm[n]
        if _leg_end(n):
            G.insert(0, n)
    assert len(G) == 10, len(G)
    for g in G:
        assert _static_xy(g, j, pm) == (0.0, 0.0)

    # the original tag rides with the boat: take it out and reuse it as the template for every station
    tag_svg = find_img_svg(root, "boat_tag")
    assert len(tag_svg) == 1
    bob = pm[pm[pm[tag_svg[0]]]]                     # g(bob animation) > g > foreignObject > svg
    assert bob.find("animateTransform") is not None and bob.find("animateTransform").get("repeatCount") == "indefinite"
    assert _static_xy(bob, j, pm) == (0.0, 0.0)
    pm[bob].remove(bob)
    tag_xml = ET.tostring(bob, encoding="unicode")

    # station 0 (cover): shown from the start, fades out with the cover hint on the first tap
    cov = pm[pm[find_img_svg(root, "cover_tip")[0]]]          # g > foreignObject > svg
    fade = pm[cov]
    assert fade.find("animate") is not None and fade.find("animate").get("begin") == "click"
    sx, sy = _static_xy(fade, j, pm)
    t0 = el('<g transform="translate(%g %g)">%s</g>' % (-sx, -sy, tag_xml))
    fade.insert(list(fade).index(cov) + 1, t0)

    timing = {}
    for c in range(1, 10):
        g = G[c - 1]
        branch = [k for k in g if k.tag != "animateTransform" and k is not G[c]]
        assert len(branch) == 1, (c, len(branch))
        T = round(_scene_end(branch[0]) + TAG_PAUSE, 2)
        D = T - 0.02
        p = (D - TAG_SLIDE) / D
        kt = "0;%.4f;%.4f;1" % (p, p + 0.001)
        ks = "0 0 1 1;0 0 1 1;0.25 0.8 0.3 1"

        def pair(sign):
            return ('<animateTransform attributeName="transform" type="translate" values="{h} 0;{h} 0" begin="click" dur="3s" '
                    'fill="freeze" restart="whenNotActive"/>'
                    '<animateTransform attributeName="transform" type="translate" values="{h} 0;{h} 0;0 {d};0 0" '
                    'keyTimes="{kt}" calcMode="spline" keySplines="{ks}" begin="click+0.02s" dur="{D:.2f}s" fill="freeze" '
                    'restart="never"/>').format(h=sign * HIDE, d=sign * 26, kt=kt, ks=ks, D=D)
        K = el('<g transform="translate(%d 0)">%s</g>' % (HIDE, pair(1)))
        C = el('<g transform="translate(%d 0)">%s</g>' % (-HIDE, pair(-1)))
        for k in [k for k in g if k.tag != "animateTransform"]:
            g.remove(k)
            C.append(k)
        K.append(C)
        K.append(el(tag_xml))
        g.append(K)
        timing[c] = T
    print("tag relay: station -> seconds after the tap", timing)


# ---------------------------------------------------------------- v8 auto-play
AUTO_START = 2.0      # the boat leaves the cover this long after the article opens
DWELL = 3.0           # and leaves each station this long after its text and animations are done
HINT_Y = 1650         # cover hint (top), centred under the boat


def _ancestors(n, stop, pm):
    out = []
    while n is not stop:
        n = pm[n]
        out.append(n)
    return out


def autoplay(root):
    """Every click-started animation gets a second begin: a fixed time on an auto schedule.

    A tap reaches the groups that contain the tapped hit area, so an animation belongs to the first tap whose hit area
    sits inside the element it animates. Tap c's absolute time A[c] replaces the reader's tap: begin="click+Ns;A[c]+Ns".
    All of them are restart="never", so whichever comes first wins and the other is ignored: a tap can only make a
    station come sooner, never later than the schedule. A[0] = AUTO_START; A[c] = A[c-1] + (that scene's last one-shot
    animation end) + DWELL. Tap 10 is the ending's 「点击 · 扬帆起航」, so the big ship sails by itself as well."""
    svg = root.find("svg")
    j = next(c for c in svg if c.tag == "g" and c.get("transform") is None)
    pm = parent_map(root)

    # 「点我·下一站」 rides with the boat (g bob > g > foreignObject > svg): not needed when nobody has to tap
    tag = find_img_svg(root, "boat_tag")
    assert len(tag) == 1
    bob = pm[pm[pm[tag[0]]]]
    assert bob.find("animateTransform").get("repeatCount") == "indefinite"
    pm[bob].remove(bob)

    # cover hint: out of the first tap chain (where it vanished on the tap) into the static cover layer, for good
    tip = find_img_svg(root, "cover_tip")
    assert len(tip) == 1
    wrap = pm[pm[tip[0]]]                                   # g > foreignObject > svg
    pm[wrap].remove(wrap)
    cover = next(g for g in svg if g.tag == "g" and g.get("transform") == "translate(0 0)")
    hint = Image.open(A("assets", "v8", "cover_auto.png"))
    hx = (1080 - hint.width) // 2
    cover.append(el(fo("cover_auto", hx, HINT_Y, hint.width, hint.height)))
    cy = HINT_Y + hint.height + 6                           # a soft bobbing chevron under it: "scroll down"
    chev = ''.join('<path d="M{a},{y} L540,{b} L{c},{y}" fill="none" stroke="{s}" stroke-width="{w}" stroke-linecap="round" '
                   'stroke-linejoin="round" opacity="{o}"/>'.format(a=504, c=576, y=cy + dy, b=cy + dy + 24, s=s, w=w, o=o)
                   for dy, o in ((0, 1), (24, 0.55)) for s, w in (("#BE966E", 11), ("#FCF9F2", 6)))
    cover.append(el('<g><animateTransform attributeName="transform" type="translate" values="0 0;0 12;0 0" dur="1.6s" '
                    'begin="0s" repeatCount="indefinite"/>%s</g>' % chev))

    # hit areas -> tap index (the deepest leg group above it; the ending's sail tap is the one switched off at once)
    pm = parent_map(root)
    boat = find_img_svg(root, "boat")[0]
    G = [n for n in _ancestors(boat, j, pm) if _leg_end(n)][::-1]
    assert len(G) == 10, len(G)
    tap_of = {}
    for r in j.iter("rect"):
        if "pointer-events:painted" not in (r.get("style") or ""):
            continue
        anc = _ancestors(r, j, pm)
        c = max(G.index(a) for a in anc if a in G)
        off = pm[r].find("animateTransform")
        assert off.get("values") == "%d 0" % HIDE, off.attrib
        if off.get("begin") == "click":
            c += 1
        tap_of[r] = c
    assert sorted(tap_of.values()) == list(range(11)), sorted(tap_of.values())

    info = []
    for a in j.iter():
        b = a.get("begin") or ""
        if a.tag not in ("animate", "animateTransform", "set") or "click" not in b:
            continue
        m = re.fullmatch(r"click(?:\+([\d.]+)s)?", b)
        assert m and a.get("restart") == "never", a.attrib
        taps = [tap_of[r] for r in pm[a].iter("rect") if r in tap_of]
        assert taps, a.attrib
        info.append((a, min(taps), float(m.group(1) or 0)))
    assert not [a for a in root.iter() if "click" in (a.get("begin") or "") and a not in {x[0] for x in info}]

    E = [0.0] * 11                                          # scene end per tap (boat legs and hit-area switches aside)
    for a, c, off in info:
        v = (a.get("values") or "").split(";")
        if len(v) >= 30 or a.get("values") == "%d 0" % HIDE:
            continue
        E[c] = max(E[c], off + float(a.get("dur").rstrip("s")))
    At = [AUTO_START]
    for c in range(1, 11):
        At.append(round(At[-1] + E[c - 1] + DWELL, 2))
    for a, c, off in info:
        a.set("begin", "%s;%gs" % (a.get("begin"), round(At[c] + off, 3)))
    print("auto-play: departures (s)", At, "\n           scene ends", [round(e, 2) for e in E],
          "\n           %d animations scheduled; big ship done at %.1f s" % (len(info), At[10] + E[10]))
    return At, E


# ---------------------------------------------------------------- images + packaging
def images(bg, cards):
    imgs = {}
    for sid, y, h in SEC:
        sl = bg[y:y + h]
        if sid == "ending":                      # 1926 tall (rows past the scroll end are clipped) so its size
            sl = np.concatenate([sl, np.repeat(sl[-1:], ENDING_H - sl.shape[0], 0)])   # is >1px from the cover's
        imgs["slice_" + sid] = Image.fromarray(sl)
    for name in ["boat", "bigship", "sail", "knoll", "sheep_big", "sheep_mid", "sheep_small", "trophy", "dragonlion", "giftbag",
                 "model", "wupeng", "emblem", "b_lcg", "b_ldt", "t_bb", "t_bbb", "t_a", "glow_warm", "glow_blue", "glow_big",
                 "ship_shadow", "boat_tag", "cover_tip", "sail_tip", "glow_gold", "orb", "glow_ship", "end_title", "end_year"] + \
                ["seal%d" % k for k in range(1, 10)]:
        imgs[name] = rec_img(name)
    imgs["certificate"] = Image.open(A("assets", "v5", "certificate.png"))
    imgs["bridge"] = Image.open(A("assets", "v5", "zhongshan_bridge.png"))
    imgs["cover_auto"] = Image.open(A("assets", "v8", "cover_auto.png"))
    for c in cards:
        imgs[c["img"]] = Image.open(A("assets", "v5", c["img"] + ".png"))
    return imgs


def check_sizes(imgs):
    sizes = {}
    for n, im in imgs.items():
        sizes.setdefault(im.size, []).append(n)
    dup = {k: v for k, v in sizes.items() if len(v) > 1}
    assert not dup, dup
    keys = sorted(sizes)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1:
                raise AssertionError("sizes too close: %s %s %s %s" % (a, sizes[a], b, sizes[b]))


def save_images(imgs, used):
    d = os.path.join(OUT, "图床图片")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    files = {}
    for i, name in enumerate(sorted(used), start=1):
        im = imgs[name]
        if name.startswith("slice_"):
            fn = "%02d_%s.jpg" % (i, name)
            im.convert("RGB").save(os.path.join(d, fn), quality=86, optimize=True, progressive=True)
        elif im.mode in ("RGBA", "LA", "P"):
            fn = "%02d_%s.png" % (i, name)
            im.save(os.path.join(d, fn), optimize=True)
        else:
            fn = "%02d_%s.jpg" % (i, name)
            im.convert("RGB").save(os.path.join(d, fn), quality=88, optimize=True)
        files[name] = fn
    return files


def main():
    os.makedirs(OUT, exist_ok=True)
    cards = json.load(open(A("content", "cards_v5.json")))
    bg = background()
    np.save(A("work", "bg_%s.npy" % VER), bg)
    Image.fromarray(bg).save(A("dist", "full_scroll_%s_bg.png" % VER))
    tpl = build_template(cards)
    used = sorted(set(re.findall(r"__IMG:([A-Za-z0-9_]+)__", tpl)))
    imgs = images(bg, cards)
    missing = [u for u in used if u not in imgs]
    assert not missing, missing
    imgs = {k: v for k, v in imgs.items() if k in used}
    check_sizes(imgs)
    files = save_images(imgs, used)
    open(A("content", "template_%s.html" % VER), "w", encoding="utf-8").write(tpl)
    import v5_pack
    v5_pack.pack(tpl, {n: imgs[n].size for n in used}, files, OUT, VER, key_ver=IMG_VER)
    tot = sum(os.path.getsize(os.path.join(OUT, "图床图片", f)) for f in files.values())
    print("images", len(files), "total %.1f MB" % (tot / 1e6), "max %d KB" % (max(os.path.getsize(os.path.join(OUT, "图床图片", f)) for f in files.values()) // 1024),
          "template %.1f KB" % (len(tpl.encode()) / 1024))


if __name__ == "__main__":
    main()
