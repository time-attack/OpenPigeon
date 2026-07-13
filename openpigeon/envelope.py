"""The shared state envelope: parse/build a GamePigeon URL, game-agnostic.

A *move* URL is ``data:?ver=N&data=<ciphertext>``; decrypting yields a query
string of ``key=value`` pairs. The ``replay`` value has its structural chars
inner-encoded (``&``->%26, ``#``->%23, ``|``->%7C); we store it decoded.

An *invite* URL is plaintext ``https://gamepigeonapp.com/?...`` (no cipher).
"""

from collections import OrderedDict
from typing import Optional, Tuple

from . import _encoding as enc
from ._cipher import decrypt, encrypt

MOVE_PREFIX_DATA = "data:?"
MOVE_PREFIX_HTTP = "https://gamepigeonapp.com/?"
CURRENT_VER = 52


def _split_move_query(url: str) -> Tuple[int, str]:
    """Return (ver, data_value) from a move URL (data: or https carrier)."""
    if url.startswith(MOVE_PREFIX_DATA):
        qs = url[len(MOVE_PREFIX_DATA):]
    elif "data=" in url and "ver=" in url:
        qs = url.split("?", 1)[1]
    else:
        raise ValueError("not a move URL")
    ver, data_val = CURRENT_VER, None
    for part in qs.split("&"):
        if part.startswith("ver="):
            ver = int(part[4:])
        elif part.startswith("data="):
            data_val = part[5:]
    if data_val is None:
        raise ValueError("move URL missing data=")
    return ver, data_val


def parse(url: str) -> Tuple["OrderedDict[str, str]", int, bool]:
    """Parse any GamePigeon URL. Returns (fields, ver, is_invite).

    ``fields`` is an ordered dict of envelope values; ``replay`` (if present) is
    inner-decoded to its readable form.
    """
    is_invite = url.startswith(MOVE_PREFIX_HTTP) and "data=" not in url
    if is_invite:
        pt = url.split("?", 1)[1]
        ver = CURRENT_VER
    else:
        ver, data_val = _split_move_query(url)
        pt = decrypt(enc.data_decode(data_val))
    if pt.startswith("?"):
        pt = pt[1:]
    fields: "OrderedDict[str, str]" = OrderedDict()
    for tok in pt.split("&"):
        if "=" not in tok:
            continue
        k, v = tok.split("=", 1)
        fields[k] = enc.replay_decode(v) if k == "replay" else v
    return fields, ver, is_invite


def to_plaintext(fields: "OrderedDict[str, str]") -> str:
    parts = []
    for k, v in fields.items():
        if k == "replay":
            v = enc.replay_encode(v)
        parts.append("%s=%s" % (k, v))
    return "?" + "&".join(parts)


def to_move_url(fields: "OrderedDict[str, str]", ver: int = CURRENT_VER) -> str:
    ct = encrypt(to_plaintext(fields))
    return "data:?ver=%d&data=%s" % (ver, enc.data_encode(ct))


def apply_turn_rule(fields: "OrderedDict[str, str]", bot_id: str) -> None:
    """Default GamePigeon turn transition (verified on pool/8-ball, general form).

    Incoming ``player`` = whose turn is next = the recipient (this bot). After the
    bot moves: claim the bot's slot, become the sender, flip the turn, bump num.
    Continuation requires BOTH player1 and player2 to be present.
    """
    slot = int(fields.get("player", "2") or "2")
    fields["player%d" % slot] = bot_id
    if "player2" not in fields:
        fields["player2"] = bot_id
    if "player1" not in fields:
        fields["player1"] = bot_id
    fields["sender"] = bot_id
    fields["player"] = str(3 - slot)
    fields["num"] = str(int(fields.get("num", "0") or "0") + 1)
