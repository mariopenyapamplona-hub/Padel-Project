"""Escribe un guion nuevo con IA gratuita (GitHub Models) cuando se acaba el banco.

Dentro de GitHub Actions usa el GITHUB_TOKEN del propio workflow (permiso `models: read`),
sin coste ni claves extra. Si falla, repite un episodio antiguo como "Repaso" para no dejar
ningún día sin vídeo.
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

# Rotación de series cuando se acaba el banco escrito a mano
SERIES_CYCLE = ["Nivel avanzado", "Errores que te cuestan puntos", "Nivel avanzado", "Juega como un pro"]
TENS = {"Nivel avanzado"}  # series de "10 tips"

PROS = ("Agustín Tapia (creatividad y defensa espectacular), Arturo Coello (potencia y remate), "
        "Ale Galán (agresividad en la red), Juan Lebrón (agresividad, famoso por su víbora), "
        "Federico Chingotto (velocidad y paciencia defendiendo), Paquito Navarro (espectáculo y remate por 3), "
        "Gemma Triay, Paula Josemaría, Ari Sánchez y Delfina Brea (referentes del circuito femenino)")

PROMPT = """Eres entrenador de pádel y creador de TikTok, con un estilo enérgico y cercano, en español de España.
Escribe UN episodio de la serie "{series}" ({part}).
Debe ser MUY práctico: un consejo que la gente pueda aplicar en su partido de esta semana.
Si encaja, nombra a un jugador profesional de esta lista para enganchar, usando solo rasgos generales conocidos,
sin inventar datos (ni resultados, ni rankings, ni con quién juega ahora): {pros}.
Títulos ya publicados (no repitas la idea): {titles}

Solo puedes usar estas animaciones (campo "play"):
{plays}

Devuelve SOLO un JSON:
{{"slug": "palabras-con-guiones", "title": "título hablado para anunciarlo, máx. 60 caracteres",
  "hook": "gancho en pantalla, máx. 40 caracteres; marca 1-2 palabras clave entre *asteriscos*",
  "description": "frase corta para la descripción de TikTok", "hashtags": ["#uno", "#dos"],
  "segments": [{{"play": "nombre", "mirror": false, "text": "frase narrada, enérgica, máx. 22 palabras",
                 "headline": "texto en pantalla de 2 a 5 palabras, con 1 palabra entre *asteriscos*"}}]}}
Reglas: exactamente 4 segmentos. El primero es un gancho (pregunta o error típico) y no lleva headline.
Habla de tú. La animación de cada segmento debe ilustrar lo que se dice. Sin emojis. Tácticamente correcto.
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
    ep["title"] = ep["title"].replace("*", "").strip()[:70]
    ep["hook"] = (ep.get("hook") or ep["title"]).strip()[:60]
    segs = []
    for i, s in enumerate(ep.get("segments", [])):
        if s.get("play") not in PLAYS or not s.get("text"):
            continue
        out = {"play": s["play"], "text": s["text"].strip()}
        if s.get("mirror"):
            out["mirror"] = True
        if i > 0 and s.get("headline"):
            out["headline"] = s["headline"].strip()[:40]
        segs.append(out)
    if len(segs) < 3:
        raise ValueError("el guion generado no tiene suficientes segmentos válidos")
    ep["segments"] = segs[:5]
    ep["hashtags"] = [h for h in ep.get("hashtags", []) if isinstance(h, str)][:4]
    return ep


def generate(existing, model="openai/gpt-4.1-mini"):
    gen = json.loads(GEN.read_text(encoding="utf-8")) if GEN.exists() else []
    series = SERIES_CYCLE[len(gen) % len(SERIES_CYCLE)]
    k = sum(1 for e in existing if e.get("series") == series) + 1
    part = f"Tip {k}/10" if series in TENS and k <= 10 else f"#{k}"
    plays = "\n".join(f"- {name}: {v['desc']}" for name, v in PLAYS.items())
    titles = "; ".join(e["title"] for e in existing[-40:])
    try:
        raw = _call(PROMPT.format(series=series, part=part, pros=PROS, titles=titles, plays=plays), model)
        raw = re.sub(r"^```(json)?|```$", "", raw.strip(), flags=re.M).strip()
        ep = _clean(json.loads(raw))
        print(f"  guion nuevo generado con IA: [{series} {part}] {ep['title']}")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::No se pudo generar el guion con IA ({type(e).__name__}: {e}). Repito uno anterior como repaso.")
        bank = [x for x in existing if not x.get("generated")] or existing
        src = bank[len(gen) % len(bank)]
        ep = json.loads(json.dumps(src))
        ep["slug"] = src["slug"] + "-repaso"
        ep["title"] = "Repaso: " + src["title"]
        for s in ep["segments"]:
            s["mirror"] = not s.get("mirror", False)
        series, part = "Repaso", ""
    ep["series"], ep["part"], ep["generated"] = series, part, True
    gen.append(ep)
    GEN.write_text(json.dumps(gen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return ep
