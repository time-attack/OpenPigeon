"""The Move object — what you get back from ``gamepigeon.read(url)``.

Dead-simple contract:

    m = gamepigeon.read(url)
    m.game       -> friendly game name (e.g. "cup_pong") or the raw token
    m.num        -> turn counter
    m.turn       -> player index (1/2) whose turn is next (== the recipient)
    m.players    -> (player1, player2)
    m.sender     -> who sent this move
    m.id         -> game id
    m.env        -> full envelope as a plain dict (all fields)
    m.state      -> friendly game-specific structure (dict/list), or None
    m.raw_replay -> the raw 'replay' string (empty if the game keeps state in env)

    url2 = m.reply(bot_id="ME", state=<modified state>)   # your move -> URL
"""

from collections import OrderedDict
from typing import Optional

from . import envelope as env_mod
from .registry import GameSpec, by_token


class Move:
    def __init__(self, fields: "OrderedDict[str, str]", ver: int,
                 is_invite: bool, spec: Optional[GameSpec]):
        self._fields = fields
        self.ver = ver
        self.is_invite = is_invite
        self.spec = spec

    # ---- envelope conveniences ----------------------------------------------
    @property
    def game(self) -> str:
        return self.spec.name if self.spec else self._fields.get("game", "?")

    @property
    def token(self) -> str:
        return self._fields.get("game", "?")

    @property
    def num(self) -> int:
        return int(self._fields.get("num", "0") or "0")

    @property
    def turn(self) -> int:
        return int(self._fields.get("player", "0") or "0")

    @property
    def sender(self) -> str:
        return self._fields.get("sender", "")

    @property
    def id(self) -> str:
        return self._fields.get("id", "")

    @property
    def players(self):
        return (self._fields.get("player1", ""), self._fields.get("player2", ""))

    @property
    def env(self) -> dict:
        return dict(self._fields)

    @property
    def raw_replay(self) -> str:
        return self._fields.get("replay", "")

    @property
    def state(self):
        if self.spec and self.spec.parse:
            return self.spec.parse(self.raw_replay, dict(self._fields))
        return None

    # ---- build a reply -------------------------------------------------------
    def reply(self, bot_id: str, state=None, replay: Optional[str] = None,
              env: Optional[dict] = None, https: bool = False) -> str:
        """Return the URL for the bot's move in response to this one.

        Pass ONE of:
          * ``state``  - a friendly game-specific structure (encoded via the spec)
          * ``replay`` - a raw replay string (used verbatim)
          * neither    - re-send the current replay (plumbing only)
        ``env`` lets you override/add envelope fields (e.g. scores).
        ``https=True`` returns an https carrier URL (required for the Photon
        provider, which drops the ``data:`` scheme on-device); Linq accepts
        either.
        """
        f = OrderedDict(self._fields)
        # game-specific turn rule, else the shared default
        if self.spec and self.spec.turn_reply:
            self.spec.turn_reply(f, bot_id)
        else:
            env_mod.apply_turn_rule(f, bot_id)
        if env:
            f.update(env)
        if replay is not None:
            f["replay"] = replay
        elif state is not None:
            if not (self.spec and self.spec.build):
                raise ValueError("game %r has no build(); pass replay= instead" % self.game)
            f["replay"] = self.spec.build(state, dict(f))
        url = env_mod.to_move_url(f, self.ver)
        return to_https(url) if https else url


def to_https(move_url: str) -> str:
    """Convert a ``data:?ver=N&data=...`` move URL to an https carrier URL.

    GamePigeon reads ``ver``/``data`` from the query regardless of scheme/host,
    so ``https://gamepigeonapp.com/?ver=N&data=...`` renders identically and is
    what Photon needs. A no-op if already https.
    """
    if move_url.startswith("data:?"):
        return "https://gamepigeonapp.com/?" + move_url[len("data:?"):]
    return move_url

    def __repr__(self):
        return "<Move game=%s num=%s turn->p%s sender=%s..>" % (
            self.game, self.num, self.turn, self.sender[:8])


def read(url: str) -> Move:
    fields, ver, is_invite = env_mod.parse(url)
    spec = by_token(fields.get("game", ""))
    return Move(fields, ver, is_invite, spec)
