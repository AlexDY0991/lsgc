"""v10 closing words: the client's own copy (verbatim), in 汇迹正楷. Only the line breaks are mine; 「羊」's 羊 is set in
red to carry the 羊/扬 pun. Writes assets/v10/end2_l*.png."""
import sys, os
sys.path.insert(0, "/home/user/lishang-dashiji/build")
from recover_common import A
from PIL import Image, ImageDraw
import fonts_v9 as FT
import v9_text as T

OUT = A("assets", "v10")
COPY = "一岁九喜，足迹成卷；一脉国潮，薪火相传。这一年，我们以创新启新境，以同心聚万商，以坚守致远方。潮起丽尚，风正帆悬；2027，三阳开泰，「羊」帆起航，共赴新程！"
# (text, size, gap before); a [..] span is red
LINES = [
    ("一岁九喜，足迹成卷；", 56, 0),
    ("一脉国潮，薪火相传。", 56, 18),
    ("这一年，", 46, 70),
    ("我们以创新启新境，", 46, 20),
    ("以同心聚万商，", 46, 20),
    ("以坚守致远方。", 46, 20),
    ("潮起丽尚，风正帆悬；", 50, 70),
    ("2027，三阳开泰，", 50, 20),
    ("「[羊]」帆起航，共赴新程！", 50, 20),
]
assert "".join(t.replace("[", "").replace("]", "") for t, _, _ in LINES) == COPY


def mixed(text, size, extra_w=0, pad=(6, 4)):
    f = FT.font(size)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    segs, red = [], False
    for part in text.replace("]", "[").split("["):
        if part:
            segs.append((part, T.RED if red else T.INK))
        red = not red
    plain = "".join(s for s, _ in segs)
    l, t, r, b = FT.bbox(probe, (0, 0), plain, f)
    im = Image.new("RGBA", (r - l + 2 * pad[0] + extra_w, b - t + 2 * pad[1]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = pad[0] + extra_w // 2 - l
    for s, col in segs:
        FT.text(d, (x, pad[1] - t), s, f, col)
        x += FT.font(size).getlength(s)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for k, (text, size, gap) in enumerate(LINES):
        mixed(text, size, extra_w=2 * k).save(os.path.join(OUT, "end2_l%d.png" % k), optimize=True)
    print("v10 closing lines ->", OUT)


if __name__ == "__main__":
    main()
