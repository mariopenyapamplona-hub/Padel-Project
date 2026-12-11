"""Genera una base musical enérgica (sin derechos de autor: la crea el propio programa).

Se usa solo si no has puesto tus propias canciones en assets/music/.
"""
import math
import random
import struct
import wave

RATE = 44100


def make_beat(path, seconds=70, bpm=118, seed=0):
    rnd = random.Random(seed)
    n = int(seconds * RATE)
    buf = [0.0] * n
    beat = 60 / bpm
    roots = [[45, 52, 57], [41, 48, 53], [48, 55, 60], [43, 50, 55]]  # Am F C G
    roots = roots[seed % 4:] + roots[:seed % 4]

    def add(start, samples):
        i0 = int(start * RATE)
        for i, v in enumerate(samples):
            j = i0 + i
            if j >= n:
                break
            buf[j] += v

    def midi(m):
        return 440 * 2 ** ((m - 69) / 12)

    kick = [math.sin(2 * math.pi * (50 + 110 * math.exp(-i / 900)) * i / RATE) * math.exp(-i / 5500) * 0.9
            for i in range(int(0.3 * RATE))]
    clap = [(rnd.random() * 2 - 1) * math.exp(-i / 2200) * 0.35 for i in range(int(0.2 * RATE))]
    hat = [(rnd.random() * 2 - 1) * math.exp(-i / 350) * 0.12 for i in range(int(0.05 * RATE))]

    t, step = 0.0, 0
    while t < seconds:
        bar = step // 16
        chord = roots[bar % 4]
        if step % 4 == 0:
            add(t, kick)
        if step % 8 == 4:
            add(t, clap)
        if step % 2 == 1:
            add(t, hat)
        if step % 2 == 0:  # bajo en corcheas
            f = midi(chord[0] - 12 + (12 if step % 8 == 6 else 0))
            L = int(beat / 2 * RATE * 0.9)
            add(t, [0.22 * (1 if math.sin(2 * math.pi * f * i / RATE) > 0 else -1) * math.exp(-i / (L * 0.6)) * 0.5
                    for i in range(L)])
        if step % 16 == 0:  # acorde suave
            L = int(beat * 4 * RATE)
            fs = [midi(m + 12) for m in chord]
            add(t, [0.05 * sum(math.sin(2 * math.pi * f * i / RATE) for f in fs) * min(1, i / 3000) * math.exp(-i / (L * 0.7))
                    for i in range(L)])
        t += beat / 4
        step += 1

    peak = max(abs(v) for v in buf) or 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(v / peak * 0.8 * 32767)) for v in buf))
