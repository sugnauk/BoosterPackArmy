#!/usr/bin/env python3
"""War cries and the sound of the fight for Booster Pack Army (used by tools/gen_audio.py; no third-party samples).

Voices are built the way a formant synthesiser builds them: a band-limited glottal source (jitter, shimmer, rasp and a
breath noise that also makes the "h"), shaped by a cascade of five time-varying formant resonators that glide between
vowels, so a voice can shout "HAAA", "HURRAH", "UUURAH" or ululate. A host is 8 to 20 such voices with their own
pitch, throat size, timing and strain, swelling together, in a field reverb (early reflections off the lines and the
treeline, then a dark tail). Each era adds its own signal: ancient war horns and ululation, medieval horn calls and
beaten shields, gunpowder drum rolls and fifes, modern whistles, and far-future synthetic horns and helmeted voices.

The fight: steel on steel (modal blade partials and a scrape), blows that land on bodies, bows, muskets, rifles and
energy shots near and far, distant cannon, death cries, and two murmur loops (melee; volleys) that the game turns up
with the number of men fighting.

Long sounds (war cries, signals, loops) are written as Ogg Vorbis; short transients as 16-bit WAV.
"""
import os
import subprocess
import tempfile
import wave
import numpy as np
from scipy import signal

SR = 44100
LSR = 32000  # loops
WSR = 32000  # the WAVs
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "audio")
ERAS = ("ancient", "medieval", "gunpowder", "modern", "future")

# the names this module draws: gen_audio.py's own (older) versions of them are no longer written
NAMES = {"warcry_host", "bark_alarm", "bark_alarm_2", "bark_call", "bark_cheer", "boss_roar", "cry_0", "cry_1", "cry_2",
         "cry_3", "grunt_1", "grunt_2", "grunt_3", "grunt_4", "clang_1", "clang_2", "clang_3", "hit", "hit_1", "hit_2",
         "hit_3", "shield", "arrow", "charge", "death", "cheer", "abil_shout"}

r = np.random.default_rng(7331)


# ------------------------------------------------------------------ output
def _shape(x, peak, sr):
    x = np.asarray(x, dtype=np.float64)
    x = x - np.mean(x)
    m = np.max(np.abs(x)) or 1.0
    x = np.tanh(x / m * 1.1) / np.tanh(1.1) * peak  # gentle soft-clip to the target peak: never past it
    fi, fo = min(int(0.001 * sr), len(x) // 4), min(int(0.004 * sr), len(x) // 4)
    if fi > 0:
        x[:fi] *= np.linspace(0, 1, fi)
        x[-fo:] *= np.linspace(1, 0, fo)
    return x


def _wav(path, x, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def write(name, x, sr=SR, peak=0.5):
    """16-bit WAV at 32 kHz (the short, often-played sounds: cheap to mix on a phone)."""
    os.makedirs(OUT, exist_ok=True)
    if sr == SR:
        x, sr = signal.resample_poly(np.asarray(x, dtype=np.float64), 320, 441), WSR
    _wav(os.path.join(OUT, name + ".wav"), _shape(x, peak, sr), sr)


def write_ogg(name, x, sr=SR, peak=0.5, q=3, loop_xf=0.0):
    """Ogg Vorbis (the war cries, signals and loops: long sounds, small files). A loop's tail crossfades into its head."""
    x = np.asarray(x, dtype=np.float64)
    if loop_xf > 0.0:
        n = int(loop_xf * sr)
        a = np.linspace(0, np.pi / 2, n)
        x = np.concatenate([x[:n] * np.sin(a) + x[-n:] * np.cos(a), x[n:-n]])
        x = x - np.mean(x)
        m = np.max(np.abs(x)) or 1.0
        x = np.tanh(x / m * 1.1) / np.tanh(1.1) * peak
    else:
        x = _shape(x, peak, sr)
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, "x.wav")
        _wav(tmp, x, sr)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", str(q),
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1",
                        os.path.join(OUT, name + ".ogg")], check=True)
    old = os.path.join(OUT, name + ".wav")
    for p in (old, old + ".import"):
        if os.path.exists(p):
            os.remove(p)


# ------------------------------------------------------------------ basics
def tt(dur, sr=SR):
    return np.arange(int(dur * sr)) / sr


def nz(n):
    return r.standard_normal(n)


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


def env(n, a=0.005, d=0.2, sr=SR, s=0.0, rel=None):
    q = np.arange(n) / sr
    e = np.minimum(1.0, q / max(a, 1e-4)) * (s + (1 - s) * np.exp(-np.maximum(0, q - a) / max(d, 1e-4)))
    if rel:
        k = min(n, int(rel * sr))
        e[-k:] *= np.linspace(1, 0, k)
    return e


def curve(points, n):
    """A piecewise-linear contour over n samples from (fraction, value) points."""
    xs, ys = zip(*points)
    return np.interp(np.linspace(0, 1, n), xs, ys)


def smooth_noise(n, rate, sr=SR):
    """Slow random wobble (about `rate` Hz), unit-ish amplitude."""
    k = max(2, int(n * rate / sr) + 2)
    return np.interp(np.arange(n), np.linspace(0, n, k), r.standard_normal(k))


def place(n, parts):
    y = np.zeros(n)
    for at, x, g in parts:
        s = int(at * SR) if isinstance(at, float) else at
        if s >= n:
            continue
        e = min(n, s + len(x))
        y[s:e] += x[:e - s] * g
    return y


def chirp(f, sr=SR):
    return np.sin(2 * np.pi * np.cumsum(f) / sr)


