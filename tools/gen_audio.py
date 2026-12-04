#!/usr/bin/env python3
"""Original, procedural sound for Booster Pack Army (no third-party samples).

Usage: python3 tools/gen_audio.py        (needs numpy, scipy and ffmpeg; writes assets/audio/*.wav and *.ogg)
       python3 tools/gen_audio.py --war  (only the war cries and the sound of the fight: tools/audio_war.py)
       python3 tools/gen_audio.py --check (prints peak / RMS / clipping / loop-seam for every file)

Built to be clean: band-limited sources through proper biquad filters, click-free envelopes (every sound starts and ends
at zero), a light reverb, gentle soft-clipping and a loudness target per sound instead of slamming everything to full
scale. Effects are 44.1 kHz; music and ambient loops 32 kHz with crossfaded seams.
"""
import os
import sys
import wave
import numpy as np
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "audio")
SR = 44100
MSR = 32000
rng = np.random.default_rng(11)
# sounds only the retired old hub and expedition used: still drawn below, so the shared random stream (and every
# sound after them) comes out the same, but no longer written
RETIRED = {"dig", "swell", "music_night"}
# sounds tools/audio_war.py now draws (war cries, voices, steel, shots): still drawn below for the same reason, not written
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio_war  # noqa: E402
SUPERSEDED = audio_war.NAMES


# ------------------------------------------------------------------ basics
def t(dur, sr=SR):
    return np.arange(int(dur * sr)) / sr


def write(name, x, sr=SR, peak=0.5):
    x = np.asarray(x, dtype=np.float64)
    x = x - np.mean(x)
    m = np.max(np.abs(x)) or 1.0
    x = np.tanh(x / m * 1.15) / np.tanh(1.15) * peak  # gentle soft-clip to the target peak
    n = len(x)
    fade = min(int(0.004 * sr), n // 4)
    if fade > 0:
        x[:fade] *= np.linspace(0, 1, fade)
        x[-fade:] *= np.linspace(1, 0, fade)
    if name in RETIRED or name in SUPERSEDED:
        return
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def write_loop(name, x, sr=MSR, peak=0.5, xf=1.0):
    """A seamless loop: the tail crossfades into the head (equal power)."""
    n = int(xf * sr)
    a = np.linspace(0, np.pi / 2, n)
    head = x[:n] * np.sin(a) + x[-n:] * np.cos(a)
    y = np.concatenate([head, x[n:-n]])
    y = y - np.mean(y)
    m = np.max(np.abs(y)) or 1.0
    y = np.tanh(y / m * 1.1) / np.tanh(1.1) * peak
    if name in RETIRED:
        return
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())


def env(n, a=0.005, d=0.2, sr=SR, s=0.0, r=None):
    """Attack, then exponential decay toward sustain s; optional release ramp at the end."""
    tt = np.arange(n) / sr
    e = np.minimum(1.0, tt / max(a, 1e-4))
    dec = s + (1 - s) * np.exp(-np.maximum(0, tt - a) / max(d, 1e-4))
    e = e * dec
    if r:
        nr = min(n, int(r * sr))
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def bq(x, kind, f, q=0.7, sr=SR):
    f = min(f, sr * 0.45)
    if kind == "lp":
        b, a = signal.butter(2, f / (sr / 2), "low")
    elif kind == "hp":
        b, a = signal.butter(2, f / (sr / 2), "high")
    else:
        lo, hi = f / (1 + 0.5 / q), f * (1 + 0.5 / q)
        b, a = signal.butter(2, [lo / (sr / 2), min(hi / (sr / 2), 0.99)], "band")
    return signal.lfilter(b, a, x)


def noise(n):
    return rng.standard_normal(n)


def pink(n):
    w = rng.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w) * 3.0


def brown(n):
    x = np.cumsum(rng.standard_normal(n))
    return bq(x - np.convolve(x, np.ones(512) / 512, "same"), "hp", 20) * 0.05


