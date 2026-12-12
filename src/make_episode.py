"""Crea un episodio completo: voz en off + animación + texto para TikTok.

Uso:
  python -m src.make_episode --episode 3
  python -m src.make_episode --today          # según config.json -> start_date
"""
import argparse
import datetime as dt
import json
import random
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from . import tts
from .plays import PLAYS
from .render import render_video
from .sfx import build_track

ROOT = Path(__file__).resolve().parent.parent
GAP = 0.2    # silencio entre frases (s): ritmo ágil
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
    segs[0]["headline"] = ep.get("hook") or segs[0].get("headline") or ep["title"]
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


def pick_music(cfg, td, seed):
    mdir = ROOT / "assets" / "music"
    music = sorted(mdir.glob("*.mp3")) + sorted(mdir.glob("*.wav"))
    if music:
        return random.Random(seed).choice(music), None
    if cfg.get("auto_music", True):
        from .music import make_beat
        auto = Path(td) / "beat.wav"
        make_beat(auto, seed=seed)
        return auto, "base automática"
    return None, None


def mix_audio(voice_wav, sfx_wav, out, cfg, td, seed=0):
    """Voz + efectos + música (que baja sola cuando habla la voz)."""
    track, label = pick_music(cfg, td, seed)
    vol = cfg.get("music_volume", 0.14)
    sfx_vol = cfg.get("sfx_volume", 0.55)
    inputs = ["-i", str(voice_wav), "-i", str(sfx_wav)]
    if track:
        inputs += ["-stream_loop", "-1", "-i", str(track)]
        fc = (f"[0:a]asplit=2[v][vk];[2:a]volume={vol * 1.6},afade=t=in:d=0.4[m0];"
              "[m0][vk]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=350[m];"
              f"[1:a]volume={sfx_vol}[s];[v][s][m]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
              "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        fc = (f"[1:a]volume={sfx_vol}[s];[0:a][s]amix=inputs=2:duration=first:normalize=0,"
              "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                    "-map", "[a]", "-ar", "44100", str(out)], check=True)
    return label or (track.name if track else None)


def prosody(i, n_segs, cfg):
    """Más energía en el gancho y en el cierre."""
    def num(v):
        return int(re.sub(r"[^-0-9]", "", v) or 0)
    rate, pitch = num(cfg.get("rate", "+15%")), num(cfg.get("pitch", "+4Hz"))
    if i == 0:
        rate, pitch = rate + 6, pitch + 5
    elif i == n_segs - 1:
        rate, pitch = rate + 4, pitch + 3
    return f"{rate:+d}%", f"{pitch:+d}Hz"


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
            rate, pitch = prosody(i, len(segs), cfg)
            eng, words = tts.synth(s["text"], wav, cfg.get("voice", "es-ES-AlvaroNeural"), rate, engine, pitch)
            engines.add(eng)
            d = tts.duration(wav) + GAP
            if i == len(segs) - 1:
                d += 0.8  # cierre
            s["start"], s["dur"], s["words"] = start, d, words
            start += d
            parts.append((wav, d))
        segs[0]["dur"] += LEAD
        segs[0]["start"] = 0.0
        segs[0]["words"] = [(a + LEAD, b + LEAD, w) for a, b, w in segs[0]["words"]]
        voice = td / "voice.wav"
        concat_wavs(parts, voice)
        silent = td / "video.mp4"
        events = render_video(segs, series_label(ep, n, cfg), cfg.get("handle", ""), silent)
        sfx_wav = td / "sfx.wav"
        build_track(events, start, sfx_wav)
        audio = td / "audio.wav"
        music = mix_audio(voice, sfx_wav, audio, cfg, td, seed=n)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(audio),
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                        str(mp4)], check=True)
        print(f"  voz: {', '.join(sorted(engines))}; música: {music or 'ninguna'}; "
              f"efectos: {len(events)}; duración: {start:.1f}s")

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
