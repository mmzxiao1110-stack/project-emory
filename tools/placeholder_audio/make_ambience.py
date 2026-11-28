"""Synthesises the placeholder ambience and footstep sounds (no recordings needed).

Run from the repo root:  python tools/placeholder_audio/make_ambience.py
Needs numpy and scipy. Writes WAV files into assets/audio/ambience and assets/audio/sfx.

Everything outside is filtered and given a little echo so it sounds like it's coming
through a closed window. These are stand-ins; swap in real recordings any time by
replacing the files (keep the names) or pointing the RoomAudio node at new ones.
"""
import os
import wave
import numpy as np
from scipy import signal

SR = 44100
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
AMB = os.path.join(ROOT, "assets", "audio", "ambience")
SFX = os.path.join(ROOT, "assets", "audio", "sfx")
rng = np.random.default_rng(1962)


def t_axis(seconds):
    return np.arange(int(seconds * SR)) / SR


def lowpass(x, hz, order=4):
    sos = signal.butter(order, hz, "low", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def highpass(x, hz, order=2):
    sos = signal.butter(order, hz, "high", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def bandpass(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], "band", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0)


def env(n, attack, release, shape=3.0):
    """Fast attack, curved release, as sample arrays."""
    a = max(int(attack * SR), 1)
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    r = min(int(release * SR), n - a)
    if r > 0:
        e[n - r:] = np.linspace(1, 0, r) ** shape
    return e


def reverb(x, seconds=0.5, amount=0.25, cutoff=3000):
    """Small diffuse echo: convolve with decaying filtered noise."""
    ir_t = t_axis(seconds)
    ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t * 6.0 / seconds)
    ir = lowpass(ir, cutoff)
    ir /= np.sqrt(np.sum(ir ** 2))
    if x.ndim == 1:
        wet = signal.fftconvolve(x, ir)[: len(x) + len(ir) - 1]
        out = np.concatenate([x, np.zeros(len(ir) - 1)])
        return out + amount * wet
    chans = [reverb(x[:, c], seconds, amount, cutoff) for c in range(x.shape[1])]
    return np.stack(chans, axis=1)


def through_window(x, cutoff=4200, echo=0.22):
    return reverb(lowpass(highpass(x, 120), cutoff), 0.6, echo, 2500)


def normalise(x, peak_db=-1.0):
    peak = np.max(np.abs(x)) + 1e-9
    return x / peak * 10 ** (peak_db / 20)


def write(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = normalise(x)
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if pcm.ndim == 1 else pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def tone(freq_curve, amp_curve, harmonics=((1, 1.0), (2, 0.18), (3, 0.05))):
    phase = 2 * np.pi * np.cumsum(freq_curve) / SR
    out = np.zeros_like(freq_curve)
    for k, a in harmonics:
        out += a * np.sin(phase * k)
    return out * amp_curve


# ------------------------------------------------------------------ birds
def chirp(dur, f0, f1, vibrato=0.0, vib_rate=40.0, curve=1.0):
    t = t_axis(dur)
    u = (t / dur) ** curve
    f = f0 + (f1 - f0) * u + vibrato * np.sin(2 * np.pi * vib_rate * t)
    return tone(f, env(len(t), 0.004, dur * 0.6, 2.0))


def silence(dur):
    return np.zeros(int(dur * SR))


def bird_trill():
    """Sparrow-like: a quick run of falling chirps."""
    parts = []
    n = rng.integers(6, 10)
    base = rng.uniform(4200, 5200)
    for i in range(n):
        d = rng.uniform(0.035, 0.06)
        parts += [chirp(d, base * rng.uniform(0.98, 1.04), base * 0.72, 120, 55), silence(rng.uniform(0.03, 0.05))]
        base *= rng.uniform(0.96, 1.0)
    return np.concatenate([silence(0.05)] + parts + [silence(0.1)])


def bird_two_note():
    """A clear two-note whistle, high then lower."""
    hi = rng.uniform(3700, 4100)
    return np.concatenate([
        silence(0.05),
        chirp(0.32, hi, hi * 0.97, 25, 6, 1.0),
        silence(0.07),
        chirp(0.38, hi * 0.84, hi * 0.82, 25, 6, 1.0),
        silence(0.1),
    ])


def bird_warble():
    """A short warbling phrase."""
    t = t_axis(0.7)
    f = 3000 + 700 * np.sin(2 * np.pi * 28 * t) * np.sin(np.pi * t / 0.7) + 400 * (t / 0.7)
    amp = env(len(t), 0.01, 0.25, 1.5) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 9 * t)))
    return np.concatenate([silence(0.05), tone(f, amp), silence(0.1)])


def bird_double_up():
    """Two quick rising chirps."""
    lo = rng.uniform(2500, 2900)
    c = lambda: chirp(0.07, lo, lo * 1.7, 0, 1, 0.6)
    return np.concatenate([silence(0.05), c(), silence(0.06), c(), silence(0.1)])


