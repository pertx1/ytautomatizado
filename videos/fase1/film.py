"""La película de este vídeo (propia de este vídeo, no una plantilla). draw(c, t) pinta el segundo t."""
import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np, skia
from render import atlas
from render.creature import draw as creature
from render.data import load
from render.text import text, width

F = "videos/fase1"; VW, VH, FPS, DUR = 1920, 1080, 30, 30.0
START = dict(s1=.45, s2=5.85, s3=9.95, s4=14.75, s5=20.1, s6=26.2)      # entrada de cada frase
SCENES = [("isla", 0, 5.65), ("regla", 5.65, 9.75), ("tiempo", 9.75, 14.6), ("tipos", 14.6, 19.95), ("cuenta", 19.95, 26.0), ("semillas", 26.0, 30.0)]
S = 6.35; MW, MH = int(atlas.W * S), int(atlas.H * S); XA, XB, Y0 = 48, VW - 48 - MW, 128
PAPER, INK, CREAM, DIM = skia.Color(243, 232, 206), skia.Color(38, 30, 40), skia.Color(250, 241, 219), skia.Color(170, 190, 204)
TALL, SHORT = skia.Color(222, 48, 104), skia.Color(255, 193, 61)


def ez(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ramp(t, a, d): return ez((t - a) / d)
def paint(color, a=1.0, stroke=0):
    p = skia.Paint(AntiAlias=True, Color=color, StrokeCap=skia.Paint.kRound_Cap); p.setAlphaf(a)
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
    return p


@lru_cache(None)
def assets():
    land, A, B, f = load(F); return A, B, f, atlas.base_map(land, S, f["seed"]), atlas.table(VW, VH)


def shadow(c, x, y, w, h, a=1.0):
    p = paint(skia.ColorBLACK, .5 * a); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)); c.drawRect(skia.Rect.MakeXYWH(x + 4, y + 12, w, h), p)


def sheet(c, x, y, rot=0.0):
    m = assets()[3]; c.save(); c.translate(x + MW / 2, y + MH / 2); c.rotate(rot); c.translate(-MW / 2, -MH / 2)
    shadow(c, -9, -9, MW + 18, MH + 18); c.drawRect(skia.Rect.MakeXYWH(-9, -9, MW + 18, MH + 18), paint(PAPER)); c.drawImage(m, 0, 0)


def cellxy(x, y): return (x + atlas.PAD + .5) * S, (y + atlas.PAD + .5) * S


@lru_cache(None)
def jitter():
    r = np.random.default_rng(3); return r.uniform(-.32, .32, (2, 2, 200, 200))


def mix(a, b, t): return skia.Color(*[int(getattr(skia, "ColorGet" + k)(a) * (1 - t) + getattr(skia, "ColorGet" + k)(b) * t) for k in "RGB"])


def dots(c, w, year, span, focus=None):
    early = ez((year - 100) / 300)          # los fundadores aún no son "altos" ni "bajitos": color neutro
    G = w.counts(year / 10, span); J = jitter()
    for q, color in ((0, SHORT), (1, TALL)):
        a = 1.0 if focus is None or focus[1] == q else 1 - .82 * focus[0]; k = 1.0 + (.25 * focus[0] if focus and focus[1] == q else 0)
        ys, xs = np.nonzero(G[q] > .16); fill, edge = paint(mix(CREAM, color, early), a), paint(INK, .75 * a, 1.1)
        for y, x, n in zip(ys, xs, G[q][ys, xs]):
            X, Y = cellxy(x + J[q, 0, y, x], y + J[q, 1, y, x]); r = k * S * .42 * min(1.35, math.sqrt(n))
            c.drawCircle(X, Y, r, fill); c.drawCircle(X, Y, r, edge)


