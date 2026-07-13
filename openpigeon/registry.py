"""Game registry — every GamePigeon game is one small GameSpec plugged in here.

All games share the same balloon identity, the same cipher, and the same state
envelope (``sender, player1/2, game, id, player, num, replay, ...``). A game only
differs in:
  * its ``game=`` token(s),
  * how its per-turn state is laid out (in the ``replay`` string and/or extra
    envelope fields),
  * a few invite parameters.

A GameSpec captures exactly that. ``parse``/``build`` are OPTIONAL: without them
you still get the full envelope and the raw ``replay`` string — the game just
won't have a friendly typed ``state``.
"""

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class GameSpec:
    name: str                                   # friendly name, e.g. "cup_pong"
    tokens: List[str]                           # game= values, e.g. ["beer"]
    doc: str = ""                               # human/AI-readable schema notes
    players: int = 2
    # replay/env  -> JSON-serializable state (dict/list). Receives (replay, env).
    parse: Optional[Callable[[str, dict], object]] = None
    # state/env   -> replay string. Receives (state, env); returns replay string.
    build: Optional[Callable[[object, dict], str]] = None
    # extra invite query params merged on top of the shared defaults
    invite_params: Dict[str, str] = field(default_factory=dict)
    # optional override of the turn-transition applied to the envelope on reply
    turn_reply: Optional[Callable[[dict, str], None]] = None


_BY_TOKEN: Dict[str, GameSpec] = {}
_BY_NAME: Dict[str, GameSpec] = {}


def register(spec: GameSpec) -> GameSpec:
    _BY_NAME[spec.name] = spec
    for t in spec.tokens:
        _BY_TOKEN[t] = spec
    return spec


def by_token(token: str) -> Optional[GameSpec]:
    return _BY_TOKEN.get(token)


def by_name(name: str) -> Optional[GameSpec]:
    return _BY_NAME.get(name) or _BY_TOKEN.get(name)


def all_specs() -> List[GameSpec]:
    return list(_BY_NAME.values())
