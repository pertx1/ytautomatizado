"""Animal dibujado solo con sus genes: masa, pata, grosor, cuello, pelaje, color y manchas."""
import math, random
import numpy as np, skia
from sim.world import body_len, body_h

INK = skia.Color(38, 30, 40)
RAMP = np.array([[236, 196, 120], [226, 150, 84], [196, 96, 66], [150, 82, 92], [104, 92, 128]], float)


def pigment(h):
    x = np.clip(h, 0, 1) * (len(RAMP) - 1); i = min(int(x), len(RAMP) - 2)
    return RAMP[i] + (RAMP[i + 1] - RAMP[i]) * (x - i)


def col(c, k=1.0, a=255):
    return skia.Color(*[int(np.clip(v * k, 0, 255)) for v in c], a)


def blob(x, y, rx, ry, rot=0):
    p = skia.Path(); p.addOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry))
    m = skia.Matrix(); m.setRotate(rot); m.postTranslate(x, y); p.transform(m); return p


def taper(x0, y0, w0, x1, y1, w1, bend=0.0):
    dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / d, dx / d
    mx, my, mw = (x0 + x1) / 2 + nx * bend, (y0 + y1) / 2 + ny * bend, (w0 + w1) / 2
    p = skia.Path(); p.moveTo(x0 + nx * w0, y0 + ny * w0)
    p.quadTo(mx + nx * mw, my + ny * mw, x1 + nx * w1, y1 + ny * w1)
    p.lineTo(x1 - nx * w1, y1 - ny * w1)
    p.quadTo(mx - nx * mw, my - ny * mw, x0 - nx * w0, y0 - ny * w0); p.close(); return p


def union(*ps):
    b = skia.OpBuilder()
    for p in ps: b.add(p, skia.PathOp.kUnion_PathOp)
    return b.resolve()


