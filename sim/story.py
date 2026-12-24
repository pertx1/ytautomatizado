"""Todas las cifras del vídeo largo → videos/<v>/facts.json.  python -m sim.story videos/gravedad
Los fundadores se numeran del 1 al 60."""
import csv, json, sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from .facts import SPLIT, kinds, snaps
from .twins import load
from .world import GENES, Rules, physiology, reach, run

SEEDS = [1225, 1226, 1227, 1228, 1229]


def fams(s, mask=None):
    f = s["f"] if mask is None else s["f"][mask]; u, c = np.unique(f, return_counts=True); o = np.argsort(-c)
    return {str(u[i] + 1): int(c[i]) for i in o}


def end(S):
    s = S[-1]; r = reach(s["g"]); t = r >= SPLIT
    return kinds(s["g"]) | dict(last_year=s["year"], families=fams(s), tall_families=fams(s, t), short_families=fams(s, ~t),
                                tallest=round(float(r.max()), 3) if len(r) else None)


def _job(a):
    seed, rules, years = a; _, log, S = run(seed, rules, years); S = [s for s in S if len(s["x"])]
    return dict(seed=seed, gravity=rules.gravity, survives=len(log) == years + 1 and log[-1]["pop"] > 0, end_year=log[-1]["year"], end_pop=log[-1]["pop"],
                births=sum(r["births"] for r in log)) | {"final": end(S)}


def world(folder, n, rules):
    S = snaps(folder, n); log = [{k: float(v) for k, v in r.items() if v} for r in csv.DictReader(open(folder / f"data/log_{n}.csv"))]
    pop = [int(r["pop"]) for r in log]; low = int(np.argmin(pop[:50])); nf = [len(np.unique(s["f"])) for s in S]
    seen = {}
    for s in S:
        for f in np.unique(s["f"]): seen[int(f) + 1] = s["year"]
    g0 = S[0]["g"]; first = lambda c: next((s["year"] for s in S if c(s)), None)
    typ = {}
    for k in ("tall", "short"):
        t = (reach(S[-1]["g"]) >= SPLIT) == (k == "tall"); g = np.median(S[-1]["g"][t], 0)
        cost = lambda G: float(physiology(g[None], replace(rules, gravity=G))[1][0])
        typ[k] = {a: round(float(v), 3) for a, v in zip(GENES, g)} | dict(cost_1g=round(cost(1.), 3), cost_half=round(cost(.5), 3), cost_0=round(cost(1e-9), 3),
                  gravity_share_1g=round(1 - cost(1e-9) / cost(1.), 3), saving_half=round(1 - cost(.5) / cost(1.), 3))
    return end(S) | dict(births=int(sum(r["births"] for r in log)), low_pop=pop[low], low_year=low, pop_max=max(pop), pop_max_year=int(np.argmax(pop)),
        east_year=first(lambda s: (s["x"] > 100).any()), families_by_year={str(s["year"]): c for s, c in zip(S, nf)},
        two_families_year=first(lambda s: len(np.unique(s["f"])) == 2), gap_year=first(lambda s: not ((reach(s["g"]) > .72) & (reach(s["g"]) < .85)).any()),
        family_last_seen={str(k): v for k, v in sorted(seen.items())}, typical=typ,
        timeline={str(y): kinds(S[y // 10]["g"]) | dict(families=fams(S[y // 10])) for y in (50, 100, 200, 300, 400, 500, 750, 1000, 1500, 2000)},
        founders={str(i + 1): {a: round(float(v), 3) for a, v in zip(GENES, g0[i])} | dict(reach=round(float(reach(g0[i:i + 1])[0]), 3)) for i in range(len(g0))})


def main(folder):
    folder = Path(folder); c, A, B = load(folder); Y = c["years"]; s0 = c["seed"]
    jobs = [("control", s0, g) for g in (.998, .999, 1.001, 1.002, .498, .499, .501, .502)] + [("dial", s0, g) for g in (.25, .75, 1.25, 1.5, 2.0)] \
         + [("seeds", s, g) for s in SEEDS for g in (A.gravity, B.gravity)]
    with Pool(4) as p: R = p.map(_job, [(s, replace(A, gravity=g), Y) for _, s, g in jobs], chunksize=1)
    f = dict(seed=s0, years=Y, founders=A.founders, gravity_b=B.gravity, a=world(folder, "a", A), b=world(folder, "b", B))
    for k in ("control", "dial", "seeds"): f[k] = [r for j, r in zip(jobs, R) if j[0] == k]
    (folder / "facts.json").write_text(json.dumps(f, indent=1))


if __name__ == "__main__": main(sys.argv[1])
