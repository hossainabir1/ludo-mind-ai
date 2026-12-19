"""Baseline agents: Random and Rule-based.

Every agent has the same interface:
    choose(state, dice, moves)  -> token index from `moves`
    explain(state, dice, moves) -> {"agent", "chosen", "candidates": [...], "stats"}
"""
import random

from agents.features import describe_move, unique_moves


class RandomAgent:
    """Picks any legal move. Shows what 'no intelligence' looks like."""

    name = "random"
    label = "Random"

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def choose(self, state, dice, moves):
        return self.rng.choice(moves)

    def explain(self, state, dice, moves):
        chosen = self.choose(state, dice, moves)
        candidates = [{"token": t, "score": 0.0, "reason": "random choice",
                       "features": describe_move(state, dice, t)}
                      for t in unique_moves(state, moves)]
        return {"agent": self.name, "chosen": chosen,
                "candidates": candidates, "stats": {}}


# Fixed priorities, highest first. The first rule that fires is the reason.
RULES = [
    ("finishes", 1000, "brings a token home"),
    ("captures", 800, "captures an opponent"),
    ("escapes_danger", 500, "escapes danger"),
    ("leaves_yard", 400, "leaves the yard"),
    ("enters_home_column", 300, "enters the home column"),
    ("lands_safe", 200, "lands on a safe square"),
]
RISK_PENALTY = 400      # subtracted x capture risk after the move
PROGRESS_BONUS = 0.5    # prefer moving the most advanced token


class RuleBasedAgent:
    """Scores each move with fixed priorities minus a risk penalty."""

    name = "rulebased"
    label = "Rule-based"

    def score(self, state, dice, token):
        f = describe_move(state, dice, token)
        score, reason = 0.0, None
        for key, points, text in RULES:
            if f[key]:
                score += points
                reason = reason or text
        score -= RISK_PENALTY * f["risk_after"]
        score += PROGRESS_BONUS * max(f["from"], 0)
        return score, reason or "moves forward", f

    def explain(self, state, dice, moves):
        candidates = []
        for t in unique_moves(state, moves):
            score, reason, f = self.score(state, dice, t)
            candidates.append({"token": t, "score": round(score, 2),
                               "reason": reason, "features": f})
        best = max(candidates, key=lambda c: c["score"])
        return {"agent": self.name, "chosen": best["token"],
                "candidates": candidates, "stats": {}}

    def choose(self, state, dice, moves):
        return self.explain(state, dice, moves)["chosen"]
