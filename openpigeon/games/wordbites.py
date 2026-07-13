"""Word Bites (game=wordbites) — build words from letter tiles/pieces.

State lives in ENVELOPE fields (replay is empty). Inner seps %7C='|', %26='&'.
  * letters      loose letter pool (short string).
  * level        the tile pieces: pieces joined by '&'; each piece is
                 "<orient>|<x>|<y>|<letters>" (orient 1/2 = horizontal/vertical
                 pair; x,y = board cell; letters = the tile's characters).
  * lang, mode
  * score1/2, words1/2, words_list1/2  per-player results (words joined by '|').
  * winner

state = {
  "letters": str,
  "lang": str,
  "pieces": [ {"orient": int, "x": int, "y": int, "letters": str}, ... ],
  "players": [ {"score": int, "count": int, "words": [str, ...]}, {...} ],
  "winner": str,
}
`orient` semantics (1 vs 2) inferred; the encoding is exact. to_env() re-encodes
level + word lists. CONFIRMED reversible on fixtures.
"""

from ..registry import GameSpec, register

_PIPE, _AMP = "%7C", "%26"


def _dec_words(raw: str):
    dec = raw.replace(_PIPE, "|")
    return [w for w in dec.split("|") if w], dec.endswith("|")


def _enc_words(words, trailing):
    return _PIPE.join(words) + (_PIPE if trailing else "")


def _dec_level(raw: str):
    pieces = []
    if not raw:
        return pieces
    for chunk in raw.split(_AMP):
        f = chunk.split(_PIPE)
        if len(f) >= 4:
            pieces.append({"orient": int(f[0]), "x": int(f[1]),
                           "y": int(f[2]), "letters": f[3]})
    return pieces


def _enc_level(pieces):
    return _AMP.join("%d%s%d%s%d%s%s" % (p["orient"], _PIPE, p["x"], _PIPE,
                                         p["y"], _PIPE, p["letters"])
                     for p in pieces)


def parse(replay: str, env: dict):
    players = []
    for i in ("1", "2"):
        words, trail = _dec_words(env.get("words_list" + i, ""))
        players.append({
            "score": int(env.get("score" + i, "0") or "0"),
            "count": int(env.get("words" + i, "0") or "0"),
            "words": words, "_trailing": trail,
        })
    return {"letters": env.get("letters", ""), "lang": env.get("lang", ""),
            "pieces": _dec_level(env.get("level", "")),
            "players": players, "winner": env.get("winner", "")}


def build(state, env):
    return ""  # Word Bites carries no replay; state is in the envelope


def to_env(state) -> dict:
    out = {"letters": state["letters"], "level": _enc_level(state["pieces"])}
    for i, pl in zip(("1", "2"), state["players"]):
        out["words_list" + i] = _enc_words(pl["words"], pl.get("_trailing", True))
        out["score" + i] = str(pl["score"])
        out["words" + i] = str(pl["count"])
    return out


register(GameSpec(
    name="wordbites", tokens=["wordbites"], players=2,
    parse=parse, build=build, doc=__doc__,
))
