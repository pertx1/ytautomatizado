"""Película "mitad de gravedad". Un plano por frase del guion: s1_1 es la frase 1 del capítulo 1.
Cada plano recibe (c, u, d): lienzo, segundos desde que empieza y duración."""
import json, math
from functools import lru_cache
from pathlib import Path
import numpy as np, skia
from render import atlas
from render.creature import draw as creature
from render.stage import backdrop, foreground
from render.text import text, width
from sim.facts import SPLIT, snaps
from sim.world import ANCESTOR, H, LAYERS, MUT, W, reach
from .claims import values

D = Path(__file__).parent; VW, VH, FPS = 1920, 1080, 30
PAPER, INK, CREAM, DIM, NIGHT = skia.Color(243, 232, 206), skia.Color(38, 30, 40), skia.Color(250, 241, 219), skia.Color(170, 190, 204), skia.Color(24, 38, 58)
TALL, SHORT, BLUE, HOT = skia.Color(222, 48, 104), skia.Color(255, 193, 61), skia.Color(62, 92, 118), skia.Color(222, 48, 104)
FAM = {37: skia.Color(122, 62, 196), 54: skia.Color(255, 128, 24), 44: skia.Color(92, 200, 255), 48: skia.Color(255, 246, 214)}
TL = json.loads((D / "timeline.json").read_text()); TAIL = 9.0
TITLES = {2: "The twins", 3: "The landing", 4: "The family names", 5: "Two ways to live", 6: "The prediction", 7: "The count", 8: "The one-thousandth test", 9: "Five other islands", 10: "Turning the dial", 11: "What this is not", 12: "Rewind"}


def shots():
    out = []
    for i, r in enumerate(TL):
        ch, ln = map(int, r["id"].split(".")); a = r["start"] - .15 if i else 0.
        b = TL[i + 1]["start"] - .15 if i + 1 < len(TL) else r["start"] + r["dur"] + TAIL
        if i + 1 < len(TL) and TL[i + 1]["id"].endswith(".1"):
            m = b - 2.1; out += [(f"s{ch}_{ln}", a, m), (f"title{ch + 1}", m, b)]
        else: out.append((f"s{ch}_{ln}", a, b))
    q = lambda t: round(t * FPS) / FPS
    return [(n, q(a), q(b)) for n, a, b in out]


SCENES = shots(); DUR = SCENES[-1][2]


# ---------------- utilidades ----------------
def ez(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ramp(u, a, d=.45): return ez((u - a) / d)
def pop(u, a, d=.4): x = min(max((u - a) / d, 0), 1); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x > 0 else 0
def P(color, a=1.0, stroke=0):
    p = skia.Paint(AntiAlias=True, Color=color, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join); p.setAlphaf(max(0, min(1, a)))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
    return p
def R(x, y, w, h): return skia.Rect.MakeXYWH(x, y, w, h)
def cmix(a, b, t): return skia.Color(*[int(getattr(skia, "ColorGet" + k)(a) * (1 - t) + getattr(skia, "ColorGet" + k)(b) * t) for k in "RGB"])
def n_(v): return f"{int(round(v)):,}"
LIN = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


class Run:
    """Un mundo listo para pintar."""
    def __init__(self, n):
        self.S = S = snaps(D, n); self.n = len(S); self.kind = np.zeros((self.n, 2, H, W), "f4"); self.fam = np.zeros((self.n, 5, H, W), "f4")
        self.count = np.zeros((self.n, 61), int); self.fids = [37, 54, 44, 48]; self.nk = np.zeros((self.n, 2), int); self.hist = np.zeros((self.n, 60)); self.med = np.zeros((self.n, 2, 7))
        for i, s in enumerate(S):
            r = reach(s["g"]); t = (r >= SPLIT).astype(int); np.add.at(self.kind[i], (t, s["y"], s["x"]), 1); f = s["f"] + 1
            q = np.full(len(f), 4); [q.__setitem__(f == v, k) for k, v in enumerate(self.fids)]; np.add.at(self.fam[i], (q, s["y"], s["x"]), 1)
            self.count[i] = np.bincount(f, minlength=61); self.nk[i] = np.bincount(t, minlength=2); self.hist[i] = np.histogram(r, 60, (.15, 1.5))[0]
            for k in (0, 1): self.med[i, k] = np.median(s["g"][t == k], 0) if (t == k).sum() > 2 else np.median(s["g"], 0)
    def smooth(self, arr, year, span):
        i = year / 10; span = min(span, i); a, b = max(0, int(round(i - span))), min(self.n - 1, int(round(i + span))); return arr[a:b + 1].mean(0)
    def at(self, arr, year):
        i = min(max(year / 10, 0), self.n - 1); a = int(i); b = min(a + 1, self.n - 1); return arr[a] + (i - a) * (arr[b] - arr[a])
    def body(self, k, year): return self.smooth(self.med[:, k], year, 6)
    def typical(self, tall, fam=None):
        s = self.S[-1]; m = (reach(s["g"]) >= SPLIT) == tall
        if fam: m &= s["f"] + 1 == fam
        g = s["g"][m]; return g[np.argmin((((g - np.median(g, 0)) / (g.std(0) + 1e-6)) ** 2).sum(1))]


@lru_cache(None)
def data():
    return dict(np.load(D / "data/land.npz")), Run("a"), Run("b"), json.loads((D / "facts.json").read_text()), values(), dict(np.load(D / "data/extra.npz"))


@lru_cache(None)
def base(s, seed=1224):
    land, X = data()[0], data()[5]
    if seed != 1224: land = {k: X[f"L{seed}_{k}"] for k in ("elev", "land", "wet", "temp", "forest")}
    return atlas.base_map(land, s, seed)


@lru_cache(None)
def table(): return atlas.table(VW, VH)


def shadow(c, x, y, w, h, a=1.0):
    p = P(skia.ColorBLACK, .5 * a); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)); c.drawRect(R(x + 4, y + 12, w, h), p)


JIT = np.random.default_rng(3).uniform(-.32, .32, (2, 5, H, W))


def view(c, x, y, h, layers, cam=None, seed=1224, under=None):
    """Lámina de altura h. layers = [(rejilla, color, alfa, tamaño)]; cam = (celda x, celda y, zoom)."""
    w = h * atlas.W / atlas.H; cx, cy, z = cam or (W / 2, H / 2, 1); k = h / atlas.H * z
    shadow(c, x - 9, y - 9, w + 18, h + 18); c.drawRect(R(x - 9, y - 9, w + 18, h + 18), P(PAPER)); c.save(); c.clipRect(R(x, y, w, h))
    ox = x + w / 2 - (cx + atlas.PAD) * k; oy = y + h / 2 - (cy + atlas.PAD) * k
    ox = min(x, max(x + w - atlas.W * k, ox)); oy = min(y, max(y + h - atlas.H * k, oy)); im = base(13 if k > 8 else 6.4 if k > 2.5 else 3, seed)
    c.drawImageRect(im, R(ox, oy, atlas.W * k, atlas.H * k), LIN); xy = lambda a, b: (ox + (a + atlas.PAD + .5) * k, oy + (b + atlas.PAD + .5) * k)
    if under: under(xy, k)
    for q, (G, color, a, sz) in enumerate(layers):
        if a <= .01: continue
        ys, xs = np.nonzero(G > .16); fill, edge = P(color, a), P(INK, .8 * a, max(1., k * .17))
        for yy, xx, n in zip(ys, xs, G[ys, xs]):
            X, Y = xy(xx + JIT[0, q, yy, xx], yy + JIT[1, q, yy, xx]); r = sz * k * .56 * min(1.3, math.sqrt(n)); c.drawCircle(X, Y, r, fill); c.drawCircle(X, Y, r, edge)
    c.restore(); return xy, k


def kinds(w, year, span=2, short=1., tall=1.):
    e = ez((year - 100) / 300); G = w.smooth(w.kind, year, span); return [(G[0], cmix(CREAM, SHORT, e), short, 1), (G[1], cmix(CREAM, TALL, e), tall, 1)]


def fams(w, year, hl, span=2, rest=.55):
    G = w.smooth(w.fam, year, span); oth = [i for i, f in enumerate(w.fids) if f not in hl]
    return [(G[4] + sum(G[i] for i in oth), skia.Color(206, 204, 190), rest, .8)] + [(G[w.fids.index(f)], FAM[f], 1, 1.15) for f in hl]


MH = 772; MW = MH * atlas.W / atlas.H; XA, XB, Y0 = 50, VW - 50 - MW, 130


def header(c, x, name, g, a=1.0, hot=0.0, w=None):
    text(c, name, x, 94, "black", 62, CREAM, alpha=a, track=.04); q = width(name, "black", 62, .04); s = f"gravity {g}"; bw = width(s, "bold", 40) + 42
    c.save(); c.translate(x + q + 28 + bw / 2, 73); c.scale(1 + .14 * hot, 1 + .14 * hot); c.drawRoundRect(R(-bw / 2, -28, bw, 56), 28, 28, P(HOT if g in ("½", "0.5") else BLUE, a)); text(c, s, 0, 14, "bold", 40, CREAM, "c", a); c.restore()


def heads(c, gb="½", a=1., hot=0): header(c, XA, "WORLD A", "1", a); header(c, XB, "WORLD B", gb, a, hot)
def yearfoot(c, y, a=1.): text(c, "YEAR", VW / 2, 966, "bold", 34, DIM, "c", a, .18); text(c, n_(y), VW / 2, 1054, "black", 106, CREAM, "c", a)
def key(c, items, a=1., y=1006):
    for x, al, color, s in items:
        w = width(s, "bold", 42); X = x if al == "l" else x - w - 44; c.drawCircle(X + 15, y - 14, 15, P(color, a)); c.drawCircle(X + 15, y - 14, 15, P(CREAM, a * .8, 2)); text(c, s, X + 44, y, "bold", 42, CREAM, alpha=a)
