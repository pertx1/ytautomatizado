"""Mundos gemelos: isla + animales con genes. Un paso = un año.

Regla de oro: todo el azar sale de Philox(semilla, año) en tablas de tamaño fijo,
idénticas para los dos mundos. Lo único que puede diferir es Rules.
"""
from dataclasses import dataclass, asdict
import numpy as np
from scipy.ndimage import gaussian_filter, zoom, label

W, H = 128, 112            # celdas del mapa
CAP = 9000                 # huecos para animales
LAYERS = np.array([0.5, 0.8, 1.1, 1.5, 2.0, 2.5, 3.0, 3.6, 4.3, 5.0])  # altura de la hoja (m)
K = len(LAYERS)
GENES = ["mass", "leg", "thick", "neck", "fur", "hue", "spots"]  # kg, m, m, m, 0-1, 0-1, 0-1
ANCESTOR = np.array([18.0, 0.45, 0.045, 0.30, 0.5, 0.5, 0.5])
MUT = np.array([0.05, 0.035, 0.035, 0.035, 0.03, 0.02, 0.03])  # tamaño típico de mutación


@dataclass(frozen=True)
class Rules:
    """Lo que define un mundo. Entre A y B solo puede cambiar UN campo."""
    gravity: float = 1.0        # en g terrestres
    food: float = 1.0           # multiplicador de crecimiento de plantas
    climate: float = 0.0        # grados extra
    founders: int = 60


def rng_for(seed, year):
    return np.random.Generator(np.random.Philox(key=[seed, year + 1000]))


def fractal(rng, octaves=5, base=4):
    out = np.zeros((H, W)); amp = 1.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.standard_normal((n + 3, n + 3))
        z = zoom(g, (H / n, W / n), order=3)[2:H + 2, 2:W + 2]
        out += amp * z[:H, :W]; amp *= 0.5
    return (out - out.mean()) / out.std()


def make_land(seed):
    rng = rng_for(seed, -1)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W * 0.47), (yy - H / 2) / (H * 0.47))
    z = 0.42 * fractal(rng) + 1.05 - 1.75 * r ** 2.2
    lab, _ = label(z > 0)
    sizes = np.bincount(lab.ravel()); sizes[0] = 0
    main = lab == sizes.argmax()               # solo la isla grande es habitable
    z = np.where((z > 0) & ~main, -0.05, z)
    elev = np.clip(z, None, 2.2)
    wet = fractal(rng)
    temp = 24 - 13 * np.clip(elev, 0, None) / 1.6 + 6 * (yy / H - 0.5)
    forest = np.clip(0.5 + 0.55 * wet - 0.45 * np.clip(elev - 1.1, 0, None), 0, 1) * main
    return dict(elev=elev, land=main, wet=wet, temp=temp, forest=forest)


def carrying(land, rules):
    """Hojas que puede sostener cada celda en cada altura."""
    grow = np.clip(1 - np.abs(land["temp"] + rules.climate - 19) / 22, 0.1, 1) * rules.food
    f = land["forest"]
    cap = np.zeros((H, W, K))
    cap[..., 0] = 16.0 * grow * (1 - 0.55 * f)          # hierba
    for k in range(1, K):
        cap[..., k] = 11.0 * grow * f * np.exp(-((LAYERS[k] - 2.6) / 2.2) ** 2)
    return cap * land["land"][..., None]


def reach(g):
    """Altura a la que llega la boca (m)."""
    return g[:, 1] + body_h(g[:, 0]) * 0.6 + g[:, 3] * 0.9


def body_len(mass):
    return (mass / 1000 * 3.61 / 0.5236) ** (1 / 3)


def body_h(mass):
    return body_len(mass) / 1.9


def graze(g):
    """Pastar exige que la boca llegue al suelo: patas largas piden cuello largo."""
    return np.clip((g[:, 3] + 0.5 * body_h(g[:, 0])) / (0.9 * g[:, 1]), 0, 1) ** 2


