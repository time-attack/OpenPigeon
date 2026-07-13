"""Cup Pong / Beer Pong (game token = "beer").

A cup-pong turn's ``replay`` is a "|"-joined list of segments. In every
captured sample the order is:  one starting board, one or more throws, one
ending board:

    board:<cups1>&<cups2> | move:<path><status?>&<markers> | ... | board:<cups1>&<cups2>

CONFIRMED (fully decoded, byte-exact):
  * board:<cups1>&<cups2>
      Two comma-separated lists of the cup indices STILL STANDING, one per
      player. Cups are numbered 0..9 (a 10-cup rack). An empty side is "".
      e.g. "board:0,1,2,3,4,5,6,7,8,9&0,2,3,4,5,6,7,8,9" -> p1 has all 10,
      p2 is missing cup 1.
  * move: trailing "&<markers>" -> ``markers`` is a list of ints (comma
      separated). These are increasing frame/tick indices at which events
      (bounces / cup hits) occurred during the throw. [meaning INFERRED;
      values preserved exactly].
  * move: the ball trajectory ``path`` is a string of fixed 6-character
      records. Sometimes a single extra digit char follows the last record,
      just before "&"; that is captured as ``status`` (an int, else None).
      It appears to flag the throw outcome. [status meaning INFERRED].

INFERRED / NOT numerically decoded (kept as raw sub-strings):
  * Each 6-char path record appears to be three 2-char big-endian values
      (a sampled x/y[/z] position of the ball over time) in a custom ~74-symbol
      URL-safe digit alphabet. The exact base/offset could not be pinned from
      the captured data alone, so records are exposed VERBATIM as 6-char
      tokens rather than guessed floats. Concatenating them reproduces the
      path byte-for-byte.

state (friendly) = {
  "board_start": {"cups1": [int,...], "cups2": [int,...]},
  "throws": [
     {"records": ["6-char token", ...],  # raw trajectory samples (see above)
      "status":  int | None,             # trailing outcome digit, if present
      "markers": [int, ...]},            # trailing "&"-list (event ticks)
     ...
  ],
  "board_end": {"cups1": [int,...], "cups2": [int,...]},
  # Fallback used only for replays that don't match the board/move/board
  # layout (e.g. an empty replay): {"raw": "<full replay string>"}.
}
"""

from ..registry import GameSpec, register


def _cups(s):
    return [int(x) for x in s.split(",")] if s else []


def _cups_str(lst):
    return ",".join(str(c) for c in lst)


def _parse_board(seg):
    a, b = seg[len("board:"):].split("&", 1)
    return {"cups1": _cups(a), "cups2": _cups(b)}


def _build_board(b):
    return "board:%s&%s" % (_cups_str(b["cups1"]), _cups_str(b["cups2"]))


def _parse_move(seg):
    body = seg[len("move:"):]
    head, sep, tail = body.rpartition("&")
    if sep == "":            # no markers section
        head, tail = body, ""
    markers = [int(x) for x in tail.split(",")] if tail else []
    status = None
    if len(head) % 6 == 1:   # trailing outcome digit
        status = int(head[-1])
        head = head[:-1]
    records = [head[i:i + 6] for i in range(0, len(head), 6)]
    return {"records": records, "status": status, "markers": markers}


def _build_move(m):
    head = "".join(m["records"])
    if m["status"] is not None:
        head += str(m["status"])
    tail = ",".join(str(x) for x in m["markers"])
    return "move:%s&%s" % (head, tail)


def parse(replay: str, env: dict):
    segs = replay.split("|")
    boards = [s for s in segs if s.startswith("board:")]
    moves = [s for s in segs if s.startswith("move:")]
    # only handle the canonical board / move+ / board shape; else pass through
    if (len(segs) < 2 or len(boards) != 2 or len(boards) + len(moves) != len(segs)
            or not segs[0].startswith("board:") or not segs[-1].startswith("board:")):
        return {"raw": replay}
    return {
        "board_start": _parse_board(segs[0]),
        "throws": [_parse_move(s) for s in moves],
        "board_end": _parse_board(segs[-1]),
    }


def build(state, env):
    if "raw" in state:
        return state["raw"]
    parts = [_build_board(state["board_start"])]
    parts += [_build_move(m) for m in state["throws"]]
    parts.append(_build_board(state["board_end"]))
    return "|".join(parts)


register(GameSpec(
    name="cup_pong", tokens=["beer"], players=2,
    parse=parse, build=build, doc=__doc__,
))