KINDKEY = [(XA, "l", SHORT, "short"), (XB + MW, "r", TALL, "tall")]
def desk(c): c.drawImage(table(), 0, 0)


def bignum(c, x, y, s, sub, k, size=230):
    if k <= 0: return
    a = min(1, k); c.save(); c.translate(x, y); c.scale(.7 + .3 * k, .7 + .3 * k); text(c, s, 0, 0, "black", size, CREAM, "c", a, outline=(INK, size * .09)); text(c, sub, 0, size * .32, "black", 62, CREAM, "c", a, outline=(INK, 13)); c.restore()


def sheet(c, u, title=None, sub=None, x=110, y=56, w=1700, h=968, enter=True):
    k = out(u / .55) if enter else 1; Y = y + (1 - k) * 1060; shadow(c, x, Y, w, h); c.drawRect(R(x, Y, w, h), P(PAPER)); c.drawRect(R(x + 18, Y + 18, w - 36, h - 36), P(INK, .55, 2))
    if title: text(c, title, x + w / 2, Y + 100, "ital", 70, INK, "c")
    if sub: text(c, sub, x + w / 2, Y + 148, "med", 38, INK, "c", .75)
    return Y


def tag(c, x, y, s, color, a=1., size=44, dark=None):
    if a <= 0: return
    w = width(s, "black", size) + size * .8; h = size * 1.35; lum = sum(getattr(skia, "ColorGet" + q)(color) * m for q, m in zip("RGB", (.3, .59, .11)))
    p = skia.Path(); p.moveTo(x - 12, y - 16); p.lineTo(x, y); p.lineTo(x + 12, y - 16); p.close(); c.drawPath(p, P(color, a)); r = R(x - w / 2, y - 14 - h, w, h); c.drawRoundRect(r, h / 2, h / 2, P(color, a)); c.drawRoundRect(r, h / 2, h / 2, P(INK, a, 3)); text(c, s, x, y - 14 - h * .28, "black", size, INK if lum > 150 else CREAM, "c", a)


def gshadow(c, x, y, r, a=.25): c.drawOval(R(x - r, y - r * .13, 2 * r, r * .26), P(INK, a))
def speed(g, ppm): return .28 * g[1] * 7 * .60 * ppm


def ground(c, kind, u, d, drift=30, zoom=(1., 1.04), ppm=330, x0=190):
    """Fondo con un acercamiento lento. Hay que cerrar con c.restore()."""
    b, G = backdrop(kind, ppm); z = zoom[0] + (zoom[1] - zoom[0]) * ez(u / max(d, .1)); c.save(); c.translate(VW / 2, G); c.scale(z, z); c.translate(-VW / 2, -G); c.drawImage(b, -x0 - drift * u / max(d, .1), 0); return G


def front(c, kind, u, d, drift=90): c.drawImage(foreground(kind), -300 - drift * u / max(d, .1), 905)


def graze(u, ph, lo, hi=30, per=5.5):
    """Ángulo del cuello: come un rato, levanta la cabeza, vuelve."""
    x = ((u + ph) % per) / per; k = ez(x / .16) - ez((x - .70) / .16); return hi + (lo - hi) * k + (4 * math.sin(u * 9 + ph) if k > .9 else 0)


