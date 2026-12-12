"""Efectos de sonido sintetizados (sin derechos): golpe de pala, bote, cristal, whoosh y pop."""
import wave

import numpy as np

RATE = 44100
_rng = np.random.default_rng(7)


def _t(sec):
    return np.arange(int(sec * RATE)) / RATE


def hit():  # "pok" de pala
    t = _t(0.12)
    body = np.sin(2 * np.pi * (900 + 500 * np.exp(-t * 60)) * t) * np.exp(-t * 55)
    click = _rng.standard_normal(t.size) * np.exp(-t * 400) * 0.6
    return (body * 0.8 + click) * 0.9


def bounce():  # bote en el suelo
    t = _t(0.1)
    return np.sin(2 * np.pi * (260 + 200 * np.exp(-t * 80)) * t) * np.exp(-t * 60) * 0.45


def glass():  # bola contra el cristal
    t = _t(0.25)
    tone = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((180, 0.6), (420, 0.3), (1150, 0.12)))
    thud = _rng.standard_normal(t.size) * np.exp(-t * 120) * 0.5
    return (tone * np.exp(-t * 22) + thud) * 0.6


def whoosh(sec=0.35):
    t = _t(sec)
    noise = _rng.standard_normal(t.size)
    # filtro paso bajo móvil sencillo: suaviza más al principio y al final
    k = np.convolve(noise, np.ones(12) / 12, mode="same")
    env = np.sin(np.pi * t / sec) ** 2
    return k * env * 0.55


def pop():
    t = _t(0.07)
    return np.sin(2 * np.pi * (600 + 900 * t / 0.07) * t) * np.exp(-t * 50) * 0.25


SOUNDS = {"hit": hit(), "bounce": bounce(), "glass": glass(), "whoosh": whoosh(), "pop": pop()}


def build_track(events, total, path, gain=1.0):
    """events: lista de (segundo, tipo). Escribe un wav mono con los efectos."""
    buf = np.zeros(int((total + 1) * RATE))
    for at, kind in events:
        s = SOUNDS.get(kind)
        if s is None:
            continue
        i = int(at * RATE)
        if i >= buf.size:
            continue
        j = min(buf.size, i + s.size)
        buf[i:j] += s[: j - i]
    peak = np.max(np.abs(buf)) or 1
    buf = buf / max(peak, 1.0) * gain
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype("<i2").tobytes())
