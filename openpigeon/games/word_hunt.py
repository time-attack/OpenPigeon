"""Word Hunt (game=hunt) — Boggle-style letter grid.

State lives in ENVELOPE fields (replay is empty). Inner sep %7C='|'.
  * letters      the grid letters as one string; 16 chars => 4x4 grid.
  * lang         language pack (e.g. "en", "gp_en2").
  * score1/2     each player's score.
  * words1/2     each player's word count.
  * words_list1/2  words found, joined by '|' (trailing '|' preserved).
  * winner       "<uuid>|<code>" winner marker.

state = {
  "letters": str,
  "grid": [[str]*cols]*rows,   # square grid if len(letters) is a perfect square
  "lang": str,
  "players": [ {"score": int, "count": int, "words": [str, ...]}, {...} ],
  "winner": str,
}
to_env() re-encodes the word lists back to the exact envelope form. CONFIRMED
reversible on fixtures.
"""

from ..registry import GameSpec, register

_PIPE = "%7C"


def _dec_words(raw: str):
    dec = raw.replace(_PIPE, "|")
    words = [w for w in dec.split("|") if w]
    return words, dec.endswith("|")


def _enc_words(words, trailing):
    return _PIPE.join(words) + (_PIPE if trailing else "")


def _grid(letters: str):
    n = len(letters)
    s = int(n ** 0.5)
    if s * s == n and s > 0:
        return [list(letters[r * s:(r + 1) * s]) for r in range(s)]
    return []


def parse(replay: str, env: dict):
    players = []
    for i in ("1", "2"):
        words, trail = _dec_words(env.get("words_list" + i, ""))
        players.append({
            "score": int(env.get("score" + i, "0") or "0"),
            "count": int(env.get("words" + i, "0") or "0"),
            "words": words, "_trailing": trail,
        })
    letters = env.get("letters", "")
    return {"letters": letters, "grid": _grid(letters),
            "lang": env.get("lang", ""), "players": players,
            "winner": env.get("winner", "")}


def build(state, env):
    return ""  # Word Hunt carries no replay; state is in the envelope


def to_env(state) -> dict:
    out = {}
    for i, pl in zip(("1", "2"), state["players"]):
        out["words_list" + i] = _enc_words(pl["words"], pl.get("_trailing", True))
        out["score" + i] = str(pl["score"])
        out["words" + i] = str(pl["count"])
    out["letters"] = state["letters"]
    return out


register(GameSpec(
    name="word_hunt", tokens=["hunt"], players=2,
    parse=parse, build=build, doc=__doc__,
))
