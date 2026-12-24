"""Paisajes a ras de suelo: playa, prado y bosque. Las hojas cuelgan a las alturas reales del modelo (LAYERS)."""
import math
from functools import lru_cache
import numpy as np, skia
from sim.world import LAYERS
from .atlas import noise

VW, VH = 1920, 1080
INK = skia.Color(38, 30, 40)


def P(c, a=1.0, stroke=0):
    p = skia.Paint(AntiAlias=True, Color=c, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); p.setAlphaf(a)
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
    return p


def ridge(rng, w, y, amp, n=6):
    x = np.linspace(0, 1, 160); v = sum(rng.uniform(.4, 1) / (k + 1) * np.sin(2 * np.pi * (k + 1) * x * rng.uniform(.6, 1.2) + rng.uniform(0, 6)) for k in range(n))
    p = skia.Path(); p.moveTo(0, VH); [p.lineTo(float(a * w), float(y + amp * b)) for a, b in zip(x, v)]; p.lineTo(w, VH); p.close(); return p


def grade(c, w, y0, y1, a, b): c.drawRect(skia.Rect.MakeLTRB(0, y0, w, y1), (lambda p: (p.setShader(skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [a, b])), p)[1])(P(a)))


def leafball(c, rng, x, y, r, base):
    pts = [(x + rng.uniform(-.7, .7) * r, y + rng.uniform(-.38, .38) * r, r * rng.uniform(.38, .58)) for _ in range(9)] + [(x, y, r * .6)]
    for px, py, q in pts: c.drawCircle(px, py, q, P(INK, 1, 7))
    for px, py, q in pts: c.drawCircle(px, py, q, P(skia.Color(*base)))
    for px, py, q in pts: c.drawCircle(px - q * .25, py - q * .3, q * .55, P(skia.Color(*[min(255, int(v * 1.18 + 8)) for v in base]), .7))


def tree(c, rng, x, ground, ppm, shelves, spread=1.0):
    top = max(shelves); p = skia.Path(); w = .055 * ppm; p.moveTo(x - w, ground + 8); p.quadTo(x - w * .4, ground - top * ppm * .5, x - w * .3, ground - top * ppm); p.lineTo(x + w * .3, ground - top * ppm); p.quadTo(x + w * .4, ground - top * ppm * .5, x + w * 1.1, ground + 8); p.close()
    c.drawPath(p, P(skia.Color(132, 96, 74))); c.drawPath(p, P(INK, 1, 6)); side = rng.choice([-1, 1])
    for i, h in enumerate(sorted(shelves)):
        s = side * (-1) ** i; bx = x + s * (.26 + .05 * rng.random()) * ppm * spread; y = ground - h * ppm
        c.drawLine(x, y + .10 * ppm, bx, y - .02 * ppm, P(INK, 1, 13)); c.drawLine(x, y + .10 * ppm, bx, y - .02 * ppm, P(skia.Color(132, 96, 74), 1, 6)); leafball(c, rng, bx, y - .06 * ppm, .19 * ppm, (92, 152, 104) if i % 2 else (112, 168, 106))
    leafball(c, rng, x, ground - (top + .15) * ppm, .3 * ppm, (92, 152, 104))


def tuft(c, rng, x, y, h, col):
    for k in range(5):
        a = (k - 2) * .28 + rng.uniform(-.1, .1); q = skia.Path(); q.moveTo(x + k * 3 - 6, y); q.quadTo(x + a * h * .4, y - h * .6, x + a * h, y - h * rng.uniform(.75, 1.1)); c.drawPath(q, P(skia.Color(*col), 1, max(2.5, h * .09)))


