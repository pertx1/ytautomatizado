"""Saca del registro todas las cifras que puede usar el guion → facts.json
python -m sim.facts videos/fase1 1225 1226 ...   (semillas extra = prueba de robustez)"""
import json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from .world import reach, run
from .twins import load

SPLIT = 0.8   # m: hueco vacío entre los dos tipos (ver histograma en facts.json)


def kinds(g):
    r = reach(g); t = r >= SPLIT
    return dict(pop=len(g), tall=int(t.sum()), short=int((~t).sum()),
                tall_reach=round(float(np.median(r[t])), 3) if t.any() else None,
                short_reach=round(float(np.median(r[~t])), 3) if (~t).any() else None)


def snaps(folder, n):
    z = np.load(Path(folder) / f"data/snaps_{n}.npz"); e = np.cumsum(z["count"]); d = {k: z[k] for k in z.files}
    return [dict(year=int(y), **{k: d[k][b - c:b] for k in "xygf" if k in d}) for y, c, b in zip(d["years"], d["count"], e)]


def _job(a):
    s, w, r, y = a
    return s, w, kinds(run(s, r, y)[2][-1]["g"])


def main(folder, extra):
    c, A, B = load(folder); f = dict(seed=c["seed"], years=c["years"], founders=A.founders, gravity_b=B.gravity)
    for n in "ab":
        S = snaps(folder, n); f[n] = kinds(S[-1]["g"])
        f[n]["tall_mean_last_500y"] = round(float(np.mean([kinds(s["g"])["tall"] for s in S[-50:]])), 1)
        f[n]["short_mean_last_500y"] = round(float(np.mean([kinds(s["g"])["short"] for s in S[-50:]])), 1)
        f[n]["histogram_reach"] = np.histogram(reach(S[-1]["g"]), np.arange(0, 1.75, .1))[0].tolist()
    if extra:
        with Pool(4) as p:
            r = p.map(_job, [(s, w, R, c["years"]) for s in extra for w, R in (("a", A), ("b", B))], chunksize=1)
        f["other_seeds"] = {str(s): {w: k for s2, w, k in r if s2 == s} for s in extra}
    else:
        old = Path(folder) / "facts.json"
        if old.exists(): f["other_seeds"] = json.loads(old.read_text()).get("other_seeds", {})
    (Path(folder) / "facts.json").write_text(json.dumps(f, indent=1)); print(json.dumps(f))


if __name__ == "__main__":
    main(sys.argv[1], [int(s) for s in sys.argv[2:]])
