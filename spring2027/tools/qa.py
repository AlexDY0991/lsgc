# python3 tools/qa.py <成片.mp4> <检查图目录>  从编码后的文件查：时长、帧数、黑帧、死帧、镜头切点、响度，并抽每个镜头的头中尾
import sys, os, json, subprocess, numpy as np
f, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); F = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/../src/film.json')); sh = lambda c: subprocess.run(c, capture_output=True, text=True)
print(sh(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,profile,width,height,r_frame_rate,nb_frames,duration,bit_rate,color_space', '-of', 'compact', f]).stdout)
w, h = 192, 108; raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; a = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32); d = np.abs(np.diff(a, axis=0)).mean((1, 2, 3)); m = a.mean((1, 2, 3))
cuts, t = [], 0
for s, n in F['shots']: t += n; cuts.append((t * 2, s))
exp = {c for c, _ in cuts[:-1]}; big = [i + 1 for i in range(len(d)) if d[i] > 18]
print('帧数', len(a), '应为', t * 2, '| 黑帧', int((m < 8).sum()), '| 完全相同的相邻帧', int((d < .02).sum())); print('切点变化量', {s: round(float(d[c - 1]), 1) for c, s in cuts[:-1]}); print('非切点的大跳变（帧号）', [i for i in big if i not in exp])
o = sh(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr; o = o[o.rfind('Summary'):]; print(' '.join(x.strip() for x in o.splitlines() if 'I:' in x or 'Peak:' in x)); t = 0; fr = []
for s, n in F['shots']: fr += [t * 2 + 1, (t + n // 2) * 2, (t + n) * 2 - 2]; t += n
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-vf', "select='" + '+'.join(f'eq(n\\,{i})' for i in fr) + "',scale=480:-1,tile=6x7", '-fps_mode', 'vfr', '-frames:v', '1', out + '/sheet.jpg']); print('检查图', out + '/sheet.jpg')
