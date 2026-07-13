"""Mini Golf (game token=``golf``).

Each turn's ``replay`` is the sending player's *complete stroke log so far*, one
entry per shot, grouped by hole:

    replay = "hole0 | hole1 | ..."          (holes separated by '|')
    hole   = "shot0 & shot1 & ..."          (shots separated by '&')
    shot   = "power,angle"

  * ``power`` — shot strength, float, observed range 0..300 (clamped at
    300.000000 = max backswing). Always printed with ``%f`` (6 decimals).
  * ``angle`` — aim direction in radians, float (observed roughly -3.14..3.14),
    ``%f`` formatted.

Holes accumulate across turns: turn N shows every hole the sender has completed
plus the one in progress, so the replay only ever grows. The two players keep
independent logs — the recipient/opponent's log lives in the ``replay2``
envelope field (same grammar but URL-inner-encoded: ``&``->``%26``,
``|``->``%7C``, and NOT decoded by the envelope layer). ``parse`` decodes it into
``opponent_holes`` for convenience; ``build`` reconstructs only ``replay`` (the
sender's log) — ``replay2`` is carried through the envelope untouched by
``reply()``.

state (friendly) = {
  "holes":          [ [ {"power":float, "angle":float}, ... ],  # hole 0 shots
                      ... ],                                     # from replay
  "opponent_holes": [ [ {"power":float, "angle":float}, ... ], ... ],  # replay2
}

CONFIRMED (byte-exact round-trip on all fixtures): grammar, the two floats per
shot, and ``%f`` formatting.
INFERRED (consistent with data, not proven from the binary): the semantic
meaning power=strength / angle=radians, the 0..300 power clamp, and that
``replay``/``replay2`` are the sender's vs opponent's stroke logs. ``seed`` and
``mode`` (=5 in every fixture) travel in the envelope and are not part of the
replay; they presumably pick the course/hole layout but are left as raw env
fields.
"""

from ..registry import GameSpec, register


def _shot(rec):
    p = rec.split(",")
    return {"power": float(p[0]), "angle": float(p[1])}


def _shot_str(s):
    return "%f,%f" % (s["power"], s["angle"])


def _parse_log(text):
    """Grammar-decode a stroke log into a list of holes (list of shots)."""
    holes = []
    if not text:
        return holes
    for hole in text.split("|"):
        shots = []
        for rec in hole.split("&"):
            if rec.count(",") == 1:
                shots.append(_shot(rec))
        holes.append(shots)
    return holes


def _build_log(holes):
    return "|".join("&".join(_shot_str(s) for s in hole) for hole in holes)


def parse(replay: str, env: dict):
    opp = env.get("replay2") or ""
    # replay2 keeps its structural chars inner-encoded (& -> %26, | -> %7C)
    opp = opp.replace("%7C", "|").replace("%26", "&")
    return {
        "holes": _parse_log(replay),
        "opponent_holes": _parse_log(opp),
    }


def build(state, env):
    return _build_log(state.get("holes", []))


register(GameSpec(
    name="mini_golf", tokens=["golf"], players=2,
    parse=parse, build=build, doc=__doc__,
))
