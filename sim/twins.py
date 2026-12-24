"""Simula la pareja de mundos de un vídeo: python -m sim.twins videos/fase1"""
import json, sys, csv
from dataclasses import asdict, fields
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from .world import Rules, run


def load(folder):
    c = json.loads((Path(folder) / "config.json").read_text())
    return c, Rules(**c["world_a"]), Rules(**c["world_b"])


def changed(a, b):
    return [f.name for f in fields(Rules) if getattr(a, f.name) != getattr(b, f.name)]


def check_one_rule(a, b):
    d = changed(a, b)
    if len(d) != 1:
        raise ValueError(f"Entre A y B debe cambiar exactamente una regla; cambian {d}")
    return d[0]


def _job(a):
    return run(*a)


def main(folder):
    folder = Path(folder); c, A, B = load(folder); rule = check_one_rule(A, B)
    with Pool(2) as p:
        res = p.map(_job, [(c["seed"], A, c["years"]), (c["seed"], B, c["years"])])
    out = folder / "data"; out.mkdir(exist_ok=True)
    assert all(np.array_equal(res[0][0][k], res[1][0][k]) for k in res[0][0]), "terreno distinto"
    np.savez_compressed(out / "land.npz", **res[0][0])
    for n, (_, log, snaps) in zip("ab", res):
        keys = max((list(r) for r in log), key=len)
        with open(out / f"log_{n}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(log)
        np.savez_compressed(out / f"snaps_{n}.npz", years=[s["year"] for s in snaps],
                            count=[len(s["x"]) for s in snaps],
                            **{k: np.concatenate([s[k] for s in snaps]) for k in "xygf"})
        print(n, log[-1])
    print("regla que cambia:", rule)


if __name__ == "__main__":
    main(sys.argv[1])
