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

W, H, FPS = 1080, 1920, 60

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
def _ease(u, ease_in, ease_out):
    if ease_in and ease_out:
        return smooth(u)
    if ease_in:
        return u * u
    if ease_out:
        return 1 - (1 - u) * (1 - u)
    return u


def _catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return tuple(0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def interp_players(play, t):
    """Trayectorias con curvas suaves (Catmull-Rom): sin frenazos en cada punto de paso."""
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
        if t <= pts[0][0]:
            out[n] = pts[0][1]
            continue
        out[n] = pts[-1][1]
        for i in range(len(pts) - 1):
            (ta, pa), (tb, pb) = pts[i], pts[i + 1]
            if ta <= t <= tb:
                if tb <= ta or pa == pb:
                    out[n] = pa
                    break
                pm = pts[i - 1][1] if i > 0 else pa
                pn = pts[i + 2][1] if i + 2 < len(pts) else pb
                u = _ease((t - ta) / (tb - ta), pm == pa, pn == pb)
                out[n] = _catmull(pm, pa, pb, pn, u)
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


def ball_event(k):
    """Tipo de sonido de un punto de la trayectoria de la bola."""
    _, x, y, z = k[:4]
    if y <= 0.15 or y >= 19.85 or x <= 0.05 or x >= 9.95:
        return "glass"
    if z <= 0.05:
        return "bounce"
    return "hit"


# ---------------------------------------------------------------- capas animadas
_ZONE_CACHE = {}


def zone_layer(poly, color):
    key = (tuple(map(tuple, poly)), color)
    if key in _ZONE_CACHE:
        return _ZONE_CACHE[key]
    pts = [P(*p) for p in poly]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = int(max(0, min(xs) - 6)), int(max(0, min(ys) - 6))
    x1, y1 = int(min(W, max(xs) + 6)), int(min(H, max(ys) + 6))
    lp = [(px - x0, py - y0) for px, py in pts]
    w, h = x1 - x0, y1 - y0
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(lp, fill=255)
    hatch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hatch)
    hd.polygon(lp, fill=color + (45,))
    for k in range(-h, w + 1, 16):
        hd.line(((k, h), (k + h, 0)), fill=color + (120,), width=3)
    img = Image.composite(hatch, Image.new("RGBA", (w, h), (0, 0, 0, 0)), mask)
    ld = ImageDraw.Draw(img)
    for a, b in zip(lp, lp[1:] + lp[:1]):
        dashed(ld, a, b, color + (230,), width=4, dash=14, gap=9)
    _ZONE_CACHE[key] = (img, (x0, y0))
    return _ZONE_CACHE[key]


