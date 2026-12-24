# 官方小丽原图 → 分层（头 / 身 / 左右帽翅）+ 高度图。五官、服饰全部为原图像素。
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
src = Image.open(sys.argv[1]).convert('RGBA'); a = np.asarray(src).astype(np.float32).copy(); H, W = a.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
al = a[..., 3] / 255
# 去掉原图自带的投影：只保留不透明主体
solid = al > 0.55; lab, n = nd.label(solid); sz = nd.sum(solid, lab, range(1, n + 1)); body = lab == (1 + int(np.argmax(sz)))
keep = nd.binary_dilation(body, iterations=2); al = np.where(keep, al, 0)
# 去白边：边缘颜色从内部外扩
inner = nd.binary_erosion(body, iterations=3); idx = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True); rgb = a[..., :3][idx[0], idx[1]]
rgb = np.where(inner[..., None], a[..., :3], rgb); al = nd.gaussian_filter(body.astype(np.float32), 1.7)  # 平滑轮廓锯齿
al = np.clip((al - 0.42) / 0.38, 0, 1); al = al * al * (3 - 2 * al)
S = 2  # 2x 放大后再用，近景更细
ss = lambda v, lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
def up(z): return np.asarray(Image.fromarray(z.astype(np.float32)).resize((W * S, H * S), Image.LANCZOS))
def save(name, mask, colour=None):
    c = rgb if colour is None else colour; o = np.dstack([np.clip(up(c[..., i]), 0, 255) for i in range(3)] + [np.clip(up(al * mask if colour is None else mask), 0, 1) * 255]).astype(np.uint8)
    Image.fromarray(o).save(f'assets/{name}.png')
wl = (xx < 290) & (yy > 340) & (yy < 430) & (xx < 284 + 0 * yy); wr = (xx > 742) & (yy > 340) & (yy < 430)
head = ((yy < 551) | ((yy < 578) & ((xx < 402) | (xx > 632)))) & ~wl & ~wr
bod = ~head & ~wl & ~wr
soft = lambda m: nd.gaussian_filter(m.astype(np.float32), 0.7)
save('xl_head', soft(head))
# 身体层：下巴后面补一段脖子 / 领口，头转动时不露缝
c = rgb.copy(); m = al * soft(bod); im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); d.polygon([(486, 490), (542, 490), (546, 566), (482, 566)], fill=255); neck = nd.gaussian_filter(np.asarray(im) / 255., 1.0); nk = neck * (1 - m); c = c * (1 - nk[..., None]) + np.array([205, 150, 126]) * nk[..., None]; save('xl_body', np.maximum(m, neck), c)
# 帽翅：向内延长一截，藏在花后面
for nm, s, x0, x1 in (('xl_wingL', wl, 283, 345), ('xl_wingR', wr, 690, 743)):
    c = rgb.copy(); m = al * soft(s); im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); d.rectangle([x0 - 2, 361, x1 + 2, 408], fill=255); e = nd.gaussian_filter(np.asarray(im) / 255., 0.8); k = e * (1 - m); c = c * (1 - k[..., None]) + np.array([30, 30, 29]) * k[..., None]; save(nm, np.maximum(m, e), c)
# 眨眼层：眼区用周围肤色平滑补全，再画上闭眼线
P = lambda vx, vy: (300 + vx * 0.3583, 300 + (vy - 426) * 0.3583)
E = lambda vx, vy, rx, ry: ((xx - P(vx, vy)[0]) / (rx * .3583)) ** 2 + ((yy - P(vx, vy)[1]) / (ry * .3583)) ** 2 < 1
eyes = E(384, 806, 126, 108) | E(815, 810, 118, 108); hair = (rgb.max(2) < 110) & (yy < P(0, 722)[1]); mask = eyes & ~hair; ok = body & ~eyes & ~hair & (rgb.min(2) > 120)
o = rgb.copy(); i2 = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); o = np.where(mask[..., None], rgb[i2[0], i2[1]], o)
w = np.s_[340:500, 360:660]; q = o[w].copy(); mq = mask[w][..., None]
for _ in range(1200): q = np.where(mq, (np.roll(q, 1, 0) + np.roll(q, -1, 0) + np.roll(q, 1, 1) + np.roll(q, -1, 1)) / 4, q)
o[w] = q
big = Image.fromarray(np.dstack([np.clip(up(o[..., i]), 0, 255) for i in range(3)]).astype(np.uint8)); d = ImageDraw.Draw(big)
for vx, s in ((395, -1), (806, 1)):
    x, y = [v * S for v in P(vx, 838)]; pts = [(x + t * 27 * S, y + (1 - t * t) * 9 * S) for t in np.linspace(-1, 1, 40)]; d.line(pts, fill=(62, 34, 32), width=int(3.4 * S), joint='curve'); ex, ey = pts[-1] if s > 0 else pts[0]; d.line([(ex, ey), (ex + s * 9 * S, ey - 1 * S)], fill=(62, 34, 32), width=int(2.6 * S))
big = np.asarray(big.filter(ImageFilter.GaussianBlur(0.8))); em = nd.gaussian_filter(up((eyes & ~hair).astype(np.float32)), 5); em = np.clip(em * 1.6, 0, 1); Image.fromarray(np.dstack([big, (em * 255).astype(np.uint8)])).save('assets/xl_blink.png')
# 高度图（鼓起来的浮雕）
def relief(m, D): dt = nd.distance_transform_edt(m); u = np.clip(dt / D, 0, 1); return np.sqrt(1 - (1 - u) ** 2)
hh = relief(body & head, 170) * 1.0; bb = relief(body & bod, 90) * 0.6
for nm, z in (('head', hh), ('body', bb)): Image.fromarray((nd.gaussian_filter(z, 7) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.LANCZOS).save(f'assets/xl_h_{nm}.png')
print('ok', W, H)