@lru_cache(None)
def founders():
    g = data()[1].S[0]["g"]; r = np.random.default_rng(11); order = r.permutation(60); pos = {}
    for k, i in enumerate(order): pos[int(i)] = ((790, 720, 660, 620, 600)[k // 12] + (k % 12) * 108 + r.uniform(-30, 30), 742 + (k // 12) * 62 + r.uniform(-14, 14))
    pos[36] = (905, 985); pos[53] = (1335, 1000); pos[47] = (1005, 960)
    return g, sorted(pos.items(), key=lambda q: q[1][1])


def beach(c, u, d, keep=None, fade=0., tags=None, walk=1., shift=0., ppm=165, colors=FAM, zoom=(1., 1.05)):
    g, order = founders(); ground(c, "beach", u, d, 20, zoom); dx = shift; hold = []
    if fade > 0: c.saveLayer(None, P(skia.ColorBLACK, 1 - .84 * fade))
    for i, (x, y) in order:
        if keep and i + 1 in keep and fade > 0: hold.append((i, x, y)); continue
        k = ppm * (.72 + .28 * (y - 740) / 270); creature(c, g[i], x + dx, y, k, u + i * .37, walk=walk, neck=62 if walk else 62 + 6 * math.sin(i + u))
        if tags and tags(i + 1) > 0: tag(c, x + dx + k * .30, y - k * 1.18, str(i + 1), colors.get(i + 1, CREAM), tags(i + 1), 30)
    if fade > 0: c.restore()
    for i, x, y in hold:
        k = ppm * (.72 + .28 * (y - 740) / 270) * (1 + .25 * fade); hx, hy = creature(c, g[i], x + dx, y, k, u + i * .37, walk=walk); tag(c, hx, hy - 4, f"No. {i + 1}", FAM[i + 1], min(1, fade * 2), 46)
    c.restore()


# ---------------- títulos ----------------
def title(c, u, d, n):
    desk(c); s = TITLES[n]; k = out(u / .5); w = width(s, "ital", 118); c.save(); c.translate((1 - k) * 60, 0)
    text(c, s, VW / 2, 575, "ital", 118, CREAM, "c", k); c.restore(); l = w * .5 * out((u - .15) / .7); c.drawLine(VW / 2 - l, 628, VW / 2 + l, 628, P(HOT, 1, 6))
    r = data()[2] if n % 2 else data()[1]; g = r.typical(n % 3 == 0); x = VW / 2 - w * .5 + u * 90; creature(c, g, x, 1010, 150, u, walk=1)


# ---------------- 1. gancho ----------------
def s1_1(c, u, d):
    f = ramp(u, 3.1, .9); beach(c, u, d, keep={54, 48}, fade=f, walk=1 - ez((u - 2.6) / .8), shift=-150 + 150 * out(u / 3.2))
    a = ramp(u, .4, .4) * (1 - ramp(u, 2.7, .4)); text(c, "60 animals", 120, 190, "black", 150, CREAM, alpha=a, outline=(INK, 14)); a = ramp(u, 3.3, .4); text(c, "2,000 years later", 120, 190, "black", 130, CREAM, alpha=a, outline=(INK, 14))


def s1_2(c, u, d):
    _, A, B, *_ = data(); desk(c); y = 2000 * (1 - ez(u / 2.6)); k = ez((u - 3.0) / 1.0); mid = (VW - MW) / 2; hot = d - 2.0; fl = u > hot
    for w, x in ((B if fl else A, mid + (XB - mid) * k), (A, mid + (XA - mid) * k)): view(c, x, Y0, MH, kinds(w, y, 0 if y < 1 else 3))
    if k > 0: heads(c, "½" if fl else "1", k, max(0, 1 - abs(u - hot - .15) / .4) if fl else 0)
    yearfoot(c, y)
    if u < 2.7:
        for i in (0, 1): p = skia.Path(); x = 250 + i * 52; p.moveTo(x, 540); p.lineTo(x + 52, 505); p.lineTo(x + 52, 575); p.close(); c.drawPath(p, P(CREAM, .55 + .45 * math.sin(u * 9)))


def famkey(c, a, b, k):
    key(c, [(XA, "l", FAM[a[0]], f"family {a[0]}"), (XA + 330, "l", FAM[a[1]], f"family {a[1]}")], k); key(c, [(XB + MW - 330, "r", FAM[b[0]], f"family {b[0]}"), (XB + MW, "r", FAM[b[1]], f"family {b[1]}")], k)


def s1_3(c, u, d):
    _, A, B, *_ = data(); desk(c); y = 2000 * ez(u / 3.0); view(c, XA, Y0, MH, fams(A, y, (48, 54), 3)); view(c, XB, Y0, MH, fams(B, y, (44, 37), 3)); heads(c); yearfoot(c, y); famkey(c, (54, 48), (37, 44), ramp(u, 2.6))


@lru_cache(None)
def tile(key_, seed=1224, fam=None):
    """Mapa pequeño con el estado final de una de las simulaciones extra."""
    X = data()[5]; s = skia.Surface(int(atlas.W * 3), int(atlas.H * 3)); c = s.getCanvas(); c.drawImage(base(3, seed), 0, 0)
    if key_ + "_x" in X:
        x, y, g, f = (X[f"{key_}_{v}"] for v in "xygf"); t = reach(g) >= SPLIT
        for m, col in ((~t, SHORT), (t, TALL)) if fam is None else ((~(t & (f + 1 == fam)), skia.Color(206, 204, 190)), (t & (f + 1 == fam), FAM.get(fam, skia.Color(64, 200, 190)))):
            for a, b in zip(x[m], y[m]): X_, Y_ = (a + atlas.PAD + .5) * 3, (b + atlas.PAD + .5) * 3; c.drawCircle(X_, Y_, 2.3, P(col)); c.drawCircle(X_, Y_, 2.3, P(INK, .6, .8))
    return s.makeImageSnapshot()


def puttile(c, im, x, y, w, k, label=None, size=34):
    if k <= 0: return
    h = w * atlas.H / atlas.W; c.save(); c.translate(x + w / 2, y + h / 2); c.scale(k, k); c.translate(-w / 2, -h / 2); shadow(c, -5, -5, w + 10, h + 10, .7); c.drawRect(R(-5, -5, w + 10, h + 10), P(PAPER)); c.drawImageRect(im, R(0, 0, w, h), LIN)
    if label: text(c, label, w / 2, h + size * 1.15, "bold", size, CREAM, "c")
    c.restore()


EXTRA = [(f"c{g}", 1224, f"{g:.3f}") for g in (.998, .999, 1.001, 1.002, .498, .499, .501, .502)] + [(f"d{g}", 1224, f"{g:g}") for g in (.25, .75, 1.25, 1.5, 2.0)] + [(f"s{s}_{g}", s, f"{g:g}") for s in (1225, 1226, 1227, 1228, 1229) for g in (1.0, .5)]


def s1_4(c, u, d):
    desk(c); text(c, f"{data()[4]['extra']} more simulations", VW / 2, 112, "ital", 76, CREAM, "c", ramp(u, 2.2))
    for i, (k, s, l) in enumerate(EXTRA): r, q = divmod(i, 8); puttile(c, tile(k, s), 70 + q * 226 + (113 if r == 2 else 0), 160 + r * 290, 200, pop(u, .9 + i * .13), f"{l} g")


# ---------------- 2. gemelos ----------------
def s2_1(c, u, d):
    _, A, *_ = data(); desk(c); z = 1 + 1.9 * (1 - ez(u / (d * .8))); view(c, 740, 60, 960, kinds(A, 0, 0), (30 + 34 * ez(u / d), 70 - 14 * ez(u / d), z)); text(c, "WORLD A", 90, 210, "black", 104, CREAM, track=.03); text(c, "seed 1224", 90, 300, "bold", 72, DIM, alpha=ramp(u, 2.6))
    for i, (s, q) in enumerate((("mountains", .46), ("forest", .58), ("luck", .72))): k = ramp(u, d * q); text(c, s, 90 + (1 - k) * -40, 470 + i * 110, "ital", 92, CREAM, alpha=k)


def s2_2(c, u, d):
    _, A, B, *_ = data(); desk(c); k = out((u - .3) / 1.0); view(c, XB + (1 - k) * 1100, Y0, MH, kinds(B, 0, 0)); view(c, XA, Y0, MH, kinds(A, 0, 0)); header(c, XA, "WORLD A", "1", 1); header(c, XB + (1 - k) * 1100, "WORLD B", "1"); yearfoot(c, 0); a = ramp(u, 1.8); text(c, "seed 1224", XA, 1006, "bold", 46, DIM, alpha=a); text(c, "seed 1224", XB + MW, 1006, "bold", 46, DIM, "r", a)


def s2_3(c, u, d):
    _, A, B, f, *_ = data(); desk(c); view(c, XA, Y0, MH, kinds(A, 0, 0)); view(c, XB, Y0, MH, kinds(B, 0, 0)); fl = 4.4; heads(c, "½" if u > fl else "1", 1, max(0, 1 - abs(u - fl - .15) / .4)); yearfoot(c, 0)
    drop = 6.35; H0, ppm = 2.4, 205; a = ramp(u, 5.3, .4)
    for x, g in ((XA, 9.81), (XB, 9.81 * f["gravity_b"])):
        cx = x + MW / 2; top = Y0 + 110; fall = top + H0 * ppm; tau = max(0, u - drop); T = math.sqrt(2 * H0 / g); q = min(H0, .5 * g * tau ** 2)
        if tau > T: b = tau - T; q = H0 - max(0, .32 * g * T * b - .5 * g * b * b)
        c.drawRoundRect(skia.Rect.MakeLTRB(cx - 190, top - 62, cx + 190, fall + 62), 22, 22, P(NIGHT, .9 * a)); c.drawLine(cx - 140, fall + 24, cx + 140, fall + 24, P(CREAM, a, 5))
        for i in range(1, 11):
            if i * .1 < min(tau, T): c.drawCircle(cx, top + .5 * g * (i * .1) ** 2 * ppm, 15, P(CREAM, .2 * a))
        y = top + q * ppm; c.drawCircle(cx, y, 24, P(skia.Color(236, 104, 74), a)); c.drawCircle(cx, y, 24, P(INK, a, 3.5)); l = skia.Path(); l.moveTo(cx, y - 22); l.quadTo(cx + 6, y - 44, cx + 28, y - 40); l.quadTo(cx + 22, y - 20, cx, y - 22); c.drawPath(l, P(skia.Color(122, 176, 104), a)); c.drawCircle(cx - 8, y - 8, 6, P(CREAM, .7 * a))


def s2_4(c, u, d):
    _, A, *_ = data(); desk(c); y = 600 * ez((u - .8) / (d - 2)); view(c, XA, Y0, MH, kinds(A, y, 3)); view(c, XB, Y0, MH, kinds(A, y, 3)); heads(c, "1"); yearfoot(c, y); k = pop(u, 2.9); s = "identical"
    for x in (XA + MW / 2, XB + MW / 2):
        if k > 0: c.save(); c.translate(x, 1010); c.scale(k, k); p = skia.Path(); p.moveTo(-150, -16); p.lineTo(-132, 4); p.lineTo(-100, -36); c.drawPath(p, P(skia.Color(140, 214, 140), 1, 10)); text(c, s, -76, 4, "black", 56, CREAM); c.restore()


GN = ["weight", "legs", "leg thickness", "neck", "fur", "color", "spots"]


def s2_5(c, u, d):
    desk(c); Y = sheet(c, u, "Seven genes"); g = ANCESTOR.copy(); g[5], g[6] = .35, .3; t0, st = 3.2, .78; lo = np.array([8, .22, .024, .10, .05, .02, .0]); hi = np.array([34, .78, .075, .62, 1., .98, 1.]); mid = (g - lo) / (hi - lo)
    for i in range(7):
        q = (u - t0 - i * st) / st; k = ramp(u, .6 + i * .12); v = mid[i] + (.42 * math.sin(np.clip(q, 0, 1.6) / 1.6 * 2 * math.pi) if 0 < q < 1.6 else 0); v = min(max(v, 0), 1); g[i] = lo[i] + v * (hi[i] - lo[i]); on = 0 < q < 1.15
        y = Y + 236 + i * 100; text(c, GN[i], 1170, y + 14, "black" if on else "bold", 50, HOT if on else INK, "r", k); c.drawLine(1210, y, 1690, y, P(INK, .3 * k, 8)); c.drawCircle(1210 + 480 * v, y, 24 if on else 18, P(HOT if on else BLUE, k))
    gshadow(c, 500, Y + 850, 210); creature(c, g, 480, Y + 850, 500, u)


def s2_6(c, u, d):
    G = ground(c, "meadow", u, d); par = founders()[0][36]; r = np.random.default_rng(4); gshadow(c, 520, G + 60, 170); creature(c, par, 500, G + 60, 400, u, neck=graze(u, 0, 10, 62))
    for i in range(3):
        z = r.standard_normal(7) * 2.2; g = par.copy(); g[:4] *= np.exp(z[:4] * MUT[:4]); g[4:] = np.clip(g[4:] + z[4:] * MUT[4:] * 2, 0, 1); k = pop(u, 1.4 + i * .55)
        if k > 0: x = 990 + i * 300; gshadow(c, x, G + 70, 105 * k); creature(c, g, x, G + 70, 245 * k, u + i * 1.1, walk=.0, neck=graze(u, i * 1.7, -45, 62))
    front(c, "meadow", u, d); c.restore(); a = ramp(u, 2.4) * (1 - ramp(u, d - 3.0)); text(c, "same genes + tiny changes", VW / 2, 170, "ital", 92, CREAM, "c", a, outline=(INK, 12))


def s2_7(c, u, d):
    desk(c); Y = sheet(c, u, "What gravity touches"); g = ANCESTOR; x, y = 900, Y + 850; gshadow(c, x, y, 260); L = [("every step", 2.0, (x - 90, y - 60), (560, y - 60)), ("the legs", 5.1, (x - 175, y - 250), (560, y - 260)), ("holding up the neck", 7.0, (x + 255, y - 480), (1290, y - 420)), ("blood to the head", 8.6, (x + 330, y - 640), (1290, y - 640))]
    for i in range(7): yy = Y + 190 + ((u * 160 + i * 97) % 640); xx = x - 260 + i * 95; a = .30 * math.sin(math.pi * ((u * 160 + i * 97) % 640) / 640); c.drawLine(xx, yy, xx, yy + 54, P(HOT, a, 9)); c.drawLine(xx - 15, yy + 38, xx, yy + 56, P(HOT, a, 9)); c.drawLine(xx + 15, yy + 38, xx, yy + 56, P(HOT, a, 9))
    creature(c, g, x, y, 640, u, walk=.5 * ramp(u, 1.8) * (1 - ramp(u, 4.8)))
    for s, t0, (ax, ay), (tx, ty) in L:
        k = ramp(u, t0); left = tx < ax
        if k: c.drawLine(tx + (14 if left else -14), ty - 14, tx + (ax - tx) * k, ty - 14 + (ay - ty + 14) * k, P(INK, .7 * k, 4)); c.drawCircle(ax, ay, 15 * k, P(HOT, k)); text(c, s, tx, ty, "black", 48, INK, "r" if left else "l", k)


def predict(c, u, d, stamp=None):
    G = ground(c, "meadow", u, d); g = founders()[0][36]; k = pop(u, 2.0, .7)
    if k > 0: creature(c, g, 1240, G + 50, 720 * k, u, ghost=skia.Color(60, 84, 98), neck=66); text(c, "?", 1235, G - 330, "black", 240, CREAM, "c", min(1, k))
    gshadow(c, 560, G + 60, 130); creature(c, g, 540, G + 60, 330, u, neck=70); front(c, "meadow", u, d); c.restore(); a = ramp(u, 1.2); x, y = 90, 80; c.save(); c.rotate(-2.5, 400, 200); shadow(c, x, y, 760, 230, a); c.drawRect(R(x, y, 760, 230), P(PAPER, a)); text(c, "My prediction", x + 40, y + 82, "ital", 60, INK, alpha=a); text(c, "½ gravity = giants", x + 40, y + 172, "black", 84, HOT, alpha=a); c.restore()


def s2_8(c, u, d): predict(c, u, d)


# ---------------- 3. llegada ----------------
def s3_1(c, u, d):
    V = data()[4]; beach(c, u, d, walk=1 - ez((u - 3.5) / 1), shift=-160 + 160 * out(u / 4)); a = ramp(u, .5) * (1 - ramp(u, 3.6)); text(c, "Year 0", 110, 200, "black", 160, CREAM, alpha=a, outline=(INK, 15))
    for s, t0, y in ((f"{V['cm0']} cm", 4.3, 190), (f"{V['kg0']} kg", 7.3, 340)): k = pop(u, t0); text(c, s, 110, y, "black", 140, CREAM, alpha=min(1, k), outline=(INK, 15))


def s3_2(c, u, d): beach(c, u, d, walk=0, tags=lambda n: ramp(u, .8 + (n * 7 % 60) * .035, .25), zoom=(1.05, 1.16))


def portrait(c, x, y, g, n, u, k, r=235, dim=0., sub=None):
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(k, k); c.drawCircle(4, 12, r, P(skia.ColorBLACK, .3)); c.drawCircle(0, 0, r, P(PAPER)); c.save(); p = skia.Path(); p.addCircle(0, 0, r - 12); c.clipPath(p, True); c.drawPaint(P(cmix(FAM.get(n, BLUE), PAPER, .62))); c.drawCircle(0, r * 1.75, r * 1.25, P(skia.Color(150, 176, 112)))
    creature(c, g, -r * .18, r * .72, r * 1.38, u, ghost=skia.Color(150, 140, 135) if dim > .5 else None); c.restore(); c.drawCircle(0, 0, r - 8, P(FAM.get(n, BLUE), 1, 12)); c.drawCircle(0, 0, r, P(INK, 1, 3)); text(c, f"No. {n}", 0, r + 78, "black", 76, CREAM, "c", outline=(INK, 8))
    if sub: text(c, sub, 0, r + 138, "bold", 48, DIM, "c")
    c.restore()


def s3_3(c, u, d):
    desk(c); g = founders()[0]; F = data()[3]["a"]["founders"]; sub = lambda n: f"{F[str(n)]['mass']:.0f} kg, {F[str(n)]['reach'] * 100:.0f} cm"
    portrait(c, 590, 440, g[36], 37, u, pop(u, 1.2, .5), 290, sub=sub(37)); portrait(c, 1330, 440, g[53], 54, u + 1, pop(u, 2.6, .5), 290, sub=sub(54)); text(c, "not the biggest, not the tallest", VW / 2, 1030, "ital", 72, CREAM, "c", ramp(u, 4.2))


@lru_cache(None)
def logs():
    import csv
    return [{k: np.array([float(r[k]) for r in csv.DictReader(open(D / f"data/log_{n}.csv"))]) for k in ("pop", "births")} for n in "ab"]


def chart(c, X, Y, w, h, xs, ys, xmax, ymax, k, yt, xt, fmt=n_):
    for v in yt: y = Y + h - v / ymax * h; c.drawLine(X, y, X + w, y, P(INK, .18, 2)); text(c, fmt(v), X - 18, y + 13, "bold", 38, INK, "r", .8)
    for v in xt: text(c, n_(v), X + v / xmax * w, Y + h + 50, "bold", 38, INK, "c", .8)
    text(c, "year", X + w + 76, Y + h + 50, "bold", 38, INK, "l", .8); pts = []
    for v, color in ys:
        m = k * (len(v) - 1); i = int(m); q = [(X + a / xmax * w, Y + h - b / ymax * h) for a, b in zip(xs[:i + 1], v[:i + 1])]
        if i + 1 < len(v): f = m - i; a = xs[i] + f * (xs[i + 1] - xs[i]); b = v[i] + f * (v[i + 1] - v[i]); q.append((X + a / xmax * w, Y + h - b / ymax * h))
        p = skia.Path(); p.moveTo(*map(float, q[0])); [p.lineTo(float(a), float(b)) for a, b in q[1:]]; c.drawPath(p, P(color, 1, 9)); c.drawCircle(*map(float, q[-1]), 14, P(color)); pts.append(q[-1])
    return pts


def s3_4(c, u, d):
    V = data()[4]; a, b = logs(); desk(c); Y = sheet(c, u, "The first 30 years"); k = ez((u - .8) / (d - 2.2)); X, w, h = 330, 1230, 620; pts = chart(c, X, Y + 200, w, h, np.arange(31), [(a["pop"][:31], BLUE), (b["pop"][:31], TALL)], 30, 180, k, (0, 60, 120, 180), (0, 10, 20, 30))
    for (x, y), s, q in zip(pts, ("World A", "World B"), (BLUE, TALL)): text(c, s, x + 24, y + 14, "black", 46, q, alpha=ramp(u, 1.2))
    for v, yr, q, t0, dy in ((V["low_a"], data()[3]["a"]["low_year"], BLUE, 3.7, 58), (V["low_b"], data()[3]["b"]["low_year"], TALL, 5.4, -40)): e = ramp(u, t0); x, y = X + yr / 30 * w, Y + 200 + h - v / 180 * h; c.drawCircle(x, y, 20 * e, P(q, e, 6)); text(c, str(v), x + 30, y + dy, "black", 62, q, alpha=e)


def s3_5(c, u, d):
    _, A, B, f, V, _ = data(); desk(c); y = np.interp(u, [.5, d * .42, d * .55, d * .86], [0, V["east_b"], V["east_b"], V["east_a"]])
    for w, x, yr in ((A, XA, V["east_a"]), (B, XB, V["east_b"])):
        def und(xy, k): a = xy(100, 0)[0]; p = P(CREAM, .85, 5); p.setPathEffect(skia.DashPathEffect.Make([18, 14], 0)); c.drawLine(a, Y0 + 20, a, Y0 + MH - 20, p)
        view(c, x, Y0, MH, kinds(w, y, 0), under=und)
        if y >= yr - 1e-6: k = pop(u, d * (.42 if w is B else .86)); c.save(); c.translate(x + MW * .82, Y0 + 90); c.scale(k, k); tag(c, 0, 40, f"year {yr}", HOT if w is B else BLUE, 1, 54); c.restore()
    heads(c); yearfoot(c, y)


def s3_6(c, u, d):
    _, A, B, f, V, _ = data(); desk(c); view(c, XA, Y0, MH, kinds(A, 100, 0)); view(c, XB, Y0, MH, kinds(B, 100, 0)); heads(c); yearfoot(c, 100); bignum(c, XA + MW / 2, 620, n_(V["y100_a"]), "animals", pop(u, 2.4)); bignum(c, XB + MW / 2, 620, n_(V["y100_b"]), "animals", pop(u, 4.8)); k = pop(u, d - 3.6)
    if k > 0: tag(c, VW / 2, 420, "3×", HOT, min(1, k), 110)


def walkers(c, u, G, gs, ppm, x0, gap, flip=False, seed=1, dy=60):
    r = np.random.default_rng(seed); it = []
    for i, g in enumerate(gs): y = G + r.uniform(-60, dy); it.append((y, x0 + i * gap + r.uniform(-30, 30), g, i))
    for y, x, g, i in sorted(it, key=lambda q: q[0]): k = ppm * (1 + (y - G) / 500); X = x + (-1 if flip else 1) * speed(g, k) * u; gshadow(c, X, y, k * .4, .18); creature(c, g, X, y, k, u + i * .61, walk=1, flip=flip)


def s3_7(c, u, d):
    B = data()[2]; G = ground(c, "meadow", u, d); g = B.S[10]["g"]; walkers(c, u, G, g[np.random.default_rng(5).choice(len(g), 16, False)], 250, -520, 145); front(c, "meadow", u, d); c.restore()


# ---------------- 4. apellidos ----------------
def board(c, w, x, year, name, hl=(), cw=84, y0=190):
    i = year / 10; a = w.count[min(int(i), w.n - 1)] > 0; b = w.count[min(int(i) + 1, w.n - 1)] > 0; f = ez((i - int(i)) * 1.6); live = int(w.at((w.count > 0).sum(1), year) + .5) if i % 1 else int((w.count[int(i)] > 0).sum())
    text(c, name, x, 120, "black", 66, CREAM, track=.04)
    for n in range(1, 61):
        r, q = divmod(n - 1, 10); X, Y = x + q * cw, y0 + r * cw * 1.12; v = a[n] * (1 - f) + b[n] * f; on = n in hl; col = FAM.get(n, CREAM) if (on or not hl) else CREAM; s = cw - 12
        c.drawRoundRect(R(X, Y, s, s), 14, 14, P(cmix(NIGHT, col, .10 + .90 * v if v > 0 else .10))); c.drawRoundRect(R(X, Y, s, s), 14, 14, P(col, .25 + .75 * v, 3 if not on else 7)); text(c, str(n), X + s / 2, Y + s * .68, "black", 42, INK if v > .5 and n != 37 else CREAM, "c", .28 + .72 * v)
    text(c, f"{live} families" if live != 60 else "60 families", x + 5 * cw - 6, 850, "black", 78, CREAM, "c")


def boards(c, y, hl=()): _, A, B, *_ = data(); desk(c); board(c, A, 70, y, "WORLD A", hl); board(c, B, 1016, y, "WORLD B", hl); yearfoot(c, y)
def s4_1(c, u, d): boards(c, 0)
def s4_2(c, u, d):
    B = data()[2]; G = ground(c, "meadow", u, d); gs = B.S[5]["g"]
    for i, n in enumerate((3, 1, 0)):
        x = 330 + i * 600; k = ramp(u, 1.3 + i * 1.5); gshadow(c, x, G + 40, 130); hx, hy = creature(c, gs[i * 9], x, G + 40, 300, u + i, neck=graze(u, i * 2, 0, 62)); tag(c, x, G - 370, ("many", "few", "none")[i], CREAM, k, 60)
        for j in range(n): q = pop(u, 1.6 + i * 1.5 + j * .3); creature(c, gs[i * 9], x - 160 + j * 170, G + 130, 165 * max(q, .01), u + j, neck=graze(u, j * 1.3, -50, 62))
    front(c, "meadow", u, d); c.restore()
def s4_3(c, u, d): boards(c, 20 * ez((u - .3) / 2.6))


def famview(c, u, w, name, grav, fam, y, note=None):
    desk(c); view(c, 760, 60, 960, fams(w, y, (fam,), 1 if y < 80 else 3, .5)); header(c, 70, name, grav); portrait(c, 330, 420, founders()[0][fam - 1], fam, u, 1, 215); n = w.at(w.count[:, fam], y); text(c, n_(n), 330, 880, "black", 150, CREAM, "c"); text(c, "animals", 330, 940, "bold", 50, DIM, "c"); text(c, f"year {n_(y)}", 330, 1030, "black", 64, CREAM, "c")


def s4_4(c, u, d):
    if u < 2.6: boards(c, 20, (37,))
    else: famview(c, u, data()[1], "WORLD A", "1", 37, 60 * ez((u - 2.8) / (d - 4)))
def s4_5(c, u, d): famview(c, u, data()[2], "WORLD B", "½", 37, 2000 * ez((u - 2.0) / (d * .62)) ** 1.5)
def s4_6(c, u, d):
    h = d * .52
    if u < h: famview(c, u, data()[2], "WORLD B", "½", 54, 640 * ez((u - .8) / (h - 2.0)))
    else: famview(c, u, data()[1], "WORLD A", "1", 54, 2000 * ez((u - h - .2) / (d - h - 1.6)) ** 1.5)
def s4_7(c, u, d):
    V = data()[4]; desk(c); g = founders()[0]; portrait(c, 330, 250, g[36], 37, u, 1, 168); portrait(c, 330, 755, g[53], 54, u + 1, 1, 168); text(c, "WORLD A", 890, 120, "black", 62, CREAM, "c", track=.04); text(c, "WORLD B", 1500, 120, "black", 62, CREAM, "c", track=.04)
    for x, y, s, big, t0 in ((890, 340, f"gone after year {V['last37_a']}", 0, .5), (1500, 340, n_(V["n37"]), 1, 1.0), (890, 800, n_(V["n54"]), 1, 1.6), (1500, 800, f"gone after year {V['last54_b']}", 0, 2.1)): k = ramp(u, t0); text(c, s, x, y, "black", 190 if big else 58, CREAM if big else DIM, "c", k); text(c, "animals" if big else "", x, y + 62, "bold", 50, DIM, "c", k)


# ---------------- 5. dos formas de vivir ----------------
def eaters(c, u, G, w, tall=True, short=True, ta=1.):
    if short:
        for i, x in enumerate((170, 470, 760)): g = w.typical(False); y = G + 30 + 45 * (i % 2); gshadow(c, x, y, 100, .2); creature(c, g, x, y, 330, u + i * 1.4, flip=i == 1, neck=graze(u, i * 1.9, -45, 40))
    if tall:
        for i, (x, fl) in enumerate(((1080, False), (1700, True))): g = w.typical(True); y = G + 26 + 30 * i; gshadow(c, x, y, 130, .2); creature(c, g, x, y, 330, u + i, flip=fl, neck=graze(u, i * 2.2, 73, 48))


def s5_1(c, u, d):
    A = data()[1]; y = 2000 * ez((u - .4) / (d - 1.6)); G = ground(c, "edge", u, d)
    for k, x in ((0, 520), (1, 1290)): g = A.body(k, max(y, 1)); gshadow(c, x, G + 40, 170); creature(c, g, x, G + 40, 420, u + k, walk=.8)
    front(c, "edge", u, d); c.restore(); text(c, f"year {n_(y)}", VW / 2, 170, "black", 130, CREAM, "c", outline=(INK, 14))


def s5_2(c, u, d):
    G = ground(c, "edge", u, d, zoom=(1.0, 1.06)); eaters(c, u, G, data()[1]); front(c, "edge", u, d); c.restore()
    for x, s, t0 in ((420, "grass", 3.0), (1430, "leaves", 7.6)): text(c, s, x, 170, "ital", 130, CREAM, "c", ramp(u, t0), outline=(INK, 14))


def s5_3(c, u, d):
    A = data()[1]; G = ground(c, "edge", u, d); g = np.median(A.S[30]["g"], 0); m = d * .5; x = 560 + 400 * ez((u - m + .8) / 1.6); w = ez((u - m + .8) / .4) - ez((u - m - .5) / .4); nk = 62 + (-55 - 62) * (ez((u - 2.2) / .6) - ez((u - m + 1) / .5)) + 24 * ez((u - m - .7) / .6)
    gshadow(c, x, G + 40, 170); creature(c, g, x, G + 40, 420, u, walk=w, neck=nk); front(c, "edge", u, d); c.restore(); text(c, "stuck in the middle", 110, 170, "ital", 110, CREAM, "l", ramp(u, .8), outline=(INK, 14))


@lru_cache(None)
def heat(n):
    w = data()[1 + n]; H_ = w.hist / w.hist.max(1, keepdims=True); from scipy.ndimage import gaussian_filter; H_ = gaussian_filter(H_, (1.2, .6)) ** .6; H_ = H_ / H_.max(); a = np.zeros((60, w.n, 4), np.uint8); mid = np.linspace(.15, 1.5, 60)[:, None]
    k = np.clip((mid - .72) / .16, 0, 1)[..., None]; col = np.array([214, 140, 10]) * (1 - k) + np.array([210, 36, 96]) * k; v = H_.T[..., None]; a[..., :3] = (col * v).astype(np.uint8); a[..., 3] = (255 * v[..., 0]).astype(np.uint8); return skia.Image.fromarray(np.ascontiguousarray(a[::-1]), colorType=skia.kRGBA_8888_ColorType)


def river(c, Y, x, w, n, k, mark, name):
    y0, h = Y + 210, 640; yy = lambda m: y0 + h - (m - .15) / 1.35 * h
    for m in (.5, 1.0, 1.5): c.drawLine(x, yy(m), x + w, yy(m), P(INK, .2, 2)); text(c, f"{m:g} m", x - 16, yy(m) + 13, "bold", 36, INK, "r", .8)
    for v in (0, 1000, 2000): text(c, n_(v), x + w * v / 2000, y0 + h + 48, "bold", 36, INK, "c", .8)
    c.save(); c.clipRect(R(x, y0, w * k, h)); c.drawImageRect(heat(n), R(x, y0, w, h), LIN); c.restore(); text(c, name, x + w / 2, Y + 185, "black", 52, INK, "c", track=.04); q = x + w * mark / 2000
    if k * 2000 > mark: e = ez((k * 2000 - mark) / 120); c.drawLine(q, yy(1.02), q, yy(.58), P(INK, e, 5)); text(c, f"year {mark}", q + 22, yy(.80) + 18, "black", 56, INK, alpha=e)


def s5_4(c, u, d):
    V = data()[4]; desk(c); Y = sheet(c, u, "How high can they reach?"); river(c, Y, 330, 1360, 0, ez((u - 1.0) / (d - 2.4)), V["gap_a"], "WORLD A")


def s5_5(c, u, d):
    V = data()[4]; desk(c); Y = sheet(c, 9, "How high can they reach?", enter=False); river(c, Y, 270, 670, 0, 1, V["gap_a"], "WORLD A"); river(c, Y, 1090, 670, 1, ez((u - .3) / 2.4), V["gap_b"], "WORLD B")


def cousins(c, u, d, w, fam, num):
    G = ground(c, "edge", u, d, zoom=(1.0, 1.05)); t, s = w.typical(True, fam), w.typical(False, fam); gshadow(c, 1130, G + 30, 170); hx, hy = creature(c, t, 1110, G + 30, 420, u, neck=graze(u, .5, 73, 58)); tag(c, hx + 10, hy - 6, f"family {fam}", FAM[fam], ramp(u, 2.6), 50)
    gshadow(c, 520, G + 50, 130); hx, hy = creature(c, s, 500, G + 50, 420, u + 1, neck=graze(u, 2.2, -40, 45)); tag(c, 520, G - 215, f"family {fam}", FAM[fam], ramp(u, 3.4), 50); front(c, "edge", u, d); c.restore(); a = ramp(u, d * .62); text(c, f"{num} short cousins", 110, 170, "black", 100, CREAM, alpha=a, outline=(INK, 13))


def s5_6(c, u, d): cousins(c, u, d, data()[1], 54, data()[4]["s54"])
def s5_7(c, u, d): cousins(c, u, d, data()[2], 37, data()[4]["s37"])


# ---------------- 6. la predicción ----------------
def ruler(c, Y, items, ppm, u, marks=(0, .5, 1.0), left=300):
    gr = Y + 815
    for m in marks: y = gr - m * ppm; c.drawLine(left, y, 1740, y, P(INK, .9 if m == 0 else .2, 4 if m == 0 else 2)); text(c, f"{m:g} m", left - 18, y + 13, "bold", 38, INK, "r")
    for g, x, name, num, col, t0 in items:
        k = out((u - t0) / .5)
        if k <= 0: continue
        gshadow(c, x, gr, 170, .2); creature(c, g, x - (1 - k) * 120, gr, ppm, u + x, walk=1 - k); w1 = width(name, "black", 50) + 28; w2 = width(num, "black", 104) if num else -28; text(c, name, x - (w1 + w2) / 2, gr + 104, "black", 50, col, "l", k)
        if num: text(c, num, x + (w1 - w2) / 2, gr + 104, "black", 104, INK, "l", ramp(u, t0 + .9))
    return gr


def s6_1(c, u, d): predict(c, u + 2.6, d)
def tallpair(c, u, nums=True, t=(.6, 4.6), enter=True, ax=560):
    _, A, B, f, V, _ = data(); desk(c); Y = sheet(c, u, "Tall animals, year 2,000", enter=enter); ruler(c, Y, [(A.typical(True), ax, "World A", f"{V['cmt_a']} cm" if nums else "", BLUE, t[0]), (B.typical(True), 1230, "World B", f"{V['cmt_b']} cm" if nums else "", TALL, t[1])], 470, u); return Y
def s6_2(c, u, d): tallpair(c, u)
def s6_3(c, u, d):
    tallpair(c, 20 + u, False, (-9, -9), False); k = pop(u, .15, .5); c.drawRect(R(0, 0, VW, VH), P(NIGHT, .72 * min(1, k))); bignum(c, VW / 2, 600, "+1 cm", "after 2,000 years", k, 330)
def s6_4(c, u, d):
    _, A, B, f, V, _ = data(); desk(c); Y = sheet(c, u, "Short animals, year 2,000"); ruler(c, Y, [(A.typical(False), 560, "World A", f"{V['cms_a']} cm", BLUE, .5), (B.typical(False), 1230, "World B", f"{V['cms_b']} cm", TALL, 2.6)], 1000, u, (0, .25, .5))
def s6_5(c, u, d):
    f = data()[3]; Y = tallpair(c, 20 + u, False, (-9, -9), False, 450); a, b = f["a"]["typical"]["tall"], f["b"]["typical"]["tall"]
    for i, (n, va, vb, t0) in enumerate((("weight", f"{a['mass']:.0f} kg", f"{b['mass']:.0f} kg", 2.6), ("leg width", f"{a['thick'] * 100:.1f} cm", f"{b['thick'] * 100:.1f} cm", 6.6), ("neck", f"{a['neck'] * 100:.0f} cm", f"{b['neck'] * 100:.0f} cm", 8.2))):
        k = ramp(u, t0)
        for x, v, q in ((655, va, BLUE), (1435, vb, TALL)): text(c, n, x, Y + 640 + i * 80, "med", 38, INK, "l", k); text(c, v, x + 178, Y + 640 + i * 80, "black", 48, q, "l", k)


def shelves(c, u, d, note=None):
    _, A, B, *_ = data(); ppm = 480; G = ground(c, "forest", u, d, 20, (1., 1.03), ppm, 250)
    for i, h in enumerate([h for h in LAYERS if .75 < h < 1.6]): k = ramp(u, 2.8 + i * .5); y = G - h * ppm; p = P(CREAM, k, 6); p.setPathEffect(skia.DashPathEffect.Make([26, 16], 0)); c.drawLine(0, y, VW * k, y, p); text(c, f"{h:.1f} m", 60, y - 16, "black", 64, CREAM, alpha=k, outline=(INK, 10))
    for w, x, fl, n, q in ((A, 640, False, "World A", BLUE), (B, 1330, True, "World B", TALL)): gshadow(c, x, G + 40, 210); hx, hy = creature(c, w.typical(True), x, G + 40, ppm, u + x, flip=fl, neck=graze(u, x / 300, 73, 60)); tag(c, x - 40 if not fl else x + 60, G - 350, n, q, ramp(u, 1.0), 46)
    front(c, "forest", u, d); c.restore()
    if note: text(c, note, VW / 2, 130, "ital", 90, CREAM, "c", ramp(u, 6.2), outline=(INK, 13))
def s6_6(c, u, d): shelves(c, u, d)
def s6_7(c, u, d):
    _, A, B, *_ = data(); G = ground(c, "edge", u, d)
    for g, x, n, q, t0 in ((A.typical(False), 270, "A", BLUE, .5), (B.typical(False), 720, "B", TALL, .8), (A.typical(True), 1110, "A", BLUE, 1.1), (B.typical(True), 1560, "B", TALL, 1.4)): k = out((u - t0) / .5); gshadow(c, x, G + 40, 140 * k); hx, hy = creature(c, g, x - (1 - k) * 200, G + 40, 400, u + x, walk=1 - k); tag(c, hx, hy - 6, n, q, k, 56)
    front(c, "edge", u, d); c.restore()


# ---------------- 7. el recuento ----------------
def s7_1(c, u, d): _, A, B, *_ = data(); desk(c); [view(c, x, Y0, MH, kinds(w, 2000)) for w, x in ((A, XA), (B, XB))]; heads(c); yearfoot(c, 2000); key(c, KINDKEY)
def count(c, u, which, va, vb, ta, tb):
    _, A, B, *_ = data(); desk(c); k = ramp(u, .2, .6); s, t = (1, 1 - .9 * k) if which == "short" else (1 - .9 * k, 1); [view(c, x, Y0, MH, kinds(w, 2000, 2, s, t)) for w, x in ((A, XA), (B, XB))]; heads(c); yearfoot(c, 2000); key(c, KINDKEY); bignum(c, XA + MW / 2, 640, n_(va), which, pop(u, ta)); bignum(c, XB + MW / 2, 640, n_(vb), which, pop(u, tb))
def s7_2(c, u, d): V = data()[4]; count(c, u, "short", V["short_a"], V["short_b"], 2.0, 4.2)
def s7_3(c, u, d):
    V = data()[4]; count(c, u, "tall", V["tall_a"], V["tall_b"], 1.9, 3.9); k = pop(u, 6.2)
    if k > 0: tag(c, VW / 2, 420, f"{V['tall_b'] / V['tall_a']:.1f}×", HOT, min(1, k), 110)


def bill(c, u, cut, d, enter=True):
    _, A, B, f, V, _ = data(); desk(c); Y = sheet(c, u, "What a tall animal spends in a year", enter=enter); X, w, y, h = 300, 1320, Y + 620, 150; sh = V["share"] / 100; save = V["save"] / 100; k = 1 if cut >= 0 else out((u - 1.6) / 1.2); e = 1 if cut >= 0 else ramp(u, 6.6)
    gshadow(c, 960, Y + 520, 130, .2); creature(c, A.typical(True), 940, Y + 520, 265, u, walk=.6); c.drawRect(R(X, y, w * (1 - sh) * k, h), P(BLUE)); g = sh - save * max(cut, 0); c.drawRect(R(X + w * (1 - sh), y, w * g * e, h), P(HOT)); c.drawRect(R(X, y, w, h), P(INK, .5, 3)); text(c, "warmth, body, moving around", X + w * (1 - sh) / 2, y + 92, "bold", 52, CREAM, "c", k)
    text(c, f"gravity {V['share']}%", X + w - 10, y - 30, "black", 60, HOT, "r", e if cut <= 0 else 1 - cut)
    if cut > 0: text(c, f"half gravity saves {V['save']}%", X + w - 10, y - 30, "black", 60, HOT, "r", cut); c.drawRect(R(X + w * (1 - save), y, w * save * cut, h), P(skia.Color(140, 176, 120), .9))
def s7_4(c, u, d): bill(c, u, -1, d)
def s7_5(c, u, d): bill(c, u, ramp(u, 1.2, .8), d, False)


def s7_6(c, u, d):
    V = data()[4]; desk(c); sheet(c, u, "Pocket money"); s = V["save"] / 100; q = ramp(u, 6.0, 1.0); spend = 9 * (1 - s * q)
    for j, (n, v, col, t0) in enumerate((("earn", 10., BLUE, 1.6), ("spend", spend, skia.Color(120, 104, 110), 2.8), ("left", 10 - spend, HOT, 4.2))):
        y = 330 + j * 230; k = ramp(u, t0); text(c, n, 380, y + 20, "black", 66, INK, "r", k); text(c, f"{v:.1f}" if abs(v - round(v)) > .02 else f"{v:.0f}", 1690, y + 26, "black", 88, col, "r", k)
        for i in range(10):
            p = min(1, max(0, v - i)); r = 46 * out((u - t0 - i * .05) / .3)
            if r > 0: c.drawCircle(470 + i * 108, y, r, P(INK, .12)); c.save(); c.clipRect(R(470 + i * 108 - 50, y - 50, 100 * p, 100)); c.drawCircle(470 + i * 108, y, r, P(col)); c.drawCircle(470 + i * 108, y, r * .72, P(CREAM, .35, 5)); c.restore()


@lru_cache(None)
def cum(): return [np.cumsum(q["births"])[::10] for q in logs()]
def s7_7(c, u, d):
    V = data()[4]; a, b = cum(); assert int(a[-1]) == V["births_a"] and int(b[-1]) == V["births_b"]; desk(c); Y = sheet(c, u, "Births, all 2,000 years"); k = ez((u - 1.0) / (d - 5.0)); pts = chart(c, 390, Y + 200, 980, 640, np.arange(201) * 10, [(a, BLUE), (b, TALL)], 2000, 350000, k, (0, 100000, 200000, 300000), (0, 1000, 2000))
    for (x, y), v, q, n in zip(pts, (a, b), (BLUE, TALL), "AB"): text(c, n_(np.interp(k * 200, range(201), v)), x + 28, y + 6, "black", 72, q, alpha=ramp(k, .28, .1)); text(c, f"World {n}", x + 28, y + 54, "bold", 42, q, alpha=ramp(k, .28, .1))


# ---------------- 8. la milésima ----------------
def s8_1(c, u, d):
    desk(c); g = founders()[0][36]; text(c, "WORLD A", 590, 110, "black", 62, CREAM, "c", track=.04); text(c, "WORLD B", 1330, 110, "black", 62, CREAM, "c", track=.04); portrait(c, 590, 440, g, 37, u, 1, 260, dim=ramp(u, 2.4)); portrait(c, 1330, 440, g, 37, u, 1 + .06 * ramp(u, 3.4), 260); text(c, "gravity?", 590, 1010, "ital", 120, CREAM, "c", ramp(u, 4.8)); text(c, "or luck?", 1330, 1010, "ital", 120, CREAM, "c", ramp(u, 7.0))


CTL = {"a": [("c0.998", "0.998", 55), ("c0.999", "0.999", 48), ("c1.001", "1.001", 54), ("c1.002", "1.002", 55)], "b": [("c0.498", "0.498", 37), ("c0.499", "0.499", 37), ("c0.501", "0.501", 37), ("c0.502", "0.502", 37)]}
TEAL = skia.Color(64, 200, 190)


def four(c, u, which, t_in, reveal=None, head=""):
    desk(c); text(c, head, VW / 2, 120, "ital", 82, CREAM, "c")
    for i, (k, l, f) in enumerate(CTL[which]):
        x = 50 + i * 460; r = reveal(i) if reveal else 0; puttile(c, tile(k), x, 240, 440, pop(u, t_in + i * .22))
        if r > 0: c.save(); c.clipRect(R(x, 240, 440 * r, 389)); c.drawImageRect(tile(k, 1224, f), R(x, 240, 440, 440 * atlas.H / atlas.W), LIN); c.restore()
        a = ramp(u, t_in + i * .22); text(c, f"gravity {l}", x + 220, 700, "black", 52, CREAM, "c", a); tag(c, x + 220, 850, f"family {f}", FAM.get(f, TEAL), ramp(r, .5, .5), 56)
        if r > .5: S = data()[5]; m = (S[k + "_f"] + 1 == f) & (reach(S[k + "_g"]) >= SPLIT); G = S[k + "_g"][m]; q = np.argmin(np.abs(G - np.median(G, 0)).sum(1)); creature(c, G[q], x + 200, 1050, 108, u + i, walk=.8)


def s8_2(c, u, d): four(c, u, "a", 2.6, head="World A, nudged by almost nothing")
def s8_3(c, u, d): four(c, u + 9, "a", 0, head="Same winners?")
def s8_4(c, u, d): four(c, u + 9, "a", 0, lambda i: ez((u - (4.4, 6.1, 7.2, 8.4)[i] + .5) / .8), "Who leads the tall animals?")


@lru_cache(None)
def nudge():
    X = data()[5]; out_ = []
    for k in ("n1.0", "n1.001"): e = np.cumsum(X[k + "_c"]); out_.append([set(zip(X[k + "_x"][b - n:b].tolist(), X[k + "_y"][b - n:b].tolist())) for n, b in zip(X[k + "_c"], e)])
    return out_


def s8_5(c, u, d):
    A, B = nudge(); y = int(140 * ez((u - .8) / (d - 2.0))); desk(c); both = A[y] & B[y]
    for x, S, g in ((XA, A[y], "1"), (XB, B[y], "1.001")):
        G1, G2 = np.zeros((H, W)), np.zeros((H, W))
        for a, b in S: (G1 if (a, b) in both else G2)[b, a] = 1
        view(c, x, Y0, MH, [(G1, CREAM, 1, 1.1), (G2, HOT, 1, 1.1)]); header(c, x, "WORLD A", g)
    yearfoot(c, y); key(c, [(XA, "l", CREAM, "same place"), (XB + MW, "r", HOT, "different place")])


def s8_6(c, u, d): four(c, u, "b", .8, lambda i: ez((u - 4.6 - i * .45) / .7), "World B, nudged by almost nothing")


def s8_7(c, u, d):
    f, V = data()[3], data()[4]; desk(c); Y = sheet(c, u, "Tall animals in year 2,000"); X, w = 330, 1300; xx = lambda v: X + v / 1200 * w
    for v in range(0, 1201, 200): c.drawLine(xx(v), Y + 210, xx(v), Y + 800, P(INK, .15, 2)); text(c, n_(v), xx(v), Y + 860, "bold", 40, INK, "c", .8)
    for i, (n, col, base_, t0, lo, hi) in enumerate((("normal gravity", BLUE, f["a"]["tall"], 1.6, V["ca_lo"], V["ca_hi"]), ("half gravity", TALL, f["b"]["tall"], 6.2, V["cb_lo"], V["cb_hi"]))):
        y = Y + 380 + i * 270; vs = [r["final"]["tall"] for r in f["control"] if (r["gravity"] > .9) == (i == 0)]; text(c, n, xx(sum(vs) / 4) if i == 0 else xx(sum(vs) / 4) - 40, y - 86, "black", 58, col, "c", ramp(u, t0 - .6)); c.drawLine(X, y, X + w, y, P(INK, .25, 3))
        for j, v in enumerate(vs): k = pop(u, t0 + j * .25); c.drawCircle(xx(v), y, 24 * k, P(col, .85)); c.drawCircle(xx(v), y, 24 * k, P(INK, 1, 3))
        a = ramp(u, t0 + 1.4); text(c, f"{lo} to {hi}", xx((lo + hi) / 2), y + 92, "black", 62, col, "c", a)
def s8_8(c, u, d):
    _, A, B, *_ = data(); desk(c); a, b = ramp(u, 1.7), ramp(u, 3.6); text(c, "Gravity decided how many.", VW / 2, 330, "ital", 128, CREAM, "c", a); text(c, "Luck had a big say in who.", VW / 2, 520, "ital", 128, CREAM, "c", b); gs = B.S[-1]["g"]; r = np.random.default_rng(8).choice(len(gs), 13, False); walkers(c, u, 960, gs[r], 210, -260, 165, dy=70)


# ---------------- 9. otras islas ----------------
SE = (1225, 1226, 1227, 1228, 1229)
def s9_1(c, u, d): _, A, *_ = data(); desk(c); view(c, (VW - 1086) / 2, 60, 960, kinds(A, 2000), (64, 56, 1 + .12 * ez(u / d))); text(c, "?", 960, 700, "black", 460, CREAM, "c", ramp(u, 2.6), outline=(INK, 36))
def s9_2(c, u, d):
    desk(c); text(c, "1 g", 70, 400, "black", 62, CREAM, alpha=ramp(u, 4.6)); text(c, "½ g", 70, 800, "black", 62, CREAM, alpha=ramp(u, 6.2))
    for i, s in enumerate(SE): x = 210 + i * 338; text(c, f"seed {s}", x + 158, 118, "bold", 46, CREAM, "c", ramp(u, 1.6 + i * .25)); puttile(c, tile(f"s{s}_1.0", s) if u > 4.8 else base(3, s), x, 170, 316, pop(u, 1.6 + i * .25)); puttile(c, tile(f"s{s}_0.5", s), x, 580, 316, pop(u, 6.2 + i * .15))


def dumb(c, X, Y, w, u, title_, key_, t0, xmax):
    f = data()[3]; pairs = {}; [pairs.setdefault(r["seed"], {}).__setitem__(r["gravity"], r["final"][key_]) for r in f["seeds"]]; text(c, title_, X + w / 2, Y, "black", 56, INK, "c", ramp(u, t0 - .3))
    for i, s in enumerate(SE): y = Y + 110 + i * 116; k = out((u - t0 - i * .18) / .5); a, b = pairs[s][1.0], pairs[s][.5]; xa, xb = X + a / xmax * w, X + (a + (b - a) * k) / xmax * w; c.drawLine(X, y, X + w, y, P(INK, .12, 2)); c.drawLine(xa, y, xb, y, P(INK, .35 * k, 9)); c.drawCircle(xa, y, 18 * min(1, k * 3), P(BLUE)); c.drawCircle(xb, y, 18 * k, P(TALL)); text(c, n_(b), xb + 30, y + 14, "bold", 42, TALL, alpha=k); text(c, n_(a), xa - 30, y + 14, "bold", 42, BLUE, "r", k)
def s9_3(c, u, d):
    desk(c); Y = sheet(c, u, "Five new islands", x=60, w=1800); [text(c, f"seed {s}", 300, Y + 374 + i * 116, "bold", 44, INK, "r", ramp(u, .5)) for i, s in enumerate(SE)]; dumb(c, 330, Y + 250, 560, u, "all animals", "pop", .8, 2500); dumb(c, 1110, Y + 250, 560, u, "tall animals", "tall", 3.0, 1250)
    for x, n, q in ((700, "1 g", BLUE), (1080, "½ g", TALL)): c.drawCircle(x, Y + 912, 16, P(q)); text(c, n, x + 30, Y + 926, "bold", 44, INK)


def pairisle(c, u, s, va, vb, ta, tb):
    desk(c)
    for x, g, v, t0, lab in ((XA, "1.0", va, ta, "1"), (XB, "0.5", vb, tb, "½")):
        X = data()[5]; G = np.zeros((2, H, W)); np.add.at(G, ((reach(X[f"s{s}_{g}_g"]) >= SPLIT).astype(int), X[f"s{s}_{g}_y"], X[f"s{s}_{g}_x"]), 1); view(c, x, Y0, MH, [(G[0], SHORT, .12, 1), (G[1], TALL, 1, 1)], seed=s); header(c, x, f"SEED {s}", lab); bignum(c, x + MW / 2, 640, n_(v), "tall", pop(u, t0))
def s9_4(c, u, d):
    V = data()[4]; h = d * .5
    if u < h: pairisle(c, u, 1226, V["g26_a"], V["g26_b"], 2.4, 4.0)
    else: pairisle(c, u - h, 1228, V["g28_a"], V["g28_b"], 2.0, 3.8)
def s9_5(c, u, d):
    _, A, B, f, V, X = data(); desk(c); T = 6.2
    if u > T:
        Y = sheet(c, 9, "How high the tall ones reach, every run", enter=False); X0, w = 400, 1240; xx = lambda v: X0 + (v - 75) / 95 * w
        for h in (80, 110, 150): c.drawLine(xx(h), Y + 210, xx(h), Y + 800, P(INK, .3, 3)); text(c, f"{h} cm", xx(h), Y + 860, "bold", 42, INK, "c", .8)
        text(c, "leaf shelves", xx(110), Y + 910, "med", 34, INK, "c", .7)
        for i, (n, hs, col, t0) in enumerate((("1 g", V["h_one"], BLUE, 5.2), ("½ g", V["h_half"], TALL, 1.2))):
            y = Y + 380 + i * 270; text(c, n, X0 - 60, y + 22, "black", 66, col, "r"); c.drawLine(X0, y, X0 + w, y, P(INK, .2, 3)); seen = {}
            for j, h in enumerate(sorted(hs)): b = round(h / 4); q = seen[b] = seen.get(b, -1) + 1; k = pop(u - T, t0 + j * .12); c.drawCircle(xx(h), y - 26 - q * 32, 17 * k, P(col)); c.drawCircle(xx(h), y - 26 - q * 32, 17 * k, P(INK, 1, 3))
        return; Y = sheet(c, u, "Half gravity, two different islands"); g = X["s1228_0.5_g"]; g = g[reach(g) >= SPLIT]; g = g[np.argmin((((g - np.median(g, 0)) / g.std(0)) ** 2).sum(1))]; ruler(c, Y, [(B.typical(True), 560, "seed 1224", f"{V['cmt_b']} cm", BLUE, .5), (g, 1230, "seed 1228", f"{V['cm28']} cm", TALL, 2.6)], 385, u, (0, .5, 1., 1.5))


# ---------------- 10. la rueda ----------------
DG = [.25, .5, .75, 1., 1.25, 1.5, 2.]
def dialnum(g): V = data()[4]; return {.25: V["d25"], .5: V["tall_b"], .75: V["d75"], 1.: V["tall_a"], 1.25: V["d125"], 1.5: V["d150"], 2.: 0}[g]
def knob(c, x, y, r, g):
    ang = lambda v: math.radians(-220 + 260 * v / 2); c.drawCircle(x + 5, y + 14, r, P(skia.ColorBLACK, .4)); c.drawCircle(x, y, r, P(PAPER)); c.drawCircle(x, y, r, P(INK, 1, 5)); c.drawCircle(x, y, r * .62, P(BLUE)); c.drawCircle(x, y, r * .62, P(INK, 1, 5))
    for v in [0] + DG + [1.75]: a = ang(v); c.drawLine(x + math.cos(a) * r * .78, y + math.sin(a) * r * .78, x + math.cos(a) * r * .92, y + math.sin(a) * r * .92, P(INK, 1, 6))
    a = ang(g); c.drawLine(x + math.cos(a) * r * .18, y + math.sin(a) * r * .18, x + math.cos(a) * r * .72, y + math.sin(a) * r * .72, P(HOT, 1, 20)); text(c, f"{g:.2f} g", x, y + r + 110, "black", 100, CREAM, "c")
def dial(c, u, g, seen, full=False):
    desk(c); knob(c, 330, 430, 250, g); X, Y, w, h = 720, 60, 1140, 960; shadow(c, X, Y, w, h); c.drawRect(R(X, Y, w, h), P(PAPER)); c.drawRect(R(X + 18, Y + 18, w - 36, h - 36), P(INK, .55, 2)); text(c, "Tall animals in year 2,000", X + w / 2, Y + 96, "ital", 62, INK, "c")
    for i, v in enumerate(DG):
        x = X + 90 + i * 142; k = seen(v); n = dialnum(v); hh = 620 * n / 1500 * k; y0 = Y + 850; c.drawRect(R(x, y0 - hh, 104, hh), P(TALL if v < 1 else BLUE)); text(c, f"{v:g}", x + 52, y0 + 58, "black", 46, INK, "c", .3 + .7 * min(1, k)); text(c, n_(n), x + 52, y0 - hh - 20, "black", 54, INK, "c", ramp(k, .5, .5))
    c.drawLine(X + 70, Y + 850, X + w - 60, Y + 850, P(INK, 1, 4))
def sweep(u, pts): return float(np.interp(u, [p[0] for p in pts], [p[1] for p in pts]))
def s10_1(c, u, d): dial(c, u, 1 + .9 * math.sin(u * 1.1) * ramp(u, 2.5, 1) * (1 - ramp(u, d - 1, .9)), lambda v: 0)
def giants(c, u, t0, d):
    V = data()[4]
    if u > t0: X = data()[5]; g = X["d0.25_g"]; g = g[reach(g) >= SPLIT]; g = g[np.argmin((((g - np.median(g, 0)) / g.std(0)) ** 2).sum(1))]; desk(c); Y = sheet(c, u - t0, "One quarter gravity"); ruler(c, Y, [(data()[1].typical(True), 520, "normal gravity", f"{V['cmt_a']} cm", BLUE, t0 + .4), (g, 1200, "quarter gravity", f"{V['cm25']} cm", TALL, t0 + .7)], 300, u, (0, 1., 2.))
def s10_2(c, u, d):
    T = {.75: .7, .5: 3.8, .25: 7.0}; dial(c, u, sweep(u, [(0, 1), (.6, .75), (3.4, .75), (3.8, .5), (6.6, .5), (7.0, .25)]), lambda v: out((u - T[v] - .3) / .7) if v in T else 0); giants(c, u, 9.6, d)
def s10_3(c, u, d):
    T = {1.: 0, 1.25: 1.6, 1.5: 5.2}; dial(c, u, sweep(u, [(0, .25), (1.3, 1), (1.7, 1.25), (4.8, 1.25), (5.2, 1.5)]), lambda v: 1 if v < 1 else (out((u - T[v] - .3) / .7) if v in T else 0))
def s10_4(c, u, d):
    if u < 2.6: dial(c, u, sweep(u, [(0, 1.5), (.7, 2)]), lambda v: 1)
    else: ground(c, "beach", u, d, 60, (1.0, 1.08)); [c.drawLine(x + 14 * math.sin(u + i), y, x + 60 + 14 * math.sin(u + i), y, P(CREAM, .35 + .3 * math.sin(u * 1.5 + i), 4)) for i, (x, y) in enumerate((q * 131 % 780, 560 + q * 47 % 380) for q in range(22))]; front(c, "beach", u, d); c.restore()
def s10_5(c, u, d): dial(c, u, 2 - 1.75 * ez((u - .4) / (d - 1.6)), lambda v: 1)


# ---------------- 11. lo que no es ----------------
def s11_1(c, u, d):
    desk(c); k = 1 - .36 * ez((u - 1.0) / 1.2); c.save(); c.translate(VW / 2, 470 + 70 * k); c.scale(k, k); c.translate(-VW / 2, -VH / 2); shadow(c, -20, -20, VW + 40, VH + 40); c.drawRect(R(-26, -26, VW + 52, VH + 52), P(skia.Color(150, 104, 72))); c.clipRect(R(0, 0, VW, VH)); G = ground(c, "edge", u, d); eaters(c, u, G, data()[1]); front(c, "edge", u, d); c.restore(); c.restore()
    for i, (s, t0) in enumerate((("cost of a step", 4.6), ("how leaves grow", 6.0), ("how genes change", 7.3))): a = ramp(u, t0); x = 350 + i * 610; c.drawLine(x - 200, 960, x + 200, 960, P(CREAM, .5 * a, 8)); c.drawCircle(x + 130 * math.sin(u * .8 + i * 2), 960, 22, P(HOT, a)); text(c, s, x, 1040, "bold", 54, CREAM, "c", a)
def s11_2(c, u, d): shelves(c, u, d, "we chose these heights")
def s11_3(c, u, d):
    _, A, B, *_ = data(); desk(c); q = (u / 4.0) % 2; y = 2000 * ez(q if q < 1 else 2 - q); view(c, XA, Y0, MH, kinds(A, y, 3)); view(c, XB, Y0, MH, kinds(B, y, 3)); heads(c); yearfoot(c, y); s = 1 if q < 1 else -1
    for i in (0, 1): p = skia.Path(); x = XA + 60 + i * 44; p.moveTo(x + 22 * s, 1005); p.lineTo(x - 22 * s, 970); p.lineTo(x - 22 * s, 1040); p.close(); c.drawPath(p, P(CREAM, .9))


# ---------------- 12. rebobinar ----------------
def s12_1(c, u, d): beach(c, u, d, keep={37, 54}, fade=.55 * ramp(u, 5.2, .6), walk=1 - ez((u - 3.6) / 1), shift=-150 + 150 * out(u / 4))
def s12_2(c, u, d):
    G = ground(c, "edge", u, d); eaters(c, u, G, data()[2]); k = ramp(u, 6.0, 1.0)
    if k > 0: creature(c, data()[2].typical(True, 37), 1980 - 600 * out((u - 6.0) / 2.0), G + 90, 340, u, walk=1 - ramp(u, 7.6), flip=True)
    front(c, "edge", u, d); c.restore()
def s12_3(c, u, d):
    beach(c, u, d, walk=0, tags=lambda n: ramp(u, .3 + (n * 7 % 60) * .012, .2) * (1 - ramp(u, 1.8 + (n * 11 % 60) * .02, .3)), zoom=(1.08, 1.0)); a = ramp(u, 4.4); text(c, "The rule sets the stage.", VW / 2, 190, "ital", 110, CREAM, "c", a, outline=(INK, 14)); text(c, "It doesn't hand out the parts.", VW / 2, 320, "ital", 110, CREAM, "c", ramp(u, 5.9), outline=(INK, 14))
def s12_4(c, u, d):
    _, A, B, *_ = data(); G = ground(c, "meadow", u, d, 60); g = B.S[-1]["g"]; r = np.random.default_rng(21).choice(len(g), 22, False); walkers(c, u, G, g[r], 235, -2300, 190, dy=70); front(c, "meadow", u, d); c.restore(); a = ramp(u, 7.4); text(c, "Which one rule would you change?", VW / 2, 200, "ital", 112, CREAM, "c", a, outline=(INK, 14))
    if u > d - 1.0: c.drawColor(skia.Color(0, 0, 0, int(255 * ez((u - d + 1.0) / .95))))


FADE = .27
PUSH = {"s7_6", "s7_7", "s8_7", "s9_3", "s9_5", "s10_3"}   # gráficos quietos: la cámara se acerca despacio


def one(c, i, t):
    n, a, b = SCENES[i]; c.save()
    if n in PUSH: z = 1 + .0045 * (t - a); c.clear(NIGHT); c.translate(VW / 2, VH / 2); c.scale(z, z); c.translate(-VW / 2, -VH / 2)
    title(c, t - a, b - a, int(n[5:])) if n[0] == "t" else globals()[n](c, t - a, b - a); c.restore()


def draw(c, t):
    i = next((k for k, (_, a, b) in enumerate(SCENES) if t < b - 1e-6), len(SCENES) - 1); a = SCENES[i][1]
    if i and t - a < FADE: one(c, i - 1, t); c.saveLayer(None, P(skia.ColorBLACK, ez((t - a + 1 / FPS) / FADE))); one(c, i, t); c.restore()
    else: one(c, i, t)
