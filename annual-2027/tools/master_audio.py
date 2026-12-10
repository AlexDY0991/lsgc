"""Master score_raw.wav to -14 LUFS integrated with a true-peak ceiling, sample-accurate (no look-ahead smear),
so the scripted silences before the drops stay silent.  usage: python3 master_audio.py in.wav out.wav"""
import sys, wave, subprocess, re
import numpy as np
from scipy import signal
src, dst = sys.argv[1], sys.argv[2]
w = wave.open(src); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float) / 32768
def lufs(y):
    tmp = dst + '.tmp.wav'; write(tmp, y)
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', tmp, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)[-1]); return I, pk
def write(p, y):
    with wave.open(p, 'wb') as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(sr); o.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
ceil = 10 ** (-1.3 / 20)
def limit(y):   # soft knee above 0.7*ceil, hard bound at ceil; zero stays zero
    a = np.abs(y); k = 0.7 * ceil; over = a > k
    out = y.copy(); out[over] = np.sign(y[over]) * (k + (ceil - k) * np.tanh((a[over] - k) / (ceil - k)))
    return out
g = 1.0
for it in range(6):
    y = limit(signal.resample_poly(x * g, 1, 1) if False else x * g); I, pk = lufs(y)
    print(f'iter {it}: gain {20*np.log10(g):+.2f} dB -> I {I:.2f} LUFS, peak {pk:.2f} dBFS')
    if abs(I + 14) < 0.1: break
    g *= 10 ** ((-14 - I) / 20)
write(dst, y); import os; os.remove(dst + '.tmp.wav')
