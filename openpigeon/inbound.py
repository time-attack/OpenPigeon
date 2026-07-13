"""Receive path — turn a provider's inbound object into a Move. No SQLite, ever.

Both supported providers hand you the incoming message as a JSON-ish object:

* **Linq** delivers a `message.received` webhook (HTTP POST). The GamePigeon
  balloon URL lives in `data.parts[]`; sender + chat are in `data.sender_handle`
  and `data.chat`.
* **Photon** delivers messages over its gRPC stream (spectrum-ts `app.messages`,
  usually bridged to your Python service as JSON). An app balloon shows up as a
  `richlink` content whose `url` is the GamePigeon URL.

Rather than hard-code one shape, we walk the object and pull out the GamePigeon
URL wherever it is, then decode it with the codec. Provider helpers add the
sender/chat routing so your reply goes to the right place.
"""

from typing import Any, Optional

from .move import Move, read

# A GamePigeon URL is either the encrypted move (`...ver=52&data=...`) or the
# plaintext invite (`https://gamepigeonapp.com/?game=...`).
_MARKERS = ("gamepigeonapp.com", "game=pool", "game=", "&data=", "ver=52")


def looks_like_gamepigeon(url: str) -> bool:
    if not isinstance(url, str):
        return False
    if url.startswith("data:?ver="):
        return True
    return any(mk in url for mk in _MARKERS) and ("data=" in url or "game=" in url)


def extract_url(obj: Any) -> Optional[str]:
    """Recursively find the first GamePigeon URL anywhere in a nested object."""
    if isinstance(obj, str):
        return obj if looks_like_gamepigeon(obj) else None
    if isinstance(obj, dict):
        # prefer obvious url-bearing keys first
        for key in ("url", "URL", "href", "link"):
            v = obj.get(key)
            if isinstance(v, str) and looks_like_gamepigeon(v):
                return v
        for v in obj.values():
            found = extract_url(v)
            if found:
                return found
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            found = extract_url(v)
            if found:
                return found
    return None


class Inbound:
    """A received GamePigeon message, decoded + with reply routing attached.

        inbound = openpigeon.from_webhook(request.json)   # Linq
        inbound = openpigeon.from_photon(message_dict)    # Photon
        if inbound:
            print(inbound.move.game, inbound.move.state)
            reply_url = inbound.move.reply(bot_id="ME", state=...)
            provider.send(reply_url, to=inbound.reply_to, chat_id=inbound.chat_id)
    """

    def __init__(self, move: Move, reply_to: Optional[str],
                 chat_id: Optional[str], raw_url: str, provider: str):
        self.move = move
        self.reply_to = reply_to      # phone/handle to send the reply to
        self.chat_id = chat_id        # provider conversation id (if any)
        self.raw_url = raw_url
        self.provider = provider

    @property
    def is_invite(self) -> bool:
        return self.move.is_invite

    def __repr__(self):
        return "<Inbound %s game=%s num=%s from=%s>" % (
            self.provider, self.move.game, self.move.num, self.reply_to)


def from_object(obj: Any, reply_to: Optional[str] = None,
                chat_id: Optional[str] = None, provider: str = "unknown"
                ) -> Optional[Inbound]:
    """Generic: find a GamePigeon URL in `obj` and build an Inbound, or None."""
    url = extract_url(obj)
    if not url:
        return None
    return Inbound(read(url), reply_to, chat_id, url, provider)
