"""Crea un episodio completo: voz en off + animación + texto para TikTok.

Uso:
  python -m src.make_episode --episode 3
  python -m src.make_episode --today          # según config.json -> start_date
"""
import argparse
import datetime as dt
import json
import random
import subprocess
import tempfile
import wave
from pathlib import Path

from . import tts
from .plays import PLAYS
from .render import render_video

ROOT = Path(__file__).resolve().parent.parent
GAP = 0.35   # silencio entre frases (s)
LEAD = 0.25  # silencio inicial


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def load_episodes():
    eps = []
    for name in ("bank.json", "generated.json"):
        p = ROOT / "episodes" / name
        if p.exists():
            eps += json.loads(p.read_text(encoding="utf-8"))
    return eps


def episode_number_for(date, cfg):
    start = dt.date.fromisoformat(cfg["start_date"])
    return (date - start).days + 1


def validate(ep):
    assert ep.get("title") and ep.get("segments"), "episodio sin título o sin segmentos"
    for s in ep["segments"]:
        assert s["play"] in PLAYS, f"jugada desconocida: {s['play']}"
        assert s.get("text"), "segmento sin texto"


def build_segments(ep, next_title):
    segs = [dict(s) for s in ep["segments"]]
    segs[0].setdefault("headline", ep.get("hook") or ep["title"])
    outro = "Sígueme y lo pones en práctica en tu próximo partido."
    if next_title:
        outro = f"Mañana: {next_title.replace('*', '')}. ¡Sígueme para no perdértelo!"
    segs.append({"play": segs[-1]["play"], "mirror": segs[-1].get("mirror", False),
                 "text": outro, "headline": "*Sígueme* para el siguiente"})
    return segs


def concat_wavs(parts, out):
    """parts: lista de (wav_path, dur_total). Rellena con silencio hasta dur_total."""
    rate = 44100
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(LEAD * rate))
        for path, total in parts:
            with wave.open(str(path), "rb") as r:
                frames = r.readframes(r.getnframes())
            w.writeframes(frames)
            pad = int(total * rate) - len(frames) // 2
            if pad > 0:
                w.writeframes(b"\x00\x00" * pad)


def mix_music(voice_wav, out, cfg, seed=0):
    mdir = ROOT / "assets" / "music"
    music = sorted(mdir.glob("*.mp3")) + sorted(p for p in mdir.glob("*.wav"))
    auto = None
    if not music and cfg.get("auto_music", True):
        from .music import make_beat
        auto = Path(out).with_name("beat.wav")
        make_beat(auto, seed=seed)
        music = [auto]
    if not music:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice_wav), str(out)], check=True)
        return None
    track = random.Random(seed).choice(music)
    vol = cfg.get("music_volume", 0.14)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(voice_wav), "-stream_loop", "-1", "-i", str(track),
        "-filter_complex",
        f"[1:a]volume={vol},afade=t=in:d=0.5[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[a]",
        "-map", "[a]", "-ar", "44100", str(out)], check=True)
    return "base automática" if track == auto else track.name


def series_label(ep, n, cfg):
    if ep.get("series"):
        return f"{ep['series'].upper()} · {ep['part']}" if ep.get("part") else ep["series"].upper()
    return f"{cfg.get('series_name', 'Táctica de pádel').upper()} · EP {n}"


def caption_text(ep, n, cfg):
    tags = ep.get("hashtags", []) + cfg.get("base_hashtags", [])
    seen, uniq = set(), []
    for t in tags:
        t = t if t.startswith("#") else "#" + t
        if t.lower() not in seen:
            seen.add(t.lower())
            uniq.append(t)
    desc = ep.get("description") or ep["title"]
    head = f"{ep['series']} ({ep['part']})" if ep.get("series") and ep.get("part") else f"Táctica de pádel #{n}"
    return f"{head}: {desc.replace('*', '')}\n\n{' '.join(uniq)}"


def make(n, out_dir=None, engine="auto"):
    cfg = load_config()
    eps = load_episodes()
    if n < 1 or n > len(eps):
        raise SystemExit(f"No existe el episodio {n} (hay {len(eps)}).")
    ep = eps[n - 1]
    validate(ep)
    next_title = (eps[n].get("next_teaser") or eps[n]["title"]) if n < len(eps) else None
    segs = build_segments(ep, next_title)

    out_dir = Path(out_dir or ROOT / "output")
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = f"ep{n:03d}-{ep.get('slug', 'padel')}"
    mp4 = out_dir / f"{slug}.mp4"

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        parts, start, engines = [], LEAD, set()
        for i, s in enumerate(segs):
            wav = td / f"s{i:02d}.wav"
            engines.add(tts.synth(s["text"], wav, cfg.get("voice", "es-ES-AlvaroNeural"),
                                  cfg.get("rate", "+15%"), engine, cfg.get("pitch", "+4Hz")))
            d = tts.duration(wav) + GAP
            if i == len(segs) - 1:
                d += 0.8  # cierre
            s["start"], s["dur"] = start, d
            start += d
            parts.append((wav, d))
        segs[0]["dur"] += LEAD
        segs[0]["start"] = 0.0
        voice = td / "voice.wav"
        concat_wavs(parts, voice)
        audio = td / "audio.wav"
        music = mix_music(voice, audio, cfg, seed=n)
        print(f"  voz: {', '.join(sorted(engines))}; música: {music or 'ninguna'}; duración: {start:.1f}s")
        render_video(segs, series_label(ep, n, cfg), cfg.get("handle", ""), audio, mp4)

    caption = caption_text(ep, n, cfg)
    (out_dir / f"{slug}.txt").write_text(caption + "\n", encoding="utf-8")
    meta = {"episode": n, "title": ep["title"].replace("*", ""), "slug": slug, "video": mp4.name,
            "caption": caption, "voice_engine": sorted(engines), "duration_s": round(start, 1)}
    (out_dir / f"{slug}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  listo: {mp4}")
    return meta


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--episode", type=int)
    g.add_argument("--today", action="store_true")
    g.add_argument("--all", action="store_true", help="renderiza todos los episodios del banco")
    ap.add_argument("--out", default=None)
    ap.add_argument("--engine", default="auto", choices=["auto", "edge", "espeak"])
    a = ap.parse_args()
    cfg = load_config()
    if a.all:
        for i in range(1, len(load_episodes()) + 1):
            make(i, a.out, a.engine)
        return
    n = a.episode or episode_number_for(dt.date.today(), cfg)
    make(n, a.out, a.engine)


if __name__ == "__main__":
    main()
