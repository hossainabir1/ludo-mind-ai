"""List of AI agents the interface and API can use."""
from agents.baseline import RandomAgent, RuleBasedAgent
from agents.expectiminimax import ExpectiminimaxAgent

AGENTS = {
    "random": RandomAgent,
    "rulebased": RuleBasedAgent,
    "expectiminimax": ExpectiminimaxAgent,
}


def make_agent(name):
    """Create an agent by its id, e.g. make_agent("rulebased")."""
    if name not in AGENTS:
        raise ValueError(f"unknown agent: {name}")
    return AGENTS[name]()


def agent_list():
    """[{"id", "label"}] for the AI picker in the interface."""
    return [{"id": k, "label": cls.label} for k, cls in AGENTS.items()]
