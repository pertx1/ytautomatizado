"""Miniatura T1: la misma isla a los dos lados; World B tiene el doble de animales altos (1.026 / 484 = 2,1).
python -m videos.fase1.thumb"""
import numpy as np, skia
from PIL import Image
from render import atlas
from render.creature import draw as creature
from render.data import load
from render.text import text

CREAM, INK = skia.Color(255, 247, 226), skia.Color(30, 22, 36)


def main():
    land, A, B, f = load("videos/fase1"); assert round(f["b"]["tall"] / f["a"]["tall"]) == 2
    W, H = 3840, 2160; s = skia.Surface(W, H); c = s.getCanvas(); m = atlas.base_map(land, 21, f["seed"])
    for x0, cols in ((0, ((0, 120, 150, 70), (0, 44, 84, 165))), (W / 2, ((255, 60, 90, 130), (110, 10, 84, 185)))):
        c.save(); c.clipRect(skia.Rect.MakeXYWH(x0, 0, W / 2, H)); c.drawImage(m, x0 - 560, -110)
        p = skia.Paint(); p.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color(*k) for k in cols])); c.drawRect(skia.Rect.MakeXYWH(x0, 0, W / 2, H), p)
        g = skia.Paint(AntiAlias=True); g.setShader(skia.GradientShader.MakeRadial((x0 + W / 4 + 160, 1250), 1150, [skia.Color(255, 240, 200, 85), skia.Color(255, 240, 200, 0)])); c.drawRect(skia.Rect.MakeXYWH(x0, 0, W / 2, H), g)
        c.restore()
    def animal(g, x, y, ppm, t, flip=False):
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(20, 10, 30, 120)); c.drawOval(skia.Rect.MakeXYWH(x - ppm * .42, y - 45, ppm * .84, 95), sh)
        l = skia.Paint(); l.setImageFilter(skia.ImageFilters.DropShadow(0, 0, 9, 9, CREAM)); c.saveLayer(None, l); creature(c, g, x, y, ppm, t, flip=flip); c.restore()
    ga, gb = A.typical(True), B.typical(True); g2 = B.S[-1]["g"]; r = g2[(np.abs(g2[:, 5] - .15) < .05) & (g2[:, 1] > .5)]; g2 = r[np.argmin(np.abs(r - np.median(r, 0)).sum(1))]
    k = 1090                                     # misma escala para los tres
    animal(ga, 900, 2040, k, 1.0)
    animal(g2, 3215, 2040, k, 2.0); animal(gb, 2385, 2040, k, 1.3)
    c.drawRect(skia.Rect.MakeXYWH(W / 2 - 16, 0, 32, H), skia.Paint(Color=CREAM))
    text(c, "1 G", 120, 560, "black", 620, CREAM, outline=(INK, 60)); text(c, "½ G", W - 120, 560, "black", 620, CREAM, "r", outline=(INK, 60))
    s.makeImageSnapshot().save("out/fase1/T1_4k.png"); im = Image.open("out/fase1/T1_4k.png").convert("RGB")
    im.save("out/fase1/T1_4k.jpg", quality=88); im.resize((168, 94), Image.LANCZOS).save("out/fase1/T1_168x94.png"); im.resize((1280, 720), Image.LANCZOS).save("out/fase1/T1_prev.png")


if __name__ == "__main__": main()
