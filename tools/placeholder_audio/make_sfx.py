"""Synthesises every placeholder sound effect for Chapter 1 (no recordings needed).

Run from the repo root:  python tools/placeholder_audio/make_sfx.py
Needs numpy and scipy. Writes WAVs to assets/audio/sfx (sfx_<name>.wav or sfx_<name>_NN.wav
for variations) and a few background loops to assets/audio/ambience.

The game finds sounds by name, so replacing a file with a real recording (same name) is
all it takes. Add more variations by adding _03, _04... files.
"""
import os
import sys
import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(__file__))
from make_ambience import (SR, lowpass, highpass, bandpass, env, reverb, write, t_axis, silence, tone, rng)  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SFX = os.path.join(ROOT, "assets", "audio", "sfx")
AMB = os.path.join(ROOT, "assets", "audio", "ambience")


def noise(d):
    return rng.normal(0, 1, int(d * SR))


def decay(d, rate):
    return np.exp(-t_axis(d) * rate)


def save(name, x, variants=None):
    write(os.path.join(SFX, f"sfx_{name}.wav" if variants is None else f"sfx_{name}_{variants:02d}.wav"), x)


def piano_note(freq, dur=2.5, vel=1.0):
    t = t_axis(dur)
    x = np.zeros_like(t)
    B = 0.0004
    for k in range(1, 11):
        fk = k * freq * np.sqrt(1 + B * k * k)
        if fk > SR / 2.2:
            break
        amp = vel / k ** 1.25
        x += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6)) * np.exp(-t * (0.9 + 0.5 * k) * (freq / 300) ** 0.4)
    x += highpass(noise(0.02), 2000)[: len(t)].sum() * 0 + np.pad(highpass(noise(0.015), 1500) * 0.05 * vel, (0, len(t) - int(0.015 * SR)))
    return x * env(len(t), 0.003, 0.3, 2)


# ------------------------------------------------------------------ footsteps
def steps():
    for i in range(1, 5):
        # wood: a hollow knock
        d = 0.18
        t = t_axis(d)
        knock = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t / 0.03) + 0.6 * np.sin(2 * np.pi * rng.uniform(380, 450) * t) * np.exp(-t / 0.015)
        click = bandpass(noise(d), 1500, 5000) * np.exp(-t / 0.006) * 0.5
        save("step_wood", reverb(knock + click, 0.3, 0.12, 3000), i)
        # tile: a sharper click
        click = bandpass(noise(d), 2000, 8000) * np.exp(-t / 0.008) + np.sin(2 * np.pi * rng.uniform(900, 1100) * t) * np.exp(-t / 0.01) * 0.4
        save("step_tile", reverb(click, 0.35, 0.2, 5000), i)
        # concrete: a gritty scuff
        scuff = bandpass(noise(d), 300, 4000) * np.exp(-t / 0.03) * (1 + 0.5 * np.sin(2 * np.pi * 60 * t))
        thud = np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.02) * 0.5
        save("step_concrete", scuff * 0.7 + thud, i)
        # grass: soft swish and crunch
        d2 = 0.22
        t2 = t_axis(d2)
        swish = bandpass(noise(d2), 1500, 7000) * np.exp(-((t2 - 0.05) / 0.05) ** 2) * 0.8
        crunch = highpass(noise(d2) * (rng.random(len(t2)) < 0.03), 3000) * np.exp(-t2 / 0.06)
        save("step_grass", swish + crunch, i)
    for i in range(1, 3):
        d = 0.25
        t = t_axis(d)
        x = np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.05) + 0.4 * np.sin(2 * np.pi * 260 * t) * np.exp(-t / 0.03) + bandpass(noise(d), 800, 3000) * np.exp(-t / 0.01) * 0.3
        save("step_stairs", reverb(x, 0.4, 0.2, 2000), i)


def step_puddle():
    """Stepping through a puddle on the walk to school: a small splash."""
    for i in range(1, 5):
        d = 0.3
        t = t_axis(d)
        splash = bandpass(noise(d), 600, 6000) * np.exp(-t / 0.05) * 0.6
        drops = bandpass(noise(d) * (rng.random(len(t)) < 0.01), 1500, 5000) * np.exp(-t / 0.12) * 0.8
        plop = np.sin(2 * np.pi * (rng.uniform(380, 460) - 900 * t) * t) * np.exp(-t / 0.03) * 0.3
        save("step_puddle", splash + drops + plop, i)