def fauna(c, w, year, t, a=1.0):
    order = np.argsort(w.sites[:, 1])
    for j in order:
        n, g = w.site(year / 10, j)
        k = ez((n - 3) / 6) * a
        if k <= .02: continue
        X, Y = cellxy(*w.sites[j]); g = np.array(g)
        p = paint(INK, .28 * k); c.drawOval(skia.Rect.MakeXYWH(X - 24 * k, Y + 12, 48 * k, 10), p)
        creature(c, g, X, Y + 18, 74 * k, t + j * 1.3, walk=.75, flip=j % 2 == 1, detail=False)


def header(c, x, name, g, a=1.0, hot=0.0):
    text(c, name, x, 92, "black", 60, CREAM, alpha=a, track=.04); w = width(name, "black", 60, .04)
    s = f"gravity {g}"; bw = width(s, "bold", 38) + 40; k = 1 + .10 * hot
    c.save(); c.translate(x + w + 26 + bw / 2, 72); c.scale(k, k)
    col = skia.Color(222, 48, 104) if name == "WORLD B" and hot >= 0 and g != "1×" else skia.Color(62, 92, 118)
    c.drawRoundRect(skia.Rect.MakeXYWH(-bw / 2, -27, bw, 54), 27, 27, paint(col, a)); text(c, s, 0, 13, "bold", 38, CREAM, "c", a); c.restore()


def footer(c, year, a=1.0):
    text(c, "YEAR", VW / 2, 958, "bold", 34, DIM, "c", a, .18); text(c, f"{int(round(year)):,}", VW / 2, 1050, "black", 108, CREAM, "c", a)


def legend(c, a):
    for x, q, s in ((XA, SHORT, "short animals"), (XB + MW, TALL, "tall animals")):
        w = width(s, "bold", 38); X = x if q == SHORT else x - w - 40
        c.drawCircle(X + 13, 992, 13, paint(q, a)); c.drawCircle(X + 13, 992, 13, paint(CREAM, a * .8, 2)); text(c, s, X + 40, 1004, "bold", 38, CREAM, alpha=a)


def worlds(c, year, t, span=2, focus=None, fa=1.0, dx=0):
    A, B = assets()[:2]
    for w, x in ((A, XA - dx), (B, XB + dx)):
        sheet(c, x, Y0); dots(c, w, year, span, focus); fauna(c, w, year, t, fa); c.restore()


# ---------- escenas ----------
def isla(c, t):
    A, B, f = assets()[:3]; k = ez((t - 1.05) / 1.0); mid = (VW - MW) / 2
    z0 = 1.12 - .12 * out(t / 1.3); c.save(); c.translate(VW / 2, VH / 2); c.scale(z0, z0); c.translate(-VW / 2, -VH / 2)
    for w, x, r in ((B, mid + (XB - mid) * k, 3 * math.sin(k * math.pi)), (A, mid + (XA - mid) * k, -3 * math.sin(k * math.pi))):
        sheet(c, x, Y0, r); u = out((t - .15) / .9)
        c.save(); c.translate(-(1 - u) * 90, 0); dots(c, w, 0, 0) ; c.restore()
        z = ramp(t, 3.6, .5) * (1 - ramp(t, 5.25, .35)); X, Y = cellxy(*np.median(np.c_[w.S[0]["x"], w.S[0]["y"]], 0))
        if z > 0:
            p = paint(CREAM, z, 5); c.drawCircle(X, Y, 78 - 14 * z, p); s = f"{f['founders']} animals"
            text(c, s, X + 78, Y + 12, "black", 46, CREAM, alpha=z, outline=(INK, 9))
        c.restore()
    c.restore()
    header(c, XA, "WORLD A", "1×", k, -1); header(c, XB, "WORLD B", "1×", k, -1); footer(c, 0, ramp(t, 1.6, .5))
    a = ramp(t, 1.9, .4); text(c, f"seed {f['seed']}", XA, 1000, "bold", 44, DIM, alpha=a); text(c, f"seed {f['seed']}", XB + MW, 1000, "bold", 44, DIM, "r", a)