def fade(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out


def player(d, x, y, color, label=None, pulse=0.0):
    r = 0.62 * (1 + 0.05 * pulse)
    cx, cy = P(x, y)
    rx = (P(x + r, y)[0] - P(x - r, y)[0]) / 2
    ry = (P(x, y + r)[1] - P(x, y - r)[1]) / 2
    top = P(x, y, 2.6)[1]
    steps = 12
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


def draw_scene(base, play, t, pos, ball, trail, rings, ts):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for z in play.get("zones", []):
        if t >= z["t"]:
            img, at = zone_layer(z["poly"], COLORS[z["color"]])
            g = smooth((t - z["t"]) / 0.12)
            layer.alpha_composite(fade(img, g), at)
    d = ImageDraw.Draw(layer)
    for a in play.get("arrows", []):
        if t >= a["t"]:
            arrow(d, a["from"], a["to"], COLORS[a.get("color", "white")], smooth((t - a["t"]) / 0.12))
    if ball:
        sx, sy = P(ball[0], ball[1])
        rr = max(6, 0.2 * F / (CAM_Y - ball[1]))
        d.ellipse((sx - rr, sy - rr * 0.7, sx + rr, sy + rr * 0.7), fill=(0, 0, 0, 140))
    for i, name in enumerate(sorted(pos, key=lambda n: pos[n][1])):
        x, y = pos[name]
        player(d, x, y, GREEN if name.startswith("A") else RED, "TÚ" if name == "A1" else None,
               pulse=math.sin(ts * 5.0 + i * 1.7))
    # destellos de golpe
    for (rx, ry, rz, t0) in rings:
        age = ts - t0
        if 0 <= age < 0.35:
            cx, cy = P(rx, ry, rz)
            rad = 14 + age * 260
            a = int(220 * (1 - age / 0.35))
            d.ellipse((cx - rad, cy - rad * 0.8, cx + rad, cy + rad * 0.8), outline=YELLOW + (a,), width=5)
    if ball:
        n = len(trail)
        for i in range(1, n):
            a_ = int(230 * i / n)
            d.line((trail[i - 1], trail[i]), fill=YELLOW + (a_,), width=2 + (5 * i) // n)
        bx, by = trail[-1]
        br = max(10, 0.17 * F / (CAM_Y - ball[1]) * (1 + ball[2] * 0.06))
        d.ellipse((bx - br * 2.2, by - br * 2.2, bx + br * 2.2, by + br * 2.2), fill=BALL + (50,))
        d.ellipse((bx - br, by - br, bx + br, by + br), fill=BALL + (255,), outline=(90, 110, 0, 255), width=2)
    for lb in play.get("labels", []):
        if t >= lb["t"]:
            age = (t - lb["t"]) * play.get("secs", 3.0)
            g = smooth(age / 0.12)
            sc = 1 + 0.35 * math.exp(-age * 9) * math.cos(age * 18)  # rebote
            f = font(max(10, int(46 * sc)))
            col = COLORS[lb.get("color", "white")]
            d.text(P(*lb["at"]), lb["text"], font=f, fill=col + (int(255 * g),), anchor="mm",
                   stroke_width=6, stroke_fill=(5, 10, 20, int(255 * g)))
    out = base.copy()
    out.paste(layer, (0, 0), layer)
    return out


# ---------------------------------------------------------------- texto
def rich_tokens(text):
    """'¿Le quitas la bola a tu *pareja*?' -> [(palabra, resaltada), ...]"""
    toks = []
    for part in re.split(r"(\*[^*]+\*)", text):
        hl = part.startswith("*") and part.endswith("*")
        for w in part.strip("*").split():
            toks.append((w, hl))
    return toks


def _norm(w):
    return re.sub(r"[^\wáéíóúñü]", "", w.lower())


@lru_cache(maxsize=64)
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
                   stroke_width=6, stroke_fill=(5, 10, 20, 255))
            x += ww + space
        y += lh
    return img


@lru_cache(maxsize=32)
def label_img(text):
    img = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((W / 2, 30), text, font=font(32), fill=GREEN + (255,), anchor="mm")
    return img


def caption_chunks(words, keywords):
    """Agrupa las palabras habladas en trozos de 1 a 3 palabras."""
    chunks, cur = [], []
    for st, en, w in words:
        cur.append((st, en, w))
        txt = " ".join(x[2] for x in cur)
        if len(cur) >= 3 or len(txt) >= 15 or re.search(r"[.,;:?!¡¿]$", w):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        start = ch[0][0]
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else ch[-1][1] + 0.6
        out.append({"start": start, "end": end, "words": [(st, w, _norm(w) in keywords) for st, _, w in ch]})
    return out


@lru_cache(maxsize=512)
def caption_img(words, active):
    """words: tupla de (palabra, clave). active: índice de la palabra que suena."""
    f = font(96)
    space = f.getlength(" ")
    ws = [(w.upper(), k, f.getlength(w.upper())) for w, k in words]
    total = sum(x[2] for x in ws) + space * (len(ws) - 1)
    scale = min(1.0, (W - 150) / total) if total else 1
    img = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fs = font(int(96 * scale))
    ws = [(w, k, fs.getlength(w)) for w, k, _ in ws]
    total = sum(x[2] for x in ws) + fs.getlength(" ") * (len(ws) - 1)
    x = (W - total) / 2
    for i, (w, k, ww) in enumerate(ws):
        col = GREEN if k else (YELLOW if i == active else WHITE)
        if k and i == active:
            d.rounded_rectangle((x - 14, 34, x + ww + 14, 166), 22, fill=GREEN + (255,))
            col = (5, 10, 20)
        d.text((x, 100), w, font=fs, fill=col + (255,), anchor="lm",
               stroke_width=0 if (k and i == active) else 8, stroke_fill=(5, 10, 20, 255))
        x += ww + fs.getlength(" ")
    return img


def pop_scale(age):
    """Escala con rebote al aparecer: 0.7 -> 1.08 -> 1.0"""
    if age >= 0.22:
        return 1.0
    u = age / 0.22
    return 0.7 + 0.3 * (1 - (1 - u) ** 3) + 0.12 * math.sin(math.pi * u)


def paste_scaled(dst, img, cx, cy, s, alpha=1.0):
    if s != 1.0:
        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.BILINEAR)
    img = fade(img, alpha)
    dst.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


# ---------------------------------------------------------------- cámara
def camera(img, zoom, fx, fy):
    if abs(zoom - 1) < 1e-3:
        return img
    w, h = W / zoom, H / zoom
    x0 = min(max(fx - w / 2, 0), W - w)
    y0 = min(max(fy - h / 2, 0), H - h)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))


# ---------------------------------------------------------------- vídeo
PLAY_HOLD = 0.9    # pausa al final de cada jugada antes de repetirla
BLEND = 0.35       # segundos para enlazar posiciones al cambiar de jugada o repetirla
KEYWORDS = {"globo", "red", "pared", "centro", "juntos", "bandeja", "chiquita", "volea", "saque", "resto",
            "cristal", "hueco", "diagonal", "cruzado", "profundo", "profunda", "zona", "pies", "cambio",
            "paciencia", "mía", "tuya", "sube", "subid", "bajad", "remate", "bajada"}


