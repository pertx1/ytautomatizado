"""Estados finales de controles, rueda y otras islas, y comparación animal a animal A / A+0,001.  python -m sim.extra videos/gravedad"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from .story import SEEDS
from .world import Rules, make_land, run


def _job(a):
    k, seed, g, years, every = a; _, log, S = run(seed, Rules(gravity=g), years, every); return k, S, log


def main(folder):
    folder = Path(folder); J = [(f"c{g}", 1224, g, 2000, 2000) for g in (.998, .999, 1.001, 1.002, .498, .499, .501, .502)] + [(f"d{g}", 1224, g, 2000, 2000) for g in (.25, .75, 1.25, 1.5)] \
        + [(f"s{s}_{g}", s, g, 2000, 2000) for s in SEEDS for g in (1.0, .5)] + [(f"n{g}", 1224, g, 140, 1) for g in (1.0, 1.001)]
    out = {}
    with Pool(4) as p:
        for k, S, _ in p.imap_unordered(_job, J, chunksize=1):
            if k[0] == "n":
                out[k + "_c"] = np.array([len(s["x"]) for s in S])
                for v in "xyg": out[k + "_" + v] = np.concatenate([s[v] for s in S])
            else:
                for v in "xygf": out[k + "_" + v] = S[-1][v]
    for s in SEEDS:
        for n, v in make_land(s).items(): out[f"L{s}_{n}"] = v
    np.savez_compressed(folder / "data/extra.npz", **out); print(len(out))


if __name__ == "__main__": main(sys.argv[1])
