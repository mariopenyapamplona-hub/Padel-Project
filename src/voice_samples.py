"""Genera muestras de voz (MP3) para elegir la voz del canal de oído.

  python -m src.voice_samples OUT_DIR
"""
import asyncio
import sys
from pathlib import Path

import edge_tts

TEXT = ("¿Siempre acabas defendiendo en el fondo? ¡Hoy te enseño a subir a la red como un profesional! "
        "Es súper práctico para tu partido de esta semana.")  # frase de muestra

EXTRA = ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural", "en-US-AvaMultilingualNeural",
         "en-US-EmmaMultilingualNeural", "fr-FR-RemyMultilingualNeural", "it-IT-GiuseppeMultilingualNeural"]


async def main(out):
    out.mkdir(parents=True, exist_ok=True)
    voices = await edge_tts.list_voices()
    names = sorted(v["ShortName"] for v in voices if v["Locale"] in ("es-ES", "es-MX", "es-AR", "es-CO", "es-US"))
    names += [n for n in EXTRA if n in {v["ShortName"] for v in voices}]
    lines = []
    for n in names:
        for rate, tag in (("+15%", ""),):
            path = out / f"voz-{n}{tag}.mp3"
            try:
                await edge_tts.Communicate(TEXT, n, rate=rate, pitch="+4Hz").save(str(path))
                lines.append(f"- {n}")
                print("ok", n)
            except Exception as e:  # noqa: BLE001
                print("falló", n, e)
    (out / "LEEME.txt").write_text(
        "Escucha las muestras y dime cuál te gusta (el nombre del archivo).\n\n" + "\n".join(lines) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1] if len(sys.argv) > 1 else "voces")))
