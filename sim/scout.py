"""Exploración de una regla antes de escribir el guion: rueda, otras islas y copias casi idénticas.
python -m sim.scout climate -20 -15 -10 -5 0 5 10 15 -- pares -10 10  → docs/exploracion_climate.json (se guardan TODAS las pruebas)"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from .facts import SPLIT
from .world import GENES, H, Rules, reach, run

SEEDS = (1225, 1226, 1227, 1228, 1229)


def brief(S, land):
    s = S[-1]; g = s["g"]; r = reach(g); t = r >= SPLIT; T = land["temp"][s["y"], s["x"]]; hi = land["elev"][s["y"], s["x"]] > .9
    med = lambda m, i: round(float(np.median(g[m, i])), 3) if m.sum() > 2 else None
    def fam(m): u, c = np.unique(s["f"][m] + 1, return_counts=True); o = np.argsort(-c)[:4]; return {str(u[i]): int(c[i]) for i in o}
    d = dict(pop=len(g), tall=int(t.sum()), short=int((~t).sum()), highland=int(hi.sum()), north=int((s["y"] < H / 2).sum()), tall_fam=fam(t), short_fam=fam(~t))
    for n, m in (("tall", t), ("short", ~t)): d[n + "_g"] = {k: med(m, i) for i, k in enumerate(GENES)} | {"reach": round(float(np.median(r[m])), 3) if m.sum() else None}
    d["fur_high"], d["fur_low"], d["fur"] = med(hi, 4), med(~hi, 4), med(hi | ~hi, 4); d["fur_temp_corr"] = round(float(np.corrcoef(g[:, 4], T)[0, 1]), 2); return d


def job(a):
    kind, seed, rule, v = a; land, log, S = run(seed, Rules(**{rule: v}), 2000); S = [s for s in S if len(s["x"])]; p = [r["pop"] for r in log]
    return dict(kind=kind, seed=seed, value=v, end_year=log[-1]["year"], end_pop=p[-1], low=min(p[:50]), low_year=int(np.argmin(p[:50])), births=sum(r["births"] for r in log),
                pop={str(y): p[y] for y in (20, 50, 100, 200, 500, 1000, 2000) if y < len(p)}, fur={str(s["year"]): round(float(np.median(s["g"][:, 4])), 3) for s in S if s["year"] in (0, 50, 100, 200, 500, 1000, 1500, 2000)}, final=brief(S, land))


if __name__ == "__main__":
    a = sys.argv[1:]; rule = a[0]; i = a.index("--"); dial = [float(v) for v in a[1:i]]; pair = [float(v) for v in a[i + 2:]]
    J = [("dial", 1224, rule, v) for v in dial] + [("seeds", s, rule, v) for s in SEEDS for v in [0.] + pair] + [("control", 1224, rule, b + e) for b in [0.] + pair for e in (-.02, -.01, .01, .02)]
    R = []
    with Pool(4) as p:
        for r in p.imap(job, J, chunksize=1):
            R.append(r); f = r["final"]; print(r["kind"], r["seed"], r["value"], "año", r["end_year"], "pob", r["end_pop"], "alto", f["tall"], f["tall_g"]["reach"], f["tall_g"]["mass"], f["tall_fam"], "bajo", f["short"], f["short_g"]["reach"], f["short_g"]["mass"], f["short_fam"], "monte", f["highland"], "pelo", f["fur"], "alto/bajo", f["fur_high"], f["fur_low"], "min", r["low"], flush=True)
    Path(f"docs/exploracion_{rule}.json").write_text(json.dumps(R, indent=1))
