import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
F, OUT = sys.argv[1], sys.argv[2]
def load(n):
    x, sr = sf.read(F + '/' + n); return (x.mean(1) if x.ndim > 1 else x), sr
def hp(x, sr, f): return sosfiltfilt(butter(4, f, 'hp', fs=sr, output='sos'), x)
def loop(seg, sr, xf):
    n = int(xf * sr); body = seg[:-n].copy(); tail = seg[-n:]
    w = np.linspace(0, 1, n); body[:n] = body[:n] * w + tail * (1 - w)
    return body
def join(a, b, sr, xf):
    n = int(xf * sr); w = np.linspace(0, 1, n)
    return np.concatenate([a[:-n], a[-n:] * (1 - w) + b[:n] * w, b[n:]])
def norm(x, pk=0.89): return x / np.max(np.abs(x)) * pk
def save(name, x, sr):
    sf.write(OUT + '/' + name + '.wav', norm(x).astype(np.float32), sr, subtype='PCM_16'); print(name, len(x) / sr)

# drive motor: two steady sections of the electric stacker joined, then looped
x, sr = load('877386_9250976.mp3'); x = hp(x, sr, 70)
a = x[int(0.30 * sr):int(1.00 * sr)]; b = x[int(10.62 * sr):int(11.15 * sr)]
b = b * np.sqrt((a**2).mean() / (b**2).mean())
save('SW_MotorLoop', loop(join(a, b, sr, 0.08), sr, 0.08), sr)

# hydraulic pump: steady part of the electric lift recording
x, sr = load('460770_5804919.mp3'); x = hp(x, sr, 60)
save('SW_HydraulicLoop', loop(x[int(1.0 * sr):int(4.2 * sr)], sr, 0.2), sr)

# reverse beep: isolate the beep harmonics from the site ambience
x, sr = load('221927_2737063.mp3')
X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); m = np.zeros_like(f)
for h in (1186, 2372, 3557, 4745): m += np.exp(-0.5 * ((f - h) / 18.0) ** 2)
y = np.fft.irfft(X * m, len(x))
k = int(0.02 * sr); env = np.convolve(np.abs(y), np.ones(k) / k, 'same')
e = env[int(0.2*sr):int(12*sr)] - env[int(0.2*sr):int(12*sr)].mean()
lags = np.arange(int(0.8 * sr), int(1.2 * sr))
ac = [np.dot(e[:-L], e[L:]) for L in lags[::10]]
period = lags[::10][int(np.argmax(ac))]
# start just before the 2nd beep onset
thr = env.max() * 0.4; idx = np.where(env[int(0.9*sr):] > thr)[0][0] + int(0.9*sr)
s0 = idx - int(0.06 * sr)
seg = y[s0:s0 + period * 4].copy(); ev = env[s0:s0 + period * 4]
lo, hi = np.percentile(ev, 15), np.percentile(ev, 85); g = (ev > (lo + hi) / 2).astype(float)
r = int(0.012 * sr); g = np.convolve(g, np.ones(r) / r, 'same'); seg *= g
print('beep period', period / sr, 'start', s0/sr)
save('SW_ReverseBeep', seg, sr)