# ------------------------------------------------------------------ leaves
def leaves_loop(seconds=24, fade=3.0):
    n = int((seconds + fade) * SR)
    noise = rng.normal(0, 1, n)
    hiss = bandpass(noise, 1800, 7500)
    # slow gusts of wind moving the leaves
    k = int(seconds + fade) * 4
    gust = np.interp(np.linspace(0, k, n), np.arange(k + 1), rng.uniform(0.15, 1.0, k + 1))
    gust = lowpass(gust, 0.6, 2)
    gust = np.clip(gust, 0.05, None) ** 1.6
    # leaf flutter: sparse tiny crackles, denser when gusty
    crackle = np.zeros(n)
    for i in np.nonzero(rng.random(n) < 0.0009 * gust)[0]:
        L = rng.integers(60, 260)
        if i + L < n:
            crackle[i:i + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4))
    crackle = bandpass(crackle, 2500, 9000)
    x = hiss * gust * 0.6 + crackle * 0.5
    x = through_window(x, 6500, 0.15)[:n]
    # make it loop: crossfade the extra tail into the start
    f = int(fade * SR)
    body = x[: n - f].copy()
    ramp = np.linspace(0, 1, f)
    body[:f] = body[:f] * ramp + x[n - f:] * (1 - ramp)
    return body


# ------------------------------------------------------------------ car passing
def car_pass(seconds=7.5):
    t = t_axis(seconds)
    tc = seconds * rng.uniform(0.45, 0.55)
    width = 1.3
    closeness = 1 / (1 + ((t - tc) / width) ** 2)
    doppler = 1 + 0.035 * np.tanh(-(t - tc) / 0.8)  # higher as it comes, lower as it goes
    f0 = rng.uniform(70, 95) * doppler
    engine = np.zeros_like(t)
    for k in range(1, 14):
        engine += np.sin(2 * np.pi * np.cumsum(f0 * k) / SR + rng.uniform(0, 6)) / k ** 0.9
    engine = lowpass(engine, 900)
    tyres = bandpass(rng.normal(0, 1, len(t)), 180, 1600) * 1.2
    mono = (engine * 0.5 + tyres) * closeness ** 1.3
    # pan from one side to the other as it passes the window
    direction = rng.choice([-1, 1])
    pan = np.clip(direction * np.tanh((t - tc) / 1.5), -1, 1)
    left = mono * np.sqrt((1 - pan) / 2)
    right = mono * np.sqrt((1 + pan) / 2)
    stereo = np.stack([left, right], axis=1)
    return through_window(stereo, 2200, 0.2)


# ------------------------------------------------------------------ dog bark (distant)
def bark():
    d = rng.uniform(0.13, 0.19)
    t = t_axis(d)
    f0 = rng.uniform(420, 560) * (1 - 0.35 * (t / d))
    voice = np.zeros_like(t)
    for k in range(1, 12):
        voice += np.sin(2 * np.pi * np.cumsum(f0 * k) / SR) / k ** 0.7
    # mouth shape: emphasise two formants
    voice = bandpass(voice, 500, 1100) * 1.0 + bandpass(voice, 1300, 2300) * 0.6
    breath = bandpass(rng.normal(0, 1, len(t)), 700, 2500) * 0.35
    return (voice + breath) * env(len(t), 0.006, d * 0.7, 2.5)


def dog_barks():
    parts = [silence(0.1)]
    for i in range(rng.integers(2, 4)):
        parts += [bark(), silence(rng.uniform(0.22, 0.4))]
    x = np.concatenate(parts + [silence(0.4)])
    return reverb(lowpass(highpass(x, 200), 1700), 0.9, 0.45, 1800)


# ------------------------------------------------------------------ footsteps on carpet
def footstep():
    d = 0.16
    t = t_axis(d)
    thump = np.sin(2 * np.pi * np.cumsum(np.linspace(rng.uniform(85, 105), 55, len(t))) / SR) * np.exp(-t / 0.025)
    scuff = lowpass(rng.normal(0, 1, len(t)), rng.uniform(900, 1400)) * np.exp(-t / 0.035) * 0.55
    x = (thump * 0.9 + scuff) * env(len(t), 0.002, 0.05, 2)
    return reverb(x, 0.25, 0.08, 2000)


if __name__ == "__main__":
    for i, make in enumerate([bird_trill, bird_two_note, bird_warble, bird_double_up, bird_trill, bird_two_note], 1):
        write(os.path.join(AMB, f"amb_bird_{i:02d}.wav"), through_window(make(), 5500, 0.25))
    write(os.path.join(AMB, "amb_leaves_loop.wav"), leaves_loop())
    for i in range(1, 3):
        write(os.path.join(AMB, f"amb_car_pass_{i:02d}.wav"), car_pass())
    for i in range(1, 3):
        write(os.path.join(AMB, f"amb_dog_bark_{i:02d}.wav"), dog_barks())
    for i in range(1, 5):
        write(os.path.join(SFX, f"sfx_step_carpet_{i:02d}.wav"), footstep())
    print("wrote", os.path.abspath(AMB), "and", os.path.abspath(SFX))
