"""Lee los registros y los prepara para dibujar. No inventa nada: solo suaviza en el tiempo."""
import json
from functools import lru_cache
import numpy as np
from sim.world import W, H, reach
from sim.facts import snaps, SPLIT, kinds


class World:
    def __init__(self, folder, n, land):
        self.S = snaps(folder, n); self.n = len(self.S); self.kinds = [kinds(s["g"]) for s in self.S]
        self.grid = np.zeros((self.n, 2, H, W), "f4")
        for i, s in enumerate(self.S):
            t = (reach(s["g"]) >= SPLIT).astype(int); np.add.at(self.grid[i], (t, s["y"], s["x"]), 1)
        self.sites = sites(land)
        # por zona: cuántos altos/bajos cerca, y sus genes medianos
        k = len(self.sites); self.near = np.zeros((self.n, k, 2)); self.genes = np.full((self.n, k, 2, 7), np.nan)
        for i, s in enumerate(self.S):
            t = reach(s["g"]) >= SPLIT
            d = np.hypot(s["x"][:, None] - self.sites[None, :, 0], s["y"][:, None] - self.sites[None, :, 1]) < 8
            for j in range(k):
                for q in (0, 1):
                    m = d[:, j] & (t == q); self.near[i, j, q] = m.sum()
                    if m.sum() > 2: self.genes[i, j, q] = np.median(s["g"][m], 0)

    def counts(self, f, span):
        a, b = max(0, int(f - span)), min(self.n - 1, int(f + span)); return self.grid[a:b + 1].mean(0)

    def site(self, f, j, span=6):
        span = min(span, f)                      # nunca mirar años que aún no han pasado en el año 0
        a, b = max(0, int(f - span)), min(self.n - 1, int(f + span))
        n = self.near[a:b + 1, j].mean(0); q = int(n[1] >= n[0]); g = self.genes[a:b + 1, j, q]
        g = g[~np.isnan(g[:, 0])]
        return (n[q], g.mean(0)) if len(g) else (0, None)

    def typical(self, tall):
        """El animal REAL más parecido a la mediana de su tipo en el último año."""
        g = self.S[-1]["g"]; g = g[(reach(g) >= SPLIT) == tall]
        return g[np.argmin((((g - np.median(g, 0)) / g.std(0)) ** 2).sum(1))]

    def tall_at(self, year):
        i = min(year / 10, self.n - 1); a = int(i); b = min(a + 1, self.n - 1)
        return round(self.kinds[a]["tall"] + (i - a) * (self.kinds[b]["tall"] - self.kinds[a]["tall"]))


def sites(land, k=11):
    ys, xs = np.nonzero(land["land"] & (land["elev"] < 1.35)); p = np.c_[xs, ys].astype(float)
    from scipy.ndimage import distance_transform_edt
    d = distance_transform_edt(np.pad(land["land"], 1))[1:-1, 1:-1][ys, xs]; p = p[d > 5]
    out = [p[np.argmin(p[:, 0])]]
    while len(out) < k:
        out.append(p[np.argmax(np.min([np.hypot(*(p - o).T) for o in out], 0))])
    return np.array(out)


@lru_cache(None)
def load(folder):
    land = dict(np.load(f"{folder}/data/land.npz"))
    return land, World(folder, "a", land), World(folder, "b", land), json.load(open(f"{folder}/facts.json"))
