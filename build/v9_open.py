"""v9 opening pages and the paper below the ending, as background rows (numpy RGB, 1080 wide).

  page 1  年终特辑 cover: CHRONICLE OF EVENTS / 年终特辑 / 丽尚国潮 / - 2026 - over the cover picture
          (assets/v9/p1_base.png once 即梦 has redrawn it in the scroll's style; until then the client's picture,
          warmed, as a stand-in), fading into paper at the bottom
  page 2  让世界听见东方之潮 + 东方之潮 + the preface on warm paper, fading into the old cover's canal (rows 860+),
          where the boat waits; it runs straight on into x1
  end2    paper below the ending for the closing words (those are animated overlays, not painted here)
"""
import sys, os, glob
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import A
import numpy as np, cv2
from PIL import Image

H1 = 2250                 # page 1 height
P2_TOP = 1760             # page 2: paper rows above the canal scene
SCENE_Y0 = 860            # first old-cover row used (below the old title and its subtitle)
OLD_X1 = 1920             # old x1 start: page 2 ends here (2 rows of overlap like the old cover slice)
DY = H1 + P2_TOP + (OLD_X1 - SCENE_Y0) - OLD_X1        # how far everything from x1 on moves down
H2 = P2_TOP + (OLD_X1 - SCENE_Y0) + 2
E_EXT = 1330              # paper rows below the old ending
PAPER = np.array([240, 233, 222], np.float32)
V9 = A("assets", "v9")


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def paper(h, seed):
    """Warm paper with a faint fibre texture (keeps big flat areas from banding in the JPEG)."""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 4 + 1, 270)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 1.2), (1080, h), interpolation=cv2.INTER_CUBIC)
    fib = cv2.GaussianBlur(rng.normal(0, 1, (h, 1080)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.7)
    out = PAPER[None, None, :] + (n * 2.2 + fib * 3.0)[..., None]
    return out


def put(canvas, im, x, y):
    """Alpha-composite an RGBA PIL image onto a float RGB canvas at (x, y)."""
    a = np.array(im.convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]
    y0, x0 = max(0, -y), max(0, -x)
    y1, x1 = min(h, canvas.shape[0] - y), min(w, canvas.shape[1] - x)
    a = a[y0:y1, x0:x1]
    al = a[..., 3:] / 255
    reg = canvas[y + y0:y + y1, x + x0:x + x1]
    canvas[y + y0:y + y1, x + x0:x + x1] = reg * (1 - al) + a[..., :3] * al


def centred(canvas, name, y):
    im = Image.open(os.path.join(V9, name + ".png"))
    put(canvas, im, (1080 - im.width) // 2, y)
    return y + im.height


def warm(rgb):
    """Stand-in grade for the client's cover picture: less saturated, warmer, a little haze."""
    f = rgb.astype(np.float32)
    lum = f @ np.array([0.299, 0.587, 0.114], np.float32)
    f = lum[..., None] + (f - lum[..., None]) * 0.62
    f *= np.array([1.05, 1.0, 0.9], np.float32)
    return f * 0.82 + np.array([238, 228, 214], np.float32) * 0.18


def page1():
    base_p = os.path.join(V9, "p1_base.png")
    if os.path.exists(base_p):
        base = np.array(Image.open(base_p).convert("RGB").resize((1080, 1920), Image.LANCZOS)).astype(np.float32)
    else:
        src = glob.glob(A("inbox_open2_*", "开头2页", "第一页", "第一页底图.png"))[0]
        base = warm(np.array(Image.open(src).convert("RGB").resize((1080, 1920), Image.LANCZOS)))
    top = H1 - 1920
    c = np.zeros((H1, 1080, 3), np.float32)
    c[top:] = base
    sky = cv2.resize(base[:120], (1080, top + 120), interpolation=cv2.INTER_CUBIC)   # sky carried up for the title
    w = smooth((np.arange(top + 120) - top) / 120.0)[:, None, None]
    c[:top + 120] = sky * (1 - w) + c[:top + 120] * w
    fade = 380                                                                       # into page 2's paper
    t = smooth((np.arange(fade) / (fade - 1)))[:, None, None]
    c[H1 - fade:] = c[H1 - fade:] * (1 - t) + paper(fade, 1) * t
    y = centred(c, "en_1", 108)
    y = centred(c, "en_2", y + 12)
    y = centred(c, "nianzhong", y + 20)
    y = centred(c, "logo_word", y + 26)
    centred(c, "y2026", y + 22)
    return c


def page2(old_bg, bake_preface=False):
    """Returns the page and the preface's top y (the preface itself is a crisp PNG overlay unless bake_preface)."""
    c = paper(H2, 2)
    scene = old_bg[SCENE_Y0:OLD_X1 + 2].astype(np.float32)
    ramp = 300
    a = np.ones((scene.shape[0], 1, 1), np.float32)
    a[:ramp, 0, 0] = smooth(np.arange(ramp) / (ramp - 1))
    c[P2_TOP:] = c[P2_TOP:] * (1 - a) + scene * a
    y = centred(c, "rang_title", 200)
    y = centred(c, "label_dfzc", y + 34)
    if bake_preface:
        centred(c, "preface", y + 52)
    return c, y + 52


def end2(old_bg):
    c = paper(E_EXT, 3)
    last = old_bg[-1].astype(np.float32)
    t = smooth(np.arange(240) / 239.0)[:, None, None]
    c[:240] = last[None] * (1 - t) + c[:240] * t
    return c


def assemble(old_bg):
    """Preview only: the whole v9 background with the preface baked in."""
    p1, (p2, _), e2 = page1(), page2(old_bg, bake_preface=True), end2(old_bg)
    new = np.concatenate([p1, p2[:-2], old_bg[OLD_X1:].astype(np.float32), e2]).clip(0, 255).astype(np.uint8)
    assert new.shape[0] == old_bg.shape[0] + DY + E_EXT, (new.shape, DY)
    return new


if __name__ == "__main__":
    bg = np.load(A("work", "bg_v8.npy"))
    new = assemble(bg)
    Image.fromarray(new[:H1 + H2]).resize((540, (H1 + H2) // 2)).save("/tmp/claude-0/s/618446454988/scratchpad/open2/opening.jpg", quality=86)
    print("DY", DY, "H2", H2, new.shape)