def physiology(g, rules):
    """Costes físicos. La gravedad aparece aquí y en ningún otro sitio."""
    M, L, T, N = g[:, 0], g[:, 1], g[:, 2], g[:, 3]
    load = M * 9.81 * rules.gravity
    # pandeo: una pata aguanta ~ grosor^4 / largo^2
    safety = 4 * 6.0e7 * T ** 4 / L ** 2 / load
    mobility = safety / (safety + 1.0)
    basal = 0.25 * M ** 0.75
    limbs = 60.0 * (4 * T ** 2 * L) * 1.0 + 0.10 * M ** 0.67 * N   # tejido que hay que mantener
    walk = 0.0022 * load / (0.35 + L)                              # llevar el peso a cuestas
    pump = 0.0011 * load * (L + N)                                 # subir sangre hasta la cabeza
    B = body_len(M)
    fast = 0.40 * M ** 0.5                                         # meses sin comida: el pequeño aguanta menos
    neck = 0.004 * load * N ** 2 / B                               # sostener el cuello en voladizo
    swing = 0.0125 * M ** 0.75 * (L / B) ** 2                      # mover patas largas
    return mobility, basal + limbs + walk + pump + fast + neck + swing


def digestion(mass):
    """Un cuerpo grande aprovecha mejor la hoja dura (principio de Jarman-Bell)."""
    q = mass ** 0.25
    return 1.5 * q / (q + 2.0)


def step(state, land, cap, rules, seed, year):
    rng = rng_for(seed, year)
    u = rng.random((5, CAP)); mut = rng.standard_normal((CAP, len(GENES)))
    alive, g, x, y, age, en, food = (state[k] for k in ("alive", "g", "x", "y", "age", "en", "food"))
    idx = np.flatnonzero(alive)
    food += 0.65 * food * (1 - food / np.maximum(cap, 1e-9)) * (cap > 0) + 0.03 * cap
    np.clip(food, 0, cap, out=food)
    births = deaths = 0
    if len(idx):
        gi = g[idx]; mob, cost = physiology(gi, rules)
        R = reach(gi)
        # moverse: mirar una celda vecina e ir si hay más comida al alcance
        ang = u[0, idx] * 2 * np.pi; dist = 1 + 2.5 * u[1, idx] * mob
        nx = np.clip(np.round(x[idx] + np.cos(ang) * dist), 0, W - 1).astype(int)
        ny = np.clip(np.round(y[idx] + np.sin(ang) * dist), 0, H - 1).astype(int)
        acc = (LAYERS[None] <= R[:, None]) | (np.arange(K) == 0)[None]
        acc = acc.astype(float); acc[:, 0] = graze(gi)
        here = (food[y[idx], x[idx]] * acc).sum(1); there = (food[ny, nx] * acc).sum(1)
        go = land["land"][ny, nx] & (there * (0.8 + 0.4 * u[2, idx]) > here)
        x[idx] = np.where(go, nx, x[idx]); y[idx] = np.where(go, ny, y[idx])
        # comer: se reparte cada hoja entre quienes la alcanzan; el grande aparta algo al pequeño
        cell = y[idx] * W + x[idx]
        F = food.reshape(-1, K)[cell] * acc
        want = 1.0 * gi[:, 0] ** 0.75 * (0.25 + 0.75 * mob)
        d = want[:, None] * F / np.maximum(F.sum(1, keepdims=True), 1e-9)
        w = d * (gi[:, 0] ** 0.25)[:, None]
        key = (cell[:, None] * K + np.arange(K)).ravel()
        tot = np.bincount(key, w.ravel(), W * H * K)
        share = food.ravel()[key].reshape(-1, K) * w / np.maximum(tot[key].reshape(-1, K), 1e-9)
        eat = np.minimum(d, 0.8 * share)
        food -= np.bincount(key, eat.ravel(), W * H * K).reshape(H, W, K)
        np.clip(food, 0, None, out=food)
        # frío y calor: el pelaje ideal depende de la temperatura
        t = land["temp"][y[idx], x[idx]] + rules.climate
        ideal = np.clip((26 - t) / 22, 0, 1)
        cost = cost * (1 + 0.6 * (gi[:, 4] - ideal) ** 2)
        en[idx] = np.minimum(en[idx] + (eat.sum(1) * digestion(gi[:, 0]) - cost) / gi[:, 0] ** 0.75, 1.5)
        age[idx] += 1
        die = (en[idx] < 0) | (u[3, idx] < 0.03 + 0.25 * np.clip((age[idx] - 12) / 10, 0, 1))
        dead = idx[die]; alive[dead] = False; deaths = len(dead)
        # criar: hace falta reserva, y un cuerpo grande tarda más en criar
        ok = ~die & (age[idx] >= 2) & (en[idx] > 0.7) & (u[4, idx] < 0.62 * (gi[:, 0] / 18) ** -0.25)
        par = idx[ok]; free = np.flatnonzero(~alive)[: len(par)]; par = par[: len(free)]
        births = len(par)
        if births:
            c = g[par].copy(); m = mut[free]
            c[:, :4] *= np.exp(m[:, :4] * MUT[:4])
            c[:, 4:] = np.clip(c[:, 4:] + m[:, 4:] * MUT[4:], 0, 1)
            g[free] = c; state["fid"][free] = state["fid"][par]; x[free] = x[par]; y[free] = y[par]; age[free] = 0
            en[par] -= 0.45; en[free] = 0.4; alive[free] = True
    return births, deaths


