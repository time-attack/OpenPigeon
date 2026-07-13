"""End-to-end GamePigeon bot over Linq — a webhook server, ~30 lines.

No SQLite, no Mac, runs anywhere. Point your Linq webhook at POST /webhook.

    pip install openpigeon flask
    LINQ_TOKEN=linq_xxx python examples/linq_flask_bot.py
    # then: op.invite(...) + Linq.send(...) once to start a game, or let a user
    # invite your number.

This example plays a trivial "pass the turn back" move so you can see the wire
loop working. Swap `decide()` for your own logic — OpenPigeon has no AI.
"""

import os

from flask import Flask, request

import openpigeon as op

app = Flask(__name__)
linq = op.Linq(token=os.environ["LINQ_TOKEN"])
BOT_ID = "00000000-0000-4000-8000-OPENPIGEONBOT"   # keep stable per bot


def decide(move):
    """Return (state, env) for the reply. Here: re-send the board unchanged
    (a legal pass). Replace with your own move selection."""
    return move.state, None


@app.post("/webhook")
def webhook():
    inbound = op.from_webhook(request.get_json(force=True, silent=True) or {})
    if not inbound:
        return "", 204                       # not a GamePigeon message; ignore
    m = inbound.move
    print("received %s move #%s from %s" % (m.game, m.num, inbound.reply_to))
    if m.is_invite:
        return "", 204                       # someone invited us; wait for a move
    state, env = decide(m)
    reply_url = m.reply(bot_id=BOT_ID, state=state, env=env)
    linq.send(reply_url, to=inbound.reply_to, chat_id=inbound.chat_id,
              caption="Your move!")
    return "", 200


@app.get("/start")
def start():
    """GET /start?to=+1555...&game=pool  — send a fresh invite."""
    game = request.args.get("game", "pool")
    to = request.args["to"]
    inv = op.invite(game)
    linq.send(inv["url"], to=to, caption="Wanna play?")
    return {"sent": True, "game": game, "id": inv["id"]}


if __name__ == "__main__":
    app.run(port=8000)
