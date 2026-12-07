# Generates all ForkliftSim sounds and music procedurally (no third-party samples).
#   python make_sounds.py            -> writes WAVs next to this script
# Loops are rendered so their ends join seamlessly (periodic noise, wrapped tails).
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)


def write(name, x, sr):
    x = np.asarray(x, dtype=np.float64)
    peak = np.max(np.abs(x)) or 1.0
    x = x / peak * 0.89
    wavfile.write(os.path.join(OUT, name + ".wav"), sr, (x * 32767).astype(np.int16))
    print("wrote", name, f"{x.shape[0] / sr:.2f}s")


def periodic_band_noise(n, sr, lo, hi, tilt=0.0):
    """Noise whose spectrum lives in [lo, hi] Hz and that loops perfectly over n samples."""
    spec = np.zeros(n // 2 + 1, dtype=complex)
    f = np.fft.rfftfreq(n, 1 / sr)
    band = (f >= lo) & (f <= hi)
    mag = np.where(band, 1.0, 0.0) * np.where(f > 0, (f / max(lo, 1)) ** -tilt, 0)
    spec[:] = mag * np.exp(1j * rng.uniform(0, 2 * np.pi, f.shape))
    x = np.fft.irfft(spec, n)
    return x / (np.max(np.abs(x)) + 1e-9)


# ---------------------------------------------------------------- SFX (mono, 44.1k)
SR = 44100


def motor_loop():
    # Cozy, toy-like electric drive hum for a relaxing low-poly game: soft rounded tone,
    # no harsh highs. All frequencies are multiples of 0.5 Hz -> seamless 2 s loop.
    dur = 2.0
    n = int(SR * dur)
    t = np.arange(n) / SR
    wob = 1.0 + 0.06 * np.sin(2 * np.pi * 4.0 * t)          # gentle wobble
    x = np.zeros(n)
    for f, a in [(132.0, 1.0), (264.0, 0.32), (396.0, 0.10), (528.0, 0.04)]:
        x += a * np.sin(2 * np.pi * f * t)
    x += 0.35 * np.sin(2 * np.pi * 66.0 * t)                 # soft sub for warmth
    x *= wob
    x += 0.12 * np.sin(2 * np.pi * 792.0 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.0 * t))  # faint sweet whine
    x += 0.10 * periodic_band_noise(n, SR, 60, 350, tilt=1.0)                              # soft tyre rumble
    return x


def bump():
    # Forklift hitting something: heavy low thud + steel clank + short rattle.
    dur = 1.2
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 95.0 * np.exp(-t * 3.0) + 45.0
    thud = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9.0)
    clank = sum(a * np.sin(2 * np.pi * fr * t) * np.exp(-t * d)
                for fr, a, d in [(412, 0.45, 9), (1133, 0.30, 14), (1871, 0.20, 18), (2797, 0.10, 25)])
    hit = rng.standard_normal(n) * np.exp(-t * 70.0) * 0.5
    rattle = rng.standard_normal(n) * np.exp(-t * 12.0) * (np.sin(2 * np.pi * 23 * t) > 0.3) * 0.08
    return thud * 1.0 + clank * 0.6 + hit + rattle


def hydraulic_loop():
    # Hydraulic pump: buzzy small DC motor + fluid whoosh.
    dur = 2.0
    n = int(SR * dur)
    t = np.arange(n) / SR
    f0 = 95.0
    x = np.zeros(n)
    for h in range(1, 16):
        x += (1.0 / h) * np.sin(2 * np.pi * f0 * h * t + h * 0.3) * np.exp(-h * 0.12)
    x *= 0.6 * (0.85 + 0.15 * np.sin(2 * np.pi * 12.0 * t))
    x += 0.45 * periodic_band_noise(n, SR, 250, 1800, tilt=0.4)
    return x


def reverse_beep():
    n = int(SR * 1.0)
    t = np.arange(n) / SR
    on = (t < 0.42).astype(float)
    ramp = np.minimum(1, np.minimum(t / 0.008, np.maximum(0, (0.42 - t) / 0.008)))
    tone = np.sin(2 * np.pi * 1150 * t) + 0.25 * np.sin(2 * np.pi * 3450 * t)
    return tone * on * ramp


def ui_click():
    n = int(SR * 0.09)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 90) + 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 60)
    return x


def ui_hover():
    n = int(SR * 0.06)
    t = np.arange(n) / SR
    return 0.5 * np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120)


