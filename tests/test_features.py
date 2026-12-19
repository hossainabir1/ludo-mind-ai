from agents.features import describe_move, unique_moves
from ludo.engine import YARD, new_game


def test_leaving_the_yard():
    s = new_game()
    f = describe_move(s, 6, 0)
    assert f["leaves_yard"] and f["to"] == 0 and f["lands_safe"]


def test_capture_feature():
    s = new_game()
    s["tokens"][0][0] = 3
    s["tokens"][1][0] = 44                   # green on square 5
    f = describe_move(s, 2, 0)
    assert f["captures"] == 1


def test_finish_and_home_column():
    s = new_game()
    s["tokens"][0] = [53, 48, YARD, YARD]
    assert describe_move(s, 3, 0)["finishes"]
    assert describe_move(s, 4, 1)["enters_home_column"]   # 48 -> 52


def test_escapes_danger():
    s = new_game()
    s["tokens"][0][0] = 5                    # red on square 5
    s["tokens"][1][0] = 42                   # green needs a 2 ...
    s["tokens"][2][0] = 30                   # ... yellow needs a 1 -> risk about 0.31
    f = describe_move(s, 3, 0)               # move to square 8 (star)
    assert f["risk_before"] >= 0.3 and f["risk_after"] == 0.0
    assert f["escapes_danger"]


def test_describe_move_does_not_change_state():
    s = new_game()
    describe_move(s, 6, 0)
    assert s["tokens"][0][0] == YARD


def test_unique_moves_merges_tokens_in_yard():
    s = new_game()
    assert unique_moves(s, [0, 1, 2, 3]) == [0]
