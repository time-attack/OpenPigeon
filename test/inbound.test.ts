/** Validate the receive path for both providers, wrapping real captured URLs in
 *  each provider's real inbound shape. Run: node test/inbound.test.ts */

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import * as op from "../src/index.ts";

const HERE = dirname(fileURLToPath(import.meta.url));
const aMove = (g: string): string =>
  JSON.parse(readFileSync(join(HERE, "vectors", g + ".json"), "utf8")).find((x: any) => x.kind === "move").url;

let pass = 0;
function assert(cond: boolean, name: string) {
  if (!cond) { console.error("FAIL", name); process.exitCode = 1; } else { console.log("PASS", name); pass++; }
}

// Linq webhook (message.received)
{
  const body = {
    event_type: "message.received", event_id: "evt_1",
    data: {
      chat: { id: "chat-1" }, direction: "inbound",
      sender_handle: { handle: "+15551234567" },
      parts: [{ type: "imessage_app", url: aMove("connect4"), caption: "x" }],
    },
  };
  const inb = op.fromWebhook(body);
  assert(!!inb && inb.provider === "linq", "linq: parsed");
  assert(inb!.move.game === "connect4", "linq: game");
  assert(inb!.replyTo === "+15551234567", "linq: replyTo");
  assert(inb!.chatId === "chat-1", "linq: chatId");
}

// Blooio webhook (message.received) — balloon pre-decoded into data.imessage_app.url
{
  const body = {
    type: "message.received", created_at: 1730000000000, organization_id: "org_1",
    data: {
      kind: "received", message_type: "imessage_app", text: "Your turn!",
      sender: "+15551234567", recipient: "+15557654321", chat_id: "chat_1",
      message_id: "msg_1", protocol: "imessage",
      imessage_app: {
        bundle_id: "com.gamerdelights.gamepigeon.ext", team_id: "EWFNLB79LQ",
        url: aMove("connect4"), caption: "Your turn!",
      },
    },
  };
  const inb = op.fromBlooioWebhook(body);
  assert(!!inb && inb.provider === "blooio", "blooio: parsed");
  assert(inb!.move.game === "connect4", "blooio: game");
  assert(inb!.replyTo === "+15551234567", "blooio: replyTo");
  assert(inb!.chatId === "chat_1", "blooio: chatId");
}

// Photon richlink message
{
  const msg = {
    id: "m1", platform: "iMessage", sender: { id: "+1555" },
    space: { id: "sp1" }, content: { type: "richlink", url: aMove("pool") },
  };
  const inb = op.fromPhotonMessage(msg);
  assert(!!inb && inb.provider === "photon", "photon: parsed");
  assert(inb!.move.game === "pool", "photon: game");
  assert(inb!.replyTo === "+1555", "photon: replyTo");
}

// non-GamePigeon -> null
assert(op.fromWebhook({ event_type: "message.received", data: { parts: [{ type: "text", value: "hi" }] } }) === null,
  "linq: ignores non-gamepigeon");
assert(op.fromPhotonMessage({ content: { type: "text", text: "hi" } }) === null,
  "photon: ignores non-gamepigeon");
assert(op.fromBlooioWebhook({ type: "message.received", data: { message_type: "text", text: "hi" } }) === null,
  "blooio: ignores non-gamepigeon");

// https carrier reply decodes back
{
  const m = op.read(aMove("pool"));
  const https = m.reply({ botId: "BOT", state: m.state, https: true });
  assert(https.startsWith("https://gamepigeonapp.com/?ver="), "reply: https carrier");
  assert(op.read(https).game === "pool", "reply: decodes back");
}

console.log(`\n${pass} inbound assertions passed`);
