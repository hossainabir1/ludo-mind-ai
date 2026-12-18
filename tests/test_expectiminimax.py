import random

import pytest

from agents.expectiminimax import ExpectiminimaxAgent, evaluate, token_value
from ludo.engine import HOME, YARD, legal_moves, new_game, play_game


def test_token_values_increase_with_progress():
    assert token_value(YARD) == 0
    assert token_value(0) == pytest.approx(0.25 + 0.75 / 57)
    assert token_value(10) < token_value(40) < token_value(52) < token_value(HOME)


def test_evaluate_is_zero_at_start_and_extreme_on_win():
    s = new_game()
    assert evaluate(s, 0) == 0
    s["winner"] = 0
    assert evaluate(s, 0) == 100 and evaluate(s, 1) == -100


@pytest.mark.parametrize("depth", [1, 2])
def test_prefers_capture(depth):
    s = new_game()
    s["tokens"][0] = [3, 20, YARD, YARD]
    s["tokens"][1][0] = 44                   # green on square 5
    assert ExpectiminimaxAgent(depth).choose(s, 2, legal_moves(s, 2)) == 0


@pytest.mark.parametrize("depth", [1, 2])
def test_takes_the_winning_move(depth):
    s = new_game()
    s["tokens"][0] = [HOME, HOME, HOME, 53]
    s["tokens"][1] = [40, 40, 40, 40]
    assert ExpectiminimaxAgent(depth).choose(s, 3, legal_moves(s, 3)) == 3


def test_search_does_not_change_state():
    s = new_game()
    s["tokens"][0] = [10, 20, YARD, YARD]
    before = repr(s)
    ExpectiminimaxAgent(2).explain(s, 6, legal_moves(s, 6))
    assert repr(s) == before


def test_explanation_has_stats():
    s = new_game()
    s["tokens"][0] = [10, 20, YARD, YARD]
    exp = ExpectiminimaxAgent(2).explain(s, 4, legal_moves(s, 4))
    assert exp["stats"]["depth"] == 2 and exp["stats"]["nodes"] > 1
    assert exp["chosen"] in (0, 1)


def test_depth_must_be_positive():
    with pytest.raises(ValueError):
        ExpectiminimaxAgent(0)


def test_beats_random_players():
    rng = random.Random(3)
    pick = lambda st, d, m: rng.choice(m)
    agent = ExpectiminimaxAgent(2)
    wins = 0
    for _ in range(60):
        final = play_game({0: agent.choose, 1: pick, 2: pick, 3: pick}, rng=rng)
        wins += final["winner"] == 0
    assert wins / 60 > 0.5                   # fair share is 25%