def pallet_clunk():
    # wooden pallet settling on steel forks
    n = int(SR * 0.45)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
    knock = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in [(310, 38), (520, 45), (1150, 70)])
    clank = 0.25 * np.sin(2 * np.pi * 2350 * t) * np.exp(-t * 25)
    noise = rng.standard_normal(n) * np.exp(-t * 60) * 0.3
    return thump + 0.5 * knock + clank + noise


def bell(f, t, decay=2.5):
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t * 3)
            + 0.15 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6)) * np.exp(-t * decay)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def delivered_chime():
    n = int(SR * 1.4)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for i, m in enumerate([76, 83]):  # E5 -> B5
        s = int(i * 0.12 * SR)
        x[s:] += bell(mtof(m), t[: n - s], 3.0)
    return x


def complete_fanfare():
    n = int(SR * 3.2)
    t = np.arange(n) / SR
    x = np.zeros(n)
    notes = [(0.00, 72), (0.14, 76), (0.28, 79), (0.42, 84), (0.62, 84), (0.62, 88), (0.62, 79)]
    for st, m in notes:
        s = int(st * SR)
        x[s:] += bell(mtof(m), t[: n - s], 1.6 if st > 0.5 else 4.0)
    return x


# ---------------------------------------------------------------- music (stereo, 32k)
MSR = 32000


class Track:
    def __init__(self, seconds):
        self.n = int(seconds * MSR)
        self.buf = np.zeros(self.n)

    def add(self, start_s, sig):
        """Mix sig at start, wrapping anything past the end back to the beginning (seamless loop)."""
        s = int(start_s * MSR) % self.n
        idx = (np.arange(len(sig)) + s) % self.n
        np.add.at(self.buf, idx, sig)


def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * MSR), int(r * MSR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def pad(freqs, dur, bright=0.35):
    n = int((dur + 1.2) * MSR)
    t = np.arange(n) / MSR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.07, 0.0, 0.07):
            ff = f * 2 ** (det / 12)
            ph = rng.uniform(0, 2 * np.pi)
            for h in range(1, 9):
                x += np.sin(2 * np.pi * ff * h * t + ph * h) / h * np.exp(-h * (1 - bright) * 0.9)
    e = env(n, 0.6, 1.2)
    e[int(dur * MSR):] *= np.exp(-np.arange(n - int(dur * MSR)) / MSR * 3)
    return x * e / (len(freqs) * 3)


def epiano(f, dur):
    n = int((dur + 1.5) * MSR)
    t = np.arange(n) / MSR
    x = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2)
         + 0.2 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t * 18))
    x *= np.exp(-t * 1.6) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))
    return x * env(n, 0.003, 0.05)


def bass(f, dur):
    n = int((dur + 0.2) * MSR)
    t = np.arange(n) / MSR
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)
    return x * np.exp(-t * 1.2) * env(n, 0.005, 0.12)


def kick():
    n = int(0.45 * MSR)
    t = np.arange(n) / MSR
    f = 45 + 85 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / MSR) * np.exp(-t * 8)


def snare():
    n = int(0.3 * MSR)
    t = np.arange(n) / MSR
    nz = rng.standard_normal(n)
    nz = np.convolve(nz, np.ones(3) / 3, mode="same")
    return (0.6 * nz * np.exp(-t * 22) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30))


def hat(open_=False):
    n = int((0.25 if open_ else 0.06) * MSR)
    t = np.arange(n) / MSR
    nz = rng.standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(4) / 4, mode="same")  # crude high-pass
    return nz * np.exp(-t * (14 if open_ else 70))


def reverb(x, seconds=1.6, mix=0.25, seed=1):
    r = np.random.default_rng(seed)
    n = int(seconds * MSR)
    t = np.arange(n) / MSR
    ir = r.standard_normal(n) * np.exp(-t * 4.0 / seconds)
    ir = np.convolve(ir, np.ones(6) / 6, mode="same")  # darker tail
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(x, ir)
    out = wet[: len(x)].copy()
    tail = wet[len(x):]
    out[: len(tail)] += tail  # wrap tail for seamless loop
    return x * (1 - mix) + out * mix


def master(left, right):
    st = np.stack([left, right], axis=1)
    st /= np.max(np.abs(st)) + 1e-9
    st = np.tanh(st * 1.4) / np.tanh(1.4)
    return st


def write_stereo(name, st):
    wavfile.write(os.path.join(OUT, name + ".wav"), MSR, (st * 0.89 * 32767).astype(np.int16))
    print("wrote", name, f"{st.shape[0] / MSR:.2f}s")


def chord_notes(root, kind):
    iv = {"m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11], "maj": [0, 4, 7, 12], "6": [0, 4, 7, 9],
          "sus": [0, 5, 7, 10], "add9": [0, 4, 7, 14]}[kind]
    return [root + i for i in iv]


