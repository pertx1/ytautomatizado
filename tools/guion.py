"""script.txt + claims.py → guion bilingüe con cifras puestas.  python -m tools.guion videos/gravedad"""
import importlib, re, sys
from pathlib import Path


def parse(folder):
    v = importlib.import_module(folder.strip("/").replace("/", ".") + ".claims").values(); out = []; pend = None
    for ln in (Path(folder) / "script.txt").read_text().splitlines():
        if not ln.strip(): continue
        if ln[0] == "#": out.append((ln[2:].split(" | "), [])); assert pend is None; continue
        assert not re.search(r"\d", re.sub(r"\{\w+\}", "", ln)), f"cifra escrita a mano: {ln}"
        if pend is None: pend = ln
        else:
            assert sorted(re.findall(r"\{\w+\}", pend)) == sorted(re.findall(r"\{\w+\}", ln)), f"cifras distintas: {pend}"
            fmt = lambda s, sep: re.sub(r"\{(\w+)\}", lambda m: str(v[m[1]]) if m[1] == "seed" else f"{v[m[1]]:,}".replace(",", sep), s)
            out[-1][1].append((fmt(pend, ","), fmt(ln, "."))); pend = None
    assert pend is None; return out


if __name__ == "__main__":
    S = parse(sys.argv[1]); n = sum(len(e.split()) for _, L in S for e, _ in L)
    t = ["# Guion: gravedad a la mitad", "", f"{n} palabras en inglés. Primero la traducción; debajo, en cursiva, lo que dirá la voz.", ""]
    for (en, es), L in S:
        t += [f"## {es}", ""]
        for e, s in L: t += [s, "", f"*{e}*", ""]
    Path(sys.argv[1], "guion.md").write_text("\n".join(t)); print(n, "palabras;", {es: sum(len(e.split()) for e, _ in L) for (_, es), L in S})
