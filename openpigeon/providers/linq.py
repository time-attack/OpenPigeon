"""Linq provider — send GamePigeon balloons over the Linq REST API and parse the
`message.received` webhook. Pure stdlib (urllib); no third-party dependencies.

Send:
    linq = Linq(token="linq_...", from_number="+1...")
    linq.send(url, to="+1...")              # url from openpigeon.invite()/Move.reply()

Receive (in your webhook handler):
    inbound = linq.from_webhook(request.json)
    if inbound:
        reply = inbound.move.reply(bot_id="ME", state=...)
        linq.send(reply, to=inbound.reply_to, chat_id=inbound.chat_id)
"""

import json
import urllib.request
from typing import Optional

from ..identity import APP_NAME, APP_STORE_ID, BUNDLE_ID, TEAM_ID
from ..inbound import Inbound, extract_url
from ..move import read

BASE = "https://api.linqapp.com/api/partner/v3"


def app_part(url: str, caption: str = "GamePigeon") -> dict:
    """The `imessage_app` message part carrying a GamePigeon balloon.

    Field names follow the Linq partner API; centralized here so you can tweak
    them in one place if the API revs.
    """
    return {
        "type": "imessage_app",
        "team_id": TEAM_ID,
        "bundle_id": BUNDLE_ID,
        "app_store_id": APP_STORE_ID,
        "app_name": APP_NAME,
        "url": url,
        "caption": caption,
        "fallback_text": caption,
    }


class Linq:
    def __init__(self, token: str, from_number: Optional[str] = None):
        self.token = token
        self.from_number = from_number

    # -- HTTP -----------------------------------------------------------------
    def _post(self, path: str, body: dict) -> dict:
        req = urllib.request.Request(BASE + path,
                                     data=json.dumps(body).encode(), method="POST")
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req) as r:
            raw = r.read().decode()
        return json.loads(raw) if raw else {}

    def phone_numbers(self) -> dict:
        req = urllib.request.Request(BASE + "/phone_numbers")
        req.add_header("Authorization", "Bearer " + self.token)
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode())

    # -- send -----------------------------------------------------------------
    def send(self, url: str, to: Optional[str] = None, caption: str = "GamePigeon",
             chat_id: Optional[str] = None) -> dict:
        """Send any GamePigeon URL (invite or move) as a balloon."""
        part = app_part(url, caption)
        if chat_id:
            return self._post("/chats/%s/messages" % chat_id, {"parts": [part]})
        body = {"to": to, "parts": [part]}
        if self.from_number:
            body["from"] = self.from_number
        return self._post("/chats", body)

    # -- receive --------------------------------------------------------------
    @staticmethod
    def from_webhook(body: dict) -> Optional[Inbound]:
        """Parse a Linq webhook body into an Inbound, or None if not GamePigeon.

        Handles the `message.received` (v3, 2026-02-03) shape:
          body.data.parts[]         -> the GamePigeon balloon url
          body.data.sender_handle.handle  -> reply target
          body.data.chat.id               -> conversation id
        Also tolerant of older/flatter shapes.
        """
        if not isinstance(body, dict):
            return None
        if body.get("event_type") not in (None, "message.received", "message_received"):
            # only inbound message events carry a playable move
            if "received" not in str(body.get("event_type", "")):
                return None
        data = body.get("data", body)
        url = extract_url(data)
        if not url:
            return None
        sender = data.get("sender_handle") or {}
        reply_to = sender.get("handle") if isinstance(sender, dict) else sender
        reply_to = reply_to or data.get("from") or data.get("sender")
        chat = data.get("chat") or {}
        chat_id = chat.get("id") if isinstance(chat, dict) else chat
        return Inbound(read(url), reply_to, chat_id, url, "linq")
