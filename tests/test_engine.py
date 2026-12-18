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


def test_leave_yard_on_six():
    s = new_game()
    s2, ev = play_turn(s, 6, 0)
    assert s2["tokens"][0][0] == 0 and ev["entered"]


def test_input_state_is_not_changed():
    s = new_game()
    play_turn(s, 6, 0)
    assert s["tokens"][0][0] == YARD


def test_capture_sends_opponent_home():
    s = new_game()
    s["tokens"][0][0] = 3                 # red on square 3
    s["tokens"][1][0] = 44                # green: (13 + 44) % 52 = 5
    s2, ev = play_turn(s, 2, 0)           # red moves to square 5
    assert s2["tokens"][1][0] == YARD
    assert ev["captured"] == [[1, 0]]


def test_no_capture_on_safe_square():
    s = new_game()
    s["tokens"][0][0] = 5                 # red on square 5
    s["tokens"][1][0] = 47                # green: (13 + 47) % 52 = 8 (star)
    s2, ev = play_turn(s, 3, 0)           # red moves to square 8
    assert s2["tokens"][1][0] == 47 and ev["captured"] == []


def test_home_column_tokens_are_never_captured():
    s = new_game()
    s["tokens"][1][0] = 52                # green in its home column
    assert abs_square(1, 52) is None


def test_illegal_move_is_rejected():
    s = new_game()
    with pytest.raises(ValueError):
        play_turn(s, 5, 0)                # cannot leave yard on a 5


def test_turn_passes_after_normal_move():
    s = new_game()
    s["tokens"][0][0] = 10
    s2, ev = play_turn(s, 3, 0)
    assert s2["current"] == 1 and not ev["extra_turn"]


def test_no_move_passes_turn():
    s = new_game()
    s2, _ = play_turn(s, 4, None)         # all in yard, no 6
    assert s2["current"] == 1


def test_six_gives_extra_turn():
    s = new_game()
    s2, ev = play_turn(s, 6, 0)
    assert s2["current"] == 0 and ev["extra_turn"] and s2["six_count"] == 1


def test_capture_gives_extra_turn():
    s = new_game()
    s["tokens"][0][0] = 3
    s["tokens"][1][0] = 44
    s2, ev = play_turn(s, 2, 0)
    assert s2["current"] == 0 and ev["extra_turn"]


def test_reaching_home_gives_extra_turn():
    s = new_game()
    s["tokens"][0] = [53, 10, YARD, YARD]
    s2, ev = play_turn(s, 3, 0)
    assert ev["finished"] and s2["current"] == 0


def test_third_six_is_forfeited():
    s = new_game()
    s["tokens"][0][0] = 10
    s, _ = play_turn(s, 6, 0)
    s, _ = play_turn(s, 6, 0)
    assert legal_moves(s, 6) == []
    s2, ev = play_turn(s, 6, None)
    assert ev["forfeit"] and s2["current"] == 1 and s2["six_count"] == 0
    assert s2["tokens"][0][0] == 22       # third six did not move the token


def test_last_token_home_wins():
    s = new_game()
    s["tokens"][0] = [HOME, HOME, HOME, 54]
    s2, ev = play_turn(s, 2, 3)
    assert ev["won"] and s2["winner"] == 0
    assert legal_moves(s2, 6) == []
    with pytest.raises(ValueError):
        play_turn(s2, 6, 0)


def test_random_games_always_finish_with_one_winner():
    import random
    rng = random.Random(42)
    pick = lambda state, dice, moves: rng.choice(moves)
    for _ in range(100):
        final = play_game({s: pick for s in range(4)}, rng=rng)
        assert final["winner"] in final["seats"]
        assert is_winner(final, final["winner"])
