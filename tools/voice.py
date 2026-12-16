"""Synthesize Yukino's short voiced vowels, without samples or a speech engine."""
from math import exp, sin, tau
from pathlib import Path
import struct
import wave

RATE = 44100
# Base pitch, pitch glide, first and second vowel formants.
NOTES = [(349, 44, 510, 2430), (385, -47, 720, 1930), (370, 38, 410, 2750),
         (329, -32, 590, 2180), (415, -52, 540, 2400)]


def syllable(pitch, glide, f1, f2):
    samples = []
    phase = 0
    count = int(RATE * .086)
    for i in range(count):
        t = i / count
        hz = pitch + glide * (t - .4) + 19 * sin(tau * .75 * t)
        phase += tau * hz / RATE
        sample = 0
        for harmonic in range(1, 15):
            freq = harmonic * hz
            vowel = (1.25 * exp(-((freq - f1) / 250) ** 2)
                     + .7 * exp(-((freq - f2) / 330) ** 2)
                     + .26 * exp(-((freq - 3320) / 420) ** 2))
            sample += (.34 + vowel) * sin(harmonic * phase) / harmonic ** .92
        envelope = min(1, t / .14, (1 - t) / .39) ** 1.6
        samples.append(envelope * sample)
    gain = 21000 / max(map(abs, samples))
    return struct.pack(f"<{count}h", *(round(x * gain) for x in samples))


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "app/chat"
    for n, note in enumerate(NOTES):
        with wave.open(str(folder / f"voice{n}.wav"), "wb") as out:
            out.setparams((1, 2, RATE, 0, "NONE", ""))
            out.writeframes(syllable(*note))
