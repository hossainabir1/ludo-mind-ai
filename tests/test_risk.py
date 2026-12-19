import pytest

from ludo.engine import YARD, new_game
from ludo.risk import capture_risk, hit_values


def test_no_risk_in_yard_home_column_or_home():
    s = new_game()
    assert capture_risk(s, 0, YARD) == 0.0
    assert capture_risk(s, 0, 53) == 0.0     # home column
    assert capture_risk(s, 0, 56) == 0.0     # home


def test_no_risk_on_safe_square():
    s = new_game()
    s["tokens"][1][0] = 40                   # green just behind square 8
    assert capture_risk(s, 0, 8) == 0.0      # star square


def test_one_opponent_one_dice_value():
    s = new_game()
    # red on square 5; green token on (13 + 42) % 52 = 3, needs a 2
    s["tokens"][1][0] = 42
    assert hit_values(s, 1, 5) == {2}
    assert capture_risk(s, 0, 5) == pytest.approx(1 / 6)


def test_two_opponents_combine():
    s = new_game()
    s["tokens"][1][0] = 42                   # green needs a 2 to hit square 5
    s["tokens"][2][0] = 30                   # yellow: (26 + 30) % 52 = 4, needs a 1
    expected = 1 - (1 - 1 / 6) * (1 - 1 / 6)
    assert capture_risk(s, 0, 5) == pytest.approx(expected)


def test_opponent_too_far_behind_is_no_threat():
    s = new_game()
    s["tokens"][1][0] = 34                   # (13 + 34) % 52 = 47, 10 squares behind 5
    assert capture_risk(s, 0, 5) == 0.0


def test_opponent_turning_into_home_column_is_no_threat():
    s = new_game()
    # green at progress 49 stands on square (13 + 49) % 52 = 10
    s["tokens"][1][0] = 49
    # square 14 would need green progress 53, which is inside green's home column
    assert hit_values(s, 1, 14) == set()