# ------------------------------------------------------------------ interface
def ui():
    for i, f in enumerate((1180, 1240, 1120), 1):
        d = 0.03
        t = t_axis(d)
        sq = np.sign(np.sin(2 * np.pi * f * t)) * 0.4
        save("ui_blip", lowpass(sq, 4000) * env(len(t), 0.002, 0.02, 2), i)
    t = t_axis(0.05)
    save("ui_next", lowpass(np.sign(np.sin(2 * np.pi * 880 * t)), 3000) * env(len(t), 0.002, 0.04, 2) * 0.4)
    save("ui_move", lowpass(np.sign(np.sin(2 * np.pi * 660 * t)), 3000) * env(len(t), 0.002, 0.04, 2) * 0.4)
    a = tone(np.full(int(0.07 * SR), 988.0), env(int(0.07 * SR), 0.003, 0.05))
    b = tone(np.full(int(0.12 * SR), 1318.0), env(int(0.12 * SR), 0.003, 0.1))
    save("ui_select", np.concatenate([a, b]) * 0.6)


# ------------------------------------------------------------------ paper and writing
def paper_and_pencil():
    d = 0.5
    t = t_axis(d)
    crinkle = highpass(noise(d), 1500) * (rng.random(len(t)) < 0.15) * np.exp(-t * 4)
    save("paper", lowpass(crinkle + bandpass(noise(d), 2000, 6000) * np.exp(-t * 6) * 0.4, 9000))
    for i in range(1, 4):
        d = 0.18
        t = t_axis(d)
        stroke = bandpass(noise(d), 3000, 9000) * np.sin(np.pi * t / d) ** 2 * (1 + 0.6 * np.sin(2 * np.pi * 35 * t))
        save("pencil", stroke * 0.6, i)
    d = 0.35
    t = t_axis(d)
    save("eraser", bandpass(noise(d), 600, 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * np.sin(np.pi * t / d))
    d = 0.4
    t = t_axis(d)
    rip = bandpass(noise(d), 1000, 8000) * (rng.random(len(t)) < 0.4) * np.exp(-t * 5)
    save("tape", rip)
    for i in range(1, 4):
        d = 0.3
        t = t_axis(d)
        save("brush", bandpass(noise(d), 800, 5000) * np.sin(np.pi * t / d) ** 1.5 * 0.7, i)


# ------------------------------------------------------------------ fabric, bed, closet, doors
def fabric():
    d = 0.9
    t = t_axis(d)
    am = np.clip(lowpass(rng.random(len(t)), 8, 2) * 4, 0, 1)
    save("dress_rustle", bandpass(noise(d), 700, 6000) * am * np.sin(np.pi * t / d))
    d = 0.7
    t = t_axis(d)
    save("bed_rustle", lowpass(bandpass(noise(d), 400, 4000) * np.sin(np.pi * t / d) ** 2, 3500) + np.sin(2 * np.pi * 70 * t) * np.exp(-t / 0.1) * 0.3)


def creak(d, f0, f1, wobble=30):
    t = t_axis(d)
    f = np.linspace(f0, f1, len(t)) + wobble * np.sin(2 * np.pi * 13 * t)
    sq = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * (rng.random(len(t)) < 0.6))
    return bandpass(sq, 300, 3000) * np.sin(np.pi * t / d) * 0.5


def doors():
    click = lambda: bandpass(noise(0.05), 1500, 6000) * decay(0.05, 120)
    thud = lambda f, d: np.sin(2 * np.pi * f * t_axis(d)) * decay(d, 18)
    x = np.concatenate([click(), creak(0.6, 420, 360) * 0.6])
    save("door_open", reverb(x, 0.4, 0.2, 2500))
    x = np.concatenate([click() * 1.2, silence(0.05), thud(70, 0.4) + bandpass(noise(0.4), 100, 800) * decay(0.4, 15) * 0.5])
    save("front_door", reverb(x, 0.5, 0.25, 2000))
    save("closet_open", reverb(np.concatenate([click(), creak(0.5, 300, 260, 20) * 0.7]), 0.3, 0.15, 2500))
    save("closet_close", reverb(thud(110, 0.25) + click()[:int(0.25 * SR)].sum() * 0, 0.3, 0.15, 2000))
    d = 0.5
    t = t_axis(d)
    scrape = bandpass(noise(d), 300, 2500) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 22 * t))) * np.sin(np.pi * t / d)
    save("chair_scrape", scrape * 0.8)
    save("swing_creak", np.concatenate([creak(0.5, 700, 900, 40), silence(0.15), creak(0.5, 900, 700, 40)]))


