"""Describe what a move does, in numbers and flags.

Used by the Rule-based agent to score moves and by the interface to show
tags (Capture, Safe square, Risk %) for every candidate move.
"""
from ludo.engine import HOME, LAST_TRACK, YARD, abs_square, is_safe, play_turn
from ludo.risk import capture_risk


def describe_move(state, dice, token):
    """Return a dict of features for moving `token` with `dice`."""
    seat = state["current"]
    before = state["tokens"][seat][token]
    after_state, events = play_turn(state, dice, token)
    after = after_state["tokens"][seat][token]

    square = abs_square(seat, after)
    risk_before = capture_risk(state, seat, before) if before != YARD else 0.0
    # risk is measured on the board after the move (captured tokens are gone)
    risk_after = capture_risk(after_state, seat, after)

    return {
        "token": token,
        "from": before,
        "to": after,
        "leaves_yard": before == YARD,
        "captures": len(events["captured"]),
        "finishes": after == HOME,
        "enters_home_column": before <= LAST_TRACK < after < HOME,
        "lands_safe": square is not None and is_safe(square),
        "risk_before": round(risk_before, 3),
        "risk_after": round(risk_after, 3),
        "escapes_danger": risk_before >= 0.3 and risk_after < 0.1,
        "progress_gain": after - max(before, 0) if before != YARD else 1,
        "extra_turn": events["extra_turn"],
    }


def unique_moves(state, moves):
    """Drop moves of tokens that stand on the same progress (they are identical)."""
    seen, result = set(), []
    for t in moves:
        p = state["tokens"][state["current"]][t]
        if p not in seen:
            seen.add(p)
            result.append(t)
    return result
