# 70 年代胶片后期 + 剪辑：读 map.json，把每一格渲染图配上“每帧都不一样”的颗粒、片门抖动、闪烁和灰尘，叠字幕，直接编码。
# python3 tools/film.py <渲染目录> <输出.mp4> [--wav mix.wav] [--h 1080] [--crf 16] [--jobs 4] [--still 镜头:格 out.jpg]
import sys, os, json, subprocess, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
D = A[1]; H = int(opt('--h', 1080)); W = H * 16 // 9; K = H / 1080; F = json.load(open(HERE + '/../src/film.json')); M = json.load(open(D + '/map.json')) if os.path.exists(D + '/map.json') else {}
rs = lambda s: np.random.default_rng(s)
def noise(r, sig, sh=(H, W)):   # 低分辨率生成再放大：快，颗粒团更像胶片
    n = gaussian_filter(r.standard_normal(sh).astype(np.float32), sig); return n / n.std()
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u = (xx / W - .5) * 2; v = (yy / H - .5) * 2
VIG = 1 - .5 * np.clip((np.hypot(u / 2 * 1.05, v / 2 * .92) - .3) / .42, 0, 1) ** 1.7
def gate():   # 圆角片门
    r, m = 26 * K, 7 * K; dx = np.maximum(np.abs(xx - W / 2) - (W / 2 - m - r), 0); dy = np.maximum(np.abs(yy - H / 2) - (H / 2 - m - r), 0); return np.clip((r - np.hypot(dx, dy)) / (2.2 * K) + .5, 0, 1).astype(np.float32)
GATE = gate(); GR = None
def init():
    global GR; r = rs(5); GR = []
    for _ in range(4): n = np.stack([noise(r, .75 * K + .1) for _ in range(3)], 2); m = n.mean(2, keepdims=True); GR.append((.7 * m / m.std() + .5 * n) * .024)
