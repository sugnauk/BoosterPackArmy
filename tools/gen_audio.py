#!/usr/bin/env python3
"""Procedural, original sound effects and ambient music loops for Booster Pack Army.

Everything is synthesised from sines, noise and plucked strings (Karplus-Strong), so there are
no third-party samples. Usage: python3 tools/gen_audio.py   (writes assets/audio/*.wav)
"""
import os
import wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "audio")
SR = 22050
MSR = 16000  # music sample rate (smaller files for the web build)
rng = np.random.default_rng(7)


def write(name, x, sr=SR):
    x = np.asarray(x, dtype=np.float64)
    peak = np.max(np.abs(x)) or 1.0
    x = np.clip(x / peak * 0.85, -1, 1)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def t(dur, sr=SR):
    return np.arange(int(dur * sr)) / sr


def env(n, a=0.005, r=0.2, sr=SR, total=None):
    e = np.ones(n)
    na = max(1, int(a * sr))
    e[:na] = np.linspace(0, 1, na)
    tt = np.arange(n) / sr
    e *= np.exp(-tt / max(r, 1e-3))
    return e


def noise(n):
    return rng.uniform(-1, 1, n)


def lowpass(x, k):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def pluck(freq, dur, sr=SR, bright=0.5):
    n = int(dur * sr)
    period = max(2, int(sr / freq))
    buf = rng.uniform(-1, 1, period) * bright + lowpass(rng.uniform(-1, 1, period), 0.3) * (1 - bright)
    out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % period]
        buf[i % period] = 0.996 * 0.5 * (buf[i % period] + buf[(i + 1) % period])
    return out


def sine(freq, dur, sr=SR):
    return np.sin(2 * np.pi * freq * t(dur, sr))


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


# ------------------------------------------------------------------ SFX
def sfx():
    # paper tear: band-limited noise bursts with a rising crackle
    n = int(0.55 * SR)
    x = noise(n) * env(n, 0.01, 0.25)
    crack = (rng.random(n) < 0.02) * rng.uniform(0.5, 1.0, n)
    write("tear", lowpass(x, 0.6) * 0.7 + crack * env(n, 0.001, 0.3))
    write("flip", lowpass(noise(int(0.12 * SR)), 0.35) * env(int(0.12 * SR), 0.002, 0.04))
    tt = t(1.6)
    chime = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((1318, 2.0), (1760, 2.5), (2637, 3.5), (3520, 4.0)))
    write("holo", chime * (1 - np.exp(-tt * 60)))
    n = int(0.18 * SR)
    write("hit", (lowpass(noise(n), 0.5) + sine(110, 0.18) * 0.8) * env(n, 0.001, 0.05))
    tt = t(0.6)
    write("death", np.sin(2 * np.pi * (220 * np.exp(-tt * 2)) * tt) * np.exp(-tt * 4) + lowpass(noise(len(tt)), 0.2) * np.exp(-tt * 6) * 0.5)
    n = int(0.3 * SR)
    write("dig", lowpass(noise(n), 0.15) * env(n, 0.01, 0.1) + (rng.random(n) < 0.01) * 0.6)
    tt = t(0.5)
    write("drum", np.sin(2 * np.pi * (90 * np.exp(-tt * 6) + 45) * tt) * np.exp(-tt * 7) + lowpass(noise(len(tt)), 0.4) * np.exp(-tt * 30) * 0.4)
    tt = t(1.4)
    fan = sum(np.sin(2 * np.pi * note(m) * tt) * (tt > i * 0.12) * np.exp(-(tt - i * 0.12).clip(0) * 2.5) for i, m in enumerate((60, 64, 67, 72)))
    write("victory", fan)
    tt = t(1.4)
    write("defeat", sum(np.sin(2 * np.pi * note(m) * tt) * (tt > i * 0.2) * np.exp(-(tt - i * 0.2).clip(0) * 2) for i, m in enumerate((57, 55, 52))))
    n = int(0.05 * SR)
    write("click", sine(1800, 0.05) * env(n, 0.001, 0.012))
    tt = t(0.4)
    write("coin", (np.sin(2 * np.pi * 1975 * tt) + np.sin(2 * np.pi * 2637 * tt) * (tt > 0.07)) * np.exp(-tt * 9))
    tt = t(1.8)
    write("horn", (np.sin(2 * np.pi * 110 * tt) + 0.5 * np.sin(2 * np.pi * 220 * tt) + 0.2 * np.sin(2 * np.pi * 330 * tt)) * np.minimum(1, tt * 4) * np.exp(-tt * 1.2))
    tt = t(1.0)
    write("chime", (np.sin(2 * np.pi * 988 * tt) + np.sin(2 * np.pi * 1480 * tt) * 0.6) * np.exp(-tt * 3))
    n = int(0.35 * SR)
    write("whoosh", lowpass(noise(n), 0.08) * np.sin(np.linspace(0, np.pi, n)))
    n = int(0.25 * SR)
    write("stamp", (sine(70, 0.25) + lowpass(noise(n), 0.5) * 0.6) * env(n, 0.001, 0.06))
    n = int(0.8 * SR)
    write("splash", lowpass(noise(n), 0.4) * env(n, 0.005, 0.25))
    n = int(1.2 * SR)
    crowd = sum(lowpass(noise(n), 0.05 + 0.02 * k) * np.sin(np.linspace(0, np.pi, n)) for k in range(4))
    write("cheer", crowd + sine(392, 1.2) * 0.1 * np.sin(np.linspace(0, np.pi, n)))
    # footsteps
    for name, k, ln in (("step_grass", 0.25, 0.08), ("step_snow", 0.12, 0.12), ("step_sand", 0.18, 0.1), ("step_stone", 0.6, 0.05)):
        n = int(ln * SR)
        write(name, lowpass(noise(n), k) * env(n, 0.002, ln / 3))
    # loops
    n = int(4.0 * SR)
    fire = lowpass(noise(n), 0.04) * 0.6 + (rng.random(n) < 0.004) * rng.uniform(-1, 1, n)
    write("loop_fire", fire)
    write("loop_rain", lowpass(noise(n), 0.5) * 0.5 + lowpass(noise(n), 0.05) * 0.5)
    write("loop_wind", lowpass(noise(n), 0.015) * (0.6 + 0.4 * np.sin(np.linspace(0, 4 * np.pi, n))))


