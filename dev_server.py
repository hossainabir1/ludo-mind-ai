"""TEMPORARY test server for the UI. Do NOT commit this file.

Avijit's real app.py replaces it and must follow API_CONTRACT.md.
Run:  python dev_server.py   then open http://localhost:5000
"""
import random

from flask import Flask, jsonify, render_template, request

try:
    from agents.registry import agent_list, make_agent
except ImportError:  # before Farjana's agents are merged: Expectiminimax only
    from agents.expectiminimax import ExpectiminimaxAgent

    def agent_list():
        return [{"id": "expectiminimax", "label": "Expectiminimax"}]

    def make_agent(name):
        return ExpectiminimaxAgent()
from ludo.engine import is_forfeit, legal_moves, new_game, play_turn

app = Flask(__name__)
rng = random.Random()


@app.errorhandler(ValueError)
def bad_request(e):
    return jsonify(error=str(e)), 400


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/config")
def config():
    return jsonify(agents=agent_list())


@app.post("/api/new_game")
def api_new_game():
    seats = request.get_json(force=True).get("seats", [0, 1, 2, 3])
    return jsonify(state=new_game(seats))


@app.post("/api/roll")
def api_roll():
    state = request.get_json(force=True)["state"]
    dice = rng.randint(1, 6)
    return jsonify(dice=dice, moves=legal_moves(state, dice),
                   forfeit=is_forfeit(state, dice))


@app.post("/api/move")
def api_move():
    body = request.get_json(force=True)
    state, events = play_turn(body["state"], int(body["dice"]), body.get("token"))
    return jsonify(state=state, events=events)


@app.post("/api/ai_turn")
def api_ai_turn():
    body = request.get_json(force=True)
    state = body["state"]
    agent = make_agent(body.get("agent", "rulebased"))
    dice = rng.randint(1, 6)
    moves = legal_moves(state, dice)
    explanation, token = None, None
    if moves:
        explanation = agent.explain(state, dice, moves)
        token = explanation["chosen"]
    new_state, events = play_turn(state, dice, token)
    return jsonify(dice=dice, token=token, state=new_state,
                   events=events, explanation=explanation)


if __name__ == "__main__":
    app.run(debug=True)
