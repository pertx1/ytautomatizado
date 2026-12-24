"""Voz con Kokoro (gratis, local). python -m audio.voice videos/fase1 [voz ...]
Las cifras se rellenan desde facts.json; si falta una, falla."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).parents[1]
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + " hundred" + (" " + words(n % 100) if n % 100 else "")
    r = n % 1000
    return words(n // 1000) + " thousand" + ((" and " if r < 100 else " ") + words(r) if r else "")


def values(folder):
    f = json.loads((Path(folder) / "facts.json").read_text())
    seeds = f["other_seeds"]
    assert len(seeds) == 5 and all(s["b"]["tall"] > s["a"]["tall"] for s in seeds.values()), "la última frase no sería cierta"
    v = dict(founders=f["founders"], years=f["years"], tall_a=f["a"]["tall"], tall_b=f["b"]["tall"])
    return v | {k + "_words": words(n) for k, n in v.items()}


def lines(folder):
    s = json.loads((Path(folder) / "script.json").read_text()); v = values(folder)
    return s, [dict(id=l["id"], text=l["text"].format(**v), caption=l["caption"].format(**v)) for l in s["lines"]]


def trim(a, r):
    e = np.flatnonzero(np.abs(a) > 0.004); return a[max(0, e[0] - int(.02 * r)): e[-1] + int(.06 * r)]


def main(folder, voices):
    s, L = lines(folder); k = Kokoro(str(ROOT / "models/kokoro-v1.0.onnx"), str(ROOT / "models/voices-v1.0.bin"))
    out = ROOT / "out/voice"; out.mkdir(parents=True, exist_ok=True)
    for v in voices or [s["voice"]]:
        parts, info = [], []
        for l in L:
            a, r = k.create(l["text"], voice=v, speed=s["speed"], lang="en-gb" if v[0] == "b" else "en-us")
            a = trim(a, r); sf.write(out / f"{v}_{l['id']}.wav", a, r); parts += [a, np.zeros(int(.35 * r))]
            info.append(dict(l, dur=round(len(a) / r, 3)))
        full = np.concatenate(parts); sf.write(out / f"{v}_full.wav", full, r)
        (out / f"{v}.json").write_text(json.dumps(info, indent=1)); print(v, round(len(full) / r, 2), [i["dur"] for i in info])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