def osc(freq, dur, kind="sine", sr=SR, vib=0.0, vib_rate=5.0):
    tt = t(dur, sr)
    f = np.broadcast_to(np.asarray(freq, dtype=np.float64), tt.shape) * (1 + vib * np.sin(2 * np.pi * vib_rate * tt))
    ph = 2 * np.pi * np.cumsum(f) / sr
    if kind == "sine":
        return np.sin(ph)
    if kind == "saw":  # band-limited-ish: a few harmonics
        return sum(np.sin(ph * k) / k for k in range(1, 9))
    if kind == "square":
        return sum(np.sin(ph * k) / k for k in range(1, 12, 2))
    if kind == "tri":
        return sum(((-1) ** ((k - 1) // 2)) * np.sin(ph * k) / (k * k) for k in range(1, 12, 2))
    return np.sin(ph)


def fm_bell(f, dur, sr=SR, ratio=3.5, index=2.5, decay=1.2):
    tt = t(dur, sr)
    e = np.exp(-tt / decay)
    mod = np.sin(2 * np.pi * f * ratio * tt) * index * np.exp(-tt / (decay * 0.5))
    return np.sin(2 * np.pi * f * tt + mod) * e * np.minimum(1, tt / 0.003)


def pluck(f, dur, sr=SR, bright=0.6, decay=0.996):
    n = int(dur * sr)
    p = max(2, int(round(sr / f)))
    burst = np.zeros(n)
    exc = bq(rng.uniform(-1, 1, p), "lp", 1500 + 5000 * bright, sr=sr)
    burst[:p] = exc
    a = np.zeros(p + 2)
    a[0] = 1
    a[p] = -decay * 0.5
    a[p + 1] = -decay * 0.5
    y = signal.lfilter([1.0], a, burst)
    return y * np.minimum(1, np.arange(n) / (0.002 * sr))


def formant(f0, dur, vowel="a", sr=SR, glide=0.0):
    F = {"a": (800, 1150, 2900), "o": (450, 800, 2830), "e": (400, 1700, 2600), "u": (350, 600, 2700)}[vowel]
    tt = t(dur, sr)
    src = osc(f0 * (1 + glide * tt / max(dur, 1e-3)), dur, "saw", sr, vib=0.012, vib_rate=6)
    return sum(bq(src, "bp", fv, q=6.0, sr=sr) * g for fv, g in zip(F, (1.0, 0.6, 0.25)))


def reverb(x, sr=SR, mix=0.25, size=1.0):
    out = np.zeros(len(x))
    for d, g in ((0.0297, 0.77), (0.0371, 0.74), (0.0411, 0.72), (0.0437, 0.70)):
        k = int(d * size * sr)
        a = np.zeros(k + 1)
        a[0] = 1
        a[k] = -g
        out += signal.lfilter([1.0], a, x)
    for d, g in ((0.005, 0.7), (0.0017, 0.7)):
        k = int(d * sr)
        b = np.zeros(k + 1)
        b[0] = -g
        b[k] = 1
        a = np.zeros(k + 1)
        a[0] = 1
        a[k] = -g
        out = signal.lfilter(b, a, out)
    out = bq(out, "lp", 5000, sr=sr)
    return x * (1 - mix) + out * mix * 0.35


def pad_to(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def note(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


# ------------------------------------------------------------------ effects
def sfx():
    # UI: soft and short
    n = int(0.05 * SR)
    write("click", (osc(1250, 0.05) * 0.7 + osc(2500, 0.05) * 0.2) * env(n, 0.001, 0.009), peak=0.28)
    n = int(0.09 * SR)
    write("flip", bq(noise(n), "bp", 3200, 1.2) * env(n, 0.002, 0.025) + osc(180, 0.09) * env(n, 0.001, 0.02) * 0.6, peak=0.3)
    n = int(0.5 * SR)
    tear = bq(noise(n), "bp", 2400, 0.9) * (0.4 + 0.6 * np.abs(bq(noise(n), "lp", 30))) * env(n, 0.01, 0.2)
    write("tear", tear, peak=0.35)
    coin = fm_bell(1976, 0.5, ratio=2.0, index=1.2, decay=0.12)
    c2 = np.concatenate([np.zeros(int(0.06 * SR)), fm_bell(2637, 0.44, ratio=2.0, index=1.0, decay=0.12)])
    write("coin", pad_to(coin, len(c2)) + c2 * 0.8, peak=0.3)
    write("chime", reverb(fm_bell(988, 1.2, ratio=2.0, index=1.5, decay=0.5) + fm_bell(1480, 1.2, ratio=2.0, index=1.0, decay=0.4) * 0.5), peak=0.33)
    holo = np.zeros(int(1.6 * SR))
    for i, m in enumerate((84, 88, 91, 96)):
        b = fm_bell(note(m), 1.6 - i * 0.08, ratio=2.0, index=1.3, decay=0.45)
        s = int(i * 0.08 * SR)
        holo[s:s + len(b)] += b * 0.7
    write("holo", reverb(holo, mix=0.35), peak=0.33)
    n = int(0.22 * SR)
    tt = t(0.22)
    write("stamp", np.sin(2 * np.pi * np.cumsum(55 + 50 * np.exp(-tt * 30)) / SR) * env(n, 0.001, 0.06) + bq(noise(n), "lp", 900) * env(n, 0.001, 0.015) * 0.5, peak=0.42)
    # combat: sword clashes (inharmonic metal partials), three variants
    for k, parts in enumerate(((1180, 2870, 4130), (1340, 3120, 4560), (990, 2650, 3790))):
        n = int(0.3 * SR)
        tt = t(0.3)
        metal = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) * np.exp(-tt * (12 + i * 6)) * (0.9 ** i) for i, f in enumerate(parts))
        hit = metal * 0.6 + bq(noise(n), "bp", 1800, 1.0) * env(n, 0.0005, 0.012) * 0.8 + osc(140, 0.3) * env(n, 0.001, 0.03) * 0.5
        write("hit_%d" % (k + 1), hit, peak=0.4)
        if k == 0:
            write("hit", hit, peak=0.4)
    n = int(0.25 * SR)
    write("shield", osc(170, 0.25) * env(n, 0.001, 0.05) + bq(noise(n), "bp", 700, 1.5) * env(n, 0.001, 0.03) * 0.8
          + np.sin(2 * np.pi * 2100 * t(0.25)) * np.exp(-t(0.25) * 25) * 0.25, peak=0.4)
    n = int(0.2 * SR)
    tt = t(0.2)
    sweep = bq(noise(n), "bp", 2500, 1.0) * np.exp(-tt * 14)
    write("arrow", sweep * 0.6 + osc(900 * np.exp(-tt * 3), 0.2) * env(n, 0.002, 0.03) * 0.3, peak=0.26)
    write("death", formant(130, 0.32, "o", glide=-0.35) * env(int(0.32 * SR), 0.01, 0.15), peak=0.3)
    write("king_hurt", formant(115, 0.28, "a", glide=-0.25) * env(int(0.28 * SR), 0.005, 0.12), peak=0.42)
    n = int(0.6 * SR)
    tt = t(0.6)
    kick = np.sin(2 * np.pi * np.cumsum(44 + 60 * np.exp(-tt * 18)) / SR) * env(n, 0.001, 0.25)
    skin = bq(noise(n), "bp", 260, 1.5) * env(n, 0.001, 0.07) * 0.5
    write("drum", reverb(kick + skin, mix=0.2), peak=0.48)
    # brass horn: harmonics with vibrato, a slow swell, filtered
    tt = t(1.9)
    n = len(tt)
    brass = osc(110, 1.9, "saw", vib=0.006, vib_rate=5.2) + osc(110 * 1.003, 1.9, "saw") * 0.6
    brass = bq(brass, "lp", 900 + 1400 * np.minimum(1, tt[-1]), q=0.8)
    write("horn", reverb(brass * env(n, 0.18, 2.0, s=0.7, r=0.5), mix=0.3), peak=0.45)
    a = osc(note(50), 0.45, "saw", vib=0.005) * env(int(0.45 * SR), 0.05, 1, s=0.8, r=0.1)
    b = osc(note(57), 0.9, "saw", vib=0.008) * env(int(0.9 * SR), 0.05, 1, s=0.8, r=0.4)
    write("charge", reverb(bq(np.concatenate([a, b]), "lp", 1800), mix=0.3), peak=0.45)
    al = np.zeros(int(1.2 * SR))
    for s in (0.0, 0.45):
        bl = fm_bell(660, 0.75, ratio=1.4, index=2.0, decay=0.35)
        i0 = int(s * SR)
        al[i0:i0 + len(bl)] += bl
    write("alarm", reverb(al), peak=0.4)
    tt = t(1.4)
    n = len(tt)
    growl = formant(72, 1.4, "o", glide=-0.2) * (1 + 0.4 * np.sin(2 * np.pi * 23 * tt)) + bq(noise(n), "bp", 350, 1.0) * 0.4
    write("boss_roar", reverb(growl * env(n, 0.08, 0.9, r=0.3), mix=0.35), peak=0.5)
    n = int(0.32 * SR)
    tt = t(0.32)
    wh = bq(noise(n), "bp", 900, 1.2) * np.sin(np.pi * tt / 0.32) ** 2
    write("whoosh", wh, peak=0.2)
    # stings
    fan = np.zeros(int(2.0 * SR))
    for i, m in enumerate((60, 64, 67, 72)):
        s = int(i * 0.14 * SR)
        x = bq(osc(note(m), 2.0 - i * 0.14, "saw", vib=0.004), "lp", 2200) * env(int((2.0 - i * 0.14) * SR), 0.02, 0.9, s=0.3, r=0.3)
        fan[s:s + len(x)] += x
    write("victory", reverb(fan, mix=0.3), peak=0.42)
    dfe = np.zeros(int(2.2 * SR))
    for i, m in enumerate((57, 55, 52, 45)):
        s = int(i * 0.3 * SR)
        x = bq(osc(note(m), 2.2 - i * 0.3, "saw"), "lp", 1100) * env(int((2.2 - i * 0.3) * SR), 0.05, 0.8, s=0.2, r=0.3)
        dfe[s:s + len(x)] += x
    write("defeat", reverb(dfe, mix=0.35), peak=0.4)
    n = int(1.4 * SR)
    crowd = sum(formant(rng.uniform(150, 260), 1.4, rng.choice(["a", "o", "e"]), glide=rng.uniform(-0.1, 0.2)) for _ in range(10))
    write("cheer", reverb(crowd * np.sin(np.pi * t(1.4) / 1.4) ** 1.5, mix=0.4), peak=0.35)
    tt = t(3.0)
    sw = sum(bq(osc(note(m), 3.0, "saw"), "lp", 1600) for m in (62, 66, 69, 74)) * np.minimum(1, tt / 1.2) * np.exp(-np.maximum(0, tt - 1.6) * 2)
    write("swell", reverb(sw, mix=0.35), peak=0.4)
    n = int(0.6 * SR)
    write("splash", bq(noise(n), "bp", 1200, 0.8) * env(n, 0.005, 0.18), peak=0.3)
    n = int(0.25 * SR)
    write("dig", bq(noise(n), "lp", 700) * env(n, 0.003, 0.06), peak=0.3)
    for name, f, ln in (("step_grass", 700, 0.07), ("step_snow", 1100, 0.1), ("step_sand", 900, 0.08), ("step_stone", 1600, 0.05)):
        n = int(ln * SR)
        write(name, bq(noise(n), "bp", f, 1.2) * env(n, 0.002, ln / 4), peak=0.18)
    # battle cries: four voices, played at the king's pitch
    for k, (f0, vow, gl, dur) in enumerate(((150, "a", 0.25, 0.7), (190, "o", -0.15, 0.6), (120, "a", 0.1, 0.9), (210, "e", 0.35, 0.55))):
        n = int(dur * SR)
        cry = formant(f0, dur, vow, glide=gl) * env(n, 0.03, dur * 0.7, s=0.3, r=0.12)
        write("cry_%d" % k, reverb(cry, mix=0.3), peak=0.45)
    # ambient loops: soft textures, no hiss
    n = int(8.0 * MSR)
    rumble = bq(brown(n), "lp", 160, sr=MSR) * 2.0
    crack = np.zeros(n)
    for i in rng.integers(0, n - 400, 70):
        c = bq(rng.uniform(-1, 1, 300), "bp", rng.uniform(1500, 3500), 2.0, sr=MSR) * np.exp(-np.arange(300) / 40)
        crack[i:i + 300] += c * rng.uniform(0.2, 0.7)
    write_loop("loop_fire", rumble + crack * 0.5, peak=0.3)
    rain = bq(pink(n), "bp", 1400, 0.5, sr=MSR) * 0.5 + bq(pink(n), "lp", 400, sr=MSR) * 0.4
    write_loop("loop_rain", rain, peak=0.25)
    wind = bq(brown(n), "lp", 450, sr=MSR) * (0.6 + 0.4 * np.sin(np.linspace(0, 4 * np.pi, n)))
    write_loop("loop_wind", wind, peak=0.25)


# ------------------------------------------------------------------ music
class Song:
    def __init__(self, bpm, bars, beats=4, sr=MSR):
        self.sr = sr
        self.beat = 60.0 / bpm
        self.n = int(bars * beats * self.beat * sr)
        self.out = np.zeros(self.n + sr * 3)
        self.bars = bars
        self.beats = beats

    def put(self, x, at_beats, gain=1.0):
        s = int(at_beats * self.beat * self.sr)
        e = min(len(self.out), s + len(x))
        self.out[s:e] += x[:e - s] * gain

    def done(self, name, verb=0.25, peak=0.55):
        y = reverb(self.out, self.sr, mix=verb, size=1.2)
        # wrap the reverb tail onto the start, then crossfade the seam
        tail = y[self.n:]
        y = y[:self.n].copy()
        y[:len(tail)] += tail
        write_loop(name, np.concatenate([y, y[:int(0.6 * self.sr)]]), self.sr, peak=peak, xf=0.6)


def chord(root, scale, deg):
    return [root + scale[(deg + k) % len(scale)] + 12 * ((deg + k) // len(scale)) for k in (0, 2, 4)]


def inst(kind, m, dur, sr=MSR):
    f = note(m)
    n = int(dur * sr)
    if kind == "lute":
        return pluck(f, dur, sr, 0.55) * 0.8
    if kind == "bell":
        return fm_bell(f, dur, sr, ratio=2.0, index=1.4, decay=dur * 0.45) * 0.6
    if kind == "pad":
        x = sum(bq(osc(f * d, dur, "saw", sr), "lp", 900, sr=sr) for d in (1.0, 1.006, 0.994)) / 3
        return x * env(n, dur * 0.3, 10, sr=sr, s=1.0, r=dur * 0.3)
    if kind == "choir":
        x = sum(formant(f * d, dur, "a", sr) for d in (1.0, 1.005, 0.996)) / 3
        return x * env(n, dur * 0.35, 10, sr=sr, s=1.0, r=dur * 0.3) * 1.5
    if kind == "bass":
        return bq(osc(f, dur, "saw", sr), "lp", 400, sr=sr) * env(n, 0.01, dur * 0.6, sr=sr, s=0.5, r=0.05)
    if kind == "brass":
        return bq(osc(f, dur, "saw", sr, vib=0.005), "lp", 1500, sr=sr) * env(n, 0.06, 1.0, sr=sr, s=0.75, r=0.08)
    if kind == "lead":
        return bq(osc(f, dur, "square", sr, vib=0.006), "lp", 2200, sr=sr) * env(n, 0.02, 0.5, sr=sr, s=0.6, r=0.06) * 0.6
    if kind == "flute":
        return bq(osc(f, dur, "tri", sr, vib=0.01), "lp", 3000, sr=sr) * env(n, 0.06, 1.0, sr=sr, s=0.8, r=0.1)
    if kind == "arp":
        return bq(osc(f, dur, "square", sr), "lp", 1800 + 1200 * rng.random(), sr=sr) * env(n, 0.003, dur * 0.4, sr=sr) * 0.5
    return osc(f, dur, "sine", sr)


def drum(kind, sr=MSR):
    if kind == "kick":
        tt = t(0.5, sr)
        return np.sin(2 * np.pi * np.cumsum(46 + 70 * np.exp(-tt * 22)) / sr) * env(len(tt), 0.001, 0.22, sr=sr)
    if kind == "taiko":
        tt = t(0.8, sr)
        return (np.sin(2 * np.pi * np.cumsum(62 + 40 * np.exp(-tt * 10)) / sr) + bq(noise(len(tt)), "bp", 220, 2.0, sr=sr) * 0.3) * env(len(tt), 0.001, 0.3, sr=sr)
    if kind == "snare":
        n = int(0.3 * sr)
        return bq(noise(n), "bp", 1800, 0.8, sr=sr) * env(n, 0.001, 0.07, sr=sr) * 0.6 + osc(190, 0.3, sr=sr) * env(n, 0.001, 0.04, sr=sr) * 0.4
    if kind == "frame":
        n = int(0.35 * sr)
        return bq(noise(n), "bp", 420, 2.5, sr=sr) * env(n, 0.001, 0.06, sr=sr) + osc(110, 0.35, sr=sr) * env(n, 0.001, 0.08, sr=sr) * 0.5
    if kind == "shaker":
        n = int(0.12 * sr)
        return bq(noise(n), "hp", 5000, sr=sr) * env(n, 0.005, 0.03, sr=sr) * 0.25
    if kind == "tom":
        tt = t(0.5, sr)
        return np.sin(2 * np.pi * np.cumsum(95 + 40 * np.exp(-tt * 12)) / sr) * env(len(tt), 0.001, 0.2, sr=sr)
    return np.zeros(10)


def song(name, root, scale, prog, bpm, lead, comp, kit, bass=True, bars_per=2, melody_density=0.55, verb=0.25, peak=0.5, extra=None):
    S = Song(bpm, len(prog) * bars_per)
    bt = S.beats
    rng_m = np.random.default_rng(abs(hash(name)) % 1000)
    for ci, deg in enumerate(prog):
        ch = chord(root, scale, deg)
        bar0 = ci * bars_per * bt
        span = bars_per * bt * S.beat
        if comp:
            for m in ch:
                S.put(inst(comp, m, span + 0.5), bar0, 0.22)
        if bass:
            for k in range(bars_per * bt // 2):
                S.put(inst("bass", ch[0] - 12, S.beat * 1.9), bar0 + k * 2, 0.5)
        # melody: a stepwise line on chord tones
        pos = 0.0
        last = ch[2] + 12
        while pos < bars_per * bt and lead:
            dur = rng_m.choice([0.5, 1.0, 1.0, 1.5, 2.0])
            if rng_m.random() < melody_density:
                cand = [m + 12 for m in ch] + [root + 12 + s for s in scale]
                cand.sort(key=lambda m: abs(m - last) + rng_m.random() * 3)
                last = cand[0]
                S.put(inst(lead, last, dur * S.beat + 0.3), bar0 + pos, 0.32)
            pos += dur
    for b in range(S.bars):
        for k, (kind, beats, gain) in enumerate(kit):
            for bb in beats:
                S.put(drum(kind), b * bt + bb, gain)
    if extra:
        extra(S)
    S.done(name, verb=verb, peak=peak)


def all_music():
    major = [0, 2, 4, 5, 7, 9, 11]
    dorian = [0, 2, 3, 5, 7, 9, 10]
    aeolian = [0, 2, 3, 5, 7, 8, 10]
    phryg = [0, 1, 3, 5, 7, 8, 10]
    penta = [0, 3, 5, 7, 10]
    song("music_village", 55, major, [0, 3, 4, 0, 5, 3, 4, 4], 88, "lute", "pad", [("frame", [0, 2], 0.25), ("shaker", [1, 3], 0.5)], melody_density=0.6)
    song("music_night", 50, aeolian, [0, 5, 3, 4], 60, "bell", "pad", [], bass=False, melody_density=0.35, verb=0.4, peak=0.42)
    song("music_plan", 50, dorian, [0, 3, 0, 4, 5, 3, 4, 0], 72, "bell", "pad", [("frame", [0], 0.25)], melody_density=0.4, verb=0.35, peak=0.45)
    song("music_battle_hist", 50, aeolian, [0, 5, 6, 4, 0, 5, 3, 4], 118, "brass", "pad",
         [("taiko", [0, 2.5], 0.6), ("snare", [1, 3], 0.35), ("frame", [1.5, 3.5], 0.3)], melody_density=0.6)
    song("music_battle_pre", 45, penta, [0, 2, 0, 3, 0, 2, 4, 3], 108, "flute", "choir",
         [("taiko", [0, 1.5, 2, 3], 0.55), ("tom", [2.5, 3.5], 0.4), ("shaker", [0.5, 1, 2.5, 3], 0.6)], melody_density=0.45)
    song("music_battle_myth", 52, dorian, [0, 4, 3, 0, 5, 4, 6, 4], 100, "bell", "choir",
         [("taiko", [0, 2], 0.55), ("snare", [3], 0.3), ("frame", [1, 1.5, 3.5], 0.3)], melody_density=0.55, verb=0.4)

    def arps(S):
        for b in range(S.bars):
            for k in range(8):
                S.put(inst("arp", 57 + [0, 3, 7, 12, 15, 12, 7, 3][k], S.beat * 0.45), b * 4 + k * 0.5, 0.35)
    song("music_battle_future", 45, aeolian, [0, 5, 3, 4, 0, 6, 5, 4], 128, "lead", "pad",
         [("kick", [0, 1, 2, 3], 0.55), ("snare", [1, 3], 0.4), ("shaker", [0.5, 1.5, 2.5, 3.5], 0.5)], melody_density=0.5, extra=arps)
    song("music_boss", 47, phryg, [0, 1, 0, 6, 0, 1, 3, 1], 138, "brass", "choir",
         [("taiko", [0, 0.5, 2, 2.5], 0.6), ("snare", [1, 3], 0.4), ("tom", [3.5], 0.4)], melody_density=0.65, verb=0.3, peak=0.55)
    # "music_battle" (used by the raid) is an alias of music_battle_hist in scripts/core/sound.gd

# ------------------------------------------------------------------ booster opening (own RNG: the sounds above stay identical)
def pack_sfx():
    r = np.random.default_rng(404)

    def nz(n):
        return r.standard_normal(n)

    # the wrapper rustling as it strains in your hands
    n = int(0.35 * SR)
    am = np.abs(bq(nz(n), "lp", 18)) * 2.0
    write("pack_rustle", bq(nz(n), "bp", 3800, 0.8) * am * env(n, 0.03, 0.2), peak=0.22)
    # the long rip: a crackling tear that rises in pitch
    n = int(0.55 * SR)
    tt = t(0.55)
    crack = (r.random(n) < 0.012).astype(float) * r.standard_normal(n) * 0.8
    sweep = np.zeros(n)
    for k, f in enumerate(np.linspace(1400, 4200, 8)):
        a, b = int(k * n / 8), int((k + 1) * n / 8)
        sweep[a:b] = bq(nz(b - a), "bp", f, 1.4)
    rip = (sweep * (0.5 + 0.5 * np.abs(bq(nz(n), "lp", 40))) + bq(crack, "hp", 1500)) * env(n, 0.02, 0.25, s=0.6, r=0.12)
    write("rip", rip + osc(90, 0.55) * env(n, 0.001, 0.08) * 0.4, peak=0.4)
    # a card sliding out of the pack
    n = int(0.12 * SR)
    write("deal", bq(nz(n), "bp", 5200, 1.0) * env(n, 0.004, 0.06) + bq(nz(n), "lp", 700) * env(n, 0.001, 0.02) * 0.4, peak=0.26)
    # a rare: a bright two-note sparkle
    sp = np.zeros(int(0.9 * SR))
    for i, m in enumerate((88, 95)):
        b = fm_bell(note(m), 0.8, ratio=2.0, index=1.4, decay=0.3)
        s0 = int(i * 0.07 * SR)
        sp[s0:s0 + len(b)] += b
    write("reveal_rare", reverb(sp, mix=0.3), peak=0.32)
    # an epic: a whoosh into a low boom and a rising arpeggio
    n = int(1.6 * SR)
    tt = t(1.6)
    whoosh = bq(nz(n), "bp", 900 + 2000 * np.clip(tt / 0.25, 0, 1).mean(), 0.7) * env(n, 0.2, 0.15)
    boom = np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-tt * 18)) / SR) * env(n, 0.001, 0.5)
    arp = np.zeros(n)
    for i, m in enumerate((76, 80, 83, 88, 92)):
        b = fm_bell(note(m), 0.9, ratio=2.0, index=1.2, decay=0.35)
        s0 = int((0.12 + i * 0.06) * SR)
        arp[s0:s0 + len(b)] += b[:max(0, n - s0)] * 0.6
    write("reveal_epic", reverb(pad_to(whoosh * 0.5, n) + boom * 0.9 + arp, mix=0.3, size=1.3), peak=0.45)
    # a mythic: a slam, a shimmering choir tail
    n = int(2.4 * SR)
    tt = t(2.4)
    slam = np.sin(2 * np.pi * np.cumsum(38 + 120 * np.exp(-tt * 14)) / SR) * env(n, 0.001, 0.7)
    slam += bq(nz(n), "lp", 2500) * env(n, 0.001, 0.08) * 0.8
    shim = np.zeros(n)
    for i, m in enumerate((72, 79, 84, 88, 91, 96)):
        shim += osc(note(m), 2.4, vib=0.004, vib_rate=5.5 + i * 0.3) * env(n, 0.25, 1.4, s=0.0) * (0.35 - i * 0.03)
    write("reveal_mythic", reverb(slam + shim, mix=0.4, size=1.6), peak=0.5)
    # holding a mythic: a rising riser (about a second)
    n = int(1.0 * SR)
    tt = t(1.0)
    f = 200 + 900 * tt ** 2
    riser = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + bq(nz(n), "bp", 2500, 1.0) * tt * 0.6
    write("pack_charge", riser * env(n, 0.3, 0.05, s=1.0, r=0.03) * (0.3 + 0.7 * tt), peak=0.32)

# ------------------------------------------------------------------ deaths and kills (own RNG: the sounds above stay identical)
def battle_sfx():
    r = np.random.default_rng(1414)

    def nz(n):
        return r.standard_normal(n)

    # your soldier falls: a body thud and a short clatter of kit (three takes)
    for k, (f0, clat) in enumerate(((70, 2600), (58, 3100), (82, 2200))):
        n = int(0.42 * SR)
        tt = t(0.42)
        thud = np.sin(2 * np.pi * np.cumsum(f0 + 40 * np.exp(-tt * 25)) / SR) * env(n, 0.002, 0.12)
        thud += bq(nz(n), "lp", 400) * env(n, 0.001, 0.05) * 0.8
        cl = np.zeros(n)
        for j in range(3 + k):
            s0 = int((0.05 + j * 0.045 + r.random() * 0.02) * SR)
            m = int(0.06 * SR)
            cl[s0:s0 + m] += bq(nz(m), "bp", clat + r.random() * 600, 3.0) * env(m, 0.001, 0.02) * (0.6 - j * 0.1)
        write("fall_%d" % (k + 1), reverb(thud + cl * 0.7, mix=0.12), peak=0.38)
    # an enemy drops: a crunchy hit and a short bright ting (three takes)
    for k, (fc, ting) in enumerate(((1800, 1568), (2300, 1760), (1500, 1976))):
        n = int(0.3 * SR)
        tt = t(0.3)
        crunch = bq(nz(n), "bp", fc, 0.9) * env(n, 0.001, 0.03) * 1.2
        crunch += np.sin(2 * np.pi * np.cumsum(140 + 300 * np.exp(-tt * 60)) / SR) * env(n, 0.001, 0.05)
        tg = fm_bell(ting, 0.3, ratio=2.0, index=0.9, decay=0.08)
        write("kill_%d" % (k + 1), crunch + pad_to(np.concatenate([np.zeros(int(0.015 * SR)), tg]), n) * 0.45, peak=0.36)
    # a whole company has fallen: a deep tolling bell
    write("toll", reverb(fm_bell(98, 3.0, ratio=2.76, index=2.2, decay=1.6) + pad_to(fm_bell(196, 2.5, ratio=2.0, index=1.0, decay=1.0), int(3.0 * SR)) * 0.4, mix=0.4, size=1.6), peak=0.42)
    # a kill streak: a quick rising blip
    n = int(0.18 * SR)
    tt = t(0.18)
    write("streak", np.sin(2 * np.pi * np.cumsum(700 + 1400 * tt / 0.18) / SR) * env(n, 0.003, 0.08), peak=0.25)


# ------------------------------------------------------------------ wave-end cinematics (own RNG: the sounds above stay identical)
def cine_sfx():
    r = np.random.default_rng(2626)

    def nz(n):
        return r.standard_normal(n)

    def brass(m, dur, a=0.015, d=0.5, s=0.55, rel=0.2, bright=2600):
        n = int(dur * SR)
        x = osc(note(m), dur, "saw", vib=0.004, vib_rate=5.5) + osc(note(m) * 1.004, dur, "saw") * 0.5
        return bq(x, "lp", bright, q=0.8) * env(n, a, d, s=s, r=rel)

    def crash(dur, f=6000):
        n = int(dur * SR)
        return bq(nz(n), "hp", f, 0.7) * np.exp(-t(dur) * 3.2) * np.minimum(1, t(dur) / 0.002)

    def thump(dur, f0=46, sweep=90, k=16):
        n = int(dur * SR)
        tt = t(dur)
        return np.sin(2 * np.pi * np.cumsum(f0 + sweep * np.exp(-tt * k)) / SR) * env(n, 0.001, dur * 0.35)

    # the banner lands: a deep thump, a metal ring and a short crash
    n = int(1.0 * SR)
    ring = sum(np.sin(2 * np.pi * f * t(1.0)) * np.exp(-t(1.0) * (5 + i * 3)) * (0.5 ** i) for i, f in enumerate((523, 1310, 2093)))
    write("cine_slam", reverb(thump(1.0) * 1.2 + ring * 0.35 + crash(1.0, 4000) * 0.5, mix=0.3, size=1.3), peak=0.5)
    # wave cleared: da-da-DAAA, a bright major chord with a cymbal swell
    dur = 2.4
    n = int(dur * SR)
    fan = np.zeros(n)
    for at, ms, ln in ((0.0, (67, 72), 0.12), (0.13, (67, 72), 0.12), (0.27, (72, 76, 79, 84), 2.1)):
        s0 = int(at * SR)
        for m in ms:
            x = brass(m, ln, d=0.08 if ln < 0.2 else 0.9, s=0.2 if ln < 0.2 else 0.5)
            fan[s0:s0 + len(x)] += x[:n - s0] * 0.5
    fan += pad_to(np.concatenate([np.zeros(int(0.27 * SR)), crash(2.0)]), n) * 0.35
    fan += pad_to(np.concatenate([np.zeros(int(0.27 * SR)), thump(1.0, 55, 60)]), n) * 0.6
    write("cine_fanfare", reverb(fan, mix=0.32, size=1.2), peak=0.46)
    # a boss beaten / the campaign won: a rising arpeggio, timpani roll and a long royal chord
    dur = 4.0
    n = int(dur * SR)
    big = np.zeros(n)
    for i, m in enumerate((60, 64, 67, 72, 76)):
        s0 = int(i * 0.1 * SR)
        x = brass(m, 0.16, d=0.1, s=0.3)
        big[s0:s0 + len(x)] += x * 0.45
    s0 = int(0.55 * SR)
    for m in (60, 67, 72, 76, 79, 84):
        x = brass(m, 3.3, a=0.03, d=1.4, s=0.55, rel=0.6, bright=3000)
        big[s0:s0 + len(x)] += x[:n - s0] * 0.4
    for k in range(12):  # the timpani roll into the hit
        tm = thump(0.3, 70, 40, 22) * (0.25 + 0.5 * k / 12)
        a0 = int(k * 0.042 * SR)
        big[a0:a0 + len(tm)] += tm
    big += pad_to(np.concatenate([np.zeros(s0), thump(1.4, 48, 80) * 1.3 + crash(1.4, 3500)[:int(1.4 * SR)] * 0.6]), n)
    big += pad_to(np.concatenate([np.zeros(s0), crash(3.0, 7000)]), n) * 0.3
    write("cine_fanfare_big", reverb(big, mix=0.38, size=1.5), peak=0.5)
    # the king falls: a very low boom, a sub drop and a rumble that rolls away
    dur = 3.2
    n = int(dur * SR)
    tt = t(dur)
    boom = np.sin(2 * np.pi * np.cumsum(30 + 70 * np.exp(-tt * 9)) / SR) * env(n, 0.002, 1.3)
    boom += bq(brown(n), "lp", 180) * np.exp(-tt * 1.4) * np.minimum(1, tt / 0.01) * 1.6
    boom += bq(nz(n), "lp", 1400) * env(n, 0.001, 0.06) * 0.7
    write("cine_boom", reverb(boom, mix=0.4, size=1.8), peak=0.55)
    # the words crack like stone: dry snaps over a grinding scrape
    dur = 0.9
    n = int(dur * SR)
    cr = np.zeros(n)
    for k in range(7):
        s0 = int((0.02 + k * 0.09 + r.random() * 0.04) * SR)
        m = int(0.05 * SR)
        cr[s0:s0 + m] += bq(nz(m), "bp", 1800 + r.random() * 2600, 2.5) * env(m, 0.0005, 0.012) * (1.0 - k * 0.1)
    cr += bq(nz(n), "bp", 500, 1.2) * env(n, 0.02, 0.3) * 0.35
    write("cine_crack", reverb(cr, mix=0.25), peak=0.42)
    # the shine sweeping across the banner: a quick glassy run up
    sh = np.zeros(int(0.9 * SR))
    for i, m in enumerate((84, 88, 91, 96, 100)):
        b = fm_bell(note(m), 0.6, ratio=2.0, index=0.8, decay=0.18)
        s0 = int(i * 0.045 * SR)
        sh[s0:s0 + len(b)] += b * (0.5 + i * 0.1)
    write("cine_shine", reverb(sh, mix=0.35), peak=0.28)


# ------------------------------------------------------------------ the enemy abilities and battle weather (own RNG: every sound above stays identical)
def abil_sfx():
    r = np.random.default_rng(5151)

    def nz(n):
        return r.standard_normal(n)

    def pink(n):  # this section's own pink and brown noise (the shared ones draw on the global RNG)
        return signal.lfilter([0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400], nz(n)) * 3.0

    def brown(n):
        x = np.cumsum(nz(n))
        return bq(x - np.convolve(x, np.ones(512) / 512, "same"), "hp", 20) * 0.05

    def seg(dur):
        return int(dur * SR), t(dur)

    def boom(dur, f0=40, sweep=70, k=9, crack=0.6, lp=900):
        n, tt = seg(dur)
        body = np.sin(2 * np.pi * np.cumsum(f0 + sweep * np.exp(-tt * k)) / SR) * env(n, 0.002, dur * 0.3)
        rumble = bq(nz(n), "lp", lp) * env(n, 0.004, dur * 0.4) * 1.2
        cr = bq(nz(n), "hp", 2500) * env(n, 0.0005, 0.03) * crack
        return body + rumble + cr

    def whoosh(dur, f0=600, f1=2400, q=1.2):
        n, tt = seg(dur)
        x = nz(n)
        out = np.zeros(n)
        steps = 24
        for j in range(steps):
            a, b = j * n // steps, (j + 1) * n // steps
            f = f0 + (f1 - f0) * (j / steps)
            out[a:b] = bq(x, "bp", f, q)[a:b]
        return out * np.sin(np.pi * tt / dur) ** 1.5

    def place(n, parts):
        out = np.zeros(n)
        for at, x, g in parts:
            s0 = int(at * SR)
            m = min(len(x), n - s0)
            if m > 0:
                out[s0:s0 + m] += x[:m] * g
        return out

    def shot(f=1800, dur=0.35, body=110):
        n, tt = seg(dur)
        return (bq(nz(n), "bp", f, 0.7) * env(n, 0.0005, 0.04) * 1.4 + np.sin(2 * np.pi * np.cumsum(body + 200 * np.exp(-tt * 50)) / SR) * env(n, 0.001, 0.06)
                + bq(nz(n), "lp", 600) * env(n, 0.002, dur * 0.4) * 0.5)

    # thrown and loosed
    write("abil_throw", whoosh(0.35, 400, 1600) + place(int(0.35 * SR), [(0.0, bq(nz(4000), "lp", 300) * env(4000, 0.001, 0.02), 0.6)]), peak=0.3)
    n = int(0.6 * SR)
    bows = np.zeros(n)
    for j in range(7):
        m = int(0.12 * SR)
        tw = osc(220 + r.random() * 120, 0.12, "saw") * env(m, 0.001, 0.03)
        bows = bows + place(n, [(j * 0.03 + r.random() * 0.02, bq(tw, "lp", 1800), 0.5 + r.random() * 0.3)])
    write("abil_bows", reverb(bows + whoosh(0.6, 1500, 3500, 2.0) * 0.4, mix=0.15), peak=0.34)
    n = int(0.9 * SR)
    hail = np.zeros(n)
    for j in range(28):
        m = int(0.05 * SR)
        hail = hail + place(n, [(r.random() * 0.75, bq(nz(m), "bp", 1200 + r.random() * 1600, 2.0) * env(m, 0.0005, 0.012), 0.4 + r.random() * 0.6)])
    write("abil_arrows_land", hail + bq(nz(n), "lp", 500) * env(n, 0.01, 0.3) * 0.3, peak=0.32)
    n, tt = seg(0.4)
    write("abil_twang", bq(osc(150 * (1 + 0.3 * np.exp(-tt * 30)), 0.4, "saw"), "lp", 2200) * env(n, 0.001, 0.12) + bq(nz(n), "bp", 900, 1.5) * env(n, 0.001, 0.02), peak=0.36)
    n, tt = seg(0.9)
    creak = bq(osc(70 + 25 * np.sin(tt * 9), 0.9, "saw"), "bp", 500, 2.0) * env(n, 0.05, 0.4, s=0.4, r=0.2)
    write("abil_creak", reverb(creak + place(n, [(0.55, whoosh(0.35, 200, 900), 0.8)]), mix=0.2), peak=0.36)
    write("abil_thunk", place(int(0.3 * SR), [(0.0, bq(nz(3000), "bp", 300, 1.2) * env(3000, 0.001, 0.03), 1.0), (0.0, osc(90, 0.25) * env(int(0.25 * SR), 0.001, 0.06), 0.7)]), peak=0.38)
    write("abil_splinter", reverb(place(int(0.6 * SR), [(k * 0.04, bq(nz(5000), "bp", 1500 + k * 400, 3.0) * env(5000, 0.0005, 0.03), 1.0 - k * 0.15) for k in range(6)]), mix=0.2), peak=0.38)
    # impacts and blasts, small to world-ending
    write("abil_thud", boom(0.6, 38, 50, 14, 0.2, 400), peak=0.42)
    write("abil_impact", reverb(boom(0.9, 34, 70, 10, 0.8, 1200) + place(int(0.9 * SR), [(0.02, bq(nz(20000), "bp", 700, 0.6) * env(20000, 0.003, 0.15), 0.6)]), mix=0.2), peak=0.48)
    write("abil_boom_s", reverb(boom(0.8, 46, 80, 14, 0.7, 1500), mix=0.15), peak=0.42)
    write("abil_boom", reverb(boom(1.6, 32, 70, 7, 0.9, 1100), mix=0.3, size=1.4), peak=0.5)
    n, tt = seg(5.0)
    nk = boom(5.0, 22, 60, 2.2, 1.0, 600) * 1.4 + bq(brown(n), "lp", 200) * env(n, 0.3, 2.5) * 30
    nk += bq(nz(n), "lp", 2500) * env(n, 0.001, 0.4) * 0.8
    write("abil_nuke", reverb(nk, mix=0.45, size=2.0), peak=0.58)
    n, tt = seg(3.0)
    write("abil_orbital", reverb(boom(3.0, 30, 120, 4, 1.0, 1800) + osc(2400 * np.exp(-tt * 3) + 200, 3.0) * env(n, 0.001, 0.25) * 0.4, mix=0.4, size=1.8), peak=0.55)
    n, tt = seg(1.4)
    write("abil_charge", reverb(osc(150 + 1400 * (tt / 1.4) ** 2, 1.4, "saw") * env(n, 0.6, 9.0, s=1.0, r=0.05) * 0.25
          + bq(nz(n), "bp", 3000, 1.0) * (tt / 1.4) ** 2 * 0.4, mix=0.3), peak=0.32)
    n, tt = seg(3.4)
    siren = osc(480 + 260 * (0.5 - 0.5 * np.cos(2 * np.pi * tt / 1.7)), 3.4, "saw")
    write("abil_siren", reverb(bq(siren, "lp", 1600) * env(n, 0.2, 9.0, s=1.0, r=0.4), mix=0.45, size=1.6), peak=0.32)
    # gunpowder and guns
    write("abil_musket", reverb(place(int(0.9 * SR), [(r.random() * 0.25, shot(1600 + r.random() * 600, 0.5, 120), 0.6 + r.random() * 0.4) for _ in range(9)]), mix=0.25, size=1.3), peak=0.46)
    write("abil_cannon", reverb(boom(1.2, 40, 90, 12, 1.0, 1400), mix=0.3, size=1.5), peak=0.5)
    n, tt = seg(0.8)
    write("abil_fuse", bq(nz(n), "bp", 4500, 1.5) * (0.6 + 0.4 * (r.random(n) > 0.7)) * env(n, 0.01, 9.0, s=1.0, r=0.05), peak=0.22)
    write("abil_rifle", reverb(shot(2600, 0.6, 160) + place(int(0.6 * SR), [(0.0, bq(nz(3000), "hp", 5000) * env(3000, 0.0003, 0.004), 1.5)]), mix=0.35, size=1.4), peak=0.44)
    n = int(1.1 * SR)
    write("abil_mg", place(n, [(k * 0.07, shot(2000, 0.12, 140), 0.8 + 0.2 * r.random()) for k in range(15)]), peak=0.42)
    n = int(1.2 * SR)
    write("abil_flak", reverb(place(n, [(r.random() * 0.9, boom(0.3, 80, 100, 30, 0.8, 2500), 0.7 + 0.3 * r.random()) for _ in range(6)]), mix=0.25), peak=0.42)
    n, tt = seg(0.9)
    write("abil_whistle", osc(1900 - 1200 * (tt / 0.9), 0.9) * env(n, 0.05, 9.0, s=1.0, r=0.06) * 0.6 + bq(nz(n), "bp", 1500, 2.0) * 0.15, peak=0.24)
    n, tt = seg(1.0)
    write("abil_rocket", reverb(bq(nz(n), "lp", 1800) * env(n, 0.005, 0.5) + whoosh(1.0, 800, 2600) * 0.8, mix=0.2), peak=0.38)
    n, tt = seg(0.8)
    radio = bq(nz(n), "bp", 1800, 1.0) * 0.3 * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 7 * tt))) + bq(osc(1000, 0.8, "square"), "bp", 1500, 2.0) * 0.4 * (tt > 0.35) * (tt < 0.55)
    write("abil_radio", radio * env(n, 0.01, 9.0, s=1.0, r=0.05), peak=0.24)
    n, tt = seg(2.6)
    prop = osc(95, 2.6, "saw") * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * tt)) * 0.3 + bq(nz(n), "lp", 700) * 0.5
    dop = np.exp(-((tt - 1.3) / 0.6) ** 2)
    write("abil_plane", (bq(prop, "lp", 900) * (1 - dop) + bq(prop, "lp", 2400) * dop) * dop, peak=0.4)
    n, tt = seg(2.2)
    dop = np.exp(-((tt - 1.0) / 0.45) ** 2)
    jn = nz(n)
    write("abil_jet", reverb((bq(jn, "bp", 1500, 0.6) * (1 - dop) + bq(jn, "bp", 4000, 0.6) * dop) * dop + bq(nz(n), "lp", 300) * dop * 1.5, mix=0.3), peak=0.44)
    # fire, gas, spit
    n, tt = seg(1.2)
    write("abil_fire", bq(nz(n), "lp", 1400) * env(n, 0.05, 0.6) + place(n, [(r.random(), bq(nz(1500), "hp", 3000) * env(1500, 0.0005, 0.005), 0.8) for _ in range(14)]), peak=0.36)
    write("abil_flame", bq(nz(n), "bp", 900, 0.5) * env(n, 0.03, 9.0, s=1.0, r=0.3) + bq(nz(n), "lp", 200) * env(n, 0.03, 9.0, s=1.0, r=0.3) * 1.5, peak=0.4)
    n, tt = seg(1.6)
    write("abil_gas", bq(nz(n), "bp", 5000, 0.6) * env(n, 0.01, 0.9) + bq(nz(n), "lp", 400) * env(n, 0.2, 0.9) * 0.7, peak=0.28)
    n, tt = seg(0.45)
    write("abil_spit", bq(nz(n), "bp", 1100, 1.2) * env(n, 0.005, 0.08) + osc(300 * np.exp(-tt * 6), 0.45) * env(n, 0.002, 0.1) * 0.6
          + place(n, [(0.15 + j * 0.05, osc(600 + j * 150, 0.05) * env(int(0.05 * SR), 0.001, 0.01), 0.3) for j in range(4)]), peak=0.32)
    # beasts, men and steel
    n, tt = seg(1.3)
    growl = bq(osc(55 + 15 * np.sin(tt * 23), 1.3, "saw"), "lp", 700) * (0.7 + 0.3 * nz(n).clip(-1, 1))
    write("abil_roar", reverb(growl * env(n, 0.06, 0.8, r=0.3) + bq(nz(n), "bp", 400, 0.8) * env(n, 0.05, 0.6) * 0.6, mix=0.35), peak=0.48)
    write("abil_stomp", reverb(place(int(1.2 * SR), [(k * 0.28, boom(0.4, 36, 40, 18, 0.1, 300), 1.0 - k * 0.15) for k in range(4)]), mix=0.2), peak=0.46)
    n = int(1.4 * SR)
    gal = np.zeros(n)
    for k in range(10):
        for j, off in enumerate((0.0, 0.05, 0.09)):
            m = int(0.06 * SR)
            gal = gal + place(n, [(k * 0.13 + off + r.random() * 0.01, bq(nz(m), "lp", 500) * env(m, 0.001, 0.02), 0.6 + 0.2 * j)])
    write("abil_gallop", gal * np.linspace(0.5, 1.0, n), peak=0.42)
    n, tt = seg(1.0)
    crowd = sum(formant(130 + r.random() * 60, 1.0, r.choice(["a", "o"]), glide=0.1) * (0.5 + r.random() * 0.5) for _ in range(6))
    write("abil_shout", reverb(crowd * env(n, 0.04, 0.5, r=0.2), mix=0.3), peak=0.4)
    n, tt = seg(1.6)
    chant = sum(formant(110 * k, 1.6, "o") for k in (1.0, 1.5, 2.0)) + osc(55, 1.6) * 0.5
    write("abil_chant", reverb(chant * env(n, 0.3, 9.0, s=1.0, r=0.5), mix=0.5, size=1.5), peak=0.36)
    write("abil_clang", reverb(fm_bell(410, 0.9, ratio=2.4, index=2.0, decay=0.25) + bq(nz(int(0.9 * SR)), "bp", 3000, 2.0) * env(int(0.9 * SR), 0.0005, 0.02), mix=0.2), peak=0.38)
    n, tt = seg(0.35)
    write("abil_slash", whoosh(0.35, 1200, 5200, 1.5) + place(n, [(0.18, bq(nz(4000), "hp", 4000) * env(4000, 0.0005, 0.02), 0.7)]), peak=0.34)
    write("abil_snap", place(int(0.5 * SR), [(0.0, bq(nz(3000), "bp", 1600, 1.5) * env(3000, 0.0005, 0.01), 1.0), (0.04, bq(nz(9000), "lp", 600) * env(9000, 0.002, 0.05), 0.7)]), peak=0.34)
    n, tt = seg(1.4)
    tr = bq(osc(note(62), 1.4, "saw") + osc(note(69), 1.4, "saw") * 0.6, "lp", 2400) * env(n, 0.08, 9.0, s=1.0, r=0.4)
    write("abil_trumpet", reverb(tr, mix=0.35, size=1.3), peak=0.38)
    write("abil_chime", reverb(fm_bell(1320, 1.4, ratio=2.0, index=1.2, decay=0.6) + pad_to(fm_bell(1760, 1.2, ratio=2.0, index=0.8, decay=0.5), int(1.4 * SR)) * 0.6, mix=0.45), peak=0.3)
    # thunder and storms of the gods
    n, tt = seg(2.0)
    crack = bq(nz(n), "hp", 1800) * env(n, 0.0005, 0.06) * 1.6 + bq(nz(n), "lp", 300) * env(n, 0.02, 0.8) * 1.4
    write("abil_thunder", reverb(crack, mix=0.4, size=1.6), peak=0.5)
    n, tt = seg(0.6)
    write("abil_zap", bq(osc(90, 0.6, "square") * (r.random(n) > 0.5), "bp", 2500, 0.8) * env(n, 0.002, 0.15) + bq(nz(n), "hp", 3000) * env(n, 0.001, 0.05), peak=0.32)
    # the future
    n, tt = seg(0.7)
    write("abil_laser", reverb(osc(1800 * np.exp(-tt * 2.5) + 300, 0.7, "saw") * env(n, 0.002, 0.3) * 0.4 + osc(70, 0.7) * env(n, 0.002, 0.3) * 0.6, mix=0.25), peak=0.36)
    n, tt = seg(0.9)
    write("abil_rail", reverb(osc(3200 * np.exp(-tt * 10) + 120, 0.9, "saw") * env(n, 0.0005, 0.1) * 0.5 + boom(0.9, 60, 120, 25, 1.0, 3000), mix=0.35, size=1.4), peak=0.48)
    n, tt = seg(1.6)
    write("abil_drone", bq(osc(180 + 6 * np.sin(tt * 30), 1.6, "saw"), "bp", 900, 1.0) * env(n, 0.2, 9.0, s=1.0, r=0.4) * 0.5 + bq(nz(n), "bp", 2400, 2.0) * 0.2, peak=0.28)
    n, tt = seg(1.4)
    write("abil_swarm", bq(sum(osc(240 + 30 * k + 8 * np.sin(tt * (20 + k)), 1.4, "saw") for k in range(5)), "bp", 1300, 0.8) * env(n, 0.15, 9.0, s=1.0, r=0.4), peak=0.26)
    n, tt = seg(1.0)
    write("abil_emp", reverb(osc(60 + 30 * np.exp(-tt * 4), 1.0, "square") * env(n, 0.001, 0.4) * 0.5 + bq(nz(n), "bp", 4000, 3.0) * env(n, 0.001, 0.3) * 0.5, mix=0.4), peak=0.42)
    n, tt = seg(0.8)
    write("abil_shield_up", reverb(osc(300 + 900 * (tt / 0.8), 0.8, "tri") * env(n, 0.05, 0.3) * 0.4 + fm_bell(1200, 0.8, ratio=1.5, index=0.5, decay=0.3) * 0.4, mix=0.35), peak=0.3)
    n, tt = seg(0.45)
    write("abil_blink", osc(2400 * np.exp(-tt * 9) + 200, 0.45) * env(n, 0.002, 0.12) * 0.5 + whoosh(0.45, 3000, 600, 2.0) * 0.6, peak=0.3)

    # ---- weather: thunder near and far (a crack then a long roll, or only the low roll), a storm, a blizzard, a sandstorm
    n, tt = seg(4.5)
    roll = sum(bq(nz(n), "lp", 120 + k * 60) * env(n, 0.01 + k * 0.15, 1.2 + k * 0.4) * (1.0 - k * 0.2) for k in range(4))
    roll *= 0.75 + 0.25 * np.sin(tt * 7 + np.sin(tt * 2.3) * 3)
    near = bq(nz(n), "hp", 1500) * env(n, 0.0005, 0.08) * 2.0 + place(n, [(0.03, bq(nz(int(0.4 * SR)), "bp", 600, 0.5) * env(int(0.4 * SR), 0.001, 0.12), 1.2)])
    write("wx_thunder_near", reverb(near + roll * 2.4, mix=0.45, size=2.0), peak=0.55)
    n, tt = seg(5.0)
    roll2 = sum(bq(nz(n), "lp", 90 + k * 40) * env(n, 0.3 + k * 0.25, 1.5 + k * 0.3) for k in range(4))
    write("wx_thunder_far", reverb(roll2 * (0.8 + 0.2 * np.sin(tt * 5)), mix=0.5, size=2.0), peak=0.4)
    n = int(12 * MSR)
    lp_ = lambda x, f: bq(x, "lp", f, sr=MSR)
    storm = bq(pink(n), "bp", 1600, 0.5, sr=MSR) * 0.6 + lp_(pink(n), 350) * 0.6 + lp_(brown(n), 120) * 0.4 * (1 + 0.5 * np.sin(np.arange(n) / MSR * 0.7))
    write_loop("loop_storm", storm, peak=0.28)
    tt = np.arange(n) / MSR
    gust = 0.55 + 0.45 * np.sin(tt * 0.9) * np.sin(tt * 0.37 + 1.0)
    write_loop("loop_blizzard", bq(pink(n), "bp", 700, 0.9, sr=MSR) * gust + bq(pink(n), "hp", 3500, sr=MSR) * gust * 0.25, peak=0.26)
    write_loop("loop_sand", bq(pink(n), "bp", 2400, 0.7, sr=MSR) * (0.6 + 0.4 * np.sin(tt * 0.6)) + lp_(pink(n), 250) * 0.5, peak=0.22, xf=2.0)


