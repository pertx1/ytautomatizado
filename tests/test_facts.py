"""Las cifras del guion salen del registro."""
import csv, json
from pathlib import Path
from audio.voice import lines, words

F = Path(__file__).parents[1] / "videos/fase1"
facts = json.loads((F / "facts.json").read_text())


def test_facts_match_log():
    for n in "ab":
        last = list(csv.DictReader(open(F / f"data/log_{n}.csv")))[-1]
        assert int(last["year"]) == facts["years"] and int(last["pop"]) == facts[n]["pop"] == facts[n]["tall"] + facts[n]["short"]


def test_script_has_no_typed_numbers():
    raw = json.loads((F / "script.json").read_text())
    assert not any(ch.isdigit() for l in raw["lines"] for ch in l["text"])
    assert "four hundred eighty-four" in lines(F)[1][4]["text"]


def test_words():
    assert words(1026) == "one thousand and twenty-six" and words(2000) == "two thousand" and words(60) == "sixty"
