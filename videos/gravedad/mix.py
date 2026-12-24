"""Voz + música propia, distinta en cada capítulo, + efectos.  python -m videos.gravedad.mix"""
import json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt
from audio.mix import R, add, note
from .film import DUR, SCENES, TL

OUT = Path("out/gravedad")
HZ = lambda m: 440 * 2 ** ((m - 69) / 12)
D, Bm, G, A, Em, Fs = (50, 57, 62, 66), (47, 54, 59, 62), (43, 55, 59, 62), (45, 57, 61, 64), (40, 55, 59, 64), (42, 54, 57, 61)
# capítulo: acordes, segundos por nota, densidad, octava
MOOD = {1: ((Bm, G, D, A), .46, .55, 12), 2: ((D, G, D, A), .50, .45, 12), 3: ((D, A, Bm, G), .42, .60, 12), 4: ((Bm, G, Em, A), .55, .38, 0), 5: ((G, D, Em, A), .50, .48, 12), 6: ((Em, G, A, A), .60, .40, 0),
        7: ((D, Bm, G, A), .42, .55, 12), 8: ((Bm, Fs, G, Em), .60, .36, 0), 9: ((G, A, D, Bm), .46, .55, 12), 10: ((Em, A, D, G), .44, .55, 12), 11: ((G, D, Em, D), .62, .34, 0), 12: ((D, G, Bm, A), .50, .50, 12)}


def main():
    n = int(DUR * R); voice = np.zeros(n, "f4"); mus = np.zeros((n, 2), "f4"); fx = np.zeros((n, 2), "f4"); rng = np.random.default_rng(1224); S = {k: (a, b) for k, a, b in SCENES}; end = 0
    for l in TL:
        a, r = sf.read(l["file"]); a = resample_poly(a, R, r); i = int(l["start"] * R); assert i >= end and i + len(a) <= n, l["id"]; voice[i:i + len(a)] += a; end = i + len(a)
    for ch, (chords, st, dens, up) in MOOD.items():
        t0 = S[f"title{ch}"][0] if ch > 1 else 0; t1 = S[f"title{ch + 1}"][0] if ch < 12 else DUR; k = 0; t = t0; bar = st * 12
        while t < t1 - .5:
            C = chords[k % 4]
            for m in C: add(mus, note(HZ(m), min(bar * 1.35, t1 - t + 1.2), kind="pad"), t, .042)
            for q in range(12):
                x = t + q * st
                if x < t1 - .4 and rng.random() < (dens if q % 3 else min(1, dens + .3)): add(mus, note(HZ(C[1 + rng.integers(0, 3)] + up + 12 * (rng.random() < .3)), 1.7), x, .038 * (1.2 if q % 3 == 0 else 1), rng.uniform(-.6, .6))
            t += bar; k += 1
    def band(d, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=R, output="sos"), rng.standard_normal(int(d * R)))
    def swish(t, d=.6, g=.055): x = band(d, 500, 3200); add(fx, x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 2, t, g)
    def sea(k, g=.05):
        a, b = S[k]; x = band(b - a + .4, 180, 1400); t = np.arange(len(x)) / R; e = (.35 + .65 * np.sin(np.pi * t / 5.2) ** 2) * np.minimum(1, np.minimum(t / .8, (t[-1] - t) / .8)); add(fx, x * e, a, g)
    def pop(k, u, f=523, g=.045, p=0.): add(fx, note(f, .9) + .6 * note(f * 1.5, .9), S[k][0] + u, g, p)
    def thud(t, p): add(fx, note(95, .5) + .5 * note(180, .5), t, .26, p)
    for c in range(2, 13): t = S[f"title{c}"][0]; swish(t - .1, .8, .05); [add(fx, note(HZ(m), 2.2), t + .25 + i * .12, .06, (i - 1) * .4) for i, m in enumerate((74, 78, 81))]
    for k in ("s1_1", "s3_1", "s3_2", "s10_4", "s12_1", "s12_3"): sea(k)
    a, b = S["s1_2"]; swish(a, 2.4, .06); pop("s1_2", b - a - 2, 587, .06, .5); pop("s2_3", 4.4, 587, .06, .5); t = S["s2_3"][0] + 6.35; thud(t + (4.8 / 9.81) ** .5, -.6); thud(t + (4.8 / 4.905) ** .5, .6)
    for k, L in {"s2_4": (2.9,), "s3_1": (4.3, 7.3), "s3_4": (3.7, 5.4), "s3_6": (2.4, 4.8, S["s3_6"][1] - S["s3_6"][0] - 3.6), "s6_2": (.6, 4.6), "s6_4": (.5, 2.6), "s7_2": (2, 4.2), "s7_3": (1.9, 3.9, 6.2), "s8_4": (4.4, 6.1, 7.2, 8.4), "s8_8": (1.7, 3.6), "s10_2": (.7, 3.8, 7.0), "s10_3": (1.6, 5.2)}.items():
        for i, u in enumerate(L): pop(k, u, (440, 523, 587, 659)[i], p=(-.4, .4, 0, .3)[i])
    thud(S["s6_3"][0] + .25, 0); thud(S["s10_4"][0] + .7, 0)
    env = uniform_filter1d(maximum_filter1d(np.abs(voice), int(.25 * R)), int(.35 * R)); duck = 1 - .55 * np.clip(env / .15, 0, 1)
    fade = np.minimum(1, np.minimum(np.arange(n) / (.4 * R), (n - np.arange(n)) / (2.5 * R)))[:, None]; mix = voice[:, None] * .9 + (mus * duck[:, None] + fx * (.5 + .5 * duck[:, None])) * fade
    sf.write(OUT / "raw.wav", mix / max(1, np.abs(mix).max()), R); f = "loudnorm=I=-14:TP=-1.5:LRA=11:"
    q = subprocess.run(["ffmpeg", "-i", str(OUT / "raw.wav"), "-af", f + "print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; j = json.loads(q[q.rindex("{"):])
    f += ":".join(f"measured_{a}={j['input_' + b]}" for a, b in (("I", "i"), ("TP", "tp"), ("LRA", "lra"), ("thresh", "thresh"))) + f":offset={j['target_offset']}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT / "raw.wav"), "-af", f, "-ar", str(R), str(OUT / "audio.wav")], check=True)
    q = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9); v = env > .05; print("voz dB", round(q(voice[v] * .9), 1), "música bajo la voz", round(q((mus * duck[:, None])[v]), 1), "música sola", round(q(mus[~v]), 1))


if __name__ == "__main__": main()
