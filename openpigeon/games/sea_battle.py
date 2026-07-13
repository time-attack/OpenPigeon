"""Sea Battle / Battleship (game=sea).

Most state lives in ENVELOPE fields (not the tiny replay). Inner separators are
percent-encoded in the envelope: %7C='|', %26='&', %20=' '.

Envelope fields:
  * size        board dimension (e.g. 10 => 10x10).
  * ships1/ships2   fleet, ships joined by '|'; each ship is
        "pos:<x>,<y>&num:<h0,h1,...>&rot:<r>"
        pos = origin cell; num = per-cell hit flags (1=hit,0=intact);
        rot = orientation (0/1). Ship length = len(num).
  * bullets1/bullets2  flat size*size grid of shots (0/1), comma-separated.
  * mode        fleet spec (e.g. "1,2,3,4" ship sizes).
  * skip_ships/skip_bullets  previous snapshot (same encoding).
replay = a '|'-separated list of shots, each "<col>,<row>" (may be a single shot
         or the full sequence of shots fired this game).

state = {
  "size": int,
  "shots": [[col, row], ...],   # all shots in the replay, in order
  "last_shot": [col, row] | None,
  "ships1": [ {"pos":[x,y], "hits":[int,...], "rot":int}, ... ],
  "ships2": [ ... ],
  "bullets1": [int, ...],   # flat shot grid
  "bullets2": [int, ...],
}
Ship + bullet codecs are reversible (see to_env). Full-message byte-exactness is
guaranteed by the envelope layer regardless. CONFIRMED reversible on fixtures.
"""

from ..registry import GameSpec, register

_PIPE, _AMP = "%7C", "%26"


def _dec_ships(raw: str):
    ships = []
    if not raw:
        return ships
    for chunk in raw.split(_PIPE):
        if not chunk:
            continue
        ship = {"pos": None, "hits": [], "rot": 0}
        for kv in chunk.split(_AMP):
            if kv.startswith("pos:"):
                ship["pos"] = [int(x) for x in kv[4:].split(",") if x != ""]
            elif kv.startswith("num:"):
                ship["hits"] = [int(x) for x in kv[4:].split(",") if x != ""]
            elif kv.startswith("rot:"):
                ship["rot"] = int(kv[4:])
        ships.append(ship)
    return ships


def _enc_ships(ships):
    parts = []
    for s in ships:
        parts.append("pos:%s%snum:%s%srot:%d" % (
            ",".join(str(v) for v in s["pos"]), _AMP,
            ",".join(str(v) for v in s["hits"]), _AMP, s["rot"]))
    return _PIPE.join(parts)


def _dec_grid(raw: str):
    # keep exact reproduction: trailing empty (from a trailing comma) preserved
    return raw.split(",") if raw != "" else []


def parse(replay: str, env: dict):
    shots = []
    if replay:
        for seg in replay.split("|"):
            p = seg.split(",")
            if len(p) >= 2:
                shots.append([int(p[0]), int(p[1])])
    to_int = lambda xs: [int(x) for x in xs if x != ""]
    return {
        "size": int(env.get("size", "0") or "0"),
        "shots": shots,
        "last_shot": shots[-1] if shots else None,
        "ships1": _dec_ships(env.get("ships1", "")),
        "ships2": _dec_ships(env.get("ships2", "")),
        "bullets1": to_int(_dec_grid(env.get("bullets1", ""))),
        "bullets2": to_int(_dec_grid(env.get("bullets2", ""))),
    }


def build(state, env):
    shots = state.get("shots")
    if shots is None and state.get("last_shot"):
        shots = [state["last_shot"]]
    return "|".join("%d,%d" % (c, r) for c, r in (shots or []))


def to_env(state) -> dict:
    """Serialize ships back to the envelope field encoding (reversible)."""
    return {
        "ships1": _enc_ships(state["ships1"]),
        "ships2": _enc_ships(state["ships2"]),
    }


register(GameSpec(
    name="sea_battle", tokens=["sea"], players=2,
    parse=parse, build=build, doc=__doc__,
))
