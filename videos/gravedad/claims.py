"""Cifras del guion y comprobación de cada afirmación. Si un dato cambia, esto falla."""
import json
from pathlib import Path

F = Path(__file__).parent / "facts.json"


def values():
    f = json.loads(F.read_text()); a, b = f["a"], f["b"]; ta, tb = a["typical"]["tall"], b["typical"]["tall"]
    ctl_a = [r["final"] for r in f["control"] if r["gravity"] > .9]; ctl_b = [r["final"] for r in f["control"] if r["gravity"] < .9]
    dial = {r["gravity"]: r for r in f["dial"]}; pairs = {}
    for r in f["seeds"]: pairs.setdefault(r["seed"], {})[r["gravity"]] = r["final"]
    # --- lo que el guion dice con palabras ---
    assert set(a["families"]) == {"48", "54"} and set(b["families"]) == {"37", "44"}
    assert set(a["tall_families"]) == {"54"} and set(b["tall_families"]) == {"37"}
    assert "54" in a["short_families"] and "37" in b["short_families"]
    A, B = a["founders"], b["founders"]; assert A == B
    for k in ("mass", "reach", "leg"): assert max(A, key=lambda i: A[i][k]) not in ("37", "54")      # ni el mayor ni el más alto
    assert a["family_last_seen"]["37"] < 50 < b["family_last_seen"]["54"]
    assert abs(a["tall_reach"] - b["tall_reach"]) < .02 and abs(a["short_reach"] - b["short_reach"]) < .01
    assert tb["mass"] < ta["mass"] and tb["thick"] < ta["thick"] and tb["neck"] > ta["neck"]
    assert len(ctl_a) == len(ctl_b) == 4 and len(pairs) == 5
    assert [r["gravity"] for r in f["control"]][:4] == [.998, .999, 1.001, 1.002] and [tuple(r["tall_families"])[0] for r in ctl_a] == ["55", "48", "54", "55"]
    assert round(b["tall_reach"] * 100) - round(a["tall_reach"] * 100) == 1 and dial[2.]["end_year"] < 50 and dial[2.]["end_pop"] == 0
    assert dial[1.5]["final"]["short"] > dial[1.5]["final"]["tall"] and dial[1.25]["final"]["short"] > dial[1.25]["final"]["tall"]
    assert all(tuple(r["tall_families"]) == ("37",) for r in ctl_b)
    assert max(r["tall"] for r in ctl_a) < min(r["tall"] for r in ctl_b) and max(r["pop"] for r in ctl_a) < min(r["pop"] for r in ctl_b)
    assert all(p[.5]["tall"] > p[1.]["tall"] and p[.5]["pop"] > p[1.]["pop"] for p in pairs.values())
    line = [dial[.25]["final"]["tall"], b["tall"], dial[.75]["final"]["tall"], a["tall"], dial[1.25]["final"]["tall"], dial[1.5]["final"]["tall"]]
    assert line == sorted(line, reverse=True) and not dial[2.]["survives"]
    y100 = b["timeline"]["100"]["pop"] / a["timeline"]["100"]["pop"]; assert 2.9 < y100 < 3.2
    assert 2.0 < b["tall"] / a["tall"] < 2.25 and .07 < ta["saving_half"] < .09 and .155 < ta["gravity_share_1g"] < .175
    cm = lambda m: round(m * 100)
    one = [a["tall_reach"]] + [r["tall_reach"] for r in ctl_a] + [p[1.]["tall_reach"] for p in pairs.values()]; half = [b["tall_reach"]] + [r["tall_reach"] for r in ctl_b] + [p[.5]["tall_reach"] for p in pairs.values()]
    up = sum(r["tall_reach"] > 1.35 for r in ctl_b); assert max(one) < 1.25 and pairs[1228][.5]["tall_reach"] > 1.5 and all(h < 1.25 or h > 1.5 for h in half)
    return dict(up_ctl=up, n_ctl=len(ctl_b), n_one=len(one), h_one=[cm(h) for h in one], h_half=[cm(h) for h in half], extra=len(f["control"]) + len(f["dial"]) + len(f["seeds"]), seed=f["seed"], years=f["years"], founders=f["founders"], tall_a=a["tall"], tall_b=b["tall"], short_a=a["short"], short_b=b["short"],
        pop_a=a["pop"], pop_b=b["pop"], births_a=a["births"], births_b=b["births"], low_a=a["low_pop"], low_b=b["low_pop"], east_a=a["east_year"], east_b=b["east_year"],
        y100_a=a["timeline"]["100"]["pop"], y100_b=b["timeline"]["100"]["pop"], fam20_a=a["families_by_year"]["20"], fam20_b=b["families_by_year"]["20"],
        last37_a=a["family_last_seen"]["37"], last54_b=b["family_last_seen"]["54"], last48_b=b["family_last_seen"]["48"], last44_a=a["family_last_seen"]["44"],
        two_a=a["two_families_year"], two_b=b["two_families_year"], gap_a=a["gap_year"], gap_b=b["gap_year"],
        n54=a["families"]["54"], n48=a["families"]["48"], n37=b["families"]["37"], n44=b["families"]["44"],
        s54=a["short_families"]["54"], s37=b["short_families"]["37"], cm0=cm(A["37"]["reach"]), cmt_a=cm(a["tall_reach"]), cmt_b=cm(b["tall_reach"]), cms_a=cm(a["short_reach"]), cms_b=cm(b["short_reach"]),
        kg0=round(A["37"]["mass"]), kg_a=round(ta["mass"]), kg_b=round(tb["mass"]), share=round(100 * ta["gravity_share_1g"]), save=round(100 * ta["saving_half"]),
        ca_lo=min(r["tall"] for r in ctl_a), ca_hi=max(r["tall"] for r in ctl_a), cb_lo=min(r["tall"] for r in ctl_b), cb_hi=max(r["tall"] for r in ctl_b),
        d25=line[0], d75=line[2], d125=line[4], d150=line[5], cm25=cm(dial[.25]["final"]["tall_reach"]), end2=dial[2.]["end_year"],
        g28_a=pairs[1228][1.]["tall"], g28_b=pairs[1228][.5]["tall"], g26_a=pairs[1226][1.]["tall"], g26_b=pairs[1226][.5]["tall"], cm28=cm(pairs[1228][.5]["tall_reach"]))
