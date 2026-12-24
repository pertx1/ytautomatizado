"""Hoja de contactos: python -m tools.contact videos/gravedad salida.png esc@frac ..."""
import sys
from multiprocessing import Pool
import skia
from PIL import Image
import numpy as np
from render.render import film
def f(a):
    m = film(a[0]); n, q = a[1].split("@"); s, e = next((x, y) for k, x, y in m.SCENES if k == n); su = skia.Surface(m.VW, m.VH); m.draw(su.getCanvas(), s + (e - s) * float(q))
    return Image.fromarray(su.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]).resize((640, 360), 3)
if __name__ == "__main__":
    J = [(sys.argv[1], a) for a in sys.argv[3:]]
    with Pool(4) as p: R = p.map(f, J, chunksize=1)
    im = Image.new("RGB", (1920, 360 * ((len(R) + 2) // 3)))
    for i, r in enumerate(R): im.paste(r, (640 * (i % 3), 360 * (i // 3)))
    im.save(sys.argv[2])
