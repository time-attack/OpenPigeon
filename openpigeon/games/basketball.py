"""Basketball (game=basketball).

replay = "|"-joined shot records, each "<t>,<arc>,<spin>,<made>":
  * t     int   — sample/time tick (monotonic within the animation).
  * arc   float — release arc/angle (fixed 3 decimals on the wire).
  * spin  int   — spin flag (0 in all captures).
  * made  int   — 1 = basket made, 0 = missed.

The envelope also carries replay2/replay3/replay4 (same record format) for the
other shot sets/rounds; these ride along in the envelope untouched on reply and
are surfaced read-only under state["extra"]. score1/score2/round/winner live in
the envelope too.

state = {
  "shots": [ {"t": int, "arc": float, "spin": int, "made": int}, ... ],
  "extra": { "replay2": [shots...], "replay3": [...], "replay4": [...] }  # read-only
}
CONFIRMED reversible for the main replay.
"""

from ..registry import GameSpec, register


def _shots(s):
    out = []
    for rec in s.split("|"):
        if not rec:
            continue
        f = rec.split(",")
        if len(f) < 4:
            continue
        out.append({"t": int(f[0]), "arc": float(f[1]),
                    "spin": int(f[2]), "made": int(f[3])})
    return out


def _shots_str(shots):
    return "|".join("%d,%.3f,%d,%d" % (s["t"], s["arc"], s["spin"], s["made"])
                    for s in shots)


def parse(replay: str, env: dict):
    # replay2/3/4 are separate envelope fields, so they keep their inner
    # encoding (%7C='|', %26='&') — decode before parsing records.
    def _dec(s):
        return s.replace("%7C", "|").replace("%26", "&")
    extra = {}
    for k in ("replay2", "replay3", "replay4"):
        if env.get(k):
            extra[k] = _shots(_dec(env[k]))
    return {"shots": _shots(replay), "extra": extra}


def build(state, env):
    return _shots_str(state["shots"])


register(GameSpec(
    name="basketball", tokens=["basketball"], players=2,
    parse=parse, build=build, doc=__doc__,
))