# ------------------------------------------------------------------ kitchen, bathroom
def kitchen():
    for i in range(1, 5):
        d = 0.35
        t = t_axis(d)
        f = rng.uniform(2200, 3600)
        ping = sum(np.sin(2 * np.pi * f * r * t) / (j + 1) for j, r in enumerate((1, 2.76, 5.4))) * np.exp(-t * 18)
        save("cutlery", reverb(ping * 0.5, 0.3, 0.15, 6000), i)
    d = 0.6
    t = t_axis(d)
    plink = np.sin(2 * np.pi * np.cumsum(np.linspace(1400, 700, len(t))) / SR) * np.exp(-t * 14)
    save("water_drip", reverb(plink, 0.6, 0.3, 4000))
    d = 1.4
    t = t_axis(d)
    save("water_tap", bandpass(noise(d), 500, 6000) * env(len(t), 0.05, 0.4) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t)))
    d = 2.6
    t = t_axis(d)
    whoosh = lowpass(noise(d), 1800) * np.sin(np.pi * np.clip(t / 2.2, 0, 1)) ** 0.7 + bandpass(noise(d), 200, 900) * np.exp(-((t - 0.8) / 0.6) ** 2)
    save("toilet_flush", reverb(whoosh, 0.6, 0.3, 2500))
    d = 1.2
    t = t_axis(d)
    pop = bandpass(noise(d), 200, 1500) * np.exp(-t * 30) + np.sin(2 * np.pi * 60 * t) * 0.15 * (t > 0.1)
    save("fridge_open", pop)
    d = 0.9
    t = t_axis(d)
    save("tv_on", np.concatenate([bandpass(noise(0.03), 1000, 6000) * decay(0.03, 80), (np.sin(2 * np.pi * 15600 * t) * 0.15 + lowpass(noise(d), 300) * np.exp(-t * 4) * 0.6)]))
    t = t_axis(0.4)
    save("tv_off", np.concatenate([bandpass(noise(0.03), 1000, 6000) * decay(0.03, 80), np.sin(2 * np.pi * np.cumsum(np.linspace(600, 60, len(t))) / SR) * np.exp(-t * 8) * 0.4]))


def tv_show():
    """Eight seconds of a tinny early-60s children's show: chatter and a little organ tune."""
    d = 8.0
    t = t_axis(d)
    voice = np.zeros_like(t)
    pos = 0.0
    while pos < d - 0.3:
        sd = rng.uniform(0.08, 0.2)
        n = int(sd * SR)
        i0 = int(pos * SR)
        f0 = rng.uniform(160, 300)
        syl = signal.sawtooth(2 * np.pi * f0 * t_axis(sd) * (1 + 0.05 * np.sin(2 * np.pi * 5 * t_axis(sd))))
        syl = bandpass(syl, rng.uniform(500, 900), rng.uniform(1400, 2600)) * np.sin(np.pi * t_axis(sd) / sd)
        voice[i0:i0 + n] += syl[: len(voice[i0:i0 + n])]
        pos += sd + rng.uniform(0.02, 0.25)
    organ = np.zeros_like(t)
    melody = [523, 587, 659, 523, 659, 698, 784]
    for k, f in enumerate(melody):
        s = int((4.6 + k * 0.42) * SR)
        n = int(0.38 * SR)
        tt = t_axis(0.38)
        organ[s:s + n] += (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * 2 * f * tt)) * env(n, 0.01, 0.1)[: len(organ[s:s + n])]
    x = voice * (t < 4.4) + organ * 0.6
    save("tv_show", bandpass(x, 350, 3200) + highpass(noise(d), 4000) * 0.02)