# ------------------------------------------------------------------ battle feel: voices, impacts, war drums (own RNG)
def feel_sfx():
    r = np.random.default_rng(5150)

    def nz(n):
        return r.standard_normal(n)

    def syl(f0, vowel, dur, glide=0.0, cons=0.0, cf=2500, rasp=0.25):
        """One shouted syllable: a breathy consonant burst, then a strained voiced vowel (no words: any era, any tongue)."""
        n = int(dur * SR)
        v = formant(f0, dur, vowel, glide=glide)
        v += bq(nz(n), "bp", 1200, 0.6) * rasp * 0.35  # breath and strain
        v *= env(n, 0.018, dur * 0.8, s=0.55, r=min(0.08, dur * 0.3))
        if cons > 0.0:
            m = int(cons * SR)
            c = bq(nz(m), "bp", cf, 1.2) * env(m, 0.002, cons * 0.5) * 0.8
            v = np.concatenate([c, v])
        return v

    def phrase(parts, gap=0.04):
        out = []
        for p in parts:
            out.append(p)
            out.append(np.zeros(int(gap * SR)))
        return np.concatenate(out)

    def voice(x, far=0.3):
        """A messenger's shout: band-limited like a voice carried over a field, a little room."""
        x = bq(bq(x, "hp", 260), "lp", 3800)
        return reverb(x, mix=far, size=1.3)

    # the messengers' barks: an alarm (two sharp calls), a summons (a long rising call), a cheer (a few voices)
    for k, (f0, vs) in enumerate(((205, ("a", "o")), (175, ("e", "a")))):
        x = phrase([syl(f0, vs[0], 0.16, 0.2, 0.03, 3000), syl(f0 * 1.18, vs[1], 0.34, -0.25, 0.025, 2200)], 0.05)
        write("bark_alarm" if k == 0 else "bark_alarm_2", voice(x), peak=0.42)
    x = phrase([syl(165, "o", 0.22, 0.1, 0.04, 1800), syl(190, "a", 0.5, 0.2, 0.0)], 0.03)
    write("bark_call", voice(x), peak=0.4)
    n = int(1.0 * SR)
    ch = np.zeros(n)
    for f0, off, vw in ((150, 0.0, "a"), (185, 0.03, "e"), (130, 0.06, "o"), (210, 0.02, "a")):
        s = phrase([syl(f0 * r.uniform(0.97, 1.03), "u", 0.12, 0.0, 0.03, 1500), syl(f0 * 1.25, vw, 0.5, -0.2)], 0.02)
        k0 = int(off * SR)
        ch[k0:k0 + len(s)] += s[:n - k0] * r.uniform(0.6, 1.0)
    write("bark_cheer", voice(ch, 0.35), peak=0.42)
    # grunts on heavy blows (four takes): short, low, voiced and breathy
    for k, (f0, vw) in enumerate(((115, "u"), (135, "a"), (100, "o"), (150, "e"))):
        d = 0.16 + 0.04 * k
        x = syl(f0, vw, d, -0.35, 0.0, rasp=0.6)
        write("grunt_%d" % (k + 1), reverb(bq(x, "lp", 2600), mix=0.08), peak=0.34)
    # the host's war cry at the charge: forty voices, staggered, rising
    n = int(2.2 * SR)
    host = np.zeros(n)
    for j in range(40):
        f0 = r.uniform(105, 230)
        d = r.uniform(1.1, 1.7)
        s = syl(f0, ["a", "o", "e"][j % 3], d, r.uniform(0.05, 0.35), 0.0, rasp=0.5)
        k0 = int(r.uniform(0.0, 0.45) * SR)
        e = min(n - k0, len(s))
        host[k0:k0 + e] += s[:e] * r.uniform(0.3, 1.0)
    host += bq(nz(n), "bp", 900, 0.5) * env(n, 0.4, 1.0, s=0.2, r=0.5) * 2.0  # the roar of the crowd under it
    write("warcry_host", reverb(bq(host, "hp", 120), mix=0.4, size=1.8), peak=0.45)

    # metal on metal (three takes): a hard click, then a few inharmonic partials ringing out
    for k, (f, dec) in enumerate(((1730, 0.16), (2150, 0.12), (1420, 0.2))):
        n = int(0.5 * SR)
        tt = t(0.5)
        ring = sum(np.sin(2 * np.pi * f * m * tt + r.uniform(0, 6.28)) * np.exp(-tt / (dec / (1 + 0.4 * i))) * g
                   for i, (m, g) in enumerate(((1.0, 1.0), (1.51, 0.6), (2.37, 0.45), (3.11, 0.3))))
        click = bq(nz(n), "hp", 3000) * env(n, 0.0005, 0.006) * 1.5
        write("clang_%d" % (k + 1), reverb(ring * np.minimum(1, tt / 0.001) + click, mix=0.15), peak=0.34)
    # a shield split by a heavy blow: a woody crack, splinters, a low thump
    n = int(0.45 * SR)
    tt = t(0.45)
    crack = bq(nz(n), "bp", 1100, 1.5) * env(n, 0.0008, 0.025) * 1.6
    spl = np.zeros(n)
    for j in range(7):
        s0 = int((0.012 + j * 0.018 + r.random() * 0.01) * SR)
        m = int(0.03 * SR)
        spl[s0:s0 + m] += bq(nz(m), "bp", r.uniform(2200, 4200), 3.0) * env(m, 0.0005, 0.008) * (0.7 - j * 0.07)
    thump = np.sin(2 * np.pi * np.cumsum(90 + 80 * np.exp(-tt * 40)) / SR) * env(n, 0.001, 0.07)
    write("shield_crack", reverb(crack + spl + thump * 0.9, mix=0.12), peak=0.4)

    # the war drums: two seamless 4-bar loops at 100 bpm, the same length, played together; the battle turns the
    # second up with the number of duels (scripts/deck/deck_field.gd _drums)
    sr = MSR
    beat = 60.0 / 100.0
    L = int(16 * beat * sr)

    def taiko(f, dur=0.7):
        q = t(dur, sr)
        m = len(q)
        return (np.sin(2 * np.pi * np.cumsum(f + 38 * np.exp(-q * 11)) / sr)
                + bq(nz(m), "bp", 240, 2.0, sr=sr) * 0.25 * np.exp(-q * 30)) * env(m, 0.001, 0.28, sr=sr)

    def rim(dur=0.12):
        m = int(dur * sr)
        return bq(nz(m), "bp", 1900, 1.5, sr=sr) * env(m, 0.0005, 0.02, sr=sr) * 0.5

    def lay(hits):
        y = np.zeros(L + sr)
        for at, x, g in hits:
            s0 = int(at * beat * sr)
            y[s0:s0 + len(x)] += x * g
        return y

    lo = []
    for bar in range(4):
        b0 = bar * 4
        lo += [(b0, taiko(58), 1.0), (b0 + 2, taiko(58), 0.8), (b0 + 3.5, taiko(66, 0.5), 0.5)]
    hi = []
    for bar in range(4):
        b0 = bar * 4
        for s16 in range(16):
            at = b0 + s16 * 0.25
            if s16 % 4 == 0:
                hi.append((at, taiko(82, 0.4), 0.55))
            elif s16 in (6, 10, 14) or (bar == 3 and s16 >= 12):
                hi.append((at, taiko(96, 0.3), 0.45))
            if s16 % 2 == 1:
                hi.append((at, rim(), 0.35 + 0.15 * r.random()))
    for name, hits, pk in (("loop_drums", lo, 0.5), ("loop_drums_hi", hi, 0.42)):
        y = reverb(lay(hits), sr, mix=0.25, size=1.4)
        y[:sr] += y[L:L + sr]  # the tails roll over the seam
        y = y[:L]
        y = y - np.mean(y)
        m = np.max(np.abs(y)) or 1.0
        y = np.tanh(y / m * 1.1) / np.tanh(1.1) * pk
        with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())