def regla(c, t):
    A, B, f = assets()[:3]; u = t - 5.65; worlds(c, 0, t, 0, fa=0)
    flip = 2.15; hot = max(0, 1 - abs(u - flip - .15) / .35) if u > flip else 0
    header(c, XA, "WORLD A", "1×"); header(c, XB, "WORLD B", "0.5×" if u > flip else "1×", 1, hot); footer(c, 0)
    # caída real: y = g t² / 2 desde 2,4 m, a la misma escala y a la vez en los dos mundos
    a = ramp(u, .15, .4) * (1 - ramp(u, 3.75, .3)); H0, ppm = 2.4, 205; tau = (u - flip) if u > flip else 0
    for x, g in ((XA, 9.81), (XB, 9.81 * f["gravity_b"])):
        cx = x + MW * .5; top = Y0 + 110; fl = top + H0 * ppm
        c.drawRoundRect(skia.Rect.MakeLTRB(cx - 190, top - 62, cx + 190, fl + 62), 22, 22, paint(skia.Color(24, 38, 58), .88 * a))
        c.drawLine(cx - 140, fl + 24, cx + 140, fl + 24, paint(CREAM, a, 5)); d = min(H0, .5 * g * tau ** 2); T = math.sqrt(2 * H0 / g)
        if tau > T: b = tau - T; v = .32 * g * T; d = H0 - max(0, v * b - .5 * g * b * b)
        for i in range(1, 9):
            ti = i * .1
            if ti < min(tau, T): c.drawCircle(cx, top + .5 * g * ti * ti * ppm, 15, paint(CREAM, .20 * a))
        y = top + d * ppm; c.drawCircle(cx, y, 24, paint(skia.Color(236, 104, 74), a)); c.drawCircle(cx, y, 24, paint(INK, a, 3.5))
        l = skia.Path(); l.moveTo(cx, y - 22); l.quadTo(cx + 6, y - 44, cx + 28, y - 40); l.quadTo(cx + 22, y - 20, cx, y - 22); c.drawPath(l, paint(skia.Color(122, 176, 104), a))
        c.drawCircle(cx - 8, y - 8, 6, paint(CREAM, .7 * a))


def year_at(t): return 2000 * ez((t - 10.35) / 4.1) ** 1.0


def tiempo(c, t):
    y = year_at(t); worlds(c, y, t, 3 if 0 < y < 2000 else (0 if y == 0 else 2), fa=ramp(t, 10.35, .5)); header(c, XA, "WORLD A", "1×"); header(c, XB, "WORLD B", "0.5×"); footer(c, y); legend(c, ramp(t, 11.2, .5))


def tipos(c, t):
    A, B, f = assets()[:3]; u = t - 14.6; worlds(c, 2000, t); header(c, XA, "WORLD A", "1×"); header(c, XB, "WORLD B", "0.5×"); footer(c, 2000); legend(c, 1)
    k = out((u - 1.05) / .55); e = ramp(u, 4.95, .4); X, Y, w, h = 210, 70 + (1 - k) * 1050 + e * 1080, 1500, 930
    shadow(c, X, Y, w, h); c.drawRect(skia.Rect.MakeXYWH(X, Y, w, h), paint(PAPER)); c.drawRect(skia.Rect.MakeXYWH(X + 18, Y + 18, w - 36, h - 36), paint(INK, .55, 2))
    gr, ppm = Y + 780, 455
    for m in (0, .5, 1.0):
        yy = gr - m * ppm; c.drawLine(X + 130, yy, X + w - 60, yy, paint(INK, .9 if m == 0 else .22, 4 if m == 0 else 2)); text(c, f"{m:g} m", X + 112, yy + 13, "bold", 38, INK, "r")
    text(c, "Two kinds, both worlds", X + w / 2, Y + 88, "ital", 66, INK, "c")
    text(c, "drawn from the genes of two simulated animals: World B, year 2,000", X + w / 2, Y + 138, "med", 36, INK, "c", .75)
    gs = B.typical(False), B.typical(True); a1, a2 = out((u - 1.75) / .5), out((u - 3.25) / .5)
    for g, cx, a, name, sub, q in ((gs[0], X + 470, a1, "SHORT", "lives on the grass", SHORT), (gs[1], X + 1040, a2, "TALL", "lives in the forest", TALL)):
        if a <= 0: continue
        c.drawOval(skia.Rect.MakeXYWH(cx - 190, gr - 12, 380, 26), paint(INK, .2 * a))
        creature(c, g, cx - (1 - a) * 160, gr, ppm, t + cx / 500, walk=1 - a)
        s = width(name, "black", 50, .06); c.drawCircle(cx - s / 2 - 26, gr + 48, 13, paint(q, a)); c.drawCircle(cx - s / 2 - 26, gr + 48, 13, paint(INK, a, 2.5))
        text(c, name, cx, gr + 65, "black", 50, INK, "c", a, .06); text(c, sub, cx, gr + 112, "med", 40, INK, "c", a)


