"""Dibuja los fotogramas del vídeo (1080x1920, 30 fps) y los pasa a ffmpeg.

Estilo "pizarra holográfica": pista en perspectiva sobre fondo oscuro, jugadores como
discos luminosos (verde = tu pareja, rojo = rivales), zonas rayadas, flechas discontinuas
y la trayectoria de la bola en amarillo. Muy poco texto: un gancho arriba y rótulos en pista.
"""
import math
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .plays import PLAYS, mirror_play

ROOT = Path(__file__).resolve().parent.parent
FONT_BOLD = ROOT / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
FONT_REG = ROOT / "assets" / "fonts" / "DejaVuSans.ttf"

W, H, FPS = 1080, 1920, 30

# cámara: detrás de nuestro fondo, alta y lejos (perspectiva suave)
F, CAM_Y, CAM_H, H0 = 5400.0, 80.0, 46.7, -2523.0

BG_TOP, BG_BOT = (7, 13, 26), (13, 30, 52)
SURFACE = (14, 40, 66)
LINE = (88, 214, 236)
WHITE = (240, 246, 255)
GREEN = (24, 226, 160)
RED = (255, 84, 84)
YELLOW = (255, 214, 64)
BALL = (232, 255, 70)
COLORS = {"yellow": YELLOW, "green": GREEN, "red": RED, "white": WHITE}


@lru_cache(maxsize=None)
def font(size, bold=True):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REG), size)


def P(x, y, z=0.0):
    d = CAM_Y - y
    return (540 + F * (x - 5) / d, H0 + F * (CAM_H - z) / d)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def dashed(d, p0, p1, color, width=4, dash=18, gap=12):
    L = math.dist(p0, p1)
    if L < 1:
        return
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    s = 0.0
    while s < L:
        e = min(s + dash, L)
        d.line(((p0[0] + ux * s, p0[1] + uy * s), (p0[0] + ux * e, p0[1] + uy * e)), fill=color, width=width)
        s = e + gap


# ---------------------------------------------------------------- fondo fijo
def court_background(handle):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for yy in range(H):
        k = yy / H
        d.line(((0, yy), (W, yy)), fill=tuple(int(a + (b - a) * k) for a, b in zip(BG_TOP, BG_BOT)))

    d.polygon([P(0, 0), P(10, 0), P(10, 20), P(0, 20)], fill=SURFACE)

    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    lines = []
    for yy in (0, 20, 3.05, 16.95):
        lines.append((P(0, yy), P(10, yy), 4))
    lines += [(P(0, 0), P(0, 20), 4), (P(10, 0), P(10, 20), 4), (P(5, 3.05), P(5, 16.95), 4)]
    # cristales y malla
    for xx in (0, 10):
        lines += [(P(xx, 0, 3), P(xx, 4, 3), 2), (P(xx, 4, 3), P(xx, 4, 0), 2),
                  (P(xx, 16, 3), P(xx, 20, 3), 2), (P(xx, 16, 3), P(xx, 16, 0), 2),
                  (P(xx, 0, 0), P(xx, 0, 3), 2)]
        for yy in range(5, 16, 2):
            lines.append((P(xx, yy, 0), P(xx, yy, 3), 1))
        lines.append((P(xx, 4, 3), P(xx, 16, 3), 1))
    lines += [(P(0, 0, 3), P(10, 0, 3), 2)]
    for xx in range(1, 10):
        lines.append((P(xx, 0, 0), P(xx, 0, 3), 1))
    for a, b, w in lines:
        g.line((a, b), fill=LINE, width=w + 8)
    glow = glow.filter(ImageFilter.GaussianBlur(9))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L").point(lambda v: min(255, v * 2))), 0.35)
    d = ImageDraw.Draw(img)
    for a, b, w in lines:
        col = LINE if w >= 2 else (60, 140, 165)
        d.line((a, b), fill=col, width=w)
    # red
    d.line((P(-0.3, 10, 0.9), P(10.3, 10, 0.9)), fill=WHITE, width=4)
    for xx in (-0.3, 10.3):
        d.line((P(xx, 10, 0), P(xx, 10, 0.9)), fill=WHITE, width=4)
    n = 24
    for i in range(n + 1):
        xx = i * 10 / n
        d.line((P(xx, 10, 0), P(xx, 10, 0.9)), fill=(130, 160, 185), width=1)
    if handle:
        d.text((W / 2, 1830), handle, font=font(30, bold=False), fill=(130, 160, 190), anchor="mm")
    return img


