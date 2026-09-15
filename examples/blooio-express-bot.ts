// End-to-end GamePigeon bot over Blooio — an Express webhook server.
// No SQLite, no Mac, runs anywhere. Point your Blooio webhook at POST /webhook.
//
//   npm i express openpigeon
//   BLOOIO_API_KEY=api_xxx BLOOIO_FROM=+15551234567 \
//     BLOOIO_WEBHOOK_SECRET=whsec_xxx ADMIN_TOKEN=secret \
//     node examples/blooio-express-bot.ts
//
// This plays a trivial "pass the turn back" move so you can see the wire loop.
// Swap `decide()` for your own move selection — OpenPigeon has no AI.

import crypto from "node:crypto";
import express from "express";
import * as op from "openpigeon";

const app = express();

const bloo = new op.Blooio({
  apiKey: process.env.BLOOIO_API_KEY!,
  fromNumber: process.env.BLOOIO_FROM!, // your Blooio iMessage number
});
const BOT_ID = "00000000-0000-4000-8000-OPENPIGEONBOT"; // keep stable per bot
const WEBHOOK_SECRET = process.env.BLOOIO_WEBHOOK_SECRET ?? ""; // whsec_...

// Fail closed, but loudly: without the secret every webhook is rejected (401),
// so a bot that forgets this env var would run but never reply. Warn at startup
// (and again on the first rejected request) instead of dying silently.
if (!WEBHOOK_SECRET) {
  console.warn(
    "[blooio] BLOOIO_WEBHOOK_SECRET is not set — every /webhook request will be " +
      "rejected with 401 and the bot will never reply. Set it to your whsec_... " +
      "signing secret (POST /v4/webhooks response) to receive moves.",
  );
}

function decide(move: op.Move): { state?: any; env?: Record<string, string> } {
  // re-send the board unchanged (a legal pass). Replace with your logic.
  return { state: move.state };
}

// Verify Blooio's `X-Blooio-Signature: t=...,v1=...` header (HMAC-SHA256 over
// `${t}.${rawBody}`) before trusting a webhook — otherwise anyone could POST a
// body and make your bot spend your account. This needs the RAW body, so the
// route below uses express.raw (not express.json).
function verifyBlooioSignature(rawBody: Buffer, header: unknown): boolean {
  if (!WEBHOOK_SECRET || typeof header !== "string") return false;
  const t = header.split(",").find((p) => p.startsWith("t="))?.slice(2);
  const v1 = header.split(",").find((p) => p.startsWith("v1="))?.slice(3);
  if (!t || !v1) return false;
  if (Math.floor(Date.now() / 1000) - Number(t) > 300) return false; // replay guard
  const expected = crypto
    .createHmac("sha256", WEBHOOK_SECRET)
    .update(`${t}.${rawBody.toString()}`)
    .digest("hex");
  const a = Buffer.from(v1, "hex");
  const b = Buffer.from(expected, "hex");
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

app.post(
  "/webhook",
  express.raw({ type: "application/json" }),
  (req, res) => {
    if (!verifyBlooioSignature(req.body as Buffer, req.headers["x-blooio-signature"])) {
      console.warn(
        WEBHOOK_SECRET
          ? "[blooio] rejected /webhook: invalid or missing X-Blooio-Signature"
          : "[blooio] rejected /webhook: BLOOIO_WEBHOOK_SECRET is unset (see startup warning)",
      );
      return res.sendStatus(401);
    }
    // Ack immediately so a provider retry can't double-fire our reply, then do
    // the outbound send after responding and log (don't throw) on failure.
    res.sendStatus(200);
    const inbound = op.fromBlooioWebhook(JSON.parse((req.body as Buffer).toString()));
    if (!inbound || inbound.move.isInvite) return; // wait for the first real move
    const m = inbound.move;
    console.log(`received ${m.game} move #${m.num} from ${inbound.replyTo}`);
    const { state, env } = decide(m);
    const url = m.reply({ botId: BOT_ID, state, env });
    bloo
      .send(url, { to: inbound.replyTo!, caption: "Your move!" })
      .catch((err) => console.error("reply send failed:", err));
  },
);

// GET /start?to=%2B15551234567&game=pool  — send a fresh invite.
// Admin-only: guard with a bearer token so a public host can't spend your
// account. `to` must be URL-encoded (a leading + becomes %2B) and is required.
app.get("/start", async (req, res) => {
  if (!process.env.ADMIN_TOKEN || req.headers.authorization !== `Bearer ${process.env.ADMIN_TOKEN}`) {
    return res.sendStatus(401);
  }
  const to = String(req.query.to ?? "");
  if (!/^\+[1-9]\d{6,14}$/.test(to)) {
    return res
      .status(400)
      .json({ error: "`to` must be an E.164 number, URL-encoded (e.g. ?to=%2B15551234567)" });
  }
  const inv = op.invite(String(req.query.game ?? "pool"));
  try {
    await bloo.send(inv.url, { to, caption: "Wanna play?" });
  } catch (err) {
    return res.status(502).json({ error: String(err) });
  }
  res.json({ sent: true, game: inv.game, id: inv.id });
});

app.listen(8000, () => console.log("listening on :8000"));
