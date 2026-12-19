import random

from agents.baseline import RandomAgent, RuleBasedAgent
from ludo.engine import YARD, legal_moves, new_game, play_game


def test_random_agent_picks_a_legal_move():
    s = new_game()
    agent = RandomAgent(seed=1)
    for _ in range(20):
        assert agent.choose(s, 6, [0, 1, 2, 3]) in [0, 1, 2, 3]


def test_rule_based_prefers_capture():
    s = new_game()
    s["tokens"][0] = [3, 20, YARD, YARD]
    s["tokens"][1][0] = 44                   # green on square 5
    explanation = RuleBasedAgent().explain(s, 2, legal_moves(s, 2))
    assert explanation["chosen"] == 0
    chosen = [c for c in explanation["candidates"] if c["token"] == 0][0]
    assert chosen["reason"] == "captures an opponent"


def test_rule_based_prefers_finishing():
    s = new_game()
    s["tokens"][0] = [53, 10, YARD, YARD]
    assert RuleBasedAgent().choose(s, 3, legal_moves(s, 3)) == 0


def test_explanation_lists_every_distinct_move():
    s = new_game()
    s["tokens"][0] = [10, 20, YARD, YARD]
    exp = RuleBasedAgent().explain(s, 6, legal_moves(s, 6))
    assert {c["token"] for c in exp["candidates"]} == {0, 1, 2}   # 2 and 3 are the same


def _wins(agent_for_seat0, games=200, seed=7):
    rng = random.Random(seed)
    wins = 0
    for g in range(games):
        smart = agent_for_seat0
        rand = RandomAgent(seed=g)
        agents = {0: smart.choose, 1: rand.choose, 2: rand.choose, 3: rand.choose}
        final = play_game(agents, rng=rng)
        wins += final["winner"] == 0
    return wins / games


def test_rule_based_beats_random_players():
    # fair share is 25%; the rule-based agent should do far better
    assert _wins(RuleBasedAgent()) > 0.5
