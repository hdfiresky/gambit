"""Generates the court theme: a slow D-minor lute piece for the chess hall.

Deterministic (fixed seed), 22.05 kHz mono 16-bit, exactly 24 bars at 72 BPM
(80 s) with the reverb tail folded back over the loop point so it repeats
without a seam.

Usage: python tools/gen_music.py
"""

import os
import wave

import numpy as np

SR = 22050
BPM = 72
BARS = 24
BEATS_PER_BAR = 4
SPB = 60.0 / BPM                       # seconds per beat
BAR = SPB * BEATS_PER_BAR
TOTAL = int(BARS * BAR * SR)

OUT = os.path.join("assets", "audio", "music_court.wav")
PREVIEW = os.path.join("art", "preview", "music_court.png")

rng = np.random.default_rng(7)


def midi_hz(n: float) -> float:
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


# ---------------------------------------------------------------------------
# instruments


def pluck(note: int, dur: float, amp: float = 0.5, decay: float = 0.995,
          tone: float = 0.55) -> np.ndarray:
    """Karplus-Strong string: the hall's lute/harp."""
    freq = midi_hz(note)
    n = max(2, int(round(SR / freq)))
    # soft excitation so the attack is a nail, not a click
    exc = rng.uniform(-1.0, 1.0, n)
    if tone < 1.0:
        k = max(1, int((1.0 - tone) * 12))
        exc = np.convolve(exc, np.ones(k) / k, mode="same")
    buf = exc.astype(np.float64)
    out = np.empty(int(dur * SR))
    idx = 0
    loop = buf.copy()
    for i in range(out.size):
        out[i] = loop[idx]
        nxt = loop[(idx + 1) % n]
        loop[idx] = decay * 0.5 * (loop[idx] + nxt)
        idx = (idx + 1) % n
    env = np.exp(-np.linspace(0.0, 3.2, out.size))
    return out * env * amp


