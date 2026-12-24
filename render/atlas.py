"""Lámina de atlas: la isla pintada a partir de sus datos (relieve, bosque, distancia a la costa)."""
import numpy as np, skia
from scipy.ndimage import zoom, gaussian_filter, distance_transform_edt
from sim.world import W as W0, H as H0

PAD = 5                       # mar extra alrededor, solo para dibujar
W, H = W0 + 2 * PAD, H0 + 2 * PAD


def lerp(a, b, t): return a + (b - a) * t[..., None]


def noise(rng, h, w, s):
    n = gaussian_filter(rng.standard_normal((h // 2 + 2, w // 2 + 2)), s / 2); n = zoom(n, 2, order=1)[:h, :w]
    return n / n.std()


def base_map(land, s, seed):
    """Imagen skia de W*s x H*s píxeles. Es la misma para los dos mundos."""
    land = {k: np.pad(v.astype(float), PAD, mode="constant", constant_values=-.3 if k == "elev" else 0) for k, v in land.items()}
    land["land"] = land["land"] > 0
    w, h = int(W * s), int(H * s); rng = np.random.default_rng(seed)
    up = lambda a, o=3: zoom(a, (h / H, w / W), order=o, mode="nearest", grid_mode=True)[:h, :w]
    mask = up(gaussian_filter(land["land"].astype(float), .7)) + .035 * noise(rng, h, w, s * .5)
    isl = mask > .5; elev = np.clip(up(gaussian_filter(land["elev"], .6)), 0, None); fo = np.clip(up(gaussian_filter(land["forest"], .5)), 0, 1)
    gy, gx = np.gradient(gaussian_filter(elev, s * .5) * 26 * s / 7); shade = np.clip((-gx - gy) * .55, -1, 1)
    wash = noise(rng, h, w, s * 2.2); grain = noise(rng, h, w, 1.2)
    C = lambda *v: np.array(v, float)
    im = np.ones((h, w, 1)) * C(178, 205, 176)
    im = lerp(im, C(214, 208, 138), np.clip(1.15 - fo * 2 + .1 * wash, 0, 1))                       # prado claro
    im = lerp(im, C(92, 150, 112), np.clip((fo - .45) * 2.2 + .12 * wash, 0, 1) * .85)              # bosque
    im = lerp(im, C(205, 178, 150), np.clip((elev - .75) * 1.7, 0, 1) * .8)                         # monte
    im = lerp(im, C(247, 242, 236), np.clip((elev - 1.35) * 3, 0, 1))                               # cumbres
    im *= (1 + .20 * shade + .025 * wash)[..., None]
    q = elev * 6; lines = np.abs(q - np.round(q)) / (np.hypot(*np.gradient(q)) + 1e-6)
    im = lerp(im, C(110, 90, 80), np.clip(1.1 - lines, 0, 1) * .28)                                   # curvas de nivel
    d = distance_transform_edt(~isl) / s; din = distance_transform_edt(isl) / s
    sea = lerp(np.ones((h, w, 1)) * C(120, 184, 190), C(222, 226, 205), np.clip(d / 11 + .05 * wash, 0, 1))
    for k, r in enumerate((.9, 2.0, 3.4, 5.1, 7.1)):                                                # olas grabadas
        sea = lerp(sea, C(48, 104, 122), np.clip(1.25 - np.abs(d - r + .1 * wash) * s / 1.1, 0, 1) * (.55 - .09 * k))
    im = np.where(isl[..., None], im, sea)
    im = lerp(im, C(232, 205, 150), np.exp(-(din / .55) ** 2) * isl * .8)                            # playa
    im = lerp(im, C(46, 38, 52), np.clip(1.6 - (np.where(isl, din, d) * s) / (s * .16), 0, 1) * .95)  # costa a tinta
    im *= (1 + .013 * grain)[..., None]
    a = np.dstack([np.clip(im, 0, 255), np.full((h, w), 255)]).astype(np.uint8)
    surf = skia.Surface(w, h); c = surf.getCanvas(); c.drawImage(skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType), 0, 0)
    ink = skia.Paint(AntiAlias=True, Color=skia.Color(30, 62, 58), Style=skia.Paint.kStroke_Style, StrokeWidth=s * .11)
    pts = [(x + rng.uniform(-.9, .9), y + rng.uniform(-.9, .9)) for y in range(0, H, 2) for x in range(0, W, 2)
           if land["land"][y, x] and land["forest"][y, x] > .72 and land["elev"][y, x] < 1.3 and rng.random() < .62]
    for x, y in pts:                                                                               # arbolitos
        g = rng.uniform(.8, 1.15); r = s * .62 * g; X, Y = (x + .5) * s, (y + .5) * s
        c.drawLine(X, Y, X, Y + r * 1.15, ink)
        c.drawCircle(X, Y - r * .3, r, skia.Paint(AntiAlias=True, Color=skia.Color(int(66 * g), int(126 * g), int(96 * g))))
        c.drawCircle(X - r * .3, Y - r * .6, r * .45, skia.Paint(AntiAlias=True, Color=skia.Color(150, 190, 130, 130)))
        c.drawCircle(X, Y - r * .3, r, ink)
    return surf.makeImageSnapshot()


def table(w, h):
    """Mesa oscura donde se apoyan las láminas."""
    rng = np.random.default_rng(7); yy, xx = np.mgrid[0:h, 0:w]
    v = 1 - .55 * np.hypot((xx - w / 2) / w, (yy - h * .45) / h) ** 1.5
    n = 1 + .018 * noise(rng, h, w, 1.0) + .03 * noise(rng, h, w, w / 40)
    im = np.stack([28 * v * n, 44 * v * n, 66 * v * n, np.full((h, w), 255)], -1)
    return skia.Image.fromarray(np.ascontiguousarray(np.clip(im, 0, 255).astype(np.uint8)), colorType=skia.kRGBA_8888_ColorType)
