"""Photon provider — receive over Photon's message stream, and build the balloon
spec to send from your Node/spectrum-ts process.

Photon is NOT webhook-based: spectrum-ts holds a long-lived gRPC stream and you
read messages from `app.messages` in Node. Most Python services consume those
messages as JSON (e.g. the Photon sidecar forwards each one to a loopback
endpoint). So OpenPigeon splits Photon into two halves:

  RECEIVE (Python) — parse whatever message object you got from the stream:
      inbound = Photon.from_message(message_dict)
      # app balloons arrive as content.type == "richlink" with content.url

  SEND (Node)      — the actual send happens in spectrum-ts. OpenPigeon gives
      you the exact args for customizedMiniApp():
          Photon.balloon(url, caption="Your move!")
      Hand that dict to spectrum-ts in your Node process (see examples/).
"""

from typing import Optional

from ..identity import APP_NAME, APP_STORE_ID, BUNDLE_ID, TEAM_ID
from ..inbound import Inbound, extract_url
from ..move import read


class Photon:
    # -- send spec (consumed by spectrum-ts in Node) --------------------------
    @staticmethod
    def balloon(url: str, caption: str = "Your move!",
                image_path: Optional[str] = None) -> dict:
        """Args for spectrum-ts `customizedMiniApp(...)`. GamePigeon needs an
        https carrier URL (Photon drops custom schemes on-device), which is what
        openpigeon.invite()/Move.reply() already produce for the invite; for a
        move, wrap the ciphertext as https (see Move.as_https())."""
        spec = {
            "appName": APP_NAME,
            "teamId": TEAM_ID,
            "extensionBundleId": BUNDLE_ID,
            "appStoreId": APP_STORE_ID,
            "url": url,
            "layout": {"caption": caption, "imageTitle": caption},
        }
        if image_path:
            spec["layout"]["image"] = image_path  # JPEG path; Node reads bytes
        return spec

    # -- receive --------------------------------------------------------------
    @staticmethod
    def from_message(message: dict) -> Optional[Inbound]:
        """Parse a spectrum-ts Message (as JSON) into an Inbound, or None.

        Reads `content.url` for richlink balloons; falls back to a deep scan.
        Sender is `sender.id`/`sender.handle`; conversation is `space.id`.
        """
        if not isinstance(message, dict):
            return None
        url = None
        content = message.get("content")
        if isinstance(content, dict) and content.get("type") == "richlink":
            url = content.get("url")
        if not url:
            url = extract_url(message)
        if not url:
            return None
        sender = message.get("sender") or {}
        reply_to = (sender.get("handle") or sender.get("id")
                    if isinstance(sender, dict) else sender)
        space = message.get("space") or {}
        chat_id = space.get("id") if isinstance(space, dict) else space
        return Inbound(read(url), reply_to, chat_id, url, "photon")
