"""8-Ball / Pool (game=pool, pool2, pool3). Reference game module.

replay = "seg0|seg1"
  seg0 (the shot):   &d:<dur>&x:<aimX>&y:<aimY>&p:<power>&s:<spin>&balls:<blk0>
  seg1 (the result): balls:<blk1>&stripes:<k>
ball record = "x,y,rot,alpha,num,vx,vy,vz"
  alpha<1 => pocketed; num: 0=cue, 1-7 solids, 8=eight, 9-15 stripes.

The ball blocks use '#' between records, but the exact leading/trailing '#'
placement varies between segments and app versions, so we capture it verbatim
(state["_fmt"]) and reproduce it exactly — build is byte-exact regardless.

state = {
  "shot":    {"d","x","y","power","spin"},
  "initial": [ball,...],   # seg0 balls (entering the shot)
  "final":   [ball,...],   # seg1 balls (resulting layout)
  "stripes": int,
  "_fmt":    {...}          # internal: exact delimiter layout for byte-exact build
}
ball = {"x","y","rot","alpha","num","vx","vy","vz","pocketed":bool}
"""

from ..registry import GameSpec, register


def _ball(rec):
    p = rec.split(",")
    return {"x": float(p[0]), "y": float(p[1]), "rot": float(p[2]),
            "alpha": float(p[3]), "num": int(float(p[4])),
            "vx": float(p[5]), "vy": float(p[6]), "vz": float(p[7]),
            "pocketed": float(p[3]) < 1.0}


def _ball_str(b):
    return "%f,%f,%f,%f,%d,%f,%f,%f" % (b["x"], b["y"], b["rot"], b["alpha"],
                                        b["num"], b["vx"], b["vy"], b["vz"])


def _split_seg(seg):
    """seg -> dict(head,has_balls,lead,records,trail,rest). Byte-exact reversible."""
    head, sep, region = seg.partition("balls:")
    if not sep:                                    # this segment has no ball block
        return {"head": seg, "has_balls": False, "lead": False,
                "records": [], "trail": False, "rest": ""}
    amp = region.find("&")                         # optional "&stripes:.." suffix
    balls_str, rest = (region[:amp], region[amp:]) if amp >= 0 else (region, "")
    toks = balls_str.split("#")
    return {"head": head, "has_balls": True,
            "lead": bool(toks) and toks[0] == "",
            "records": [t for t in toks if t != ""],
            "trail": bool(toks) and toks[-1] == "", "rest": rest}


def _join_seg(f, records):
    if not f["has_balls"]:
        return f["head"]
    body = "#".join(records)
    return (f["head"] + "balls:" + ("#" if f["lead"] else "") + body
            + ("#" if f["trail"] else "") + f["rest"])


def parse(replay: str, env: dict):
    segs = replay.split("|")
    shot = {"d": 0.0, "x": 0.0, "y": 0.0, "power": 0.0, "spin": 0}
    for tok in segs[0].split("balls:")[0].split("&"):
        if ":" in tok:
            k, v = tok.split(":", 1)
            k = k.strip()
            if k == "p":
                shot["power"] = float(v)
            elif k in ("d", "x", "y"):
                shot[k] = float(v)
            elif k == "s":
                shot["spin"] = int(float(v))
    fmt = {"segs": []}
    balls_by_seg = []
    for seg in segs:
        f = _split_seg(seg)
        fmt["segs"].append(f)
        balls_by_seg.append([_ball(r) for r in f["records"]])
    stripes = 0
    if "stripes:" in replay:
        stripes = int(float(replay.split("stripes:")[1].split("&")[0].split("|")[0]))
    # A pool replay has N segments (usually 2, sometimes 3-4 for multi-stage
    # shots). We keep balls per-segment for exact rebuild; initial/final are
    # convenience aliases for the first and last ball-bearing segments.
    with_balls = [b for b in balls_by_seg if b]
    return {"shot": shot, "segments": balls_by_seg,
            "initial": with_balls[0] if with_balls else [],
            "final": with_balls[-1] if with_balls else [],
            "stripes": stripes, "_fmt": fmt}


def build(state, env):
    fmt = state.get("_fmt", {}).get("segs")
    if fmt:
        segments = state.get("segments")
        if segments is None:  # rebuild from initial/final aliases if segments absent
            segments = [state.get("initial", [])] + \
                       [[]] * (len(fmt) - 2) + [state.get("final", [])] \
                       if len(fmt) >= 2 else [state.get("initial", [])]
        out = []
        for i, f in enumerate(fmt):
            recs = [_ball_str(b) for b in (segments[i] if i < len(segments) else [])]
            out.append(_join_seg(f, recs))
        return "|".join(out)
    # fallback layout (building a state from scratch, no captured format)
    s = state["shot"]
    head = "&d:%f&x:%f&y:%f&p:%f&s:%d&" % (
        s["d"], s["x"], s["y"], s["power"], int(s["spin"]))
    seg0 = _join_seg({"head": head, "has_balls": True, "lead": True,
                      "trail": False, "rest": ""},
                     [_ball_str(b) for b in state.get("initial", [])])
    seg1 = _join_seg({"head": "", "has_balls": True, "lead": False, "trail": True,
                      "rest": "&stripes:%d" % state.get("stripes", 0)},
                     [_ball_str(b) for b in state.get("final", [])])
    return seg0 + "|" + seg1


register(GameSpec(
    name="pool", tokens=["pool", "pool2", "pool3"], players=2,
    parse=parse, build=build, doc=__doc__,
))