def draw(c, g, cx, ground, ppm, t=0.0, walk=0.0, flip=False, detail=True, neck=62, tilt=None, ghost=None):
    """cx, ground en píxeles; ppm = píxeles por metro (misma escala = tamaños comparables)."""
    M, L, T, N, fur, hue, spots = [float(v) for v in g]
    B, Hb = body_len(M), body_h(M); base = pigment(hue)
    lw = max(1.1, 0.011 * ppm) if detail else max(1.0, 0.012 * ppm)
    P = lambda color, stroke=0: skia.Paint(AntiAlias=True, Color=color, Style=skia.Paint.kStroke_Style if stroke
                                           else skia.Paint.kFill_Style, StrokeWidth=stroke / ppm if stroke else 0,
                                           StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if ghost is not None:                           # silueta: mismo dibujo en un solo color
        q = skia.Paint(); q.setColorFilter(skia.ColorFilters.Blend(ghost, skia.BlendMode.kSrcIn)); c.saveLayer(None, q)
        x = draw(c, g, cx, ground, ppm, t, walk, flip, False, neck, tilt); c.restore(); return x
    c.save(); c.translate(cx, ground); c.scale(-ppm if flip else ppm, ppm)
    bob = 0.012 * B * math.sin(2 * t * 7) * walk + 0.008 * B * math.sin(t * 2.2)
    by = -(L + Hb * 0.40) + bob                      # centro del cuerpo
    r = T * 0.62
    rnd_ = lambda paint, q=.10: (paint.setPathEffect(skia.CornerPathEffect.Make(Hb * q)), paint)[1]
    def legpath(x, ph):
        sw = math.sin(t * 7 + ph) * 0.28 * L * walk; lift = max(0, math.cos(t * 7 + ph)) * 0.08 * L * walk
        fx = x + sw; p = union(taper(x, by, max(r * 1.9, Hb * .13), fx - 0.02 * L, -L * 0.42 - lift, r * 1.05, 0.05 * L),
                               taper(fx - 0.02 * L, -L * 0.44 - lift, r * 1.05, fx, -r * .7 - lift, r * 0.95),
                               blob(fx + r * .35, -r * .62 - lift, r * 1.45, r * .72))
        return p
    def leg(x, ph, k):
        p = legpath(x, ph); c.drawPath(p, rnd_(P(col(base, k)))); c.drawPath(p, rnd_(P(INK, lw)))
    leg(-B * .27, math.pi, .62); leg(B * .30, 0, .62)
    # cola
    sway = 0.10 * math.sin(t * 2.6)
    tail = taper(-B * .44, by - Hb * .1, Hb * .10, -B * (.62 + .1 * sway), by + Hb * (.30 + sway), Hb * .05, -Hb * .12)
    c.drawPath(tail, P(col(base, .8))); c.drawPath(tail, P(INK, lw))
    # silueta: cuerpo + cuello + cabeza
    hs = B * .20; ang = math.radians(neck + 3 * math.sin(t * 1.7))
    if tilt is None: tilt = np.interp(neck, [-60, 0, 62, 90], [48, 26, 0, -14])       # la cabeza acompaña al cuello
    nx0, ny0 = B * .34, by - Hb * .12; nl = N * .9 + Hb * .25
    hx, hy = nx0 + math.cos(ang) * nl + hs * .2, ny0 - math.sin(ang) * nl
    torso = union(blob(-B * .12, by, B * .37, Hb * .50, -2), blob(B * .20, by - Hb * .02, B * .29, Hb * .47, 4))
    neckp = taper(nx0 - B * .03, ny0 + Hb * .12, Hb * .36, hx - hs * .1, hy, hs * .50, -N * .06)
    head = union(blob(hx, hy, hs * .72, hs * .60, 8), taper(hx + hs * .2, hy + hs * .06, hs * .50, hx + hs * 1.0, hy + hs * .24, hs * .33))
    head = union(head, blob(hx + hs * 1.02, hy + hs * .24, hs * .30, hs * .33))
    mt = skia.Matrix(); mt.setRotate(float(tilt), hx, hy); head.transform(mt)
    ear = lambda dx: blob(hx - hs * (.52 + dx), hy - hs * .72, hs * .24, hs * .50, -34)
    e2 = ear(-.32); e2.transform(mt); c.drawPath(e2, P(col(base, .66))); c.drawPath(e2, P(INK, lw))
    sil = union(torso, neckp, head, legpath(-B * .36, 0), legpath(B * .22, math.pi))
    p = rnd_(P(col(base))); p.setShader(skia.GradientShader.MakeLinear([(0, by - Hb * .6 - N * .4), (0, by + Hb * .9)],
          [col(base * .93 + 14), col(base, .84)])); c.drawPath(sil, p)
    c.save(); c.clipPath(union(torso, neckp), True)
    c.drawPath(blob(-B * .06, by + Hb * .54, B * .22, Hb * .22), P(col(base * .35 + 165, 1, 170)))      # vientre claro
    rnd = random.Random(int(hue * 1e4))
    for i in range(int(4 + 26 * spots)):
        sx, sy = rnd.uniform(-.46, .40) * B, by + rnd.uniform(-.48, .12) * Hb; s = Hb * rnd.uniform(.035, .10)
        c.drawPath(blob(sx, sy, s * 1.3, s, rnd.uniform(-30, 30)), P(col(base, .62, 190)))
    if detail:
        for i in range(int(60 + 260 * fur)):                          # pelo: más trazos cuanto más pelaje
            sx, sy = rnd.uniform(-.5, .5) * B, by + rnd.uniform(-.5, .45) * Hb; l = Hb * (.05 + .13 * fur)
            c.drawLine(sx, sy, sx - l, sy + l * .45, P(col(base, .55, 70), .0045 * ppm))
        q = P(col(base, .4, 70)); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, Hb * .07))
        c.drawPath(blob(-B * .05, by + Hb * .55, B * .5, Hb * .16), q)
    c.restore(); c.drawPath(sil, rnd_(P(INK, lw)))
    c.save(); c.rotate(float(tilt), hx, hy)
    e1 = ear(0); c.drawPath(e1, P(col(base, .95))); c.drawPath(e1, P(INK, lw))
    blink = (t % 3.7) < .12
    ex, ey, er = hx + hs * .22, hy - hs * .10, hs * .155
    if blink: c.drawLine(ex - er, ey, ex + er, ey, P(INK, lw))
    else:
        c.drawCircle(ex, ey, er, P(INK)); c.drawCircle(ex + er * .3, ey - er * .35, er * .36, P(skia.ColorWHITE))
    c.drawPath(blob(hx + hs * 1.22, hy + hs * .12, hs * .10, hs * .08), P(INK))
    m = skia.Path(); m.moveTo(hx + hs * 1.2, hy + hs * .38); m.quadTo(hx + hs * .95, hy + hs * .50, hx + hs * .72, hy + hs * .38); c.drawPath(m, P(INK, lw * .8))
    c.restore(); c.restore()
    return cx + (-1 if flip else 1) * hx * ppm, ground + (hy - hs * 1.1) * ppm      # punto sobre la cabeza
