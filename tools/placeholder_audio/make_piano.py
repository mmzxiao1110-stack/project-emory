"""Marie's piano piece: a slow, dreamy original composition, synthesised (placeholder).

Run from the repo root:  python tools/placeholder_audio/make_piano.py
Writes assets/audio/music/mus_marie_piano.ogg (needs ffmpeg). Replace it with a real
recording or an FL Studio export of the same name whenever you like.

16 bars at 60 bpm in D-flat: soft extended chords, a rolling left hand and a simple
melody, in a large room. The ending flows back into the start so it loops.
"""
import os
import subprocess
import sys
import wave
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from make_ambience import SR, lowpass, highpass, reverb, rng, env, t_axis  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "audio", "music", "mus_marie_piano.ogg")
BPM = 60
BEAT = 60 / BPM


def freq(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def note(n, dur, vel):
    f = freq(n)
    d = dur + 2.5
    t = t_axis(d)
    x = np.zeros_like(t)
    B = 0.00035
    for k in range(1, 12):
        fk = k * f * np.sqrt(1 + B * k * k)
        if fk > SR / 2.3:
            break
        amp = vel / k ** (1.1 + 0.25 * vel)
        x += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t * (0.5 + 0.35 * k) * (f / 260) ** 0.45)
    # dampers come down after the note's length (pedal held a little longer)
    release = np.ones_like(t)
    r0 = int((dur + 0.6) * SR)
    if r0 < len(t):
        release[r0:] = np.exp(-(t[r0:] - t[r0]) * 3.0)
    hammer = np.zeros_like(t)
    h = int(0.012 * SR)
    hammer[:h] = rng.normal(0, 1, h) * np.linspace(1, 0, h) * 0.03 * vel
    return (x * release + highpass(hammer, 1200)) * env(len(t), 0.002, 0.05, 1)


# chords as MIDI notes: (bass, left-hand pattern notes, melody notes [(beat, note, beats)])
D, Eb, F, Gb, Ab, Bb, C = 61, 63, 65, 66, 68, 70, 72
BARS = [
    # bar: bass, LH arpeggio (8 eighth notes), melody [(start beat, note, length in beats)]
    (37, [49, 56, 63, 65, 72, 65, 63, 56], [(0, 77, 2), (2, 75, 1), (3, 72, 1)]),            # Db maj9
    (46, [46, 53, 61, 65, 68, 65, 61, 53], [(0, 73, 3), (3, 72, 1)]),                       # Bb m9
    (42, [42, 49, 58, 65, 60, 65, 58, 49], [(0, 70, 2), (2, 68, 2)]),                       # Gb maj7#11
    (44, [44, 51, 58, 60, 63, 60, 58, 51], [(0, 70, 1.5), (1.5, 72, 0.5), (2, 75, 2)]),    # Ab 6/9
    (37, [49, 56, 63, 65, 72, 65, 63, 56], [(0, 77, 1), (1, 80, 1), (2, 77, 1), (3, 75, 1)]),
    (41, [41, 48, 56, 63, 60, 63, 56, 48], [(0, 72, 3), (3, 70, 1)]),                       # F m7
    (42, [42, 49, 58, 65, 60, 65, 58, 49], [(0, 70, 2), (2, 73, 2)]),
    (44, [44, 51, 56, 61, 63, 61, 56, 51], [(0, 72, 2), (2, 68, 2)]),                       # Ab sus4
    (46, [46, 53, 61, 65, 68, 72, 68, 61], [(0, 73, 1), (1, 75, 1), (2, 77, 2)]),           # Bb m9
    (41, [41, 48, 56, 60, 63, 67, 63, 56], [(0, 80, 2), (2, 79, 1), (3, 77, 1)]),           # F m9
    (42, [42, 49, 56, 61, 65, 68, 65, 61], [(0, 77, 2), (2, 75, 2)]),                       # Gb maj9
    (39, [39, 46, 54, 58, 61, 65, 61, 54], [(0, 73, 3), (3, 70, 1)]),                       # Eb m9
    (41, [41, 49, 56, 60, 65, 60, 56, 49], [(0, 72, 2), (2, 73, 1), (3, 75, 1)]),           # Db maj7 / F
    (42, [42, 49, 54, 58, 63, 58, 54, 49], [(0, 77, 2), (2, 75, 2)]),                       # Gb 6
    (44, [44, 51, 56, 61, 63, 61, 56, 51], [(0, 72, 4)]),                                   # Ab sus4
    (37, [37, 44, 51, 56, 63, 65, 63, 56], [(0, 73, 2), (2, 72, 1), (3, 68, 1)]),           # Db add9
]


def render():
    bar = 4 * BEAT
    total = len(BARS) * bar + 4.0
    out = np.zeros((int(total * SR), 2))

    def add(n, start, dur, vel, pan):
        x = note(n, dur, vel)
        i = int((start + rng.normal(0, 0.008)) * SR)   # tiny human timing
        seg = out[i:i + len(x)]
        k = len(seg)
        out[i:i + k, 0] += x[:k] * np.sqrt(1 - pan)
        out[i:i + k, 1] += x[:k] * np.sqrt(pan)

    for b, (bass, arp, mel) in enumerate(BARS):
        t0 = b * bar
        add(bass, t0, bar, 0.55, 0.35)
        for k, n in enumerate(arp):
            add(n, t0 + k * BEAT / 2 + 0.03 * (k == 0), BEAT * 1.5, 0.28 + 0.06 * (k % 4 == 0), 0.38 + (n - 40) / 120)
        for (s, n, l) in mel:
            add(n, t0 + s * BEAT, l * BEAT, 0.62, 0.62)
            if l >= 2:   # a soft upper octave shimmer on long melody notes
                add(n + 12, t0 + s * BEAT + 0.02, l * BEAT, 0.12, 0.7)
    out = lowpass(out, 7500)
    out = reverb(out, 3.2, 0.55, 3500)[: len(out)]
    # loop: fold the tail back over the beginning
    loop_len = int(len(BARS) * bar * SR)
    tail = out[loop_len:]
    looped = out[:loop_len].copy()
    looped[: len(tail)] += tail
    looped /= np.max(np.abs(looped)) + 1e-9
    looped *= 0.8
    return looped


if __name__ == "__main__":
    x = render()
    tmp = OUT.replace(".ogg", ".tmp.wav")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6", OUT], check=True)
    os.remove(tmp)
    print("wrote", OUT, f"{len(x) / SR:.1f}s")