# ------------------------------------------------------------------ music
def pad(freqs, dur, sr=MSR, lfo=0.1):
    tt = t(dur, sr)
    x = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * lfo * tt)) + 0.5 * np.sin(2 * np.pi * f * 1.003 * tt) for f in freqs)
    fade = np.minimum(1, np.minimum(tt / 1.0, (dur - tt) / 1.0)).clip(0)
    return x * fade / len(freqs)


def music(name, root, scale, chords, bpm, voice="pluck", extra=None, dur=16.0):
    sr = MSR
    n = int(dur * sr)
    out = np.zeros(n)
    beat = 60.0 / bpm
    bar = dur / len(chords)
    for ci, ch in enumerate(chords):
        freqs = [note(root + scale[(ch + k) % len(scale)] + 12 * ((ch + k) // len(scale))) for k in (0, 2, 4)]
        seg = pad([f / 2 for f in freqs], bar + 1.0, sr) * 0.5
        s0 = int(ci * bar * sr)
        e0 = min(n, s0 + len(seg))
        out[s0:e0] += seg[:e0 - s0]
        steps = int(bar / beat)
        for k in range(steps):
            if voice == "pluck" and rng.random() < 0.7:
                f = freqs[rng.integers(0, 3)] * (2 if rng.random() < 0.4 else 1)
                p = pluck(f, beat * 2.5, sr, 0.6) * 0.35
            elif voice == "bell" and rng.random() < 0.35:
                f = freqs[rng.integers(0, 3)] * 2
                tt = t(beat * 3, sr)
                p = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt)) * np.exp(-tt * 2.5) * 0.25
            elif voice == "drone":
                continue
            else:
                continue
            st = s0 + int(k * beat * sr)
            en = min(n, st + len(p))
            out[st:en] += p[:en - st]
    if extra == "waves":
        out += lowpass(noise(n), 0.02) * (0.5 + 0.5 * np.sin(np.linspace(0, 6 * np.pi, n))) * 0.8
    elif extra == "drums":
        for k in range(int(dur / beat)):
            st = int(k * beat * sr)
            tt = t(0.4, sr)
            hit = np.sin(2 * np.pi * (80 * np.exp(-tt * 6) + 40) * tt) * np.exp(-tt * 8) * (0.9 if k % 4 == 0 else 0.45)
            en = min(n, st + len(hit))
            out[st:en] += hit[:en - st]
    elif extra == "anvil":
        for k in range(0, int(dur / beat), 4):
            st = int(k * beat * sr)
            tt = t(0.8, sr)
            hit = (np.sin(2 * np.pi * 1200 * tt) + np.sin(2 * np.pi * 1730 * tt)) * np.exp(-tt * 6) * 0.15
            en = min(n, st + len(hit))
            out[st:en] += hit[:en - st]
    # seamless loop: crossfade the tail into the head
    xf = int(0.8 * sr)
    out[:xf] = out[:xf] * np.linspace(0, 1, xf) + out[-xf:] * np.linspace(1, 0, xf)
    write(name, out[:-xf], sr)


def all_music():
    dorian = [0, 2, 3, 5, 7, 9, 10]
    aeolian = [0, 2, 3, 5, 7, 8, 10]
    penta = [0, 2, 4, 7, 9]
    phryg = [0, 1, 3, 5, 7, 8, 10]
    lydian = [0, 2, 4, 6, 7, 9, 11]
    major = [0, 2, 4, 5, 7, 9, 11]
    music("music_marsh", 57, dorian, [0, 3, 4, 0], 84, "pluck")
    music("music_frost", 50, aeolian, [0, 5, 3, 4], 60, "bell")
    music("music_steppe", 52, penta, [0, 2, 3, 0], 96, "pluck", "drums")
    music("music_kiln", 45, phryg, [0, 1, 0, 6], 72, "pluck", "anvil")
    music("music_tide", 60, lydian, [0, 1, 4, 3], 70, "bell", "waves")
    music("music_crown", 43, [0, 1, 6, 7, 8], [0, 1, 2, 1], 50, "bell")
    music("music_night", 50, aeolian, [0, 5, 0, 3], 48, "bell")
    music("music_village", 55, major, [0, 3, 4, 0], 80, "pluck")
    music("music_battle", 50, aeolian, [0, 5, 6, 4], 120, "pluck", "drums", dur=12.0)
    # leader reveal swell (one shot)
    tt = t(3.0, MSR)
    sw = sum(np.sin(2 * np.pi * note(m) * tt) for m in (62, 66, 69, 74, 78)) * np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - 1.6) * 2)
    write("swell", sw, MSR)


if __name__ == "__main__":
    sfx()
    all_music()
    print("audio written to", OUT)