def render_video(segments, series_label, handle, out_path):
    """Renderiza el vídeo SIN audio. Devuelve la lista de eventos de sonido [(segundo, tipo)].

    segments: dicts con play, mirror, text, headline, start, dur, words [(ini, fin, palabra)] relativos al segmento.
    """
    base = court_background(handle)
    total = segments[-1]["start"] + segments[-1]["dur"]
    nframes = int(math.ceil(total * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    prepared = []
    for i, s in enumerate(segments):
        play = PLAYS[s["play"]]
        if s.get("mirror"):
            play = mirror_play(play)
        if s.get("labels"):
            play = dict(play, labels=list(s["labels"]))
        kws = set(KEYWORDS)
        for w, hl in rich_tokens(s.get("headline") or ""):
            if hl:
                kws.add(_norm(w))
        chunks = [] if (i == 0 or not s.get("words")) else caption_chunks(s["words"], frozenset(kws))
        prepared.append((s, play, chunks))

    events = []
    seg_i, last_pos, blend_from, blend_t0 = 0, {}, {}, -10.0
    trail, rings = [], []
    prev_cycle_t, prev_k = -1.0, -1
    prev_court, fade_from, fade_t0 = None, None, -10.0
    focus_x = 540.0

    for fi in range(nframes):
        ts = fi / FPS
        changed = False
        while seg_i < len(prepared) - 1 and ts >= prepared[seg_i + 1][0]["start"]:
            seg_i += 1
            changed = True
        s, play, chunks = prepared[seg_i]
        local = ts - s["start"]
        secs = play.get("secs", 3.0)
        cl = secs + PLAY_HOLD
        k = int(local // cl)
        if k > 0 and s["dur"] - k * cl < secs * 0.8:
            k -= 1
        cyc = local - k * cl
        t = min(1.0, cyc / secs)

        if changed:
            blend_from, blend_t0 = dict(last_pos), ts
            fade_from, fade_t0 = prev_court, ts
            trail, prev_cycle_t, prev_k = [], -1.0, k
            events.append((max(0.0, ts - 0.12), "whoosh"))
        elif k != prev_k:
            blend_from, blend_t0 = dict(last_pos), ts
            trail, prev_cycle_t, prev_k = [], -1.0, k

        pos = interp_players(play, t)
        bw = smooth((ts - blend_t0) / BLEND)
        if bw < 1 and blend_from:
            pos = {n: (blend_from[n][0] + (p[0] - blend_from[n][0]) * bw,
                       blend_from[n][1] + (p[1] - blend_from[n][1]) * bw) if n in blend_from else p
                   for n, p in pos.items()}
        last_pos = dict(pos)
        # balanceo suave de los jugadores (parecen vivos)
        pos_draw = {n: (x + 0.07 * math.sin(ts * 3.1 + ord(n[1]) * 1.3), y + 0.05 * math.sin(ts * 2.3 + ord(n[1]) * 0.7))
                    for n, (x, y) in pos.items()}

        ball = interp_ball(play, t) if bw >= 0.6 else None
        for kf in play.get("ball") or []:
            if prev_cycle_t < kf[0] <= t:
                ev = ball_event(kf)
                events.append((ts, ev))
                if ev in ("hit", "glass"):
                    rings.append((kf[1], kf[2], kf[3], ts))
        prev_cycle_t = t
        rings = [r for r in rings if ts - r[3] < 0.4]
        if ball:
            trail.append(P(*ball))
            del trail[:-16]
        else:
            trail = []

        court = draw_scene(base, play, t, pos_draw, ball, trail, rings, ts)
        if fade_from is not None and ts - fade_t0 < 0.2:
            court = Image.blend(fade_from, court, smooth((ts - fade_t0) / 0.2))
        prev_court = court

        # cámara: golpe de zoom al empezar cada frase y acercamiento lento
        punch = 0.07 * math.exp(-local * 7)
        zoom = 1.0 + punch + 0.05 * min(1.0, local / max(s["dur"], 0.1))
        target_x = trail[-1][0] if trail else 540.0
        focus_x += (target_x - focus_x) * 0.04
        frame = camera(court, zoom, 540 + (focus_x - 540) * 0.5, 1120)

        # texto
        frame = frame.convert("RGBA")
        frame.alpha_composite(label_img(series_label), (0, 70))
        head = s.get("headline")
        if head and (seg_i == 0 or not chunks):
            hi = headline_img(head, 84 if seg_i == 0 else 66)
            paste_scaled(frame, hi, W / 2, 140 + hi.height / 2, pop_scale(local), smooth(local / 0.15))
        for ch in chunks:
            if ch["start"] <= local < ch["end"]:
                active = max(i for i, (st, _, _) in enumerate(ch["words"]) if st <= local or i == 0)
                ci = caption_img(tuple((w, kk) for _, w, kk in ch["words"]), active)
                paste_scaled(frame, ci, W / 2, 270, pop_scale(local - ch["start"]))
                break
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falló al codificar el vídeo")
    return events