def music_game():
    # chill warehouse groove, 92 BPM, 16 bars
    bpm = 92
    beat = 60 / bpm
    bar = 4 * beat
    prog = [(57, "m7"), (53, "maj7"), (48, "add9"), (55, "6")] * 4  # Am7 Fmaj7 Cadd9 G6
    total = bar * len(prog)
    pads, keys, bs, drums = Track(total), Track(total), Track(total), Track(total)
    for i, (root, kind) in enumerate(prog):
        t0 = i * bar
        notes = chord_notes(root, kind)
        pads.add(t0, pad([mtof(m) for m in notes], bar, 0.3) * 0.55)
        # bass: root on 1, fifth on the "and" of 3
        bs.add(t0, bass(mtof(root - 12), beat * 2.5) * 0.9)
        bs.add(t0 + 2.5 * beat, bass(mtof(root - 5), beat * 1.2) * 0.6)
        # e-piano arpeggio from bar 5 on
        if i >= 4:
            pattern = [0, 2, 1, 3, 2, 1, 3, 2]
            for k, p in enumerate(pattern):
                m = notes[p] + 12
                vel = 0.35 if k % 2 else 0.5
                keys.add(t0 + k * beat / 2, epiano(mtof(m), beat / 2) * vel)
        # drums from bar 3 on (lazy lo-fi swing)
        if i >= 2:
            for k in range(8):
                sw = (beat / 2) * (0.58 if k % 2 else 0.0) + (beat / 2) * (k - k % 2)
                drums.add(t0 + sw, hat(open_=(k == 7)) * (0.18 if k % 2 else 0.25))
            drums.add(t0, kick() * 0.9)
            drums.add(t0 + 2.5 * beat, kick() * 0.6)
            drums.add(t0 + beat, snare() * 0.4)
            drums.add(t0 + 3 * beat, snare() * 0.4)
    mixL = reverb(pads.buf, 2.2, 0.45, 1) + reverb(keys.buf, 1.4, 0.35, 2) * 0.9 + bs.buf * 0.8 + drums.buf
    mixR = reverb(pads.buf, 2.2, 0.45, 3) + reverb(keys.buf, 1.4, 0.35, 4) * 0.9 + bs.buf * 0.8 + drums.buf
    write_stereo("SW_MusicGame", master(mixL, mixR))


def music_menu():
    # calm, spacious menu theme, 70 BPM, 8 bars
    bpm = 70
    beat = 60 / bpm
    bar = 4 * beat
    prog = [(48, "maj7"), (45, "m7"), (41, "maj7"), (43, "sus"), (48, "maj7"), (45, "m7"), (41, "maj7"), (43, "6")]
    melody = [(0, 76), (1.5, 79), (3, 74), (4, 72), (6, 76), (7, 77), (8, 79), (10, 76), (12, 74),
              (14, 72), (16, 76), (17.5, 79), (19, 81), (20, 79), (22, 76), (24, 77), (26, 76), (28, 74), (30, 72)]
    total = bar * len(prog)
    pads, mel, bs = Track(total), Track(total), Track(total)
    for i, (root, kind) in enumerate(prog):
        t0 = i * bar
        pads.add(t0, pad([mtof(m + 12) for m in chord_notes(root, kind)], bar, 0.2) * 0.6)
        bs.add(t0, bass(mtof(root - 12), bar * 0.9) * 0.5)
    for b, m in melody:
        mel.add(b * beat, epiano(mtof(m), beat) * 0.35)
    mixL = reverb(pads.buf, 3.0, 0.55, 5) + reverb(mel.buf, 2.4, 0.5, 6) + bs.buf * 0.7
    mixR = reverb(pads.buf, 3.0, 0.55, 7) + reverb(mel.buf, 2.4, 0.5, 8) + bs.buf * 0.7
    write_stereo("SW_MusicMenu", master(mixL, mixR))


if __name__ == "__main__":
    write("SW_MotorLoop", motor_loop(), SR)
    write("SW_Bump", bump(), SR)
    write("SW_HydraulicLoop", hydraulic_loop(), SR)
    write("SW_ReverseBeep", reverse_beep(), SR)
    write("SW_UIClick", ui_click(), SR)
    write("SW_UIHover", ui_hover(), SR)
    write("SW_PalletClunk", pallet_clunk(), SR)
    write("SW_Delivered", delivered_chime(), SR)
    write("SW_Complete", complete_fanfare(), SR)
    music_menu()
    music_game()
