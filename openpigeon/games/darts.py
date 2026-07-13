"""Darts (game=darts).

replay = "state:A,B|move:R|move:R|...|move:R|state:A,B"
  * The leading  state:A,B  is the running score BEFORE this turn.
  * The trailing state:A,B  is the running score AFTER this turn.
  * Between them come this turn's throws (usually 3, sometimes fewer when the
    turn ends early on a win/bust). Each is one comma record.

state:A,B  (CONFIRMED)
  A = player1's remaining score, B = player2's remaining score.
  Darts is a countdown game: in mode 101/301/501 each player starts at that
  number and subtracts every throw; 0 == that player has finished (won).
  A bust (a turn that would take a player below 0) leaves the score unchanged,
  so before==after for the busting player. The slot that changes across a turn
  is the thrower's (env 'player' / the sender's player index).

throw record R = "i,x,y,points,segment,mult"  (6 fields)
  i        (CONFIRMED) throw/dart index — always 0 in all observed data;
           preserved verbatim as "index".
  x        (CONFIRMED) aim X, float in ~[-0.4, 0.4]. Horizontal aim offset.
  y        (CONFIRMED) aim Y, float in ~[0.0, 0.87]. Vertical aim offset.
  points   (CONFIRMED) points scored by this throw (0 == miss).
  segment  (CONFIRMED) dartboard wedge number hit, 0..20 (0 == miss/outside).
  mult     (CONFIRMED) ring multiplier: 0 = single (x1), 2 = double, 3 = triple.
           Bull (25/50) was not present in samples; if it exists it would most
           likely appear as segment=25 with mult 0/2. Invariant that holds for
           all observed data: points == segment * (mult if mult>0 else 1).

state (friendly) = {
  "scores":     [A, B],          # remaining scores BEFORE this turn (ints)
  "scores_end": [A, B],          # remaining scores AFTER this turn (ints)
  "throws": [                    # this turn's throws, in order
      {"index": int,             # raw field 0 (always 0)
       "x": float, "y": float,   # aim offsets
       "points": int,            # points scored
       "segment": int,           # wedge number hit (0 = miss)
       "mult": int,              # 0=single, 2=double, 3=triple
       "ring": str},             # friendly: "miss"/"single"/"double"/"triple"
      ...
  ],
}
env carries: mode (101/301/501 start score), style1/style2 (0 in samples).
"""

from ..registry import GameSpec, register

_RING = {0: "single", 2: "double", 3: "triple"}


def _scores(seg):
    # seg like "state:44,33" -> [44, 33]
    body = seg.split("state:", 1)[1]
    return [int(x) for x in body.split(",")]


def _scores_str(vals):
    return "state:" + ",".join(str(int(v)) for v in vals)


def _throw(rec):
    p = rec.split(",")
    m = int(p[5])
    return {
        "index": int(p[0]),
        "x": float(p[1]),
        "y": float(p[2]),
        "points": int(p[3]),
        "segment": int(p[4]),
        "mult": m,
        "ring": "miss" if int(p[3]) == 0 and int(p[4]) == 0 else _RING.get(m, "?"),
    }


def _throw_str(t):
    return "move:%d,%f,%f,%d,%d,%d" % (
        int(t["index"]), t["x"], t["y"],
        int(t["points"]), int(t["segment"]), int(t["mult"]))


def parse(replay: str, env: dict):
    segs = replay.split("|")
    states = [s for s in segs if s.startswith("state:")]
    throws = [_throw(s[5:]) for s in segs if s.startswith("move:")]
    scores = _scores(states[0]) if states else [0, 0]
    scores_end = _scores(states[-1]) if len(states) > 1 else list(scores)
    return {"scores": scores, "scores_end": scores_end, "throws": throws}


def build(state, env):
    parts = [_scores_str(state["scores"])]
    parts += [_throw_str(t) for t in state["throws"]]
    parts.append(_scores_str(state.get("scores_end", state["scores"])))
    return "|".join(parts)


register(GameSpec(
    name="darts", tokens=["darts"], players=2,
    parse=parse, build=build, doc=__doc__,
))
