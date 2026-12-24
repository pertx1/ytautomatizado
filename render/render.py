"""Render por escenas, reanudable.  python -m render.render videos/fase1 [escena ...] [--force]
          fotograma suelto:        python -m render.render videos/fase1 --still 12.5 out/x.png"""
import importlib, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
import skia


def film(folder): return importlib.import_module(folder.strip("/").replace("/", ".") + ".film")


def still(m, t, path):
    s = skia.Surface(m.VW, m.VH); m.draw(s.getCanvas(), t); s.makeImageSnapshot().save(path)


def chunk(a):
    folder, name, f0, f1, dst = a; m = film(folder); tmp = dst.with_suffix(".part.mp4"); t0 = time.time()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{m.VW}x{m.VH}", "-r", str(m.FPS), "-i", "-",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1",
                          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-g", "30", str(tmp)], stdin=subprocess.PIPE)
    s = skia.Surface(m.VW, m.VH); c = s.getCanvas()
    for f in range(f0, f1):
        m.draw(c, f / m.FPS); p.stdin.write(s.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); assert p.wait() == 0; tmp.rename(dst); return name, f1 - f0, time.time() - t0


def main(folder, only, force):
    m = film(folder); out = Path("out") / Path(folder).name; out.mkdir(parents=True, exist_ok=True); jobs, files = [], []
    for n, a, b in m.SCENES:
        f0, f1 = round(a * m.FPS), round(b * m.FPS)
        for i, s in enumerate(range(f0, f1, 45)):                       # trozos cortos: si se corta, se pierde poco
            d = out / f"{n}_{i:02d}.mp4"; files.append(d)
            if (n in only or not only) and (force or not d.exists()): jobs.append((folder, n, s, min(s + 45, f1), d))
    t0 = time.time()
    with Pool(4) as p:
        n = sum(r[1] for r in p.imap_unordered(chunk, jobs, chunksize=1))
    if n: print(f"{n} fotogramas en {time.time() - t0:.1f} s → {n / (time.time() - t0):.2f} fps")
    lst = out / "list.txt"; lst.write_text("".join(f"file '{f.name}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", str(lst), "-c", "copy", str(out / "video.mp4")], check=True)


if __name__ == "__main__":
    a = sys.argv[2:]
    if a and a[0] == "--still": still(film(sys.argv[1]), float(a[1]), a[2])
    else: main(sys.argv[1], [x for x in a if x[0] != "-"], "--force" in a)
