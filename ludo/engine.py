"""Ludo Mind - game engine.

Each token's position is stored as progress from its own start square:
  -1       in the yard (not started)
  0 - 50   on the shared 52-square main track (0 = own start square)
  51 - 55  in the player's own home column (cannot be captured)
  56       home (finished)

The absolute board square of a token on the main track is
(START[seat] + progress) % 52, so the same code works for every colour.
"""
import copy

NUM_SEATS = 4
TOKENS_PER_PLAYER = 4
TRACK_LEN = 52          # squares on the shared main track
LAST_TRACK = 50         # last progress value on the main track
HOME = 56               # progress value of a finished token
YARD = -1

START = [0, 13, 26, 39]             # start square of each seat
STARS = [8, 21, 34, 47]             # star squares
SAFE = set(START) | set(STARS)      # captures are not allowed here
COLOURS = ["red", "green", "yellow", "blue"]


def new_game(seats=(0, 1, 2, 3)):
    """Return a fresh game state. `seats` lists the colours that play."""
    seats = sorted(seats)
    if len(seats) < 2 or any(s not in range(NUM_SEATS) for s in seats):
        raise ValueError("need 2-4 seats between 0 and 3")
    tokens = [[YARD] * TOKENS_PER_PLAYER if s in seats else None
              for s in range(NUM_SEATS)]
    return {
        "seats": seats,
        "tokens": tokens,
        "current": seats[0],
        "six_count": 0,      # sixes rolled in a row by the current player
        "winner": None,
        "turn_no": 0,
    }


def abs_square(seat, progress):
    """Absolute main-track square (0-51) of a token, or None if off the track."""
    if 0 <= progress <= LAST_TRACK:
        return (START[seat] + progress) % TRACK_LEN
    return None


def is_safe(square):
    """True if no capture can happen on this absolute square."""
    return square in SAFE


def is_forfeit(state, dice):
    """A third six in a row forfeits the turn."""
    return dice == 6 and state["six_count"] == 2


def legal_moves(state, dice):
    """Indices of the current player's tokens that may move with this roll."""
    if state["winner"] is not None or is_forfeit(state, dice):
        return []
    moves = []
    for i, p in enumerate(state["tokens"][state["current"]]):
        if p == YARD:
            if dice == 6:            # a token leaves the yard only on a 6
                moves.append(i)
        elif p + dice <= HOME:       # exact roll needed to reach home
            moves.append(i)
    return moves


def next_player(state):
    """Seat that plays after the current one."""
    seats = state["seats"]
    return seats[(seats.index(state["current"]) + 1) % len(seats)]


def _capture(state, seat, progress):
    """Send opponent tokens on the landing square back to the yard."""
    square = abs_square(seat, progress)
    if square is None or is_safe(square):
        return []
    captured = []
    for other in state["seats"]:
        if other == seat:
            continue
        for i, q in enumerate(state["tokens"][other]):
            if abs_square(other, q) == square:
                state["tokens"][other][i] = YARD
                captured.append([other, i])
    return captured


def _pass_turn(state):
    state["current"] = next_player(state)
    state["six_count"] = 0
    state["turn_no"] += 1
    return state


def play_turn(state, dice, token):
    """Apply one move and return (new_state, events).

    The input state is never changed, so search agents can try moves freely.
    `token` is None when the player has no legal move.
    Extra turn: a 6, a capture, or a token reaching home.
    A third 6 in a row is forfeited and the turn passes.
    The first player with all tokens home wins and the game stops.
    """
    if state["winner"] is not None:
        raise ValueError("game is already over")
    state = copy.deepcopy(state)
    seat = state["current"]
    events = {"seat": seat, "dice": dice, "token": token, "entered": False,
              "captured": [], "finished": False, "extra_turn": False,
              "forfeit": False, "won": False}

    if is_forfeit(state, dice):
        events["forfeit"] = True
        return _pass_turn(state), events

    if token is not None:
        if token not in legal_moves(state, dice):
            raise ValueError(f"illegal move: token {token} with dice {dice}")
        p = state["tokens"][seat][token]
        new = 0 if p == YARD else p + dice
        events["entered"] = p == YARD
        state["tokens"][seat][token] = new
        events["captured"] = _capture(state, seat, new)
        events["finished"] = new == HOME

        if is_winner(state, seat):
            state["winner"] = seat
            events["won"] = True
            state["turn_no"] += 1
            return state, events

    extra = dice == 6 or bool(events["captured"]) or events["finished"]
    if extra:
        events["extra_turn"] = True
        state["six_count"] = state["six_count"] + 1 if dice == 6 else 0
        state["turn_no"] += 1
        return state, events
    return _pass_turn(state), events


def is_winner(state, seat):
    """True when all of this seat's tokens are home."""
    return all(p == HOME for p in state["tokens"][seat])


def play_game(agents, seats=(0, 1, 2, 3), rng=None, max_turns=10000):
    """Play one full game and return the final state.

    `agents` maps seat -> function(state, dice, moves) that returns a token
    index from `moves`. Used by tests, training and experiments.
    """
    import random
    rng = rng or random.Random()
    state = new_game(seats)
    while state["winner"] is None and state["turn_no"] < max_turns:
        dice = rng.randint(1, 6)
        moves = legal_moves(state, dice)
        token = agents[state["current"]](state, dice, moves) if moves else None
        state, _ = play_turn(state, dice, token)
    return state