def check():
    import glob
    bad = 0
    for f in sorted(glob.glob(os.path.join(OUT, "*.wav"))):
        with wave.open(f) as w:
            sr = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32767.0
        peak = np.max(np.abs(x))
        rms = np.sqrt(np.mean(x ** 2))
        clip = int(np.sum(np.abs(x) > 0.99))
        seam = abs(x[0] - x[-1])
        loop = os.path.basename(f).startswith(("loop_", "music_"))
        flag = clip > 0 or (loop and seam > 0.05) or (not loop and (abs(x[0]) > 0.01 or abs(x[-1]) > 0.01))
        bad += 1 if flag else 0
        print("%-24s %5d Hz  %5.1fs  peak %.2f  rms %.3f  clip %d  seam %.3f %s" % (os.path.basename(f), sr, len(x) / sr, peak, rms, clip, seam, "BAD" if flag else ""))
    print("problems:", bad)
    return bad


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(1 if check() else 0)
    if "--feel" in sys.argv:  # only the battle-feel voices, impacts and war drums (their own RNG too)
        feel_sfx()
        check()
        sys.exit(0)
    if "--war" in sys.argv:  # only the war cries, voices, steel, shots and battle murmur (tools/audio_war.py)
        audio_war.build()
        check()
        sys.exit(0)
    if "--abil" in sys.argv:  # only the ability and weather sounds (they draw on their own RNG)
        abil_sfx()
        check()
        sys.exit(0)
    for old in ("music_marsh", "music_frost", "music_steppe", "music_kiln", "music_tide", "music_crown"):
        for ext in (".wav", ".wav.import"):
            p = os.path.join(OUT, old + ext)
            if os.path.exists(p):
                os.remove(p)
    sfx()
    all_music()
    pack_sfx()
    battle_sfx()
    cine_sfx()
    abil_sfx()
    feel_sfx()
    audio_war.build()
    check()
    print("audio written to", OUT)
