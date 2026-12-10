"""Paso diario: decide el episodio de hoy, genera guion si hace falta y crea el vídeo.

  python -m src.daily                 # episodio según la fecha (config.json -> start_date)
  python -m src.daily --episode 5     # forzar un número
"""
import argparse
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

from .generate_episode import generate
from .make_episode import ROOT, episode_number_for, load_config, load_episodes, make


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", type=int, default=0)
    a = ap.parse_args()
    cfg = load_config()
    today = dt.datetime.now(ZoneInfo("Europe/Madrid")).date()
    n = a.episode or episode_number_for(today, cfg)
    if n < 1:
        print(f"La serie empieza el {cfg['start_date']}; hoy no toca vídeo.")
        return
    eps = load_episodes()
    while len(eps) < n + 1:  # +1 para poder anunciar el de mañana
        generate(eps, cfg.get("generator_model", "openai/gpt-4.1-mini"))
        eps = load_episodes()
    meta = make(n)
    log = ROOT / "episodes" / "published.log"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"{today.isoformat()}\tep{n:03d}\t{meta['title']}\n")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"episode={n}\nslug={meta['slug']}\ntitle={meta['title']}\n")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
