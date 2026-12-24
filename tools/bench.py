"""Mide 300 fotogramas reales (del 292 al 592). python -m tools.bench videos/fase1"""
import sys, time, tempfile
from pathlib import Path
from multiprocessing import Pool
from render.render import chunk
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        J = [(sys.argv[1], "b", s, s + 25, Path(d) / f"{s}.mp4") for s in range(292, 592, 25)]
        t = time.time()
        with Pool(4) as p: n = sum(r[1] for r in p.imap_unordered(chunk, J, chunksize=1))
        t = time.time() - t; print(f"{n} fotogramas en {t:.1f} s = {n / t:.2f} fps; 14 min (25200) ≈ {25200 * t / n / 60:.0f} min")