def start(seed, land, cap, rules):
    rng = rng_for(seed, 0)
    ys, xs = np.nonzero(land["land"] & (land["elev"] > 0.1))
    k = np.argmin(xs + 0.6 * np.abs(ys - H * 0.6))      # llegan por la costa oeste
    n = rules.founders
    near = np.argsort((xs - xs[k]) ** 2 + (ys - ys[k]) ** 2, kind="stable")[:n]   # uno por celda
    s = dict(alive=np.zeros(CAP, bool), g=np.tile(ANCESTOR, (CAP, 1)), x=np.full(CAP, xs[k]),
             y=np.full(CAP, ys[k]), age=np.zeros(CAP, int), en=np.full(CAP, 0.6), food=cap.copy(),
             fid=np.arange(CAP))                # fid = fundador del que desciende; solo se observa, no influye
    s["alive"][:n] = True; s["x"][:n] = xs[near]; s["y"][:n] = ys[near]
    m = rng.standard_normal((n, len(GENES)))
    s["g"][:n, :4] *= np.exp(m[:, :4] * MUT[:4]); s["g"][:n, 4:] = np.clip(s["g"][:n, 4:] + m[:, 4:] * MUT[4:], 0, 1)
    s["age"][:n] = rng.integers(2, 8, n)
    return s


def run(seed, rules, years, every=10):
    """Devuelve registro anual (lista de dicts) y fotos cada `every` años."""
    land = make_land(seed); cap = carrying(land, rules)
    s = start(seed, land, cap, rules)
    log, snaps = [], []
    for yr in range(years + 1):
        b = d = 0
        if yr: b, d = step(s, land, cap, rules, seed, yr)
        a = np.flatnonzero(s["alive"]); g = s["g"][a]
        row = dict(year=yr, pop=len(a), births=b, deaths=d,
                   cells=int(len(np.unique(s["y"][a] * W + s["x"][a]))))
        if len(a):
            row |= {n: round(float(v), 4) for n, v in zip(GENES, np.median(g, 0))}
            row["reach"] = round(float(np.median(reach(g))), 4)
            row["reach_max"] = round(float(reach(g).max()), 4)
        log.append(row)
        if yr % every == 0:
            snaps.append(dict(year=yr, x=s["x"][a].astype("i2"), y=s["y"][a].astype("i2"), g=g.astype("f4"), f=s["fid"][a].astype("i2")))
        if not len(a): break
    return land, log, snaps
