"""Python half of the Photon bridge (pairs with photon_bridge.mjs).

The Node bridge POSTs each incoming spectrum-ts message here as JSON; we decode
it, compute the reply, and return {"reply_url", "caption"}.

    pip install openpigeon flask
    python examples/photon_service.py     # listens on :8000/photon
"""

from flask import Flask, request

import openpigeon as op

app = Flask(__name__)
BOT_ID = "00000000-0000-4000-8000-OPENPIGEONBOT"


@app.post("/photon")
def photon():
    inbound = op.from_photon(request.get_json(force=True, silent=True) or {})
    if not inbound or inbound.move.is_invite:
        return {}
    m = inbound.move
    print("photon: %s move #%s from %s" % (m.game, m.num, inbound.reply_to))
    reply_url = m.reply(bot_id=BOT_ID, state=m.state, https=True)  # https for Photon
    return {"reply_url": reply_url, "caption": "Your move!"}


if __name__ == "__main__":
    app.run(port=8000)