# ------------------------------------------------------------------ music box and piano key
def music_box():
    tune = [(0, 1568), (0.3, 1319), (0.6, 1175), (0.9, 1319), (1.2, 1568), (1.5, 1760), (1.8, 1568), (2.4, 1319)]
    d = 3.4
    out = np.zeros(int(d * SR))
    for (s, f) in tune:
        tt = t_axis(1.0)
        tine = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 4.2 * tt) * np.exp(-tt * 12)) * np.exp(-tt * 4.5)
        i = int(s * SR)
        out[i:i + len(tine)] += tine[: len(out[i:i + len(tine)])]
    save("music_box", reverb(out * 0.5, 0.8, 0.3, 7000))
    for i, f in enumerate((262, 330, 392), 1):
        save("piano_key", reverb(piano_note(f, 2.2, 0.8), 1.0, 0.25, 4000), i)


# ------------------------------------------------------------------ school
def school():
    d = 2.2
    t = t_axis(d)
    clapper = (np.sin(2 * np.pi * 24 * t) > 0).astype(float)
    ring = sum(np.sin(2 * np.pi * 980 * r * t) / (j + 1) for j, r in enumerate((1, 2.32, 4.25, 6.8)))
    bell = ring * (0.5 + 0.5 * clapper) * np.clip(1 - (t - 1.6) / 0.6, 0, 1)
    save("school_bell", reverb(bell * 0.5, 1.0, 0.3, 5000))
    d = 0.4
    t = t_axis(d)
    save("tag", np.concatenate([tone(np.full(int(0.08 * SR), 784.0), env(int(0.08 * SR), 0.003, 0.06)), tone(np.full(int(0.08 * SR), 1047.0), env(int(0.08 * SR), 0.003, 0.06)), tone(np.full(int(0.2 * SR), 1319.0), env(int(0.2 * SR), 0.003, 0.18))]) * 0.6)
    d = 0.5
    t = t_axis(d)
    chime = np.concatenate([tone(np.full(int(0.1 * SR), 1047.0), env(int(0.1 * SR), 0.003, 0.08)), tone(np.full(int(0.3 * SR), 1568.0), env(int(0.3 * SR), 0.003, 0.25))])
    save("pickup", reverb(chime * 0.5, 0.4, 0.2, 6000))


# ------------------------------------------------------------------ Emory
def emory():
    d = 6.0
    t = t_axis(d)
    drone = (np.sin(2 * np.pi * 55 * t) + 0.8 * np.sin(2 * np.pi * 55.7 * t) + 0.5 * np.sin(2 * np.pi * 82.1 * t) + 0.25 * np.sin(2 * np.pi * 116.9 * t))
    air = bandpass(noise(d), 200, 600) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.33 * t))
    x = drone * 0.6 + air
    f = int(0.5 * SR)  # make it loop
    x[:f] = x[:f] * np.linspace(0, 1, f) + x[-f:] * np.linspace(1, 0, f)
    save("emory_drone", x[: len(x) - f])
    d = 2.4
    t = t_axis(d)
    swell = bandpass(noise(d), 300, 3000) * (t / d) ** 3
    thud = np.sin(2 * np.pi * 45 * t) * np.exp(-np.clip(t - 1.9, 0, None) * 6) * (t > 1.9)
    save("emory_sting", reverb(swell * 0.6 + thud, 1.2, 0.4, 2000))


