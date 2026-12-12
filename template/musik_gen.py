"""Pembuat musik latar orisinal untuk Reels senjahari66.

Suasana senja: pad lembut, petikan pelan, tanpa drum. Semua bunyi disintesis
dari nol (tanpa sampel atau lagu orang lain), jadi bebas klaim hak cipta.
Hasil: musik/musik-01.m4a .. musik-05.m4a, masing-masing sekitar 48 detik.

Jalankan: python3 template/musik_gen.py
"""
import os
import subprocess
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "musik")
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def midi(name, octave):
    return NOTE[name] + 12 * (octave + 1)


def f(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def chord(root, kind, octave=3):
    steps = {"maj": [0, 7, 11, 16], "min": [0, 7, 10, 15], "sus": [0, 7, 14, 17]}[kind]
    b = midi(root, octave)
    return [f(b + s) for s in steps]


def lp(x, fc):
    b, a = butter(2, fc / (SR / 2), "low")
    return lfilter(b, a, x)


def hp(x, fc):
    b, a = butter(2, fc / (SR / 2), "high")
    return lfilter(b, a, x)


def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] = np.linspace(1, 0, nr)
    return e


def pad(freqs, dur, rng):
    t = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(t)
    for fr in freqs:
        lfo = 1 + 0.002 * np.sin(2 * np.pi * rng.uniform(0.1, 0.25) * t)
        x += np.sin(2 * np.pi * fr * t * lfo) + 0.4 * np.sin(2 * np.pi * fr * 1.004 * t)
    x = lp(x, 900)
    return x * env(len(t), 1.8, 1.8) / len(freqs)


def pluck(fr, dur=2.2):
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * fr * t) + 0.3 * np.sin(2 * np.pi * 2 * fr * t) + 0.1 * np.sin(2 * np.pi * 3 * fr * t)
    return x * np.exp(-t * 2.2) * env(len(t), 0.006, 0.1)


def add(buf, x, start):
    i = int(start * SR)
    j = min(len(buf), i + len(x))
    if i < len(buf):
        buf[i:j] += x[: j - i]


def reverb(x, rng):
    n = int(2.8 * SR)
    ir = lp(rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 1.8), 2500)
    wet = np.convolve(x, ir)[: len(x)]
    wet /= np.max(np.abs(wet)) + 1e-9
    return x + 0.35 * wet * np.max(np.abs(x))


def track(seed, bpm, prog, melody):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = 4 * beat
    n_bars = int(round(48 / bar))
    dur = n_bars * bar
    n = int(dur * SR) + 3 * SR
    pads, notes, bass = np.zeros(n), np.zeros(n), np.zeros(n)
    for b in range(n_bars):
        root, kind = prog[b % len(prog)]
        add(pads, pad(chord(root, kind, 3), bar + 1.6, rng), b * bar)
        tb = np.arange(int((bar + 1.0) * SR)) / SR
        add(bass, lp(np.sin(2 * np.pi * f(midi(root, 2)) * tb), 200) * env(len(tb), 0.8, 1.0), b * bar)
        tones = chord(root, kind, 4)
        for k, step in enumerate(melody[b % len(melody)]):
            if step is not None:
                add(notes, pluck(tones[step % len(tones)]), b * bar + k * beat)
    air = lp(hp(rng.standard_normal(n), 300), 1200) * 0.015  # desir angin halus
    mix = 0.6 * pads + 0.3 * notes + 0.35 * bass + air
    mix = reverb(mix[: int(dur * SR)], rng)
    mix = hp(mix, 30)
    mix /= np.max(np.abs(mix)) + 1e-9
    mix *= 0.7
    fd = int(1.0 * SR)
    mix[:fd] *= np.linspace(0, 1, fd)
    mix[-fd:] *= np.linspace(1, 0, fd)
    return mix


TRACKS = [
    ("musik-01", 101, 64, [("D", "min"), ("A#", "maj"), ("F", "maj"), ("C", "sus")], [[0, None, 2, None], [1, None, None, 3]]),
    ("musik-02", 202, 60, [("A", "min"), ("F", "maj"), ("C", "maj"), ("E", "min")], [[2, None, 1, None], [0, None, 3, None]]),
    ("musik-03", 303, 66, [("F", "maj"), ("D", "min"), ("G", "min"), ("C", "sus")], [[0, 2, None, None], [3, None, 1, None]]),
    ("musik-04", 404, 58, [("E", "min"), ("C", "maj"), ("A", "min"), ("B", "min")], [[None, 0, None, 2], [1, None, None, None]]),
    ("musik-05", 505, 62, [("C", "maj"), ("A", "min"), ("F", "maj"), ("G", "sus")], [[0, None, None, 2], [None, 3, None, 1]]),
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, seed, bpm, prog, mel in TRACKS:
        x = track(seed, bpm, prog, mel)
        st = np.stack([x, np.roll(x, int(0.015 * SR))], axis=1)
        pcm = (st * 32767).astype(np.int16).tobytes()
        path = os.path.join(OUT, f"{name}.m4a")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", path], input=pcm, check=True)
        print(path, round(len(x) / SR, 1), "dtk")
