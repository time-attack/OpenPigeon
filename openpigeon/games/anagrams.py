"""Anagrams (game=anagrams) — scramble a letter pool into words.

State lives in ENVELOPE fields (replay is empty). Inner sep %7C='|'.
  * letters      the scramble pool (e.g. "EKAWLY").
  * lang         language pack.
  * game_name/caption/start  invite metadata (percent-encoded text).
  * score1/2, words1/2, words_list1/2  per-player results (words joined by '|').
  * winner       winner marker.

state = {
  "letters": str,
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
    return [w for w in dec.split("|") if w], dec.endswith("|")


def _enc_words(words, trailing):
    return _PIPE.join(words) + (_PIPE if trailing else "")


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
            "players": players, "winner": env.get("winner", "")}


def build(state, env):
    return ""  # Anagrams carries no replay; state is in the envelope


def to_env(state) -> dict:
    out = {}
    for i, pl in zip(("1", "2"), state["players"]):
        out["words_list" + i] = _enc_words(pl["words"], pl.get("_trailing", True))
        out["score" + i] = str(pl["score"])
        out["words" + i] = str(pl["count"])
    out["letters"] = state["letters"]
    return out


register(GameSpec(
    name="anagrams", tokens=["anagrams"], players=2,
    parse=parse, build=build, doc=__doc__,
))