# ------------------------------------------------------------------ background loops
def loops():
    # clock: tick... tock
    d = 2.0
    out = np.zeros(int(d * SR))
    for k, f in ((0, 3200), (1, 2600)):
        tt = t_axis(0.03)
        click = bandpass(noise(0.03), f - 600, f + 600) * np.exp(-tt * 200)
        i = int(k * SR)
        out[i:i + len(click)] += click
    write(os.path.join(AMB, "amb_clock_tick.wav"), reverb(out, 0.3, 0.15, 4000)[: len(out)])
    # classroom murmur: many children talking quietly
    d = 12.0
    t = t_axis(d)
    murmur = np.zeros_like(t)
    for v in range(10):
        pos = rng.uniform(0, 0.5)
        f0 = rng.uniform(230, 360)
        while pos < d - 0.3:
            sd = rng.uniform(0.07, 0.18)
            n = int(sd * SR)
            i0 = int(pos * SR)
            syl = signal.sawtooth(2 * np.pi * f0 * t_axis(sd))
            syl = bandpass(syl, rng.uniform(500, 1000), rng.uniform(1500, 3000)) * np.sin(np.pi * t_axis(sd) / sd)
            murmur[i0:i0 + n] += syl[: len(murmur[i0:i0 + n])] * rng.uniform(0.3, 1.0)
            pos += sd + rng.uniform(0.03, 0.6 if rng.random() < 0.8 else 2.0)
    murmur = lowpass(murmur, 2500)
    f = int(1.0 * SR)
    murmur[:f] = murmur[:f] * np.linspace(0, 1, f) + murmur[-f:] * np.linspace(1, 0, f)
    write(os.path.join(AMB, "amb_kids_murmur.wav"), reverb(murmur[: len(murmur) - f], 0.8, 0.3, 3000)[: len(murmur) - f])
    # crickets at night
    d = 6.0
    t = t_axis(d)
    cr = np.zeros_like(t)
    for c in range(4):
        rate = rng.uniform(1.2, 2.2)
        f = rng.uniform(4200, 5200)
        phase = rng.uniform(0, 1)
        pulses = (np.sin(2 * np.pi * 30 * t) > 0) * ((t * rate + phase) % 1 < 0.25)
        cr += np.sin(2 * np.pi * f * t) * pulses * rng.uniform(0.3, 1.0)
    fl = int(0.5 * SR)
    cr[:fl] = cr[:fl] * np.linspace(0, 1, fl) + cr[-fl:] * np.linspace(1, 0, fl)
    write(os.path.join(AMB, "amb_crickets.wav"), lowpass(cr[: len(cr) - fl], 7000))


# ------------------------------------------------------------------ Chapter 2: locked in
def locked_in():
    """The front door rattling against its lock, keys, the lock turning, and Mom snoring."""
    click = lambda f0=1500, f1=6000, k=1.0: bandpass(noise(0.04), f0, f1) * decay(0.04, 140) * k
    knock = lambda f, d: np.sin(2 * np.pi * f * t_axis(d)) * decay(d, 30)
    # a handle tried twice: the latch catches against the bolt
    x = np.concatenate([click(800, 4000, 0.8), silence(0.04), knock(95, 0.12) * 0.7, silence(0.18),
                        click(800, 4000, 0.9), silence(0.03), knock(90, 0.14) * 0.8])
    save("door_locked", reverb(x, 0.35, 0.2, 2500))
    # keys on a ring: a few small bright metal taps
    parts = []
    for i in range(6):
        f = rng.uniform(3200, 5200)
        d = rng.uniform(0.06, 0.12)
        parts += [np.sin(2 * np.pi * f * t_axis(d)) * decay(d, 45) * 0.35 + click(3000, 9000, 0.4)[:int(d * SR)].sum() * 0, silence(rng.uniform(0.01, 0.05))]
    save("keys", reverb(np.concatenate(parts), 0.2, 0.15, 6000))
    # a key going in and the bolt sliding back
    slide = bandpass(noise(0.18), 900, 3500) * np.linspace(0.2, 0.7, int(0.18 * SR))
    x = np.concatenate([click(2000, 8000, 0.6), silence(0.12), slide, click(600, 3000, 1.2), knock(140, 0.1) * 0.6])
    save("unlock", reverb(x, 0.3, 0.2, 3000))
    # slow, soft snoring: breath in (noisy, low) and out
    d = 4.0
    t = t_axis(d)
    breath = lowpass(noise(d), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * t / d - np.pi / 2)) ** 2
    rumble = np.sin(2 * np.pi * 60 * t + 2 * np.sin(2 * np.pi * 7 * t)) * np.clip(np.sin(2 * np.pi * t / d), 0, 1) ** 3 * 0.25
    save("snore", (breath * 0.5 + rumble) * 0.7)


if __name__ == "__main__":
    os.makedirs(SFX, exist_ok=True)
    steps()
    step_puddle()
    ui()
    paper_and_pencil()
    fabric()
    doors()
    kitchen()
    tv_show()
    music_box()
    school()
    emory()
    loops()
    locked_in()
    print("wrote", SFX)
