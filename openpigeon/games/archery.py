"""Archery (game=archery).

replay = "state:<S>|move:<M>|move:<M>|...|state:<S>"
  * leading state = the 5-int state BEFORE this turn's throws.
  * trailing state = the 5-int state AFTER.
  * each move = one arrow: "<player>,<x>,<y>,<z>" (player int; x,y,z floats, %f).
    x,y = aim offsets; z = draw/distance (clusters at -14.4, -26.4 ... per range).

state = {
  "state_before": [int, int, int, int, int],
  "state_after":  [int, int, int, int, int],
  "throws": [ {"player": int, "x": float, "y": float, "z": float}, ... ]
}
The 5-int state tuple is preserved verbatim; positionally it tracks round /
scores / turn flags (exact semantics inferred, encoding is exact). CONFIRMED
reversible.
"""

from ..registry import GameSpec, register


def _ints(s):
    return [int(x) for x in s.split(",") if x != ""]


def parse(replay: str, env: dict):
    before, after, throws = [], [], []
    seen_state = False
    for part in replay.split("|"):
        if part.startswith("state:"):
            vals = _ints(part[len("state:"):])
            if not seen_state:
                before = vals
                seen_state = True
            else:
                after = vals
        elif part.startswith("move:"):
            p = part[len("move:"):].split(",")
            throws.append({"player": int(p[0]), "x": float(p[1]),
                           "y": float(p[2]), "z": float(p[3])})
    return {"state_before": before, "state_after": after, "throws": throws}


def build(state, env):
    parts = ["state:" + ",".join(str(int(v)) for v in state["state_before"])]
    for t in state["throws"]:
        parts.append("move:%d,%f,%f,%f" % (t["player"], t["x"], t["y"], t["z"]))
    parts.append("state:" + ",".join(str(int(v)) for v in state["state_after"]))
    return "|".join(parts)


register(GameSpec(
    name="archery", tokens=["archery"], players=2,
    parse=parse, build=build, doc=__doc__,
))
