"""Garantiza que los gemelos lo son: solo cambia la regla."""
import ast, inspect
from dataclasses import replace
from pathlib import Path
import numpy as np, pytest
from sim import world
from sim.world import Rules, run, make_land
from sim.twins import load, check_one_rule

FOLDER = Path(__file__).parents[1] / "videos/fase1"
C, A, B = load(FOLDER)
Y = 60


def same(r1, r2):
    return r1[1] == r2[1] and all(np.array_equal(p["g"], q["g"]) and np.array_equal(p["x"], q["x"])
                                  for p, q in zip(r1[2], r2[2]))


@pytest.mark.parametrize("cfg", sorted(FOLDER.parent.glob("*/config.json")), ids=lambda p: p.parent.name)
def test_every_video_changes_exactly_one_rule(cfg):
    c, a, b = load(cfg.parent); rule = check_one_rule(a, b)
    assert same(run(c["seed"], a, Y), run(c["seed"], replace(b, **{rule: getattr(a, rule)}), Y))


@pytest.mark.parametrize("extra", [dict(food=1.1), dict(climate=1.0), dict(founders=61)])
def test_second_change_is_rejected(extra):
    with pytest.raises(ValueError):
        check_one_rule(A, replace(B, **extra))


def test_no_change_is_rejected():
    with pytest.raises(ValueError):
        check_one_rule(A, A)


def test_same_seed_same_result():
    assert same(run(C["seed"], A, Y), run(C["seed"], A, Y))


def test_removing_the_rule_makes_worlds_identical():
    """Si B solo se diferencia en la gravedad, al igualarla todo coincide."""
    assert same(run(C["seed"], A, Y), run(C["seed"], replace(B, gravity=A.gravity), Y))


def test_twins_share_land_and_founders():
    a, b = run(C["seed"], A, 0), run(C["seed"], B, 0)
    assert all(np.array_equal(a[0][k], b[0][k]) for k in a[0]) and same(a, b)


def test_rule_has_an_effect():
    assert not same(run(C["seed"], A, Y), run(C["seed"], B, Y))


def test_gravity_is_read_in_one_place_only():
    tree = ast.parse(inspect.getsource(world))
    users = [f.name for f in tree.body if isinstance(f, ast.FunctionDef)
             for n in ast.walk(f) if isinstance(n, ast.Attribute) and n.attr == "gravity"]
    assert users == ["physiology"]


def test_other_seed_other_island():
    assert not np.array_equal(make_land(C["seed"])["elev"], make_land(C["seed"] + 1)["elev"])
