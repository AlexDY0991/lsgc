# python3 tools/contact.py <渲染目录> <out.jpg> <列数> <单格宽> [镜头:格,格 …]  按 map.json 拼样片，左上角标镜头和格号
import sys, json, os
from PIL import Image, ImageDraw
d, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); m = json.load(open(d + '/map.json')); F = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/../src/film.json'))
want = [(a.split(':')[0], [int(x) for x in a.split(':')[1].split(',')] if ':' in a else None) for a in sys.argv[5:]] or [(s, None) for s, _ in F['shots']]
it = [(s, k, m[s][k]) for s, ks in want if s in m for k in (ks if ks is not None else range(len(m[s]))) if k < len(m[s]) and m[s][k] and os.path.exists(d + '/' + m[s][k])]
h = w * 9 // 16; S = Image.new('RGB', (cols * w, -(-len(it) // cols) * h))
for i, (s, k, f) in enumerate(it):
    im = Image.open(d + '/' + f).convert('RGB').resize((w, h), Image.LANCZOS); g = ImageDraw.Draw(im); g.rectangle([0, 0, 70, 13], fill=(0, 0, 0)); g.text((3, 1), f'{s} {k}', fill=(255, 255, 0)); S.paste(im, (i % cols * w, i // cols * h))
S.save(out, quality=90); print(len(it), S.size)
