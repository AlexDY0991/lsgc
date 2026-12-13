"""v9: every piece of text in the scroll is set in 汇迹正楷 (CooperZhengKai v2.001, SIL OFL 1.1, free for commercial
use; see assets/fonts/CooperZhengKai_OFL.txt). The font has one weight, so the old Noto weights map to a light
stroke of the same colour; use text()/bbox() so the stroke is drawn and measured."""
import sys
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import A
from PIL import ImageFont

KAI = A("assets", "fonts", "CooperZhengKai-2.001.ttf")
STROKE = {"ExtraLight": 0, "Light": 0, "Regular": 0, "Medium": 0, "SemiBold": 0.012, "Bold": 0.016,
          "ExtraBold": 0.022, "Black": 0.026}


def font(size, w="Regular"):
    if isinstance(w, bytes):
        w = w.decode()
    f = ImageFont.truetype(KAI, int(round(size)))
    f.stroke = int(round(size * STROKE.get(w, 0)))
    return f


def bbox(d, xy, text, f, **kw):
    return d.textbbox(xy, text, font=f, stroke_width=getattr(f, "stroke", 0), **kw)


def text(d, xy, s, f, fill, **kw):
    sw = getattr(f, "stroke", 0)
    d.text(xy, s, font=f, fill=fill, stroke_width=sw, stroke_fill=fill if sw else None, **kw)
