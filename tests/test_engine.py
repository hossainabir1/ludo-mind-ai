import pytest
from ludo.engine import *


def test_new_game_all_tokens_in_yard():
    s = new_game()
    assert s["seats"] == [0, 1, 2, 3]
    assert all(t == [YARD] * 4 for t in s["tokens"])
    assert s["current"] == 0 and s["winner"] is None


def test_two_player_game():
    s = new_game([0, 2])
    assert s["tokens"][1] is None and s["tokens"][3] is None


def test_abs_square_same_formula_for_every_colour():
    assert abs_square(0, 0) == 0
    assert abs_square(1, 0) == 13
    assert abs_square(3, 20) == (39 + 20) % 52   # wraps around the board
    assert abs_square(0, YARD) is None
    assert abs_square(0, 53) is None             # home column is off the track


def test_safe_squares():
    for sq in [0, 8, 13, 21, 26, 34, 39, 47]:
        assert is_safe(sq)
    assert not is_safe(5)


def test_yard_needs_a_six():
    s = new_game()
    assert legal_moves(s, 5) == []
    assert legal_moves(s, 6) == [0, 1, 2, 3]


def test_exact_roll_needed_to_finish():
    s = new_game()
    s["tokens"][0] = [53, YARD, YARD, YARD]
    assert legal_moves(s, 3) == [0]       # 53 + 3 = 56 home
    assert legal_moves(s, 4) == []        # would overshoot


def test_finished_token_cannot_move():
    s = new_game()
    s["tokens"][0] = [HOME, 10, YARD, YARD]
    assert legal_moves(s, 2) == [1]
