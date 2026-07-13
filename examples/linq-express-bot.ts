// End-to-end GamePigeon bot over Linq — an Express webhook server, ~25 lines.
// No SQLite, no Mac, runs anywhere. Point your Linq webhook at POST /webhook.
//
//   npm i express openpigeon
//   LINQ_TOKEN=linq_xxx node examples/linq-express-bot.ts
//
// This plays a trivial "pass the turn back" move so you can see the wire loop.
// Swap `decide()` for your own move selection — OpenPigeon has no AI.

import express from "express";
import * as op from "openpigeon";

const app = express();
app.use(express.json());

const linq = new op.Linq({ token: process.env.LINQ_TOKEN! });
const BOT_ID = "00000000-0000-4000-8000-OPENPIGEONBOT"; // keep stable per bot

function decide(move: op.Move): { state?: any; env?: Record<string, string> } {
  // re-send the board unchanged (a legal pass). Replace with your logic.
  return { state: move.state };
}

app.post("/webhook", async (req, res) => {
  const inbound = op.fromWebhook(req.body);
  if (!inbound) return res.sendStatus(204);         // not a GamePigeon message
  const m = inbound.move;
  console.log(`received ${m.game} move #${m.num} from ${inbound.replyTo}`);
  if (m.isInvite) return res.sendStatus(204);        // wait for the first move
  const { state, env } = decide(m);
  const url = m.reply({ botId: BOT_ID, state, env });
  await linq.send(url, { to: inbound.replyTo!, chatId: inbound.chatId ?? undefined, caption: "Your move!" });
  res.sendStatus(200);
});

// GET /start?to=+1555...&game=pool  — send a fresh invite
app.get("/start", async (req, res) => {
  const inv = op.invite(String(req.query.game ?? "pool"));
  await linq.send(inv.url, { to: String(req.query.to), caption: "Wanna play?" });
  res.json({ sent: true, game: inv.game, id: inv.id });
});

app.listen(8000, () => console.log("listening on :8000"));
