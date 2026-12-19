"""Capture risk: the chance that a token is captured before its owner moves again.

For each opponent we count k, the number of distinct dice values (1-6) that
would move one of that opponent's tokens exactly onto our square. Treating the
opponents' rolls as independent:

    P(captured) = 1 - prod over opponents of (1 - k / 6)

Tokens in the yard, in the home column, at home, or on a safe square have
zero risk. Extra turns (a 6 lets the opponent roll again) are ignored to keep
the model simple.
"""
from ludo.engine import LAST_TRACK, abs_square, is_safe


def hit_values(state, opponent, square):
    """Dice values (1-6) with which `opponent` can land a token on `square`."""
    values = set()
    for q in state["tokens"][opponent]:
        if not 0 <= q <= LAST_TRACK:
            continue                      # yard, home column or home
        for d in range(1, 7):
            # the opponent must stay on the main track to land on our square
            if q + d <= LAST_TRACK and abs_square(opponent, q + d) == square:
                values.add(d)
    return values


def capture_risk(state, seat, progress):
    """Probability (0-1) that a `seat` token at `progress` is captured next round."""
    square = abs_square(seat, progress)
    if square is None or is_safe(square):
        return 0.0
    survive = 1.0
    for other in state["seats"]:
        if other == seat:
            continue
        k = len(hit_values(state, other, square))
        survive *= 1 - k / 6
    return 1 - survive
