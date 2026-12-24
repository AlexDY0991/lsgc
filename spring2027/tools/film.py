#!/usr/bin/env python3
"""胶片调色：python3 tools/film.py 输入.png 输出.png [种子]  褪色彩色胶片 + 光晕 + 颗粒 + 灰尘 + 片门圆角"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as G, zoom
src, dst, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 7
im = Image.open(src).convert('RGB'); x = np.asarray(im, np.float32) / 255; h, w = x.shape[:2]; s = w / 1920; rng = np.random.default_rng(seed)
lin = x ** 2.2
hot = np.clip(lin.max(2) - 0.62, 0, 1); hal = G(hot, 16 * s)[..., None] * np.array([1.0, 0.36, 0.12]) * 1.0 + G(hot, 46 * s)[..., None] * np.array([1.0, 0.5, 0.22]) * 0.55   # 片基光晕
x = np.clip(lin + hal, 0, 4) ** (1 / 2.2)
x = np.stack([G(x[..., c], 0.55 * s + 0.12) for c in range(3)], 2)                                                              # 老镜头略软
l = (x * [0.299, 0.587, 0.114]).sum(2, keepdims=True); x = l + (x - l) * 0.98
x = np.clip(x, 0, 1.25); x = x + 0.10 * (x - 0.42) * (1 - np.abs(2 * np.clip(x, 0, 1) - 1) ** 2) * 2.2                             # S 曲线
x = 1 - np.exp(-x * 1.9); x = x / (1 - np.exp(-1.9)); x = 0.985 * x ** 1.58                                                       # 高光肩部
l = np.clip((x * [0.299, 0.587, 0.114]).sum(2, keepdims=True), 0, 1)
x = x + (1 - l) ** 2.2 * np.array([0.022, 0.044, 0.046]) + l ** 1.6 * np.array([0.012, -0.004, -0.05])                            # 阴影偏青、亮部奶黄
yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx / w - 0.5) * 1.05, (yy / h - 0.5) * 0.92); x *= (1 - 0.5 * np.clip((r - 0.3) / 0.42, 0, 1) ** 1.7)[..., None]
n = np.stack([G(rng.standard_normal((h, w)).astype(np.float32), 0.75 * s + 0.1) for _ in range(3)], 2); n /= n.std(); mono = n.mean(2, keepdims=True) / n.mean(2).std(); x += (0.7 * mono + 0.5 * n) * 0.024 * (1.15 - 0.75 * l)   # 颗粒
x = np.clip(x, 0, 1); o = Image.fromarray((x * 255 + 0.5).astype(np.uint8))
d = Image.new('L', (w * 2, h * 2), 0); q = ImageDraw.Draw(d)
for _ in range(9): cx, cy, rr = rng.random() * w * 2, rng.random() * h * 2, (1 + rng.random() * 2.2) * s * 2; q.ellipse([cx - rr, cy - rr * 0.7, cx + rr, cy + rr * 0.7], fill=int(90 + rng.random() * 110))
px, py, a = rng.random() * w * 2, rng.random() * h * 0.5, rng.random() * 6; pts = []
for _ in range(26): pts.append((px, py)); a += rng.normal() * 0.35; px += np.cos(a) * 5 * s; py += np.sin(a) * 5 * s
q.line(pts, fill=110, width=max(1, int(2 * s))); d = d.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5 * s)); o = Image.composite(Image.new('RGB', (w, h), (238, 228, 205)), o, d)
m = Image.new('L', (w * 2, h * 2), 0); ImageDraw.Draw(m).rounded_rectangle([8 * s, 8 * s, w * 2 - 8 * s, h * 2 - 8 * s], 44 * s, fill=255); m = m.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.4 * s)); Image.composite(o, Image.new('RGB', (w, h), (10, 8, 7)), m).save(dst, quality=95)