def flute(note: int, dur: float, amp: float = 0.22) -> np.ndarray:
    """Breathy recorder for the melody."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = midi_hz(note)
    vib = 1.0 + 0.0035 * np.sin(2 * np.pi * 5.1 * t)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    sig = np.sin(phase) + 0.22 * np.sin(2 * phase) + 0.06 * np.sin(3 * phase)
    attack = np.clip(t / 0.07, 0, 1)
    release = np.clip((dur - t) / 0.22, 0, 1)
    env = attack * release
    breath = rng.normal(0, 1, n) * 0.05 * np.exp(-t / 0.09)
    return (sig * env + breath) * amp


def drone(note: int, dur: float, amp: float = 0.16) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = midi_hz(note)
    sig = (np.sin(2 * np.pi * freq * t)
           + 0.45 * np.sin(2 * np.pi * freq * 2 * t)
           + 0.18 * np.sin(2 * np.pi * freq * 3 * t))
    sig += 0.35 * np.sin(2 * np.pi * (freq * 1.004) * t)
    swell = 0.72 + 0.28 * np.sin(2 * np.pi * 0.035 * t - 1.2)
    edge = np.minimum(1.0, np.minimum(t / 3.0, (dur - t) / 3.0))
    return sig * swell * edge * amp


def drum(dur: float = 0.42, amp: float = 0.3) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * (62 - 28 * t) * t) * np.exp(-t / 0.13)
    slap = rng.normal(0, 1, n) * np.exp(-t / 0.012) * 0.25
    return (body + slap) * amp


def place(track: np.ndarray, sig: np.ndarray, at: float, gain: float = 1.0) -> None:
    i = int(at * SR)
    if i >= track.size:
        return
    j = min(track.size, i + sig.size)
    track[i:j] += sig[: j - i] * gain


# ---------------------------------------------------------------------------
# score


# D minor, one chord per bar, repeated three times with a shift on the last pass
PROGRESSION = [
    ("Dm", [50, 53, 57]),
    ("Bb", [46, 50, 53]),
    ("F", [41, 45, 48]),
    ("C", [48, 52, 55]),
    ("Dm", [50, 53, 57]),
    ("Bb", [46, 50, 53]),
    ("F", [41, 45, 48]),
    ("A", [45, 49, 52]),
]

# melody phrases: (midi, beat_offset, beats) — 4 bars each
PHRASE_A = [
    (74, 0, 2), (77, 2, 2), (76, 4, 1.5), (74, 5.5, 0.5), (72, 6, 2),
    (74, 8, 1), (69, 9, 1), (70, 10, 2),
    (69, 12, 1.5), (72, 13.5, 0.5), (70, 14, 2),
]
PHRASE_B = [
    (77, 0, 2), (81, 2, 2), (79, 4, 1.5), (77, 5.5, 0.5), (76, 6, 2),
    (74, 8, 1), (72, 9, 1), (74, 10, 2),
    (70, 12, 1), (69, 13, 1), (70, 14, 2),
]
PHRASE_C = [
    (74, 0, 2), (77, 2, 1), (79, 3, 1), (81, 4, 2), (77, 6, 2),
    (76, 8, 1.5), (74, 9.5, 0.5), (72, 10, 2),
    (69, 12, 1), (72, 13, 1), (74, 14, 2),
]


def build() -> np.ndarray:
    music = np.zeros(TOTAL + int(3.0 * SR))

    # drone bed, refreshed every four bars so the swells breathe
    for bar in range(0, BARS, 4):
        at = bar * BAR
        place(music, drone(38, 4 * BAR + 0.4, 0.15), at)   # D2
        place(music, drone(45, 4 * BAR + 0.4, 0.075), at)  # A2

    # lute arpeggios: eighths through the chord, low then high
    pattern = [0, 1, 2, 1, 0, 2, 1, 2]
    for bar in range(BARS):
        name, chord = PROGRESSION[bar % len(PROGRESSION)]
        for step in range(8):
            at = bar * BAR + step * SPB * 0.5
            tone = chord[pattern[step] % 3] + 12 * (1 if step >= 4 else 0)
            acc = 0.5 if step in (0, 3, 6) else 0.34
            place(music, pluck(tone, 1.1, acc), at)
        # a single low root on the downbeat of each bar
        place(music, pluck(chord[0] - 12, 1.6, 0.45, tone=0.35), bar * BAR)

    # melody: intro (4) solo (8) rest (4) return (8)
    def phrase(notes, at):
        for note, beat, beats in notes:
            place(music, flute(note, beats * SPB * 0.96, 0.2), at + beat * SPB)

    phrase(PHRASE_A, 4 * BAR)
    phrase(PHRASE_B, 8 * BAR)
    phrase(PHRASE_C, 16 * BAR)
    phrase(PHRASE_A, 20 * BAR)
    # a quiet answering line over the second half of the rest
    phrase([(69, 0, 2), (70, 2, 1), (72, 3, 1), (74, 4, 3),
            (72, 8, 2), (70, 10, 2), (69, 12, 4)], 12 * BAR)

    # tabor from the second half, very low in the mix
    for bar in range(12, BARS):
        for beat in (0, 2):
            place(music, drum(0.42, 0.26 if beat == 0 else 0.16),
                  bar * BAR + beat * SPB)
        if bar >= 16:
            place(music, drum(0.28, 0.1), bar * BAR + 3.5 * SPB)

    return music


# ---------------------------------------------------------------------------
# space and glue


def lowpass(x: np.ndarray, k: int) -> np.ndarray:
    return np.convolve(x, np.ones(k) / k, mode="same")


def reverb(x: np.ndarray) -> np.ndarray:
    n = int(1.7 * SR)
    t = np.arange(n) / SR
    ir = rng.normal(0, 1, n) * np.exp(-t / 0.52)
    ir = lowpass(ir, 6)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    size = 1
    while size < x.size + n:
        size <<= 1
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[: x.size]
    return wet


def main() -> None:
    dry = build()

    # fold the tail past the loop point back onto the head so the reverb
    # carries across the seam instead of being chopped
    body = dry[:TOTAL].copy()
    tail = dry[TOTAL:]
    m = min(tail.size, body.size)
    body[:m] += tail[:m]

    wet = reverb(body)
    mix = body + wet * 0.30

    # 40 ms equal-power fold at the seam
    fade = int(0.04 * SR)
    ramp = np.linspace(0, np.pi / 2, fade)
    head = mix[:fade].copy()
    mix[:fade] = mix[:fade] * np.sin(ramp) + mix[-fade:] * np.cos(ramp)
    mix[-fade:] = head * np.cos(ramp) + mix[-fade:] * np.sin(ramp)

    # gentle high trim and peak normalisation
    mix = lowpass(mix, 2)
    peak = np.max(np.abs(mix))
    mix = mix / peak * 0.84
    rms = np.sqrt(np.mean(mix ** 2))
    print(f"length {mix.size / SR:.2f}s  peak {20 * np.log10(np.max(np.abs(mix))):.1f} dBFS"
          f"  rms {20 * np.log10(rms):.1f} dBFS  seam step "
          f"{abs(mix[0] - mix[-1]):.4f}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote", OUT, f"{os.path.getsize(OUT) / 1e6:.2f} MB")

    # spectrogram + envelope preview for review
    try:
        from PIL import Image

        rows, cols = 180, 700
        hop = max(1, mix.size // cols)
        win = 1024
        img = np.zeros((rows, cols), dtype=np.float32)
        for c in range(cols):
            s = c * hop
            seg = mix[s:s + win] * np.hanning(win)
            if seg.size < win:
                seg = np.pad(seg, (0, win - seg.size))
            spec = np.abs(np.fft.rfft(seg))[1:rows + 1]
            img[:, c] = np.log1p(spec * 400)
        img = np.flipud(img)
        img = np.clip(img / (img.max() + 1e-9), 0, 1)
        rgb = (np.stack([img ** 0.8, img ** 1.1, img ** 1.4], -1) * 255).astype(np.uint8)
        os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
        Image.fromarray(rgb).resize((cols * 2, rows * 2), Image.NEAREST).save(PREVIEW)
        print("wrote", PREVIEW)
    except Exception as exc:  # preview only
        print("preview skipped:", exc)


if __name__ == "__main__":
    main()