# ---------------------------------------------------------------- interpolación
def interp_players(play, t):
    keys = play["players"]
    names = set()
    for _, pos in keys:
        names |= set(pos)
    out = {}
    for n in names:
        pts, last = [], None
        for kt, pos in keys:
            if n in pos:
                last = pos[n]
            if last is not None:
                pts.append((kt, last))
        if not pts:
            continue
        out[n] = pts[0][1] if t <= pts[0][0] else pts[-1][1]
        for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
            if ta <= t <= tb:
                u = smooth((t - ta) / (tb - ta)) if tb > ta else 1
                out[n] = (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u)
                break
    return out


def interp_ball(play, t):
    keys = play.get("ball") or []
    if not keys or t < keys[0][0] or t > keys[-1][0] + 0.03:
        return None
    if t >= keys[-1][0]:
        k = keys[-1]
        return (k[1], k[2], k[3])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            h = b[4] if len(b) > 4 else 0
            return (a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u,
                    a[3] + (b[3] - a[3]) * u + 4 * h * u * (1 - u))
    return None


# ---------------------------------------------------------------- capas animadas
def hatched_zone(layer, poly, color, alpha):
    pts = [P(*p) for p in poly]
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    hatch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hatch)
    hd.polygon(pts, fill=color + (int(45 * alpha),))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for k in range(int(min(xs) - (max(ys) - min(ys))), int(max(xs)) + 1, 16):
        hd.line(((k, max(ys)), (k + (max(ys) - min(ys)), min(ys))), fill=color + (int(120 * alpha),), width=3)
    layer.alpha_composite(Image.composite(hatch, Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask))
    ld = ImageDraw.Draw(layer)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        dashed(ld, a, b, color + (int(230 * alpha),), width=4, dash=14, gap=9)


def player(layer, x, y, color, label=None):
    d = ImageDraw.Draw(layer)
    r = 0.62
    cx, cy = P(x, y)
    rx = (P(x + r, y)[0] - P(x - r, y)[0]) / 2
    ry = (P(x, y + r)[1] - P(x, y - r)[1]) / 2
    top = P(x, y, 2.6)[1]
    # columna de luz
    steps = 14
    for i in range(steps):
        y0 = cy - (cy - top) * i / steps
        y1 = cy - (cy - top) * (i + 1) / steps
        a = int(110 * (1 - i / steps) ** 1.6)
        d.rectangle((cx - rx * 0.62, y1, cx + rx * 0.62, y0), fill=color + (a,))
    d.ellipse((cx - rx * 1.7, cy - ry * 1.7, cx + rx * 1.7, cy + ry * 1.7), fill=color + (40,))
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=color + (255,))
    d.ellipse((cx - rx * 0.6, cy - ry * 0.6 - 2, cx + rx * 0.6, cy + ry * 0.6 - 2),
              fill=tuple(min(255, c + 60) for c in color) + (255,))
    if label:
        d.text((cx, cy + ry + 30), label, font=font(32), fill=WHITE + (255,), anchor="mm",
               stroke_width=4, stroke_fill=(5, 10, 20, 255))


def arrow(d, a, b, color, g):
    p0, p1 = P(*a), P(*b)
    L = math.dist(p0, p1)
    if L > 90:  # que el disco no tape la punta
        k = 34 / L
        p0 = (p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k)
        p1 = (p1[0] - (p1[0] - p0[0]) * k, p1[1] - (p1[1] - p0[1]) * k)
    p1 = (p0[0] + (p1[0] - p0[0]) * g, p0[1] + (p1[1] - p0[1]) * g)
    dashed(d, p0, p1, color + (255,), width=5)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    hl = 30
    tip = (p1[0] + math.cos(ang) * 8, p1[1] + math.sin(ang) * 8)
    left = (tip[0] - hl * math.cos(ang - 0.42), tip[1] - hl * math.sin(ang - 0.42))
    right = (tip[0] - hl * math.cos(ang + 0.42), tip[1] - hl * math.sin(ang + 0.42))
    d.polygon([tip, left, right], fill=color + (255,))