def field(x, sr=SR, wet=0.3, size=1.0, dark=3500.0, far=0.0):
    """Open-field reverb: early reflections off the ground, the lines and a treeline, then a dark, sparse tail."""
    n_ir = int((0.6 + 0.6 * size) * sr)
    q = np.arange(n_ir) / sr
    ir = np.zeros(n_ir)
    for d, g in ((0.011, 0.45), (0.023, 0.3), (0.037, 0.26), (0.058, 0.2), (0.083, 0.16), (0.12, 0.13), (0.19, 0.11),
                 (0.31, 0.07)):
        k = int(d * size * sr)
        if k < n_ir:
            ir[k] += g * (1 if r.random() < 0.5 else -1)
    tail = r.standard_normal(n_ir) * np.exp(-q / (0.2 * size)) * np.minimum(1, q / 0.03) * 0.09
    tail = bq(tail, "lp", dark, sr=sr) + bq(r.standard_normal(n_ir) * np.exp(-q / (0.4 * size)), "lp", dark * 0.35, sr=sr) * 0.03
    ir += tail
    y = np.pad(signal.fftconvolve(x, ir), (0, 1))[:len(x) + n_ir]
    y = bq(y, "hp", 60, sr=sr)
    dry = np.pad(x, (0, n_ir))
    if far > 0.0:  # far off: the air takes the top, the dry sound thins
        dry = bq(dry, "lp", 6000 - 4500 * far, sr=sr) * (1 - 0.6 * far)
    wet_n = wet / (np.sqrt(np.mean(y ** 2)) + 1e-9) * (np.sqrt(np.mean(x ** 2)) + 1e-9)
    out = dry * (1 - wet * 0.5) + y * wet_n
    # trim the silent tail
    a = np.abs(out)
    keep = np.nonzero(bq(a, "lp", 30, sr=sr) > a.max() * 0.006)[0]
    end = min(len(out), (keep[-1] if len(keep) else len(out)) + int(0.05 * sr))
    out = out[:end]
    k = min(int(0.05 * sr), len(out) // 4)
    out[-k:] *= np.linspace(1, 0, k)
    return out


# ------------------------------------------------------------------ the voice
# (F1..F5) for a grown man's shout; F1 sits high because a shout opens the jaw
VOW = {
    "a": (820, 1220, 2550, 3400, 4300),
    "o": (580, 920, 2450, 3350, 4200),
    "u": (380, 800, 2300, 3300, 4200),
    "e": (600, 1750, 2500, 3400, 4300),
    "i": (330, 2150, 2900, 3500, 4400),
    "r": (500, 1300, 1650, 3200, 4200),
    "l": (400, 1050, 2600, 3300, 4200),
    "m": (300, 1200, 2400, 3300, 4200),
}
BW = np.array((95.0, 115.0, 170.0, 250.0, 320.0))

# words: vowel track, pitch contour (x f0), loudness contour, breath ("h") at the start, all over the word's length
WORDS = {
    "HAAA": dict(v=[(0, "a"), (1, "a")], p=[(0, 0.86), (0.12, 1.05), (0.6, 1.12), (0.85, 1.06), (1, 0.82)],
                 a=[(0, 0.3), (0.08, 1.0), (0.75, 0.95), (1, 0.0)], h=0.07),
    "HAH": dict(v=[(0, "a"), (1, "o")], p=[(0, 1.0), (0.3, 1.1), (1, 0.8)], a=[(0, 0.4), (0.15, 1.0), (0.6, 0.8), (1, 0)], h=0.12),
    "HURRAH": dict(v=[(0, "u"), (0.2, "u"), (0.32, "r"), (0.44, "a"), (1, "a")],
                   p=[(0, 0.88), (0.25, 0.92), (0.46, 1.18), (0.8, 1.14), (1, 0.9)],
                   a=[(0, 0.35), (0.1, 0.75), (0.3, 0.55), (0.46, 1.0), (0.85, 0.9), (1, 0)], h=0.05),
    "UUURAH": dict(v=[(0, "u"), (0.45, "u"), (0.56, "r"), (0.66, "a"), (1, "a")],
                   p=[(0, 0.85), (0.45, 0.95), (0.62, 1.2), (0.9, 1.1), (1, 0.92)],
                   a=[(0, 0.2), (0.12, 0.75), (0.48, 0.8), (0.56, 0.55), (0.68, 1.0), (0.9, 0.9), (1, 0)], h=0.0),
    "HAIYA": dict(v=[(0, "a"), (0.22, "e"), (0.32, "i"), (0.42, "a"), (1, "a")],
                  p=[(0, 1.0), (0.3, 1.15), (0.42, 1.05), (0.6, 1.2), (1, 0.85)],
                  a=[(0, 0.4), (0.08, 1.0), (0.32, 0.7), (0.45, 1.0), (0.85, 0.85), (1, 0)], h=0.08),
    "HOOAH": dict(v=[(0, "u"), (0.35, "u"), (0.5, "o"), (0.62, "a"), (1, "a")],
                  p=[(0, 0.9), (0.35, 0.95), (0.6, 1.12), (1, 0.85)],
                  a=[(0, 0.4), (0.1, 0.9), (0.4, 0.75), (0.6, 1.0), (0.9, 0.8), (1, 0)], h=0.1),
    "UGH": dict(v=[(0, "u"), (0.5, "o"), (1, "u")], p=[(0, 1.0), (0.2, 1.05), (1, 0.75)], a=[(0, 0.5), (0.1, 1.0), (0.5, 0.6), (1, 0)], h=0.15),
    "AARGH": dict(v=[(0, "a"), (0.6, "a"), (0.8, "r"), (1, "o")], p=[(0, 1.1), (0.15, 1.2), (0.6, 1.0), (1, 0.7)],
                  a=[(0, 0.4), (0.08, 1.0), (0.6, 0.8), (1, 0)], h=0.04),
    "UHH": dict(v=[(0, "o"), (1, "u")], p=[(0, 1.0), (0.3, 0.95), (1, 0.7)], a=[(0, 0.5), (0.15, 1.0), (0.5, 0.5), (1, 0)], h=0.25),
}


def _lulu(dur, rate):
    """Ululation: the tongue flicking between L and a bright vowel `rate` times a second."""
    pts = []
    k = 0
    q = 0.0
    while q < 1.0:
        pts.append((q, "l"))
        pts.append((min(1.0, q + 0.45 / (rate * dur)), "i" if k % 3 else "e"))
        q += 1.0 / (rate * dur)
        k += 1
    pts.append((1.0, "i"))
    amp = [(0, 0.2), (0.05, 1.0), (0.85, 0.9), (1, 0)]
    return dict(v=pts, p=[(0, 0.95), (0.1, 1.05), (0.8, 1.1), (1, 0.85)], a=amp, h=0.0, flick=rate)


def _alala(dur, rate=4.5):
    """The old Greek war cry, "a-la-la-la": open vowels with quick L's between them."""
    pts = [(0, "a")]
    q = 0.12
    while q < 0.9:
        pts += [(q, "a"), (q + 0.04 / dur, "l"), (q + 0.09 / dur, "a")]
        q += 1.0 / (rate * dur)
    pts.append((1.0, "a"))
    return dict(v=pts, p=[(0, 0.95), (0.15, 1.1), (0.7, 1.15), (1, 0.85)], a=[(0, 0.3), (0.06, 1.0), (0.8, 0.9), (1, 0)], h=0.05)


def _formants(word, n, scale):
    pts = word["v"]
    fr = np.linspace(0, 1, n)
    xs = np.array([p[0] for p in pts], dtype=float)
    F = np.zeros((5, n))
    for i in range(5):
        F[i] = np.interp(fr, xs, [VOW[p[1]][i] for p in pts]) * scale
    return F


def _cascade(x, F, bw, sr=SR, block=96):
    """Five formant resonators in series (unity gain at DC each), their centres gliding block by block."""
    n = len(x)
    y = x
    for i in range(5):
        out = np.empty(n)
        zi = np.zeros(2)
        rr = np.exp(-np.pi * bw[i] / sr)
        for b0 in range(0, n, block):
            th = 2 * np.pi * min(F[i, min(n - 1, b0 + block // 2)], sr * 0.45) / sr
            a1 = -2 * rr * np.cos(th)
            a2 = rr * rr
            seg, zi = signal.lfilter([1 + a1 + a2], [1, a1, a2], y[b0:b0 + block], zi=zi)
            out[b0:b0 + block] = seg
        y = out
    return y


def voice(word, dur, f0, scale=1.0, rough=0.25, breath=0.1, strain=1.0, robot=0.0, sr=SR):
    """One voice saying `word` (a WORDS entry, or a dict like one) for `dur` seconds at about f0 Hz.
    scale: throat size (formants x scale); rough: rasp; breath: air in the voice; strain: brightness of the shout;
    robot: 0 a man, 1 a flat, buzzing machine voice."""
    W = WORDS[word] if isinstance(word, str) else word
    n = int(dur * sr)
    pc = curve(W["p"], n)
    jit = 1 + (0.018 * smooth_noise(n, 30, sr) + 0.006 * smooth_noise(n, 6, sr)) * (1 - robot)
    vib = 1 + 0.008 * np.sin(2 * np.pi * r.uniform(4.5, 6.5) * np.arange(n) / sr + r.uniform(0, 6)) * (1 - robot)
    f = f0 * (pc * (1 - robot) + robot * pc.mean()) * jit * vib
    ph = 2 * np.pi * np.cumsum(f) / sr
    # the glottal source: harmonics falling ~1/k^tilt, brighter as the shout strains, faded out under 6 kHz
    tilt = 1.25 - 0.35 * strain
    src = np.zeros(n)
    kmax = int(6000 / max(40.0, f.min()))
    for k in range(1, kmax + 1):
        w = np.clip((6000 - k * f) / 1200.0, 0, 1) / k ** tilt
        if not np.any(w):
            break
        src += np.sin(k * ph + r.uniform(0, 0.3) * k) * w
    if rough > 0.0:  # rasp: a period-doubling flutter and an irregular growl
        src *= 1 + rough * (0.5 * np.sin(ph * 0.5 + 1.0) + 0.5 * smooth_noise(n, 70, sr))
    amp = curve(W["a"], n) * (1 + 0.12 * smooth_noise(n, 18, sr) * (1 - robot))
    h = W.get("h", 0.0)
    voicing = np.clip(np.arange(n) / sr / max(h, 1e-3), 0, 1) if h > 0 else np.ones(n)
    if "flick" in W:  # the tongue's flick also dips the loudness
        amp *= 0.75 + 0.25 * np.cos(2 * np.pi * W["flick"] * np.arange(n) / sr) ** 2
    pulse = 0.6 + 0.4 * np.maximum(0, np.sin(ph))  # breath noise rides the glottal pulses
    asp = nz(n) * (breath * pulse * voicing + (1 - voicing) * 0.9)
    x = (src * voicing * 0.12 + asp * 0.05) * amp
    F = _formants(W, n, scale)
    y = _cascade(x, F, BW * (1.0 + 0.4 * robot), sr)
    y = bq(bq(y, "hp", 90, sr=sr), "lp", 7000, sr=sr)
    k = min(int(0.006 * sr), n // 4)
    y[:k] *= np.linspace(0, 1, k)
    y[-k:] *= np.linspace(1, 0, k)
    return y


def host(word, n_voices, dur, f_lo=100, f_hi=200, spread=0.3, swell=0.35, rough=(0.15, 0.55), scale=(0.88, 1.04),
         robot=0.0, total=None, words=None, chest=0.35, drive=1.8):
    """Many voices shouting together: their own pitch, throat, strain and timing, swelling as they join in."""
    total = total or dur + spread + 0.3
    n = int(total * SR)
    out = np.zeros(n)
    for j in range(n_voices):
        w = word if words is None else words[j % len(words)]
        d = dur * r.uniform(0.85, 1.12)
        W = w(d) if callable(w) else w
        v = voice(W, d, r.uniform(f_lo, f_hi), scale=r.uniform(*scale), rough=r.uniform(*rough),
                  breath=r.uniform(0.06, 0.18), strain=r.uniform(0.6, 1.0), robot=robot)
        at = int((r.random() ** 1.6) * spread * SR)
        e = min(n, at + len(v))
        out[at:e] += v[:e - at] * r.uniform(0.6, 1.0) * (1.0 if j < max(3, n_voices // 3) else 0.8)
    # the swell: the host gathers its breath and comes in harder
    q = np.linspace(0, 1, n)
    out *= (1 - swell) + swell * np.clip(q * total / max(0.1, spread + dur * 0.35), 0, 1)
    # under it, the rush of many throats (unvoiced, shaped by the host's own loudness)
    lvl = bq(np.abs(out), "lp", 8)
    out += bq(bq(nz(n), "bp", 1100, 0.5), "lp", 3000) * lvl * 0.15
    # chest: the low formant region of many deep throats, then a touch of saturation (strained, thick, loud)
    out += bq(out, "bp", 330, 0.9) * chest
    m = np.max(np.abs(out)) or 1.0
    return np.tanh(out / m * drive) / np.tanh(drive) * m


# ------------------------------------------------------------------ era instruments
def brass(f0, dur, notes=None, growl=0.0, bright=1.0, scoop=2.0, sr=SR):
    """A lip-buzzed horn: harmonics that brighten as it gets louder, a scoop up into the note, a bell resonance.
    notes: [(fraction, semitones)] for a call on one breath."""
    n = int(dur * sr)
    q = np.arange(n) / sr
    semis = curve(notes, n) if notes else np.zeros(n)
    f = f0 * 2 ** ((semis - scoop * np.exp(-q / 0.07)) / 12.0) * (1 + 0.004 * np.sin(2 * np.pi * 5.0 * q))
    f *= 1 + 0.004 * smooth_noise(n, 8, sr)
    a = env(n, 0.09, dur, sr, s=0.85, rel=min(0.35, dur * 0.3)) * (1 + 0.06 * smooth_noise(n, 5, sr))
    ph = 2 * np.pi * np.cumsum(f) / sr
    cut = 300 + 2200 * bright * a  # brass: louder is brighter
    x = np.zeros(n)
    for k in range(1, 40):
        if k * f0 > 7000:
            break
        x += np.sin(k * ph) * np.exp(-k * f / cut) / k ** 0.5
    if growl > 0.0:  # the carnyx's rattle: a fast, rough flutter
        x *= 1 + growl * (0.6 * np.sin(2 * np.pi * 31 * q) + 0.4 * smooth_noise(n, 60, sr))
        x += bq(nz(n), "bp", 900, 0.7, sr) * a * growl * 0.15
    x = x * a
    x = x + bq(x, "bp", 520, 2.0, sr) * 0.6 + bq(x, "bp", 1400, 2.5, sr) * 0.3
    return bq(x, "hp", 50, sr=sr)


def fife(melody, beat, sr=SR):
    """A fife: breathy, bright and a little shrill; melody [(semitone above C6, beats)]."""
    out = []
    for m, b in melody:
        d = b * beat
        n = int(d * sr)
        f = 1046.5 * 2 ** (m / 12.0) * (1 + 0.006 * np.sin(2 * np.pi * 6 * np.arange(n) / sr))
        ph = 2 * np.pi * np.cumsum(f) / sr
        a = env(n, 0.02, d, sr, s=0.9, rel=min(0.03, d * 0.3))
        x = (np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph)) * a
        x += bq(nz(n), "bp", f.mean() * 1.2, 1.5, sr) * a * 0.12
        out.append(x)
    return np.concatenate(out)


def snare(sr=SR, g=1.0):
    n = int(0.18 * sr)
    q = np.arange(n) / sr
    head = np.sin(2 * np.pi * np.cumsum(185 + 60 * np.exp(-q * 50)) / sr) * env(n, 0.0008, 0.03, sr)
    wires = bq(nz(n), "bp", 3800, 0.6, sr) * env(n, 0.0008, 0.06, sr)
    return (head * 0.6 + wires) * g


def roll(dur, rate0=11.0, rate1=19.0, cresc=(0.25, 1.0), sr=SR):
    """A snare roll that quickens and swells (the drummer beating the advance)."""
    n = int(dur * sr)
    out = np.zeros(n + int(0.2 * sr))
    q = 0.0
    while q < dur:
        k = q / dur
        g = (cresc[0] + (cresc[1] - cresc[0]) * k) * r.uniform(0.75, 1.0)
        s = snare(sr, g)
        i = int(q * sr)
        out[i:i + len(s)] += s
        q += 1.0 / (rate0 + (rate1 - rate0) * k)
    return out[:n]


def bass_drum(sr=SR):
    n = int(0.6 * sr)
    q = np.arange(n) / sr
    return np.sin(2 * np.pi * np.cumsum(52 + 40 * np.exp(-q * 18)) / sr) * env(n, 0.001, 0.22, sr) + bq(nz(n), "lp", 500, sr=sr) * env(n, 0.001, 0.02, sr) * 0.4


def whistle(dur, f=2900.0, sr=SR):
    """A pea whistle: a bright tone the pea rattles (a fast warble), with breath."""
    n = int(dur * sr)
    q = np.arange(n) / sr
    pea = 0.5 + 0.5 * np.sin(2 * np.pi * 28 * q + 1.5 * np.sin(2 * np.pi * 3 * q))
    ff = f * (1 + 0.03 * pea) * (1 + 0.02 * np.exp(-q / 0.03))
    a = env(n, 0.012, dur, sr, s=0.9, rel=0.03)
    x = (np.sin(2 * np.pi * np.cumsum(ff) / sr) + 0.15 * np.sin(4 * np.pi * np.cumsum(ff) / sr)) * (0.65 + 0.35 * pea)
    return (x + bq(nz(n), "bp", f, 2.0, sr) * 0.25) * a


def shields(n_hits, gap, sr=SR):
    """Spears and swords beaten on shields: wooden, many at once, a little ragged."""
    hits = []
    for k in range(n_hits):
        for m in range(6):
            m_ = int(0.25 * sr)
            q = np.arange(m_) / sr
            wood = sum(np.sin(2 * np.pi * fr * q + r.uniform(0, 6)) * np.exp(-q * dk) * g
                       for fr, dk, g in ((r.uniform(150, 230), 30, 1.0), (r.uniform(380, 470), 45, 0.6), (r.uniform(700, 900), 70, 0.35)))
            click = bq(nz(m_), "bp", r.uniform(1500, 2600), 1.2, sr) * env(m_, 0.0005, 0.008, sr)
            hits.append((k * gap + r.normal(0, 0.012) + 0.015, (wood + click) * r.uniform(0.5, 1.0), 1.0))
    n = int((n_hits * gap + 0.3) * sr)
    return place(n, [(max(0.0, a), x, g) for a, x, g in hits])


def synth_horn(dur, f0=55.0, sr=SR):
    """The far future's signal: a detuned stack sweeping open, a ring of metal, a sub under it."""
    n = int(dur * sr)
    q = np.arange(n) / sr
    a = env(n, 0.12, dur, sr, s=0.9, rel=0.4)
    x = np.zeros(n)
    for d in (1.0, 1.007, 0.993, 2.0, 1.498, 3.0):
        ph = 2 * np.pi * np.cumsum(f0 * d * (1 + 0.02 * np.exp(-q / 0.15))) / sr
        x += sum(np.sin(ph * k) / k for k in range(1, 14)) * (0.5 if d >= 2 else 1.0)
    cut = 200 + 3000 * np.clip(q / (dur * 0.5), 0, 1)
    y = np.zeros(n)
    blk = 512
    zi = np.zeros(2)
    for b0 in range(0, n, blk):  # a filter sweeping open
        b, aa = signal.butter(2, min(0.95, cut[b0] / (sr / 2)), "low")
        seg, zi = signal.lfilter(b, aa, x[b0:b0 + blk], zi=zi * 1.0)
        y[b0:b0 + blk] = seg
    y = y * a + np.sin(2 * np.pi * f0 * 0.5 * q) * a * 0.8
    return y


def helmet(x, sr=SR):
    """Voices through visors and radios: a short metallic comb, a light ring modulation, a narrow band."""
    d = int(0.0045 * sr)
    y = np.copy(x)
    y[d:] += x[:-d] * 0.6
    y[2 * d:] += x[:-2 * d] * 0.3
    q = np.arange(len(x)) / sr
    y = y * (0.7 + 0.3 * np.sin(2 * np.pi * 42 * q))
    return bq(bq(y, "hp", 260, sr=sr), "lp", 4200, sr=sr)


# ------------------------------------------------------------------ war cries
def signals():
    """The opening signal of a battle, by era (about two seconds)."""
    # ancient: a war horn (a carnyx's bray, rattling) answered by a second
    a = brass(73.4, 2.2, notes=[(0, 0), (0.35, 0), (0.45, 7), (1, 7)], growl=0.45, bright=0.9, scoop=4)
    b = brass(110, 1.4, growl=0.3, bright=0.8, scoop=3)
    write_ogg("signal_ancient", field(place(int(2.6 * SR), [(0.0, a, 1.0), (0.8, b, 0.45)]), wet=0.45, size=1.6), peak=0.5)
    # medieval: a horn call on one breath, rising (ta-da-DAAA), and beaten shields answering it
    call = brass(146.8, 2.1, notes=[(0, 0), (0.16, 0), (0.2, 7), (0.36, 7), (0.4, 12), (1, 12)], bright=1.0, scoop=2)
    write_ogg("signal_medieval", field(place(int(2.8 * SR), [(0.0, call, 1.0), (1.35, shields(3, 0.42), 0.5)]), wet=0.4, size=1.5), peak=0.5)
    # gunpowder: the drum beats the advance, a fife over it
    beat = 0.16
    tune = [(7, 1), (7, 1), (12, 2), (11, 1), (9, 1), (7, 2), (4, 1), (7, 3)]
    fi = fife(tune, beat)
    dr = roll(2.3, 9, 18, (0.3, 1.0))
    bd = place(int(2.6 * SR), [(0.0, bass_drum(), 0.9), (1.92, bass_drum(), 1.0)])
    write_ogg("signal_gunpowder", field(place(int(2.6 * SR), [(0.0, dr, 0.55), (0.0, bd, 0.7), (0.3, fi, 0.35)]), wet=0.3, size=1.2), peak=0.48)
    # modern: the officers' whistles all along the line (short, short, long; the next ones a beat behind)
    parts = []
    for k, (at, f, g) in enumerate(((0.0, 2950, 1.0), (0.13, 2700, 0.55), (0.3, 3150, 0.4))):
        parts += [(at, whistle(0.16, f), g), (at + 0.24, whistle(0.16, f), g), (at + 0.5, whistle(1.0, f), g)]
    write_ogg("signal_modern", field(place(int(2.2 * SR), parts), wet=0.35, size=1.3), peak=0.42)
    # far future: a synthetic horn sweeping open, a chirp of the network
    h = synth_horn(2.2)
    ch = sum(place(int(2.4 * SR), [(0.05 + k * 0.09, chirp(np.linspace(1800 + 300 * k, 2600 + 300 * k, int(0.06 * SR))) * env(int(0.06 * SR), 0.002, 0.03), 0.25)]) for k in range(4))
    write_ogg("signal_future", field(pad(h, int(2.4 * SR)) + ch, wet=0.35, size=1.4, dark=5000), peak=0.5)


def pad(x, n):
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def warcries():
    """The host's war cry at the charge, by era: 8 to 20 voices and the era's own signal under them."""
    L = int(3.2 * SR)
    # ancient: "a-la-la-la" from the line, ululation over it, the horns braying
    men = host(_alala(1.7), 14, 1.7, 105, 190, spread=0.35)
    hi = host(lambda d: _lulu(d, 7.0), 6, 1.6, 320, 470, spread=0.4, scale=(1.12, 1.22), rough=(0.05, 0.2))
    horn = brass(73.4, 1.6, growl=0.45, bright=0.8, scoop=4)
    x = place(L, [(0.0, horn, 0.17), (0.15, men, 1.0), (0.55, hi, 0.3)])
    write_ogg("warcry_ancient", field(x, wet=0.38, size=1.5), peak=0.62)
    # medieval: a great deep "HAAA", the horn under it, steel and shields
    men = host("HAAA", 24, 1.8, 88, 170, spread=0.4)
    horn = brass(146.8, 1.2, notes=[(0, 0), (0.3, 0), (0.36, 7), (1, 7)], bright=0.9)
    x = place(L, [(0.0, horn, 0.15), (0.0, shields(2, 0.2), 0.18), (0.25, men, 1.0)])
    write_ogg("warcry_medieval", field(x, wet=0.38, size=1.5), peak=0.62)
    # gunpowder: "HURRAH!" (a huzzah) over the drum roll and the fife
    men = host("HURRAH", 24, 1.5, 92, 180, spread=0.3)
    fi = fife([(12, 1), (11, 1), (9, 1), (7, 1), (12, 3)], 0.13)
    x = place(L, [(0.0, roll(2.6, 14, 20, (0.4, 0.8)), 0.2), (0.0, bass_drum(), 0.3), (0.1, fi, 0.12), (0.45, men, 1.0)])
    write_ogg("warcry_gunpowder", field(x, wet=0.33, size=1.3), peak=0.62)
    # modern: a whistle, then "UUURAH!" from rough throats
    men = host("UUURAH", 22, 1.6, 90, 175, spread=0.25, rough=(0.3, 0.7))
    x = place(L, [(0.0, whistle(0.7, 2950), 0.2), (0.05, whistle(0.65, 3150), 0.12), (0.35, men, 1.0)])
    write_ogg("warcry_modern", field(x, wet=0.3, size=1.2), peak=0.62)
    # far future: helmeted voices, flattened and buzzing, over the synth horn
    men = helmet(host("UUURAH", 20, 1.6, 90, 155, spread=0.2, robot=0.55, rough=(0.1, 0.3)))
    x = place(L, [(0.0, synth_horn(2.0, 49.0), 0.17), (0.3, men, 1.0)])
    write_ogg("warcry_future", field(x, wet=0.32, size=1.3, dark=5000), peak=0.62)
    # the generic host (any era: the quick battle, old saves): a deep "HAAA"
    write("warcry_host", field(host("HAAA", 16, 1.6, 95, 185, spread=0.35), wet=0.38, size=1.5), peak=0.5)


def barks():
    """The messengers: a shout and the men near him taking it up."""
    for name, wd, f0 in (("bark_alarm", "HAIYA", 190), ("bark_alarm_2", "HAH", 175)):
        lead = voice(wd, 0.55, f0, rough=0.35, strain=1.0)
        lead2 = voice("HAH", 0.4, f0 * 1.05, rough=0.35)
        echo = host("HAH", 7, 0.4, 110, 185, spread=0.12)
        lead = np.tanh(lead / (np.max(np.abs(lead)) + 1e-9) * 1.8)
        x = place(int(1.5 * SR), [(0.0, lead, 1.0), (0.6, lead2 / (np.max(np.abs(lead2)) + 1e-9), 0.8), (0.65, echo / (np.max(np.abs(echo)) + 1e-9), 0.6)])
        write_ogg(name, field(bq(x, "hp", 160), wet=0.28, size=1.0, far=0.1), peak=0.52)
    lead = voice("HOOAH", 0.9, 165, rough=0.25)
    resp = host("HOOAH", 8, 0.7, 100, 165, spread=0.15)
    write_ogg("bark_call", field(place(int(1.8 * SR), [(0.0, lead, 1.0), (0.85, resp, 0.5)]), wet=0.33, size=1.2, far=0.1), peak=0.5)
    write_ogg("bark_cheer", field(host("HURRAH", 16, 0.9, 105, 195, spread=0.15), wet=0.33, size=1.2), peak=0.52)
    # the wave won: two great cheers
    a = host("HURRAH", 18, 0.95, 110, 210, spread=0.2)
    b = host("HAAA", 18, 0.9, 115, 220, spread=0.15)
    write("cheer", field(place(int(2.4 * SR), [(0.0, a, 1.0), (1.05, b, 0.85)]), wet=0.4, size=1.4), peak=0.36)
    write("abil_shout", field(host("HAAA", 12, 0.8, 100, 190, spread=0.15), wet=0.3), peak=0.4)
    # the command "charge" (any era): a short roar from the retinue
    write("charge", field(host("HAH", 10, 0.7, 100, 180, spread=0.12), wet=0.3, size=1.1), peak=0.45)


def king_cries():
    """The King's own cry (played at his pitch): one voice, close, with his guard taking it up behind."""
    for k, (wd, f0, dur) in enumerate((("HAAA", 150, 0.9), ("HURRAH", 165, 0.95), ("HAIYA", 135, 0.85), ("UUURAH", 175, 1.0))):
        lead = voice(wd, dur, f0, rough=0.35, strain=1.0, scale=0.94)
        lead = np.tanh(lead / (np.max(np.abs(lead)) + 1e-9) * 1.8) + bq(lead, "bp", 320, 0.9) * 3.0
        guard = host(wd, 8, dur * 0.85, f0 * 0.72, f0 * 1.02, spread=0.12, swell=0.2)
        x = place(int((dur + 0.5) * SR), [(0.0, lead / (np.max(np.abs(lead)) + 1e-9), 1.0), (0.18, guard / (np.max(np.abs(guard)) + 1e-9), 0.45)])
        write("cry_%d" % k, field(x, wet=0.26, size=1.1), peak=0.55)


def beast():
    """A boss's roar: a vast throat, rattling, a sub-harmonic under it, in three overlapping breaths."""
    n = int(2.4 * SR)
    W = dict(v=[(0, "u"), (0.2, "o"), (0.45, "a"), (0.8, "o"), (1, "u")], p=[(0, 0.8), (0.25, 1.15), (0.6, 1.05), (1, 0.6)],
             a=[(0, 0.2), (0.12, 1.0), (0.7, 0.85), (1, 0)], h=0.08)
    layers = []
    for f0, sc, g, at in ((58, 0.62, 1.0, 0.0), (74, 0.7, 0.7, 0.04), (46, 0.55, 0.8, 0.02), (95, 0.78, 0.35, 0.1)):
        layers.append((at, voice(W, 1.9, f0, scale=sc, rough=0.9, breath=0.35, strain=1.0), g))
    x = place(n, layers)
    q = np.arange(n) / SR
    x *= 1 + 0.35 * np.sin(2 * np.pi * 27 * q) * np.exp(-q / 1.5)
    x += bq(nz(n), "bp", 380, 0.8) * bq(np.abs(x), "lp", 10) * 0.8
    x += np.sin(2 * np.pi * np.cumsum(38 - 8 * q / 2.4) / SR) * env(n, 0.15, 1.2, s=0.0) * 0.12
    write("boss_roar", field(np.tanh(x / (np.max(np.abs(x)) + 1e-9) * 2.2), wet=0.4, size=1.7), peak=0.52)


def bodies():
    """Grunts on heavy blows and death cries."""
    for k, (wd, f0, d) in enumerate((("HAH", 120, 0.2), ("UGH", 105, 0.24), ("HAH", 140, 0.18), ("UGH", 95, 0.26))):
        x = voice(wd, d, f0, rough=0.7, breath=0.3, strain=1.0, scale=r.uniform(0.95, 1.05))
        write("grunt_%d" % (k + 1), field(x, wet=0.1, size=0.6), peak=0.34)
    for k, (wd, f0, d) in enumerate((("AARGH", 150, 0.65), ("UHH", 115, 0.55), ("AARGH", 175, 0.5), ("UGH", 125, 0.6))):
        x = voice(wd, d, f0, rough=0.6, breath=0.3, strain=0.9, scale=r.uniform(0.94, 1.06))
        y = field(x, wet=0.22, size=0.9)
        write("death_%d" % (k + 1), y, peak=0.32)
        if k == 0:
            write("death", y, peak=0.32)


# ------------------------------------------------------------------ steel, bodies, shots
def blade(f, dur, dk=1.0):
    """A struck blade: free-bar partials (1 : 2.76 : 5.40 : 8.93) each split into a slow beat."""
    q = tt(dur)
    x = np.zeros(len(q))
    for m, g, d in ((1.0, 1.0, 0.25), (2.756, 0.7, 0.16), (5.404, 0.45, 0.09), (8.933, 0.3, 0.05)):
        fr = f * m * r.uniform(0.99, 1.01)
        if fr > 15000:
            continue
        for det in (1.0, 1.0 + r.uniform(0.002, 0.006)):
            x += np.sin(2 * np.pi * fr * det * q + r.uniform(0, 6)) * np.exp(-q / (d * dk)) * g * 0.5
    return x


def steel():
    for k, (fa, fb, scr) in enumerate(((1180, 1560, 0.0), (980, 1730, 0.25), (1390, 1240, 0.0), (870, 1490, 0.35))):
        n = int(0.6 * SR)
        click = bq(nz(n), "hp", 2500) * env(n, 0.0003, 0.004) * 2.0
        x = blade(fa, 0.6, 1.0) + blade(fb, 0.6, 0.8) * 0.8 + click
        if scr > 0.0:  # the blades slide: a grinding sweep
            m = int(scr * SR)
            sw = np.zeros(m)
            fs = np.linspace(4200, 2600, m)
            for b0 in range(0, m, 256):
                sw[b0:b0 + 256] = bq(nz(min(256, m - b0) + 64), "bp", fs[b0], 6.0)[64:]
            sw *= (0.5 + 0.5 * np.abs(smooth_noise(m, 90))) * env(m, 0.01, scr * 0.6, rel=0.05)
            x = place(n, [(0.0, x, 1.0), (0.04, sw, 0.5)])
        write("clang_%d" % (k + 1), field(x, wet=0.15, size=0.8), peak=0.34)
    # a blow lands on a man: a meaty thump, a slap of leather and mail, a tick of a buckle
    for k, (f0, punch, slap, mail_g) in enumerate(((82, 420, 900, 0.12), (68, 340, 750, 0.05), (96, 520, 1150, 0.18),
                                                   (74, 380, 820, 0.0))):
        n = int(0.3 * SR)
        q = tt(0.3)
        thump = np.sin(2 * np.pi * np.cumsum(f0 + 85 * np.exp(-q * 38)) / SR) * env(n, 0.001, 0.075) * 1.3
        body = bq(nz(n), "bp", punch, 1.0) * env(n, 0.001, 0.035) * 2.2  # the dull punch of flesh and padding
        sl = bq(nz(n), "bp", slap, 0.8) * env(n, 0.0006, 0.012) * 0.7
        mail = sum(bq(nz(n), "bp", r.uniform(4000, 6500), 4.0) * env(n, 0.0005, 0.008) for _ in range(3)) * mail_g
        mail = place(n, [(0.008, mail, 1.0)])
        x = np.tanh((thump + body + sl + mail) * 1.4)
        x = field(bq(x, "lp", 5000), wet=0.08, size=0.5)
        write("hit_%d" % (k + 1), x, peak=0.44)
        if k == 0:
            write("hit", x, peak=0.44)
    # a blow taken on a shield: wood and a boss ringing
    n = int(0.4 * SR)
    q = tt(0.4)
    wood = sum(np.sin(2 * np.pi * f * q) * np.exp(-q * d) * g for f, d, g in ((140, 26, 1.0), (330, 40, 0.6), (610, 70, 0.35), (1050, 110, 0.15)))
    x = wood + bq(nz(n), "bp", 500, 1.0) * env(n, 0.0008, 0.02) * 1.2 + bq(nz(n), "bp", 1300, 1.0) * env(n, 0.0005, 0.008) * 0.5
    write("shield", field(x, wet=0.12, size=0.7), peak=0.4)


def missiles():
    # a bow loosed close by: the string's thrum, the arrow away
    for k, f in enumerate((120, 150)):
        n = int(0.5 * SR)
        q = tt(0.5)
        string = bq(np.sign(np.sin(2 * np.pi * f * (1 + 0.15 * np.exp(-q * 40)) * q)), "lp", 1400) * env(n, 0.0008, 0.05)
        thwip = bq(nz(n), "bp", 2400, 1.0) * env(n, 0.001, 0.02)
        away = bq(nz(n), "bp", 3000, 1.5) * np.exp(-((q - 0.12) / 0.07) ** 2) * 0.5
        write("bow_%d" % (k + 1), field(string * 0.7 + thwip * 0.6 + away, wet=0.15, size=0.8), peak=0.3)
    # a volley overhead: many shafts hissing past
    n = int(0.9 * SR)
    q = tt(0.9)
    x = np.zeros(n)
    for j in range(12):
        c = r.uniform(0.15, 0.6)
        w = r.uniform(0.05, 0.12)
        x += bq(nz(n), "bp", r.uniform(2000, 4500), 2.0) * np.exp(-((q - c) / w) ** 2) * r.uniform(0.4, 1.0)
    write("arrow", field(x, wet=0.2, size=0.9), peak=0.26)
    # an arrow or ball striking: a short thud and splinter
    n = int(0.25 * SR)
    q = tt(0.25)
    x = np.sin(2 * np.pi * np.cumsum(130 + 120 * np.exp(-q * 60)) / SR) * env(n, 0.0008, 0.04) + bq(nz(n), "bp", 2200, 1.2) * env(n, 0.0005, 0.012) * 0.7
    write("impact_thunk", field(x, wet=0.12, size=0.7), peak=0.32)

    def echoes(x, far=0.0):
        """A shot's sound coming back off the field: a few delayed, darker copies."""
        out = np.pad(x, (0, int(0.9 * SR)))
        for d, g, lp in ((0.13, 0.35, 2500), (0.29, 0.25, 1600), (0.47, 0.17, 1100), (0.7, 0.1, 800)):
            k = int(d * SR)
            out[k:k + len(x)] += bq(x, "lp", lp * (1 - 0.4 * far)) * g * (1 + far)
        return out

    # a musket: the pan flashing, the deep cough of black powder, the smoke
    for k, (lp, body) in enumerate(((2200, 70), (1800, 60))):
        n = int(0.5 * SR)
        q = tt(0.5)
        pan = place(n, [(0.0, bq(nz(int(0.03 * SR)), "hp", 3000) * env(int(0.03 * SR), 0.001, 0.01), 0.3)])
        boom = bq(nz(n), "lp", lp) * env(n, 0.001, 0.07) * 1.4 + np.sin(2 * np.pi * np.cumsum(body + 90 * np.exp(-q * 40)) / SR) * env(n, 0.001, 0.09)
        x = pan + place(n, [(0.035, boom, 1.0)])
        write("shot_musket_%d" % (k + 1), field(echoes(x), wet=0.2, size=1.2), peak=0.45)
    # a rifle: the sharp crack of the bullet, the muzzle's thump, the slap back off the field
    for k, f in enumerate((5200, 4400)):
        n = int(0.4 * SR)
        q = tt(0.4)
        crack = bq(nz(n), "hp", f * 0.5) * env(n, 0.0002, 0.004) * 2.5
        thump = bq(nz(n), "lp", 900) * env(n, 0.001, 0.035) + np.sin(2 * np.pi * np.cumsum(80 + 120 * np.exp(-q * 60)) / SR) * env(n, 0.001, 0.05)
        write("shot_rifle_%d" % (k + 1), field(echoes(crack + thump), wet=0.2, size=1.2), peak=0.45)
    # a shot far down the line: no crack left, a dull pop and the field's echo
    n = int(0.4 * SR)
    q = tt(0.4)
    pop = bq(nz(n), "lp", 700) * env(n, 0.004, 0.05) + np.sin(2 * np.pi * np.cumsum(60 + 50 * np.exp(-q * 30)) / SR) * env(n, 0.003, 0.07) * 0.6
    write("shot_far", field(echoes(pop, far=0.6), wet=0.4, size=1.5, far=0.8), peak=0.36)
    # an energy weapon: a bright falling zap, a ring, a thump
    for k, f in enumerate((2600, 2100)):
        n = int(0.4 * SR)
        q = tt(0.4)
        zap = chirp(f * np.exp(-q * 9) + 180) * env(n, 0.001, 0.08)
        ring = np.sin(2 * np.pi * f * 0.37 * q) * np.sin(2 * np.pi * 63 * q) * env(n, 0.001, 0.12) * 0.4
        thump = np.sin(2 * np.pi * np.cumsum(70 + 80 * np.exp(-q * 50)) / SR) * env(n, 0.001, 0.05) * 0.8
        write("shot_energy_%d" % (k + 1), field(zap * 0.6 + ring + thump, wet=0.22, size=1.0, dark=6000), peak=0.36)
    # a cannon far off: a low thud and a roll that rumbles away down the valley
    n = int(2.2 * SR)
    q = tt(2.2)
    bang = bq(nz(n), "lp", 380) * env(n, 0.006, 0.12) * 1.5 + np.sin(2 * np.pi * np.cumsum(34 + 40 * np.exp(-q * 12)) / SR) * env(n, 0.004, 0.25)
    rollx = bq(nz(n), "lp", 200) * env(n, 0.15, 0.7) * 0.5 * (1 + 0.3 * smooth_noise(n, 6))
    write_ogg("cannon_far", field(bang + rollx, wet=0.45, size=1.8, dark=1500, far=0.8), peak=0.45, q=2)


def loops():
    """The murmur of the fight (melee) and of the firing line (volleys): 8-second loops, far off and dark."""
    dur = 8.0
    n = int(dur * SR)
    # melee: shouts from all along the line, steel on steel, the shuffle of a thousand feet
    x = np.zeros(n)
    words = ["HAH", "HAAA", "UGH", "AARGH", "HAIYA", "HOOAH"]
    for j in range(60):
        d = r.uniform(0.25, 0.7)
        v = voice(words[j % len(words)], d, r.uniform(100, 210), rough=r.uniform(0.2, 0.7), scale=r.uniform(0.92, 1.1))
        at = int(r.uniform(0, dur - d) * SR)
        x[at:at + len(v)] += v * r.uniform(0.2, 0.8)
    for j in range(110):
        m = int(0.2 * SR)
        q = tt(0.2)
        b = (np.sin(2 * np.pi * np.cumsum(r.uniform(65, 110) + 70 * np.exp(-q * 40)) / SR) * env(m, 0.001, 0.06)
             + bq(nz(m), "bp", r.uniform(300, 600), 1.0) * env(m, 0.001, 0.03) * 1.6) * r.uniform(0.1, 0.5)
        at = int(r.uniform(0, dur - 0.25) * SR)
        x[at:at + m] += b
    for j in range(14):
        b = blade(r.uniform(800, 1700), 0.3, 0.5) * r.uniform(0.04, 0.15)
        at = int(r.uniform(0, dur - 0.4) * SR)
        x[at:at + len(b)] += b
    feet = bq(nz(n), "lp", 350) * (0.6 + 0.4 * smooth_noise(n, 3)) * 0.6
    y = field(bq(x, "lp", 2600) + feet, wet=0.55, size=1.6, dark=1800, far=0.6)[:n]
    y = np.concatenate([y[:n], np.zeros(max(0, n - len(y)))])
    y = signal.resample_poly(y, LSR, SR)
    write_ogg("loop_melee", y, LSR, peak=0.35, q=1, loop_xf=1.0)
    # volleys: ragged firing down the line, now and then a gun
    x = np.zeros(n)
    for j in range(60):
        m = int(0.3 * SR)
        q = tt(0.3)
        pop = bq(nz(m), "lp", r.uniform(600, 1200)) * env(m, 0.002, 0.04) + np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-q * 30)) / SR) * env(m, 0.002, 0.05) * 0.5
        at = int(r.uniform(0, dur - 0.3) * SR)
        x[at:at + m] += pop * r.uniform(0.15, 1.0)
    for at in (1.3, 5.6):
        m = int(1.6 * SR)
        q = tt(1.6)
        g = bq(nz(m), "lp", 250) * env(m, 0.008, 0.25) + np.sin(2 * np.pi * np.cumsum(32 + 30 * np.exp(-q * 10)) / SR) * env(m, 0.005, 0.3) * 0.8
        k = int(at * SR)
        x[k:k + m] += g * 0.7
    y = field(x, wet=0.6, size=1.8, dark=1500, far=0.7)[:n]
    y = np.concatenate([y[:n], np.zeros(max(0, n - len(y)))])
    y = signal.resample_poly(y, LSR, SR)
    write_ogg("loop_volleys", y, LSR, peak=0.32, q=1, loop_xf=1.0)


def build():
    signals()
    warcries()
    barks()
    king_cries()
    beast()
    bodies()
    steel()
    missiles()
    loops()


if __name__ == "__main__":
    build()
