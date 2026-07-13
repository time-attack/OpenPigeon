"""Fresh-game invites (plaintext https URLs)."""

import secrets
from typing import Optional

from .registry import by_name

HOST = "https://gamepigeonapp.com/"
_B62 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def gen_id(n: int) -> str:
    return "".join(_B62[secrets.randbelow(62)] for _ in range(n))


def invite(game: str, build: int = 19, any_version: bool = False, **overrides) -> dict:
    """Build a fresh-game invite URL for ``game`` (friendly name or token).

    Returns ``{"url", "id", "player_id_new", "game"}``. ``any_version=True`` sets
    ver/build=9999 to bypass the "opponent needs to update" gate. ``overrides``
    add/replace query params (e.g. ``size=7`` for connect4, ``mode="n"``).
    """
    spec = by_name(game)
    token = spec.tokens[0] if spec else game
    game_id = gen_id(16)
    player_id = gen_id(20)
    params = OrderedParams()
    params["game"] = token
    params["version"] = "5"
    params["tver"] = "5"
    if any_version:
        params["ver"] = "9999"
    params["num"] = "0"
    params["ios"] = "1"
    params["build"] = "9999" if any_version else str(build)
    params["player"] = "1"
    params["id"] = game_id
    params["player_id_new"] = player_id
    if spec and spec.invite_params:
        params.update(spec.invite_params)
    params.update({k: str(v) for k, v in overrides.items()})
    url = HOST + "?" + "&".join("%s=%s" % (k, v) for k, v in params.items())
    return {"url": url, "id": game_id, "player_id_new": player_id, "game": token}


class OrderedParams(dict):
    """dict that preserves insertion order (py3.7+) — thin alias for clarity."""