def cuenta(c, t):
    A, B, f = assets()[:3]; u = t - 19.95; k = ramp(u, .1, .7); worlds(c, 2000, t, focus=(k, 1), fa=1 - k)
    header(c, XA, "WORLD A", "1×"); header(c, XB, "WORLD B", "0.5×"); footer(c, 2000)
    for x, n, w, t0 in ((XA, f["a"]["tall"], A, 2.35), (XB, f["b"]["tall"], B, 4.55)):
        a = out((u - t0) / .45)
        if a <= 0: continue
        cx, y = x + MW / 2, Y0 + 470; c.save(); c.translate(cx, y); c.scale(.8 + .2 * a, .8 + .2 * a)
        text(c, f"{n:,}", 0, 0, "black", 250, CREAM, "c", a, outline=(INK, 22)); text(c, "tall animals", 0, 74, "black", 60, CREAM, "c", a, outline=(INK, 13)); c.restore()


def semillas(c, t):
    A, B, f = assets()[:3]; u = t - 26.0; worlds(c, 2000, t, focus=(1, 1), fa=0); k = out(u / .55); X, Y, w, h = 210, 60 + (1 - k) * 1080, 1500, 960
    shadow(c, X, Y, w, h); c.drawRect(skia.Rect.MakeXYWH(X, Y, w, h), paint(PAPER)); c.drawRect(skia.Rect.MakeXYWH(X + 18, Y + 18, w - 36, h - 36), paint(INK, .55, 2))
    text(c, "Tall animals in year 2,000", X + w / 2, Y + 96, "ital", 66, INK, "c")
    ca, cb = skia.Color(62, 92, 118), TALL
    for i, (cx, s, q) in enumerate(((X + w / 2 - 190, "World A", ca), (X + w / 2 + 90, "World B", cb))):
        c.drawCircle(cx, Y + 150, 14, paint(q)); text(c, s, cx + 28, Y + 164, "bold", 42, INK)
    x0, sc = X + 330, 1000 / 1100; rows = [(str(f["seed"]), f)] + list(f["other_seeds"].items())
    for i, (s, r) in enumerate(rows):
        y = Y + 250 + i * 116; a = out((u - .45 - i * .22) / .5); text(c, f"seed {s}", X + 280, y + 14, "bold", 42, INK, "r", ramp(u, .3, .3))
        na, nb = r["a"]["tall"], r["b"]["tall"]; xa, xb = x0 + na * sc, x0 + (na + (nb - na) * a) * sc
        if a <= 0: continue
        c.drawLine(xa, y, xb, y, paint(INK, .35, 8)); c.drawCircle(xa, y, 17, paint(ca)); c.drawCircle(xb, y, 17, paint(cb))
        text(c, f"{na:,}", xa - 30, y + 14, "bold", 40, ca, "r"); text(c, f"{nb:,}", xb + 30, y + 14, "bold", 40, cb, alpha=a)
    if u > 3.6: c.drawColor(skia.Color(0, 0, 0, int(255 * ez((u - 3.65) / .35))))


def draw(c, t):
    c.drawImage(assets()[4], 0, 0)
    for n, a, b in SCENES:
        if t < b - 1e-6 or n == SCENES[-1][0]: return globals()[n](c, t)
