"""Validate the receive path for both providers using real captured URLs
wrapped in the providers' real inbound shapes."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpigeon as op  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _a_move(game):
    with open(os.path.join(FIX, game + ".json")) as f:
        return [x for x in json.load(f) if x["kind"] == "move"][0]["url"]


def test_linq_webhook():
    url = _a_move("connect4")
    body = {
        "event_type": "message.received", "event_id": "evt_1",
        "data": {
            "chat": {"id": "chat-1"}, "direction": "inbound",
            "sender_handle": {"handle": "+15551234567"},
            "parts": [{"type": "imessage_app", "url": url, "caption": "x"}],
        },
    }
    inb = op.from_webhook(body)
    assert inb is not None and inb.provider == "linq"
    assert inb.move.game == "connect4"
    assert inb.reply_to == "+15551234567"
    assert inb.chat_id == "chat-1"


def test_photon_richlink():
    url = _a_move("pool")
    msg = {"id": "m1", "platform": "iMessage", "sender": {"id": "+1555"},
           "space": {"id": "sp1"}, "content": {"type": "richlink", "url": url}}
    inb = op.from_photon(msg)
    assert inb is not None and inb.provider == "photon"
    assert inb.move.game == "pool"
    assert inb.reply_to == "+1555"


def test_non_gamepigeon_returns_none():
    assert op.from_webhook({"event_type": "message.received",
                            "data": {"parts": [{"type": "text", "value": "hi"}]}}) is None
    assert op.from_photon({"content": {"type": "text", "text": "hi"}}) is None


def test_reply_https_carrier():
    url = _a_move("pool")
    m = op.read(url)
    https = m.reply(bot_id="BOT", state=m.state, https=True)
    assert https.startswith("https://gamepigeonapp.com/?ver=")
    assert op.read(https).game == "pool"   # decodes back


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("PASS", name); n += 1
    print("\n%d inbound tests passed" % n)
