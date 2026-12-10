"""Dibuja los fotogramas del vídeo (1080x1920, 30 fps) y los pasa a ffmpeg."""
import math
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .plays import PLAYS, mirror_play

ROOT = Path(__file__).resolve().parent.parent
FONT_BOLD = ROOT / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
FONT_REG = ROOT / "assets" / "fonts" / "DejaVuSans.ttf"

W, H, FPS = 1080, 1920, 30
S = 56                 # píxeles por metro
CX0, CY0 = 260, 520    # esquina superior izquierda de la pista

BG = (11, 22, 38)
COURT = (27, 98, 168)
COURT_OUT = (20, 70, 125)
LINE = (240, 246, 255)
GLASS = (150, 220, 245)
TEAM_A = (255, 209, 102)
TEAM_B = (239, 71, 111)
BALL = (215, 255, 60)
COLORS = {
    "yellow": (255, 209, 102),
    "green": (6, 214, 160),
    "red": (239, 71, 111),
    "white": (240, 246, 255),
}
NAMES = {"A1": "TÚ", "A2": "COMPI", "B1": "RIVAL", "B2": "RIVAL"}


@lru_cache(maxsize=None)
def font(size, bold=True):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REG), size)


def m2p(x, y):
    return (CX0 + x * S, CY0 + y * S)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def wrap(text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if fnt.getlength(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_centered(draw, cx, y, lines, fnt, fill, stroke=0, stroke_fill=(0, 0, 0), spacing=1.18):
    lh = fnt.size * spacing
    for i, ln in enumerate(lines):
        w = fnt.getlength(ln)
        draw.text((cx - w / 2, y + i * lh), ln, font=fnt, fill=fill,
                  stroke_width=stroke, stroke_fill=stroke_fill)
    return y + len(lines) * lh


# ---------------------------------------------------------------- fondo fijo
def court_background(ep_label, title, handle):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # zona exterior y pista
    x0, y0 = m2p(0, 0)
    x1, y1 = m2p(10, 20)
    d.rounded_rectangle((x0 - 26, y0 - 26, x1 + 26, y1 + 26), 18, fill=COURT_OUT)
    d.rectangle((x0, y0, x1, y1), fill=COURT)
    # líneas
    lw = 4
    for yy in (3.05, 16.95):
        d.line((m2p(0, yy), m2p(10, yy)), fill=LINE, width=lw)
    d.line((m2p(5, 3.05), m2p(5, 16.95)), fill=LINE, width=lw)
    # red
    d.line((m2p(-0.35, 10), m2p(10.35, 10)), fill=(25, 25, 30), width=9)
    d.line((m2p(0, 10), m2p(10, 10)), fill=(230, 230, 235), width=3)
    for px in (-0.35, 10.35):
        cx, cy = m2p(px, 10)
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(25, 25, 30))
    # cristales: fondos completos y 4 m laterales; resto malla
    gw = 9
    d.line((m2p(0, 0), m2p(10, 0)), fill=GLASS, width=gw)
    d.line((m2p(0, 20), m2p(10, 20)), fill=GLASS, width=gw)
    for xx in (0, 10):
        d.line((m2p(xx, 0), m2p(xx, 4)), fill=GLASS, width=gw)
        d.line((m2p(xx, 16), m2p(xx, 20)), fill=GLASS, width=gw)
        yy = 4.0
        while yy < 16:
            d.line((m2p(xx, yy), m2p(xx, min(yy + 0.35, 16))), fill=(170, 180, 195), width=3)
            yy += 0.7
    # rótulos de campo
    f = font(22)
    d.text((x1 + 30, m2p(0, 14.5)[1]), "NOSOTROS", font=f, fill=TEAM_A, anchor="lm")
    d.text((x1 + 30, m2p(0, 5.5)[1]), "RIVALES", font=f, fill=TEAM_B, anchor="lm")

    # cabecera
    d.text((W / 2, 70), ep_label, font=font(30), fill=COLORS["green"], anchor="mm")
    tf = font(60)
    lines = wrap(title.upper(), tf, W - 120)[:2]
    draw_centered(d, W / 2, 105, lines, tf, (255, 255, 255))
    if handle:
        d.text((W / 2, 1815), handle, font=font(30, bold=False), fill=(160, 180, 205), anchor="mm")
    return img


# ---------------------------------------------------------------- animación
def interp_players(play, t):
    keys = play["players"]
    names = set()
    for _, pos in keys:
        names |= set(pos)
    out = {}
    for n in names:
        pts = []
        last = None
        for kt, pos in keys:
            if n in pos:
                last = pos[n]
            if last is not None:
                pts.append((kt, last))
        if not pts:
            continue
        if t <= pts[0][0]:
            out[n] = pts[0][1]
            continue
        out[n] = pts[-1][1]
        for (ta, pa), (tb, pb) in zip(pts, pts[1:]):
            if ta <= t <= tb:
                u = smooth((t - ta) / (tb - ta)) if tb > ta else 1
                out[n] = (pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u)
                break
    return out


def interp_ball(play, t):
    keys = play.get("ball") or []
    if not keys or t < keys[0][0] or t > keys[-1][0] + 0.04:
        return None
    if t >= keys[-1][0]:
        k = keys[-1]
        return (k[1], k[2], k[3])
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            h = b[4] if len(b) > 4 else 0
            x = a[1] + (b[1] - a[1]) * u
            y = a[2] + (b[2] - a[2]) * u
            z = a[3] + (b[3] - a[3]) * u + 4 * h * u * (1 - u)
            return (x, y, z)
    return None


def arrow(d, p0, p1, color, width=8, head=26):
    d.line((p0, p1), fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (-1, 1):
        a = ang + math.pi + s * 0.45
        d.line((p1, (p1[0] + head * math.cos(a), p1[1] + head * math.sin(a))), fill=color, width=width)


def draw_play(base, play, t, ball_trail):
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for z in play.get("zones", []):
        if t >= z["t"]:
            a = int(95 * smooth((t - z["t"]) / 0.1))
            od.polygon([m2p(*p) for p in z["poly"]], fill=COLORS[z["color"]] + (a,))
    img = Image.alpha_composite(base.convert("RGBA"), over)
    d = ImageDraw.Draw(img)

    pos = interp_players(play, t)
    link = play.get("link")
    if link and all(k in pos for k in link):
        pa, pb = m2p(*pos[link[0]]), m2p(*pos[link[1]])
        dist = math.dist(pos[link[0]], pos[link[1]])
        col = COLORS["green"] if dist < 5.6 else COLORS["red"]
        # línea discontinua
        n = 14
        for i in range(n):
            if i % 2 == 0:
                u0, u1 = i / n, (i + 1) / n
                d.line(((pa[0] + (pb[0] - pa[0]) * u0, pa[1] + (pb[1] - pa[1]) * u0),
                        (pa[0] + (pb[0] - pa[0]) * u1, pa[1] + (pb[1] - pa[1]) * u1)), fill=col, width=5)

    for a in play.get("arrows", []):
        if t >= a["t"]:
            g = smooth((t - a["t"]) / 0.15)
            p0, p1 = m2p(*a["from"]), m2p(*a["to"])
            L_ = math.dist(p0, p1)
            if L_ > 90:  # recorta 0.8 m en cada extremo para que el jugador no tape la punta
                k = 0.8 * S / L_
                p0, p1 = ((p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k),
                          (p1[0] - (p1[0] - p0[0]) * k, p1[1] - (p1[1] - p0[1]) * k))
            p1 =(p0[0] + (p1[0] - p0[0]) * g, p0[1] + (p1[1] - p0[1]) * g)
            arrow(d, p0, p1, COLORS[a.get("color", "yellow")])

    for name in ("B1", "B2", "A1", "A2"):
        if name not in pos:
            continue
        cx, cy = m2p(*pos[name])
        col = TEAM_A if name.startswith("A") else TEAM_B
        r = 27
        d.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill=(10, 15, 25))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        lab = NAMES[name]
        d.text((cx, cy + r + 20), lab, font=font(24), fill=(255, 255, 255), anchor="mm",
               stroke_width=4, stroke_fill=(10, 15, 25))

    b = interp_ball(play, t)
    if b:
        x, y, z = b
        sx, sy = m2p(x, y)
        ball_trail.append((sx, sy - z * 24, z))
        del ball_trail[:-6]
        sr = 9 + z * 0.4
        d.ellipse((sx - sr, sy - sr * 0.6, sx + sr, sy + sr * 0.6), fill=(12, 40, 75))
        for i, (tx, ty, tz) in enumerate(ball_trail[:-1]):
            rr = 4 + i
            d.ellipse((tx - rr, ty - rr, tx + rr, ty + rr), fill=(170, 210, 60))
        br = 12 + z * 1.8
        by = sy - z * 24
        d.ellipse((sx - br, by - br, sx + br, by + br), fill=BALL, outline=(60, 80, 10), width=2)
    else:
        ball_trail.clear()

    for lb in play.get("labels", []):
        if t >= lb["t"]:
            g = smooth((t - lb["t"]) / 0.08)
            f = font(int(34 + 8 * g))
            cx, cy = m2p(*lb["at"])
            col = COLORS[lb.get("color", "yellow")]
            w = f.getlength(lb["text"])
            d.rounded_rectangle((cx - w / 2 - 18, cy - 30, cx + w / 2 + 18, cy + 30), 14, fill=(10, 15, 25))
            d.text((cx, cy), lb["text"], font=f, fill=col, anchor="mm")
    return img


# ---------------------------------------------------------------- subtítulos
def subtitle_chunks(text, dur):
    """Divide la narración en trozos cortos y reparte el tiempo por longitud."""
    words = text.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 7 or (w[-1] in ".,;:?!" and len(cur) >= 3):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    total = sum(len(c) for c in chunks) or 1
    out, acc = [], 0.0
    for c in chunks:
        d = dur * len(c) / total
        out.append((acc, acc + d, c))
        acc += d
    return out


@lru_cache(maxsize=256)
def subtitle_img(text):
    f = font(50)
    lines = wrap(text, f, W - 140)[:3]
    img = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lh = 50 * 1.2
    top = (220 - lh * len(lines)) / 2
    draw_centered(d, W / 2, top, lines, f, (255, 255, 255), stroke=6, stroke_fill=(0, 0, 0), spacing=1.2)
    return img


def pill(d, text, cy, color):
    f = font(36)
    w = f.getlength(text)
    d.rounded_rectangle((W / 2 - w / 2 - 28, cy - 34, W / 2 + w / 2 + 28, cy + 34), 34, fill=color)
    d.text((W / 2, cy), text, font=f, fill=(10, 15, 25), anchor="mm")


# ---------------------------------------------------------------- vídeo
def render_video(segments, ep_label, title, handle, audio_path, out_path):
    """segments: lista de dicts con play, mirror, text, caption, start, dur."""
    base = court_background(ep_label, title, handle)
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
        extra = s.get("extra") or {}
        if extra:
            play = dict(play)
            for k in ("arrows", "zones", "labels"):
                if k in extra:
                    play[k] = list(play.get(k, [])) + list(extra[k])
        prepared.append((s, play, subtitle_chunks(s["text"], s["dur"])))

    trail = []
    seg_i = 0
    for fi in range(nframes):
        ts = fi / FPS
        while seg_i < len(prepared) - 1 and ts >= prepared[seg_i + 1][0]["start"]:
            seg_i += 1
            trail = []
        s, play, chunks = prepared[seg_i]
        local = ts - s["start"]
        t = min(1.0, local / s["dur"])
        img = draw_play(base, play, t, trail)
        d = ImageDraw.Draw(img)
        # barra de progreso
        d.rectangle((0, 0, W * ts / total, 10), fill=COLORS["green"])
        # subtítulo
        for a, b, txt in chunks:
            if a <= local < b or (b == chunks[-1][1] and local >= b):
                img.alpha_composite(subtitle_img(txt), (0, 270))
                break
        if s.get("caption"):
            pill(d, s["caption"], 1730, COLORS.get(s.get("caption_color", "yellow"), COLORS["yellow"]))
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar el vídeo")