@lru_cache(None)
def backdrop(kind, ppm=330, w=2300, seed=5):
    """kind: beach | meadow | forest | edge (prado a la izquierda, bosque a la derecha). Devuelve (imagen, y del suelo)."""
    s = skia.Surface(w, VH); c = s.getCanvas(); rng = np.random.default_rng(seed); G = 890
    if kind == "beach":
        grade(c, w, 0, 560, skia.Color(150, 205, 214), skia.Color(247, 231, 200)); c.drawCircle(w * .30, 330, 92, P(skia.Color(255, 244, 214), .9))
        grade(c, w, 500, VH, skia.Color(86, 160, 176), skia.Color(158, 212, 206))
        for i in range(70):
            y = 520 + (i / 70) ** 1.5 * 260; x = rng.uniform(0, w); l = 20 + (y - 500) * .35; c.drawLine(x, y, x + l, y, P(skia.Color(236, 246, 236), .55, 3))
        p = skia.Path(); p.moveTo(w * .30, VH); p.cubicTo(w * .36, 800, w * .30, 735, w * .5, 700); p.cubicTo(w * .7, 668, w * .8, 640, w, 610); p.lineTo(w, VH); p.close()
        c.drawPath(p, P(skia.Color(245, 248, 236), .9, 26)); c.drawPath(p, P(skia.Color(238, 214, 164)))
        q = skia.Path(); q.moveTo(w * .72, 672); q.cubicTo(w * .8, 560, w * .92, 520, w, 500); q.lineTo(w, 640); q.close(); c.drawPath(q, P(skia.Color(150, 184, 120))); c.drawPath(q, P(INK, .5, 4))
        for i in range(240):
            x, y = rng.uniform(w * .36, w), rng.uniform(740, VH); c.drawCircle(x, y, rng.uniform(1.5, 4), P(skia.Color(196, 160, 112), .6))
    else:
        f = {"meadow": 0., "edge": .5, "forest": 1.}[kind]
        grade(c, w, 0, G, skia.Color(176, 214, 212), skia.Color(250, 238, 206))
        c.drawPath(ridge(rng, w, 560, 46), P(skia.Color(186, 206, 190))); c.drawPath(ridge(rng, w, 640, 34), P(skia.Color(160, 194, 160))); c.drawPath(ridge(rng, w, 730, 22), P(skia.Color(150, 188, 132)))
        for x in np.sort(rng.uniform(w * (1 - f), w, int(26 * f))):                                       # árboles lejanos
            y = 742 + rng.uniform(-10, 24); r = rng.uniform(34, 58); c.drawLine(x, y, x, y - r * 2, P(skia.Color(92, 110, 92), .8, 9)); c.drawCircle(x, y - r * 2.3, r, P(skia.Color(112, 158, 124), .95))
        grade(c, w, 760, VH, skia.Color(196, 200, 122), skia.Color(170, 182, 104))
        if f:
            p = P(skia.Color(110, 150, 98)); p.setShader(skia.GradientShader.MakeLinear([(w * (1 - f) - 160, 0), (w * (1 - f) + 260, 0)], [skia.Color(110, 150, 98, 0), skia.Color(110, 150, 98, 235)])); c.drawRect(skia.Rect.MakeLTRB(0, 760, w, VH), p)
        for i in range(260):
            x, y = rng.uniform(0, w), rng.uniform(790, VH); tuft(c, rng, x, y, 14 + (y - 780) * .10, (132, 158, 78) if x < w * (1 - f) else (74, 122, 84))
        if f:
            xs = np.arange(w * (1 - f) + 170, w, 1.18 * ppm)
            for x in xs: tree(c, rng, float(x), G - 46, ppm, [h for h in LAYERS if .75 < h < 2.1])
    arr = np.random.default_rng(1); n = noise(arr, VH, w, 1.1) * 5 + noise(arr, VH, w, 40) * 4
    a = np.zeros((VH, w, 4), np.uint8); a[..., 3] = np.clip(np.abs(n) * 1.0, 0, 16); a[..., :3] = np.where(n[..., None] > 0, 255, 60); a[..., :3] = (a[..., :3].astype(int) * a[..., 3:4] // 255).astype(np.uint8)
    c.drawImage(skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType), 0, 0); return s.makeImageSnapshot(), G


@lru_cache(None)
def foreground(kind, w=2700, seed=9):
    s = skia.Surface(w, 200); c = s.getCanvas(); rng = np.random.default_rng(seed)
    for i in range(110):
        x = rng.uniform(0, w); tuft(c, rng, x, 205, rng.uniform(50, 120), {"beach": (176, 172, 104), "forest": (56, 98, 74)}.get(kind, (112, 140, 66)))
    return s.makeImageSnapshot()
