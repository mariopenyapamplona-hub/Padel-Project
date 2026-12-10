"""Escribe un guion nuevo con IA gratuita (GitHub Models) cuando se acaba el banco.

Dentro de GitHub Actions usa el GITHUB_TOKEN del propio workflow (permiso `models: read`),
sin coste ni claves extra. Si falla, reutiliza un episodio antiguo con otra orientación
de pista para no dejar ningún día sin vídeo.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

from .plays import PLAYS

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "episodes" / "generated.json"
API = "https://models.github.ai/inference/chat/completions"

TOPICS = ["Subir y bajar de la red", "Bajada de pared", "Globo", "Juego en pareja y comunicación"]

PROMPT = """Eres entrenador de pádel y guionista de TikTok en español de España.
Escribe UN episodio nuevo de la serie de tácticas de pádel en pareja.
Tema de hoy: {topic}.
Títulos ya publicados (no repitas la idea): {titles}

Solo puedes usar estas animaciones (campo "play"):
{plays}

Devuelve SOLO un JSON con esta forma:
{{"slug": "palabras-con-guiones", "title": "título corto y atractivo (máx. 45 caracteres)",
  "description": "frase corta para la descripción de TikTok",
  "hashtags": ["#dos", "#tres"],
  "segments": [{{"play": "nombre", "mirror": false, "text": "frase narrada (máx. 25 palabras)",
                 "caption": "RÓTULO EN MAYÚSCULAS (máx. 28 caracteres)", "caption_color": "yellow|green|red"}}]}}
Reglas: 4 segmentos. El primero es un gancho (pregunta o error típico). Usa "tú".
La animación de cada segmento debe ilustrar lo que se dice. Sin emojis. Consejos tácticamente correctos.
"""


def _call(prompt, model):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_MODELS_TOKEN")
    if not token:
        raise RuntimeError("Sin GITHUB_TOKEN")
    body = json.dumps({"model": model, "temperature": 0.8,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json",
        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    return data["choices"][0]["message"]["content"]


def _clean(ep):
    ep["slug"] = re.sub(r"[^a-z0-9-]+", "-", ep.get("slug", "episodio").lower()).strip("-")[:50] or "episodio"
    ep["title"] = ep["title"].strip()[:60]
    segs = []
    for s in ep["segments"]:
        if s.get("play") not in PLAYS or not s.get("text"):
            continue
        segs.append({"play": s["play"], "mirror": bool(s.get("mirror")), "text": s["text"].strip(),
                     "caption": (s.get("caption") or "").upper()[:32],
                     "caption_color": s.get("caption_color") if s.get("caption_color") in ("yellow", "green", "red") else "yellow"})
    if len(segs) < 3:
        raise ValueError("el guion generado no tiene suficientes segmentos válidos")
    ep["segments"] = segs[:5]
    ep["hashtags"] = [h for h in ep.get("hashtags", []) if isinstance(h, str)][:4]
    ep["generated"] = True
    return ep


def generate(existing, model="openai/gpt-4.1-mini"):
    n = len(existing) + 1
    topic = TOPICS[n % len(TOPICS)]
    plays = "\n".join(f"- {k}: {v['desc']}" for k, v in PLAYS.items())
    titles = "; ".join(e["title"] for e in existing[-40:])
    try:
        raw = _call(PROMPT.format(topic=topic, titles=titles, plays=plays), model)
        raw = re.sub(r"^```(json)?|```$", "", raw.strip(), flags=re.M).strip()
        ep = _clean(json.loads(raw))
        print(f"  guion nuevo generado con IA: {ep['title']}")
    except Exception as e:  # noqa: BLE001
        print(f"  no se pudo generar con IA ({type(e).__name__}: {e}); reutilizo un episodio anterior")
        src = existing[(n - 1) % 21]
        ep = json.loads(json.dumps(src))
        ep["slug"] = src["slug"] + "-repaso"
        ep["title"] = "Repaso: " + src["title"]
        for s in ep["segments"]:
            s["mirror"] = not s.get("mirror", False)
        ep["generated"] = True
    gen = json.loads(GEN.read_text(encoding="utf-8")) if GEN.exists() else []
    gen.append(ep)
    GEN.write_text(json.dumps(gen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ep
