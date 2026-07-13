"""Connect 4 / Four in a Row (game=connect).

replay = "board:<cells>|move:<col>,<row>,<player>"
  * cells: flat comma list of 42 ints (0=empty, 1=player1, 2=player2), laid out
    ROW-MAJOR on a 7-column x 6-row board (index = row*7 + col).
  * move: the disc to drop THIS turn — col, row, player. The board is the state
    *before* this move (the move cell is empty in `cells`; confirmed 19/19).
    Note: `size` in the envelope is the win length (4 = "connect 4"), NOT a
    board dimension.

state = {
  "cells":  [int, ...],          # flat board (row-major), exactly as on the wire
  "cols":   7, "rows": 6,        # grid dimensions (confirmed from move columns)
  "grid":   [[int]*7]*6,         # convenience 2D view, row 0 = top
  "move":   {"col": int, "row": int, "player": int} | None  # the drop to apply
}
CONFIRMED reversible (byte-exact) and grid orientation confirmed against 19/19
fixtures.
"""

from ..registry import GameSpec, register


COLS, ROWS = 7, 6   # GamePigeon Four-in-a-Row board (42 cells, row-major)


def parse(replay: str, env: dict):
    cells, move = [], None
    cols = COLS
    for part in replay.split("|"):
        if part.startswith("board:"):
            body = part[len("board:"):]
            cells = [int(x) for x in body.split(",") if x != ""]
        elif part.startswith("move:"):
            m = part[len("move:"):].split(",")
            if len(m) >= 3:
                move = {"col": int(m[0]), "row": int(m[1]), "player": int(m[2])}
    rows = (len(cells) // cols) if cols else 0
    grid = [cells[r * cols:(r + 1) * cols] for r in range(rows)] if rows else []
    return {"cells": cells, "cols": cols, "rows": rows, "grid": grid, "move": move}


def build(state, env):
    out = "board:" + ",".join(str(int(c)) for c in state["cells"])
    m = state.get("move")
    if m is not None:
        out += "|move:%d,%d,%d" % (m["col"], m["row"], m["player"])
    return out


def render(state) -> str:
    """ASCII board (top row first). '.'=empty, 'X'=p1, 'O'=p2."""
    sym = {0: ".", 1: "X", 2: "O"}
    return "\n".join(" ".join(sym.get(c, "?") for c in row) for row in state["grid"])


register(GameSpec(
    name="connect4", tokens=["connect"], players=2,
    parse=parse, build=build, doc=__doc__,
))
