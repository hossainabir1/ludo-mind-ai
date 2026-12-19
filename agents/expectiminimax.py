"""Expectiminimax agent (basic version, depth 1-2).

The search tree has three kinds of node:
    MAX     our turn: value = best child
    CHANCE  a dice roll: value = average of the 6 outcomes (each 1/6)
    MIN     an opponent's turn: value = worst child for us
            ("paranoid" assumption: every opponent plays against us)

Depth counts turns including our own move:
    depth 1 = judge the position right after our move (greedy)
    depth 2 = our move + every possible dice roll and reply of the next player
Extra turns are handled naturally: after a 6 the engine keeps the same
player as `current`, so the next node is MAX again.
"""
import time

from ludo.engine import HOME, YARD, legal_moves, play_turn

WIN_SCORE = 100.0


def token_value(p):
    """Value of one token by how far it has come."""
    if p == YARD:
        return 0.0
    if p == HOME:
        return 1.2
    value = 0.25 + 0.75 * (p + 1) / 57   # 0.25 base: leaving the yard matters
    if p > 50:
        value += 0.1                     # home column: safe from capture
    return value


def evaluate(state, me):
    """Position value for `me`: our tokens minus the opponents' average."""
    if state["winner"] is not None:
        return WIN_SCORE if state["winner"] == me else -WIN_SCORE
    mine = sum(token_value(p) for p in state["tokens"][me])
    others = [sum(token_value(p) for p in state["tokens"][s])
              for s in state["seats"] if s != me]
    return mine - sum(others) / len(others)


def unique_moves(state, moves):
    """Tokens on the same progress give identical moves; search each once."""
    seen, result = set(), []
    for t in moves:
        p = state["tokens"][state["current"]][t]
        if p not in seen:
            seen.add(p)
            result.append(t)
    return result


class ExpectiminimaxAgent:
    name = "expectiminimax"
    label = "Expectiminimax"

    def __init__(self, depth=2):
        if depth < 1:
            raise ValueError("depth must be at least 1")
        self.depth = depth
        self.nodes = 0

    # ---- search ----
    def chance_value(self, state, depth, me):
        """Average over the 6 dice outcomes for the player to move."""
        self.nodes += 1
        if state["winner"] is not None or depth == 0:
            return evaluate(state, me)
        maximise = state["current"] == me
        total = 0.0
        for dice in range(1, 7):
            moves = legal_moves(state, dice)
            if not moves:            # no move or third six: the turn passes
                child, _ = play_turn(state, dice, None)
                total += self.chance_value(child, depth - 1, me)
                continue
            values = []
            for t in unique_moves(state, moves):
                child, _ = play_turn(state, dice, t)
                values.append(self.chance_value(child, depth - 1, me))
            total += max(values) if maximise else min(values)
        return total / 6

    # ---- agent interface ----
    def explain(self, state, dice, moves):
        me = state["current"]
        self.nodes = 0
        start = time.perf_counter()
        candidates = []
        for t in unique_moves(state, moves):
            child, events = play_turn(state, dice, t)
            value = self.chance_value(child, self.depth - 1, me)
            candidates.append({
                "token": t,
                "score": round(value, 4),
                "reason": self._reason(events),
                "features": {"from": state["tokens"][me][t],
                             "to": child["tokens"][me][t],
                             "captures": len(events["captured"]),
                             "finishes": events["finished"],
                             "leaves_yard": events["entered"]},
            })
        best = max(candidates, key=lambda c: c["score"])
        elapsed = (time.perf_counter() - start) * 1000
        return {"agent": self.name, "chosen": best["token"],
                "candidates": candidates,
                "stats": {"depth": self.depth, "nodes": self.nodes,
                          "time_ms": round(elapsed, 2)}}

    def choose(self, state, dice, moves):
        return self.explain(state, dice, moves)["chosen"]

    @staticmethod
    def _reason(events):
        if events["won"]:
            return "wins the game"
        if events["finished"]:
            return "brings a token home"
        if events["captured"]:
            return "captures an opponent"
        if events["entered"]:
            return "leaves the yard"
        return "best expected value"
