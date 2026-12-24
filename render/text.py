"""Texto con cifras alineadas (la fuente trae por defecto cifras antiguas)."""
from functools import lru_cache
from pathlib import Path
import skia
from fontTools.ttLib import TTFont

D = Path(__file__).parents[1] / "assets/fonts"
FILES = dict(black="AlegreyaSans-Black.ttf", bold="AlegreyaSans-Bold.ttf", med="AlegreyaSans-Medium.ttf", ital="Alegreya-Italic.ttf")


@lru_cache(None)
def face(k):
    tf = TTFont(D / FILES[k]); gs = tf["GSUB"].table; cmap = tf.getBestCmap(); name = {c: cmap[ord(c)] for c in "0123456789"}
    for tag in ("lnum", "tnum"):
        for fr in gs.FeatureList.FeatureRecord:
            if fr.FeatureTag != tag: continue
            for i in fr.Feature.LookupListIndex:
                for st in gs.LookupList.Lookup[i].SubTable:
                    m = getattr(getattr(st, "ExtSubTable", st), "mapping", {})
                    name = {c: m.get(n, n) for c, n in name.items()}
            break
    return skia.Typeface.MakeFromFile(str(D / FILES[k])), {c: tf.getGlyphID(n) for c, n in name.items()}


def glyphs(s, k, size, track):
    tf, dig = face(k); f = skia.Font(tf, size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias)
    ids = [dig.get(ch, g) for ch, g in zip(s, f.textToGlyphs(s))]
    xs, x = [], 0.0
    for ch, w in zip(s, f.getWidths(ids)): xs.append(x); x += w + (track + (.06 if ch == ' ' else 0)) * size
    return f, ids, xs, x - track * size


def width(s, k, size, track=0.0): return glyphs(s, k, size, track)[3]


def text(c, s, x, y, k, size, color, align="l", alpha=1.0, track=0.0, outline=None):
    if not s or alpha <= 0: return 0
    f, ids, xs, w = glyphs(s, k, size, track); x -= {"l": 0, "c": w / 2, "r": w}[align]
    b = skia.TextBlobBuilder(); b.allocRunPosH(f, ids, xs, 0); blob = b.make()
    if outline:
        p = skia.Paint(AntiAlias=True, Color=outline[0], Style=skia.Paint.kStroke_Style, StrokeWidth=outline[1], StrokeJoin=skia.Paint.kRound_Join)
        p.setAlphaf(alpha); c.drawTextBlob(blob, x, y, p)
    p = skia.Paint(AntiAlias=True, Color=color); p.setAlphaf(alpha); c.drawTextBlob(blob, x, y, p); return w