def soft(q, sig, f):   # 大半径模糊：缩小做，再双线性放大
    z = np.asarray(Image.fromarray(q).resize((W // f, H // f), Image.BOX)); return np.asarray(Image.fromarray(gaussian_filter(z, sig / f)).resize((W, H), Image.BILINEAR))
def base(path):   # 一格画面只调一次色：公式和定调图完全一致
    x = np.asarray(Image.open(path).convert('RGB').resize((W, H), Image.LANCZOS), np.float32) / 255; lin = x ** 2.2; hot = np.clip(lin.max(2) - .62, 0, 1).astype(np.float32)
    x = np.clip(lin + soft(hot, 16 * K, 4)[..., None] * np.array([1., .36, .12], np.float32) + soft(hot, 46 * K, 8)[..., None] * np.array([.55, .275, .121], np.float32), 0, 4) ** (1 / 2.2)
    x = np.stack([gaussian_filter(x[..., c], .55 * K + .12) for c in range(3)], 2); LM = np.array([.299, .587, .114], np.float32); l = (x @ LM)[..., None]; x = np.clip(l + (x - l) * .98, 0, 1.25)
    x = x + .22 * (x - .42) * (1 - np.abs(2 * np.clip(x, 0, 1) - 1) ** 2); x = (1 - np.exp(-x * 1.9)) / (1 - np.exp(-1.9)); x = .985 * np.clip(x, 0, None) ** 1.58; l = np.clip(x @ LM, 0, 1)[..., None]
    return (x + (1 - l) ** 2.2 * np.array([.022, .044, .046], np.float32) + l ** 1.6 * np.array([.012, -.004, -.05], np.float32)).astype(np.float32)
def sub_layer(i): m = np.asarray(Image.open(f'{D}/sub_{i}.png').convert('RGBA').resize((W, H)), np.float32) / 255; m = np.stack([gaussian_filter(m[..., c], .5 * K) for c in range(4)], 2); return m[..., :3], m[..., 3:]
def finish(b, sub, n):   # 每一帧都变的部分
    r = rs(1000 + n); a = b
    if sub is not None: a = a * (1 - sub[1]) + sub[0] * sub[1]
    t = n / 24; dx = int(round((.8 * np.sin(t * 5.1) + r.normal() * .55) * K)); dy = int(round((1.1 * np.sin(t * 3.7 + 1) + r.normal() * .8) * K))
    if dx or dy: a = np.roll(a, (dy, dx), (0, 1))
    fl = 1 + .010 * np.sin(t * 9.3) + r.normal() * .007; a = a * (VIG * fl)[..., None]; g = np.roll(GR[n % 4], (r.integers(0, H), r.integers(0, W)), (0, 1)); a = a + g * (1.15 - .75 * np.clip(a.mean(2, keepdims=True), 0, 1))
    for _ in range(r.poisson(.5)):   # 灰尘
        x, y, q = r.integers(20, W - 20), r.integers(20, H - 20), int(max(2, r.uniform(1.5, 4.5) * K)); c = .85 if r.random() < .6 else .06; Y, X = np.ogrid[-q:q + 1, -q:q + 1]; m = np.clip(1.2 - np.hypot(X * r.uniform(.6, 1.4), Y) / q, 0, 1)[..., None] * .7; y0, x0 = max(y - q, 0), max(x - q, 0); s = a[y0:y0 + 2 * q + 1, x0:x0 + 2 * q + 1]; m = m[:s.shape[0], :s.shape[1]]; s[:] = s * (1 - m) + c * m
    if r.random() < .035:   # 毛发
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); x, y, th = r.uniform(.1, .9) * W, r.uniform(.05, .95) * H, r.uniform(0, 6.28); pts = []
        for _ in range(26): pts.append((x, y)); th += r.normal() * .3; x += np.cos(th) * 6 * K; y += np.sin(th) * 6 * K
        d.line(pts, fill=170, width=max(1, int(1.6 * K))); m = np.asarray(im.filter(ImageFilter.GaussianBlur(.8 * K)), np.float32)[..., None] / 255; a = a * (1 - m) + .08 * m
    return (np.clip(a * GATE[..., None] + (1 - GATE[..., None]) * .035, 0, 1) * 255 + .5).astype(np.uint8)
def job(a): f, sub, ns = a; b = base(D + '/' + f); L = sub_layer(sub) if sub is not None else None; return [(n, finish(b, L, n).tobytes()) for n in ns]
def timeline():
    out = []
    for s, ln in F['shots']:
        for k in range(ln): sub = next((i for i, (q, a, b, t) in enumerate(F['subs']) if q == s and a <= k < b), None); out.append((M[s][k] if s in M and k < len(M[s]) else None, sub))
    return out
if __name__ == '__main__':
    if '--grade' in A: init(); Image.frombytes('RGB', (W, H), finish(base(A[1]), None, 7).tobytes()).save(A[2], quality=93); sys.exit()   # 单张调色：film.py 输入.png 输出.jpg --grade
    subprocess.run(['node', HERE + '/subs.mjs', D, str(H)], check=True)
    if '--still' in A:
        i = A.index('--still'); s, k = A[i + 1].split(':'); init(); f = M[s][int(k)]; sub = next((i for i, (q, a, b, t) in enumerate(F['subs']) if q == s and a <= int(k) < b), None); Image.frombytes('RGB', (W, H), job((f, sub, [int(k) * 7 + 3]))[0][1]).save(A[i + 2], quality=93); sys.exit()
    tl = timeline(); blank = Image.new('RGB', (W // 2, H // 2)); tasks = []
    if any(f is None for f, _ in tl): blank.save(D + '/none.png'); print('缺', sum(f is None for f, _ in tl), '格')
    for i, (f, s) in enumerate(tl):
        f = f if f and os.path.exists(D + '/' + f) else 'none.png'
        if tasks and tasks[-1][0] == f and tasks[-1][1] == s and len(tasks[-1][2]) < 12: tasks[-1][2].extend([i * 2, i * 2 + 1])
        else: tasks.append((f, s, [i * 2, i * 2 + 1]))
    dur = len(tl) / 12; wav = opt('--wav'); cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-'] + (['-i', wav] if wav else []) + ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-profile:v', 'high', '-preset', opt('--preset', 'medium'), '-crf', opt('--crf', '16'), '-maxrate', opt('--maxrate', '28M'), '-bufsize', '56M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'] + (['-c:a', 'aac', '-b:a', '256k', '-ar', '48000'] if wav else []) + ['-t', f'{dur}', '-movflags', '+faststart', A[2]]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); n = 0
    with Pool(int(opt('--jobs', 4)), init) as pool:
        for r in pool.imap(job, tasks):
            for m, buf in r: assert m == n; p.stdin.write(buf); n += 1
    p.stdin.close(); assert p.wait() == 0; print(n, '帧', dur, 's →', A[2])
