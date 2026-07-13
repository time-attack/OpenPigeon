"""Quickstart — read a game, see the board, build a reply. No network.

    python examples/quickstart.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpigeon as op

FIX = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures")


def main():
    print("games:", ", ".join(sorted(op.games())), "\n")

    # a real Connect 4 move
    url = [x for x in json.load(open(os.path.join(FIX, "connect4.json")))
           if x["kind"] == "move"][0]["url"]
    m = op.read(url)
    print("game=%s  num=%s  turn->player%s" % (m.game, m.num, m.turn))

    from openpigeon.games.connect4 import render
    print("\nthe board (what an agent 'sees'):")
    print(render(m.state))
    print("\nlast move:", m.state["move"])

    reply = m.reply(bot_id="00000000-0000-4000-8000-OPENPIGEONBOT", state=m.state)
    print("\nreply URL:", reply[:70], "...")
    print("decodes back to num=%s" % op.read(reply).num)

    print("\nfresh invite:", op.invite("pool")["url"][:80], "...")


if __name__ == "__main__":
    main()