def draw_play(base, play, t, ball_hist):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for z in play.get("zones", []):
        if t >= z["t"]:
            hatched_zone(layer, z["poly"], COLORS[z["color"]], smooth((t - z["t"]) / 0.12))
    d = ImageDraw.Draw(layer)
    for a in play.get("arrows", []):
        if t >= a["t"]:
            arrow(d, a["from"], a["to"], COLORS[a.get("color", "white")], smooth((t - a["t"]) / 0.12))

    pos = interp_players(play, t)
    b = interp_ball(play, t)
    # sombra de la bola (bajo los jugadores)
    if b:
        sx, sy = P(b[0], b[1])
        rr = max(6, 0.2 * F / (CAM_Y - b[1]))
        d.ellipse((sx - rr, sy - rr * 0.7, sx + rr, sy + rr * 0.7), fill=(0, 0, 0, 140))
    # jugadores: primero los lejanos
    for name in sorted(pos, key=lambda n: pos[n][1]):
        x, y = pos[name]
        player(layer, x, y, GREEN if name.startswith("A") else RED, "TÚ" if name == "A1" else None)

    if b:
        ball_hist.append(P(*b))
        del ball_hist[:-9]
        pts = ball_hist
        for i in range(1, len(pts)):
            a_ = int(255 * i / len(pts))
            d.line((pts[i - 1], pts[i]), fill=YELLOW + (a_,), width=2 + i // 2)
        bx, by = pts[-1]
        br = max(10, 0.17 * F / (CAM_Y - b[1]) * (1 + b[2] * 0.06))
        d.ellipse((bx - br * 2.2, by - br * 2.2, bx + br * 2.2, by + br * 2.2), fill=BALL + (50,))
        d.ellipse((bx - br, by - br, bx + br, by + br), fill=BALL + (255,), outline=(90, 110, 0, 255), width=2)
    else:
        ball_hist.clear()

    for lb in play.get("labels", []):
        if t >= lb["t"]:
            g = smooth((t - lb["t"]) / 0.08)
            f = font(int(40 + 8 * g))
            col = COLORS[lb.get("color", "white")]
            d.text(P(*lb["at"]), lb["text"], font=f, fill=col + (int(255 * g),), anchor="mm",
                   stroke_width=5, stroke_fill=(5, 10, 20, int(255 * g)))
    out = base.copy()
    out.paste(layer, (0, 0), layer)
    return out


# ---------------------------------------------------------------- texto de cabecera
def rich_tokens(text):
    """'¿Le quitas la bola a tu *pareja*?' -> [(palabra, resaltada), ...]"""
    toks = []
    for part in re.split(r"(\*[^*]+\*)", text):
        hl = part.startswith("*") and part.endswith("*")
        for w in part.strip("*").split():
            toks.append((w, hl))
    return toks


@lru_cache(maxsize=128)
def headline_img(text, size, sub=""):
    f = font(size)
    toks = rich_tokens(text)
    space = f.getlength(" ")
    lines, cur, cur_w = [], [], 0.0
    for w, hl in toks:
        ww = f.getlength(w)
        if cur and cur_w + space + ww > W - 130:
            lines.append(cur)
            cur, cur_w = [], 0.0
        cur.append((w, hl, ww))
        cur_w += (space if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    lines = lines[:3]
    img = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 10
    if sub:
        d.text((W / 2, y + 16), sub, font=font(32), fill=GREEN + (255,), anchor="mm")
        y += 52
    lh = size * 1.18
    for ln in lines:
        tw = sum(ww for _, _, ww in ln) + space * (len(ln) - 1)
        x = (W - tw) / 2
        for w, hl, ww in ln:
            d.text((x, y), w, font=f, fill=(GREEN if hl else WHITE) + (255,),
                   stroke_width=5, stroke_fill=(5, 10, 20, 255))
            x += ww + space
        y += lh
    return img


# ---------------------------------------------------------------- vídeo
PLAY_HOLD = 0.9  # pausa al final de cada jugada antes de repetirla


def render_video(segments, series_label, handle, audio_path, out_path):
    """segments: dicts con play, mirror, text, headline, start, dur."""
    base = court_background(handle)
    total = segments[-1]["start"] + segments[-1]["dur"]
    nframes = int(math.ceil(total * FPS))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prepared = []
    for s in segments:
        play = PLAYS[s["play"]]
        if s.get("mirror"):
            play = mirror_play(play)
        if s.get("labels"):
            play = dict(play, labels=list(s["labels"]))
        prepared.append((s, play))

    hist, seg_i = [], 0
    for fi in range(nframes):
        ts = fi / FPS
        while seg_i < len(prepared) - 1 and ts >= prepared[seg_i + 1][0]["start"]:
            seg_i += 1
            hist = []
        s, play = prepared[seg_i]
        local = ts - s["start"]
        secs = play.get("secs", 3.0)
        cl = secs + PLAY_HOLD
        k = int(local // cl)
        if k > 0 and s["dur"] - k * cl < secs * 0.8:  # no empezar una repetición que no da tiempo a acabar
            k -= 1
        cyc = local - k * cl
        if cyc < 1 / FPS:
            hist = []
        t = min(1.0, cyc / secs)
        img = draw_play(base, play, t, hist)
        head = s.get("headline") or ""
        if True:
            g = smooth(local / 0.25) if head else 1.0
            size = 72 if seg_i == 0 else 60
            hi = headline_img(head, size, series_label)
            if g < 1:
                hi = hi.copy()
                hi.putalpha(hi.getchannel("A").point(lambda v: int(v * g)))
            img.paste(hi, (0, 110), hi)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar el vídeo")
