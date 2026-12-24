"""Miniatura: misma isla, 1 G y ½ G. Dos altos contra cuatro (484 y 1.026: 2,1 veces más).  python -m videos.gravedad.thumb"""
import skia
from PIL import Image
from render.creature import draw as creature
from render.stage import backdrop
from render.text import text
from .film import CREAM, INK, P, R, data


def main():
    _, A, B, f, *_ = data(); assert round(f["b"]["tall"] / f["a"]["tall"]) == 2
    W, H = 3840, 2160; s = skia.Surface(W, H); c = s.getCanvas(); im, G = backdrop("forest", 480); a, b = A.typical(True), B.typical(True)
    def animal(g, x, y, k, t, flip=False):
        c.drawOval(R(x - k * .42, y - 45, k * .84, 95), P(INK, .4)); l = skia.Paint(); l.setImageFilter(skia.ImageFilters.DropShadow(0, 0, 10, 10, CREAM)); c.saveLayer(None, l); creature(c, g, x, y, k, t, flip=flip); c.restore()
    for x0, cols, L in ((0, ((10, 60, 110, 120), (0, 40, 70, 150)), ((a, 1380, 1790, 760), (a, 640, 2050, 1060))), (W / 2, ((255, 90, 80, 150), (150, 20, 90, 170)), ((b, 2250, 1700, 690), (b, 3500, 1720, 690), (b, 2560, 1870, 820), (b, 3080, 2070, 1010)))):
        c.save(); c.clipRect(R(x0, 0, W / 2, H)); c.drawImageRect(im, R(x0 - 900, -150, im.width() * 2.2, im.height() * 2.2), skia.SamplingOptions(skia.FilterMode.kLinear))
        p = skia.Paint(); p.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color(*k) for k in cols])); c.drawRect(R(x0, 0, W / 2, H), p)
        for i, (g, x, y, k) in enumerate(L): animal(g, x, y, k, 1 + i * .15)
        c.restore()
    c.drawRect(R(W / 2 - 16, 0, 32, H), P(CREAM)); text(c, "1 G", 110, 530, "black", 600, CREAM, outline=(INK, 60)); text(c, "½ G", W - 110, 530, "black", 600, CREAM, "r", outline=(INK, 60))
    o = "out/gravedad/"; s.makeImageSnapshot().save(o + "mini_4k.png"); im = Image.open(o + "mini_4k.png").convert("RGB"); im.save(o + "mini_4k.jpg", quality=88); im.resize((168, 94), 1).save(o + "mini_168x94.png")
    q = Image.new("RGB", (1280, 720 + 110), (15, 15, 15)); q.paste(im.resize((1280, 720), 1), (0, 0)); q.paste(im.resize((168, 94), 1), (20, 728)); q.save(o + "mini_prev.png")


if __name__ == "__main__": main()
