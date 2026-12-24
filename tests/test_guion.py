"""El guion largo: cifras del registro, mismas cifras en los dos idiomas, ninguna escrita a mano."""
from pathlib import Path
from tools.guion import parse


def test_script_claims_hold():
    S = parse("videos/gravedad")
    assert len(S) == 12 and all(L for _, L in S)


def test_long_run_matches_sample():
    v = Path(__file__).parents[1] / "videos"
    for n in "ab":
        assert (v / f"gravedad/data/log_{n}.csv").read_bytes() == (v / f"fase1/data/log_{n}.csv").read_bytes()
