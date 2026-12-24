"""Voz del guion largo, frase a frase y en caché.  python -m audio.narrate videos/gravedad af_heart
Deja out/<v>/voice/*.wav y timeline.json (cuándo entra cada frase)."""
import hashlib, json, re, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, soundfile as sf
from .voice import ROOT, trim, words
from tools.guion import parse

GAP, PARA, SPEED = .42, 2.6, .96        # pausa entre frases, entre capítulos, y velocidad


def spoken(t):
    t = t.replace("seed number 1224", "seed number twelve twenty-four")
    return re.sub(r"\d[\d,]*", lambda m: words(int(m[0].rstrip(",").replace(",", ""))) + ("," if m[0].endswith(",") else ""), t)


def _init():
    global K
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    o = ort.SessionOptions(); o.intra_op_num_threads = 1
    K = Kokoro.from_session(ort.InferenceSession(str(ROOT / "models/kokoro-v1.0.onnx"), o), str(ROOT / "models/voices-v1.0.bin"))


def _one(a):
    text, voice, dst = a
    if not dst.exists():
        x, r = K.create(text, voice=voice, speed=SPEED, lang="en-us"); sf.write(dst, trim(x, r), r)
    return dst


def main(folder, voice, extra=None):
    S = parse(folder); out = Path("out") / Path(folder).name / "voice"; out.mkdir(parents=True, exist_ok=True); jobs, meta = [], []
    for ci, ((en, es), L) in enumerate(S):
        for li, (e, _) in enumerate(L):
            t = spoken(e); assert not re.search(r"\d", t), t
            h = hashlib.sha1(f"{t}{voice}{SPEED}".encode()).hexdigest()[:8]; jobs.append((t, voice, out / f"{ci + 1:02d}_{li + 1:02d}_{h}.wav")); meta.append((ci + 1, li + 1, e))
    with Pool(4, _init) as p: files = p.map(_one, jobs, chunksize=2)
    holds = json.loads((Path(folder) / "holds.json").read_text()) if (Path(folder) / "holds.json").exists() else {}
    t, tl = .6, []
    for i, ((c, l, e), f) in enumerate(zip(meta, files)):
        if l == 1 and c > 1: t += PARA - GAP
        d = sf.info(f).duration; tl.append(dict(id=f"{c}.{l}", start=round(t, 3), dur=round(d, 3), text=e, file=str(f))); t += d + GAP + holds.get(f"{c}.{l}", 0)
    (Path(folder) / "timeline.json").write_text(json.dumps(tl, indent=1)); print(f"{len(tl)} frases, fin {t / 60:.2f} min")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
