"""OpenPigeon — integrate GamePigeon into any iMessage agent, in a few lines.

Reverse-engineered, provider-agnostic codec for GamePigeon iMessage games, with
send/receive adapters for Linq and Photon. No AI, no SQLite, no Mac required —
you receive moves from your provider's webhook/stream and reply with a URL.

The whole surface:

    import openpigeon as op

    # --- receive (in your webhook / message handler) ---
    inbound = op.from_webhook(request.json)        # Linq webhook body  -> Inbound|None
    inbound = op.from_photon(message_dict)         # Photon message     -> Inbound|None
    if inbound:
        m = inbound.move
        m.game        # "connect4"
        m.state       # plain, documented dict — "see the board"
        m.turn        # whose turn is next

        reply_url = m.reply(bot_id="MY-STABLE-ID", state=modified_state)

    # --- send (pick your provider) ---
    op.Linq(token="linq_...").send(reply_url, to=inbound.reply_to)
    op.Photon.balloon(reply_url)                   # -> args for spectrum-ts (Node)

    # --- start a game ---
    inv = op.invite("sea_battle")                  # {"url", "id", ...}

    # --- read any URL directly ---
    m = op.read(url)

Every game exposes `m.state` as a plain dict/list documented in its module under
`openpigeon/games/`. Add a game = one file (see games/pool.py).
"""

from . import games as _games  # noqa: F401  registers all game specs
from . import identity
from .inbound import Inbound, extract_url, from_object
from .invite import gen_id, invite
from .move import Move, read, to_https
from .providers import Linq, Photon
from .registry import GameSpec, all_specs, by_name, by_token, register

__all__ = [
    "read", "invite", "to_https", "from_webhook", "from_photon", "from_object",
    "Move", "Inbound", "GameSpec", "Linq", "Photon", "games", "identity",
    "register", "by_name", "by_token", "all_specs", "gen_id", "extract_url",
]
__version__ = "0.1.0"


def games():
    """{friendly_name: [tokens]} for every registered game."""
    return {s.name: s.tokens for s in all_specs()}


def from_webhook(body):
    """Parse a Linq webhook body into an Inbound (or None if not GamePigeon)."""
    return Linq.from_webhook(body)


def from_photon(message):
    """Parse a Photon (spectrum-ts) message into an Inbound (or None)."""
    return Photon.from_message(message)
