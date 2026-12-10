"""Synthesise an original, royalty-free music loop for short Reels.

Everything is generated here from sine/saw waves and noise, so there is no
licensing question. The loop is 4 bars at 120 BPM = exactly 8 seconds, so a
Reel of the same length loops without a jump in the music.

Usage:
  .venv/bin/python scripts/make_music.py templates/audio/chat/beat_01.wav [--seed 1]
"""
import argparse
import wave
from pathlib import Path

import numpy as np

SR = 44100
BPM = 120
BEAT = 60 / BPM            # 0.5 s
BARS = 4
LEN = int(SR * BEAT * 4 * BARS)   # 8 s

# One chord per bar (MIDI notes). --seed picks the progression and key, so each
# seed gives a different-sounding loop.
PROGRESSIONS = [
    ([[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], [45, 41, 48, 43]),   # Am F C G
    ([[48, 52, 55], [55, 59, 62], [57, 60, 64], [53, 57, 60]], [48, 43, 45, 41]),   # C G Am F
    ([[50, 53, 57], [53, 57, 60], [48, 52, 55], [55, 59, 62]], [50, 41, 48, 43]),   # Dm F C G
    ([[57, 60, 64], [55, 59, 62], [53, 57, 60], [52, 56, 59]], [45, 43, 41, 40]),   # Am G F E
]
CHORDS, ROOTS = PROGRESSIONS[0]


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def env(n, attack=0.005, decay=0.25):
    t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1)
    return a * np.exp(-t / decay)


def place(track, sound, at_sec):
    i = int(at_sec * SR) % LEN
    end = min(i + len(sound), LEN)
    track[i:end] += sound[: end - i]
    rest = len(sound) - (end - i)
    if rest > 0:                      # wrap the tail round so the loop is seamless
        track[:rest] += sound[end - i:]


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)                    # pitch drop
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.12) * 1.0


def clap(rng):
    n = int(0.2 * SR)
    noise = rng.standard_normal(n)
    noise = np.convolve(noise, [1, -0.9], "same")     # brighter
    return noise * env(n, 0.001, 0.06) * 0.35


def hat(rng, open_=False):
    n = int((0.15 if open_ else 0.05) * SR)
    noise = np.diff(rng.standard_normal(n + 1))       # high-passed noise
    return noise * env(n, 0.001, 0.05 if open_ else 0.015) * 0.18


def pluck(midi, length=0.45):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    # Soft saw from a few harmonics, quick decay = plucky chord stab.
    wave_ = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 6))
    return wave_ * env(n, 0.004, 0.18) * 0.09


def bass(midi, length):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    e = np.clip(t / 0.01, 0, 1) * np.clip((length - t) / 0.05, 0, 1)
    return w * e * 0.32


def make(seed: int) -> np.ndarray:
    global CHORDS, ROOTS
    chords, roots = PROGRESSIONS[(seed - 1) % len(PROGRESSIONS)]
    shift = [0, 2, -2, 3][(seed - 1) % 4]          # a different key per seed
    CHORDS = [[n + shift for n in c] for c in chords]
    ROOTS = [r + shift for r in roots]
    rng = np.random.default_rng(seed)
    drums = np.zeros(LEN)
    music = np.zeros(LEN)
    for bar in range(BARS):
        b0 = bar * 4 * BEAT
        for beat in range(4):
            t = b0 + beat * BEAT
            if beat in (0, 2):
                place(drums, kick(), t)
            if beat in (1, 3):
                place(drums, clap(rng), t)
            place(drums, hat(rng), t + BEAT / 2)              # off-beat hats
            place(drums, hat(rng) * 0.6, t)
        if bar % 2 == 1:
            place(drums, kick() * 0.7, b0 + 3.5 * BEAT)        # pickup kick
        # Chord stabs on a syncopated rhythm.
        for pos in (0, 0.75, 1.5, 2.5, 3.25):
            for note in CHORDS[bar]:
                place(music, pluck(note + 12), b0 + pos * BEAT)
        # Bass: root on 1, octave pop on the "and" of 2.
        place(music, bass(ROOTS[bar], 1.4 * BEAT), b0)
        place(music, bass(ROOTS[bar] + 12, 0.4 * BEAT), b0 + 1.5 * BEAT)
        place(music, bass(ROOTS[bar], 1.4 * BEAT), b0 + 2 * BEAT)
    # Simple stereo: a short delay on the music for width.
    d = int(0.012 * SR)
    left = drums + music
    right = drums + np.roll(music, d)
    stereo = np.stack([left, right], axis=1)
    stereo /= np.max(np.abs(stereo)) * 1.12
    return stereo


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (make(a.seed) * 32767).astype(np.int16)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"wrote {out} ({LEN / SR:.1f}s)")
