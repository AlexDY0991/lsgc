import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
sr, x = wavfile.read(sys.argv[1]); x = x.astype(float) / 32768; m = x.mean(1); B = [sosfilt(butter(4, 150 / 24000, output='sos'), m), sosfilt(butter(4, [150 / 24000, 4000 / 24000], 'band', output='sos'), m), sosfilt(butter(4, 4000 / 24000, 'high', output='sos'), m)]
db = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9); print('sec rms low mid high')
for s in range(int(len(m) / sr)): print(s, *['%6.1f' % db(q[s * sr:(s + 1) * sr]) for q in [m] + B])
print('peak', np.abs(x).max(), 'clip', (np.abs(x) > 0.995).sum(), 'L/R corr', np.corrcoef(x[:, 0], x[:, 1])[0, 1].round(2), 'pre-zero', round(db(m[int(21.92 * sr):int(21.985 * sr)]), 1), 'post', round(db(m[int(22.0 * sr):int(22.2 * sr)]), 1))
