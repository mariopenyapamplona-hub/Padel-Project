"""Voz en off gratuita, con los tiempos de cada palabra (para sincronizar el texto).

1) edge-tts: voces neuronales de Microsoft Edge (gratis, sin clave, buena calidad).
2) Si falla (sin red, servicio caído), espeak-ng: offline y gratis, pero más robótica.
"""
import asyncio
import os
import re
import shutil
import subprocess
from pathlib import Path

_EDGE_DOWN = False


def _ffmpeg_to_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
                    "-ar", "44100", "-ac", "1", str(dst)], check=True)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


async def _edge(text, out, voice, rate, pitch):
    import edge_tts
    kw = {"rate": rate, "pitch": pitch, "boundary": "WordBoundary"}
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if proxy:
        kw["proxy"] = proxy
    words = []
    with open(out, "wb") as f:
        async for chunk in edge_tts.Communicate(text, voice, **kw).stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                st = chunk["offset"] / 1e7
                words.append((st, st + chunk["duration"] / 1e7, chunk["text"]))
    return words


def estimate_words(text, total):
    """Tiempos aproximados por longitud (para la voz de respaldo)."""
    ws = text.split()
    lens = [len(w) + 2 + (6 if re.search(r"[.,;:?!]$", w) else 0) for w in ws]
    tot = sum(lens) or 1
    out, acc = [], 0.05
    for w, n in zip(ws, lens):
        d = (total - 0.1) * n / tot
        out.append((acc, acc + d * 0.85, w))
        acc += d
    return out


def synth(text, wav_out, voice="es-ES-AlvaroNeural", rate="+15%", engine="auto", pitch="+4Hz"):
    """Genera wav_out (44.1 kHz mono). Devuelve (motor, [(inicio, fin, palabra), ...])."""
    global _EDGE_DOWN
    wav_out = Path(wav_out)
    tmp = wav_out.with_suffix(".mp3")
    if engine == "edge" or (engine == "auto" and not _EDGE_DOWN):
        for attempt in range(3):
            try:
                words = asyncio.run(_edge(text, tmp, voice, rate, pitch))
                if tmp.exists() and tmp.stat().st_size > 1000:
                    _ffmpeg_to_wav(tmp, wav_out)
                    tmp.unlink()
                    if not words:
                        words = estimate_words(text, duration(wav_out))
                    return "edge-tts", words
            except Exception as e:  # noqa: BLE001
                print(f"  edge-tts intento {attempt + 1} falló: {type(e).__name__}: {str(e)[:120]}")
        if engine == "edge":
            raise RuntimeError("edge-tts no disponible")
        _EDGE_DOWN = True
        print("::warning::edge-tts no responde; uso espeak-ng (voz más robótica) para este vídeo.")
    if not shutil.which("espeak-ng"):
        raise RuntimeError("Ni edge-tts ni espeak-ng están disponibles")
    raw = wav_out.with_suffix(".raw.wav")
    subprocess.run(["espeak-ng", "-v", "es", "-s", "175", "-p", "55", "-w", str(raw), text], check=True)
    _ffmpeg_to_wav(raw, wav_out)
    raw.unlink()
    return "espeak-ng", estimate_words(text, duration(wav_out))
