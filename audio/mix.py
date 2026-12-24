"""Mezcla: voz + música y efectos sintetizados aquí mismo (sin muestras ajenas). python -m audio.mix videos/fase1"""
import importlib, json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d

R = 48000


def note(f, d, a=.005, kind="pluck"):
    t = np.arange(int(d * R)) / R
    if kind == "pluck": return (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-6 * t) + .12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-22 * t)) * np.exp(-2.6 * t) * np.minimum(1, t / a)
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.0
    return sum(np.sin(2 * np.pi * f * k * t) for k in (.997, 1, 1.003)) / 3 * e


def add(buf, x, t, g, pan=0.0):
    i = int(t * R); x = x[: max(0, len(buf) - i)]; buf[i:i + len(x), 0] += x * g * (1 - pan) ** .5; buf[i:i + len(x), 1] += x * g * (1 + pan) ** .5


def main(folder):
    m = importlib.import_module(folder.strip("/").replace("/", ".") + ".film"); s = json.loads((Path(folder) / "script.json").read_text())
    n = int(m.DUR * R); voice = np.zeros(n); music = np.zeros((n, 2)); fx = np.zeros((n, 2)); rng = np.random.default_rng(1224); end = 0
    for l in s["lines"]:
        a, r = sf.read(f"out/voice/{s['voice']}_{l['id']}.wav"); a = resample_poly(a, R, r); i = int(m.START[l["id"]] * R)
        assert i >= end, f"{l['id']} pisa la frase anterior"; assert i + len(a) <= n, "la voz no cabe"
        voice[i:i + len(a)] += a; end = i + len(a); print(l["id"], round(i / R, 2), "→", round(end / R, 2))
    chords = [(146.8, 220, 293.7, 370), (123.5, 185, 246.9, 293.7), (98, 196, 246.9, 293.7), (110, 220, 277.2, 329.6)]
    for b in range(9):
        for f in chords[b % 4]: add(music, note(f, 5.4, kind="pad"), b * 3.75 - (0 if b == 0 else .8), .05)
    pent = [293.7, 329.6, 370, 440, 493.9, 587.3, 659.3, 740]
    for k in range(int(m.DUR / .46875)):
        t = k * .46875; busy = 9.9 < t < 14.6
        if rng.random() < (.9 if busy else .42): add(music, note(pent[rng.integers(0, 8)], 1.6), t, .055 if busy else .04, rng.uniform(-.6, .6))
    def swish(t, d, g):
        x = rng.standard_normal(int(d * R)); x = sosfilt(butter(2, [500, 3200], "band", fs=R, output="sos"), x); add(fx, x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 2, t, g)
    def thud(t, pan): add(fx, note(95, .5) + .5 * note(180, .5), t, .30, pan)
    swish(1.05, .9, .10); swish(15.65, .6, .10); swish(26.0, .6, .10); swish(19.5, .5, .06)
    fl = 5.65 + 2.15; add(fx, note(587, 1) + note(880, 1), fl, .06, .5); thud(fl + (2 * 2.4 / 9.81) ** .5, -.6); thud(fl + (2 * 2.4 / 4.905) ** .5, .6)
    for t, p in ((22.3, -.5), (24.5, .5)): add(fx, note(440, 1.4) + note(659.3, 1.4), t, .06, p)
    env = uniform_filter1d(maximum_filter1d(np.abs(voice), int(.25 * R)), int(.2 * R)); duck = 1 - .5 * np.clip(env / .15, 0, 1)
    fade = np.minimum(1, np.minimum(np.arange(n) / (.4 * R), (n - np.arange(n)) / (.7 * R)))[:, None]
    mix = voice[:, None] * .9 + (music * duck[:, None] * 1.0 + fx) * fade
    out = Path("out") / Path(folder).name; out.mkdir(parents=True, exist_ok=True); sf.write(out / "raw.wav", mix / max(1, np.abs(mix).max()), R)
    q = subprocess.run(["ffmpeg", "-i", str(out / "raw.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(q[q.rindex("{"):]); af = "loudnorm=I=-14:TP=-1.5:LRA=11:" + ":".join(f"measured_{a}={j['input_' + b]}" for a, b in (("I", "i"), ("TP", "tp"), ("LRA", "lra"), ("thresh", "thresh"))) + f":offset={j['target_offset']}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "raw.wav"), "-af", af, "-ar", str(R), str(out / "audio.wav")], check=True)


if __name__ == "__main__": main(sys.argv[1])
