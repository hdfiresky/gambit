"""Synthesises Gambit's SFX with numpy into assets/audio/sfx/*.wav.

Run: python tools/gen_sfx.py
22.05 kHz mono 16-bit, peak -3 dBFS, every sound ends with a short fade to zero.
"""

from __future__ import annotations

import os
import wave

import numpy as np

SR = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "audio", "sfx")
PEAK = 10 ** (-3 / 20)


def midi(n: float) -> float:
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


def t(seconds: float) -> np.ndarray:
    return np.arange(int(SR * seconds)) / SR


def sine(freq, n: int) -> np.ndarray:
    if np.isscalar(freq):
        freq = np.full(n, float(freq))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)


def saw(freq, n: int) -> np.ndarray:
    if np.isscalar(freq):
        freq = np.full(n, float(freq))
    phase = np.cumsum(freq) / SR
    return 2.0 * (phase - np.floor(phase + 0.5))


def noise(n: int) -> np.ndarray:
    rng = np.random.default_rng(7)
    return rng.standard_normal(n)


def env(n: int, attack: float = 0.005, decay: float = 0.15, power: float = 2.0) -> np.ndarray:
    a = max(1, int(attack * SR))
    d = max(1, n - a)
    out = np.ones(n)
    out[:a] = np.linspace(0, 1, a)
    out[a:] = np.linspace(1, 0, d) ** power
    return out


def lowpass(x: np.ndarray, cutoff: float) -> np.ndarray:
    alpha = 1.0 - np.exp(-2 * np.pi * cutoff / SR)
    out = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        out[i] = acc
    return out


def sweep(start: float, end: float, n: int, power: float = 1.0) -> np.ndarray:
    return np.linspace(start, end, n) ** power


def norm(x: np.ndarray, gain: float = 1.0) -> np.ndarray:
    peak = np.max(np.abs(x)) or 1.0
    x = x / peak * PEAK * gain
    fade = min(len(x), int(0.012 * SR))
    x[-fade:] *= np.linspace(1, 0, fade)
    return x


def write(name: str, x: np.ndarray) -> None:
    os.makedirs(OUT, exist_ok=True)
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())
    print("wrote", path, f"{len(x) / SR:.2f}s")


def move() -> np.ndarray:
    n = int(0.16 * SR)
    e = env(n, 0.002, 0.15, 2.5)
    thump = sine(sweep(150, 60, n), n) * e
    grit = lowpass(noise(n), 1400) * env(n, 0.001, 0.05, 3) * 0.5
    click = sine(1800, n) * env(n, 0.001, 0.012, 4) * 0.15
    return norm(thump * 0.9 + grit + click, 0.9)


def capture() -> np.ndarray:
    n = int(0.5 * SR)
    e = env(n, 0.002, 0.5, 1.6)
    metal = (sine(523, n) * 0.5 + sine(787, n) * 0.35 + sine(1130, n) * 0.25) * e
    shimmer = lowpass(noise(n), 5200) * env(n, 0.001, 0.06, 3) * 0.7
    thud = sine(sweep(180, 55, n), n) * env(n, 0.002, 0.18, 3) * 0.9
    return norm(metal * 0.55 + shimmer + thud, 0.95)


def select() -> np.ndarray:
    n = int(0.07 * SR)
    e = env(n, 0.001, 0.06, 2.2)
    return norm((sine(880, n) * 0.6 + sine(1320, n) * 0.25) * e, 0.6)


def ui_click() -> np.ndarray:
    n = int(0.05 * SR)
    e = env(n, 0.001, 0.04, 3)
    return norm((sine(1200, n) * 0.5 + lowpass(noise(n), 4000) * 0.3) * e, 0.55)


def check() -> np.ndarray:
    n = int(0.9 * SR)
    out = np.zeros(n)
    for start, freq, dur in [(0.0, 740, 0.22), (0.28, 554, 0.5)]:
        a = int(start * SR)
        m = int(dur * SR)
        e = env(m, 0.004, dur, 1.4)
        trem = 0.75 + 0.25 * np.sin(2 * np.pi * 12 * np.arange(m) / SR)
        out[a:a + m] += (sine(freq, m) * 0.5 + sine(freq * 2, m) * 0.16) * e * trem
    drone = sine(110, n) * env(n, 0.05, 0.8, 1.2) * 0.25
    return norm(out + drone, 0.85)


def promote() -> np.ndarray:
    notes = [midi(60), midi(64), midi(67), midi(72), midi(76)]
    step = 0.09
    n = int((step * len(notes) + 0.5) * SR)
    out = np.zeros(n)
    for i, f in enumerate(notes):
        a = int(i * step * SR)
        m = int(0.45 * SR)
        e = env(m, 0.003, 0.4, 1.5)
        out[a:a + m] += (sine(f, m) * 0.4 + sine(f * 2, m) * 0.12) * e
    return norm(out, 0.8)


def win() -> np.ndarray:
    n = int(1.8 * SR)
    out = np.zeros(n)
    melody = [(0.0, 60, 0.2), (0.2, 64, 0.2), (0.4, 67, 0.2), (0.6, 72, 0.9), (1.0, 67, 0.8)]
    for start, note, dur in melody:
        a = int(start * SR)
        m = int(dur * SR)
        e = env(m, 0.01, dur, 1.2)
        f = midi(note)
        out[a:a + m] += (saw(f, m) * 0.22 + sine(f, m) * 0.4 + sine(f * 2, m) * 0.12) * e
    chord = sum(sine(midi(60 + k), n) for k in (0, 4, 7, 12)) * env(n, 0.02, 1.6, 1.0) * 0.12
    return norm(out + chord, 0.85)


def lose() -> np.ndarray:
    n = int(1.5 * SR)
    out = np.zeros(n)
    for start, note, dur in [(0.0, 57, 0.35), (0.32, 55, 0.35), (0.64, 53, 0.8)]:
        a = int(start * SR)
        m = int(dur * SR)
        e = env(m, 0.01, dur, 1.3)
        f = midi(note)
        out[a:a + m] += (sine(f, m) * 0.45 + saw(f, m) * 0.12) * e
    low = sine(55, n) * env(n, 0.05, 1.3, 1.0) * 0.2
    return norm(out + low, 0.8)


def start() -> np.ndarray:
    n = int(1.1 * SR)
    e = env(n, 0.06, 1.0, 1.1)
    horn = (saw(110, n) * 0.25 + sine(110, n) * 0.4 + sine(165, n) * 0.25 + sine(220, n) * 0.12) * e
    return norm(horn, 0.8)


if __name__ == "__main__":
    write("move", move())
    write("capture", capture())
    write("select", select())
    write("ui", ui_click())
    write("check", check())
    write("promote", promote())
    write("win", win())
    write("lose", lose())
    write("start", start())
