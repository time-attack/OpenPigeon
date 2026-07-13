# 🕊️ OpenPigeon

**Integrate GamePigeon into your iMessage agent in a few lines of TypeScript.**

OpenPigeon is a clean, reverse-engineered SDK for GamePigeon's iMessage games. It
does one job — *turn an incoming message into a readable game state, and turn your
move into a URL you send back* — and stays out of the way. Works with
[Linq](https://linqapp.com) (webhooks) and [Photon](https://photon.codes)
(message stream).

> Real invites render **natively** on the recipient's phone — GamePigeon's own
> board, not a screenshot. Below: a bot built on OpenPigeon sending 8‑Ball and
> Cup Pong over iMessage.

<p align="center">
  <img src="docs/img/8ball.png" alt="8-Ball invite rendering natively in iMessage" width="46%">
  &nbsp;&nbsp;
  <img src="docs/img/cup-pong.png" alt="Cup Pong invite rendering natively in iMessage" width="46%">
</p>

```bash
npm install openpigeon
```

- ✅ **11 games** decoded — 8‑ball, cup pong, darts, sea battle, basketball, archery, mini golf, connect 4, word hunt, anagrams, word bites.
- ✅ **`move.state` is a plain object** — your agent reads the board directly.
- ✅ **Send + receive** adapters for Linq and Photon.
- ✅ **Native render** — over Linq the recipient's GamePigeon draws the real board (no image attached).
- ✅ **No AI, no SQLite, no Mac.** You receive from your provider's webhook/stream, never by scraping `chat.db`.
- ✅ **Zero runtime dependencies.** ESM + type declarations.

---

## 60-second tour

```ts
import * as op from "openpigeon";

// read any GamePigeon URL
const m = op.read(url);
m.game;   // "connect4"
m.num;    // 9
m.turn;   // 2  (whose turn is next)
m.state;  // { grid: [...], move: {...}, ... }  ← the board, as an object

// build your reply move
const replyUrl = m.reply({ botId: "MY-STABLE-ID", state: m.state });

// start a fresh game
op.invite("sea_battle");   // { url, id, ... }
```

No cipher, no percent-encoding, no MSMessage plumbing — `op.read()` / `Move.reply()`
handle all of it.

---

## Receive: parse a webhook / stream message (never SQLite)

### Linq — a complete bot (Express)

```ts
import express from "express";
import * as op from "openpigeon";

const app = express();
app.use(express.json());
const linq = new op.Linq({ token: process.env.LINQ_TOKEN!, fromNumber: "+1..." });
const BOT_ID = "my-stable-bot-id";

app.post("/webhook", async (req, res) => {
  res.sendStatus(200);
  const inbound = op.fromWebhook(req.body);        // -> Inbound | null
  if (!inbound || inbound.move.isInvite) return;

  const m = inbound.move;
  // ↓↓↓ your move selection goes here (OpenPigeon ships none) ↓↓↓
  const reply = m.reply({ botId: BOT_ID, state: m.state });
  await linq.send(reply, { to: inbound.replyTo!, chatId: inbound.chatId ?? undefined });
});

app.listen(8000);
```

Register a Linq webhook subscription (`message.received`) pointed at `POST /webhook`.
Full example: [`examples/linq-express-bot.ts`](examples/linq-express-bot.ts).

### Photon — one process, no bridge

```ts
import { Spectrum } from "spectrum-ts";
import { imessage, customizedMiniApp } from "spectrum-ts/providers/imessage";
import * as op from "openpigeon";

for await (const [space, message] of app.messages) {
  const inbound = op.fromPhotonMessage(message);   // -> Inbound | null
  if (!inbound || inbound.move.isInvite) continue;

  const m = inbound.move;
  const url = m.reply({ botId: BOT_ID, state: m.state, https: true }); // https carrier for Photon
  await space.send(customizedMiniApp(op.Photon.balloon(url, "your move!")));
}
```

Full example: [`examples/photon-bot.ts`](examples/photon-bot.ts).

---

## Seeing the board

Every game turns its wire format into a documented, JSON-serializable `state`.
Connect 4, for instance, even ships an ASCII renderer:

```ts
import * as op from "openpigeon";
import { render } from "openpigeon/games/connect4";

const m = op.read(url);
console.log(render(m.state));
// . . O X X X O
// . . X O . . .
// . . . . . . .
m.state.move;   // { col: 5, row: 1, player: 2 }
```

---

## Supported games

All 11 games decode to a friendly `state` and round-trip **byte-exact** against
real captured messages.

| game | `game=` token(s) | state carried in | what you can read |
|---|---|---|---|
| **pool** (8‑Ball) | `pool`, `pool2`, `pool3` | replay | shot (aim/power/spin) + every ball `{x,y,rot,alpha,num,vx,vy,vz,pocketed}` |
| **darts** | `darts` | replay | countdown scores + per-throw `{x,y,points,segment,mult,ring}` |
| **mini_golf** | `golf` | replay | stroke log per hole `{power,angle}` (+ opponent's) |
| **connect4** | `connect` | replay | 7×6 board grid + last `{col,row,player}` (+ `render()`) |
| **archery** | `archery` | replay | 5-int round state + throws `{player,x,y,z}` |
| **basketball** | `basketball` | replay (+replay2/3/4) | shots `{t,arc,spin,made}` across rounds |
| **cup_pong** | `beer` | replay | cups standing per side + throw records |
| **sea_battle** | `sea` | envelope + replay | board size, ships `{pos,hits,rot}`, shot grid, last shot |
| **word_hunt** | `hunt` | envelope | letter grid, per-player score + found words |
| **anagrams** | `anagrams` | envelope | letter pool, per-player score + found words |
| **wordbites** | `wordbites` | envelope | tile pieces, per-player score + found words |

Per-game `state` shapes are documented in [docs/GAMES.md](docs/GAMES.md).
Adding a game is one file — see [`src/games/pool.ts`](src/games/pool.ts).

## Supported providers

| provider | send | receive | notes |
|---|---|---|---|
| **Linq** | ✅ balloon + text (REST) | ✅ `message.received` webhook | end-to-end in pure TS; **native render** (Linq ships `liveLayoutInfo`) |
| **Photon** | ✅ via `spectrum-ts` in Node | ✅ gRPC message stream | one process, no bridge; moves ride an https carrier (`reply({ https: true })`) |

## What's supported

- Decode **invites** (plaintext) and **moves** (encrypted) for all 11 games.
- The full state **envelope** (`sender`, `player1/2`, `id`, `num`, `replay`, …) + the game-specific `replay`.
- **Build replies** with the verified turn rule (claim your slot, flip turn, bump `num`) via `Move.reply()`.
- **Fresh invites** for any game (`op.invite`), with `anyVersion` to dodge the "opponent needs to update" gate.
- **Native rendering** over Linq — the recipient's installed GamePigeon draws the board; OpenPigeon attaches no image.

---

## 🚫 Exclusions — what OpenPigeon does *not* do

Read this before you file an issue.

- **No AI, no move selection.** OpenPigeon reads and writes game state; it does **not** decide moves. Bring your own strategy (or a human). It is not a game engine and runs no physics.
- **It doesn't *play* games for you.** `read` → `reply` is a codec, not an opponent. Sending a legal, good, or winning move is your logic.
- **No real-time / "Play Now" online mode.** GamePigeon's live online mode is a real-time PlayerIO socket, not an iMessage payload — it can't ride the Linq/Photon message pipe. Only the **turn-based iMessage** games are supported.
- **No SQLite / `chat.db` scraping.** By design. You receive from your provider's webhook/stream. OpenPigeon never touches the Messages database and doesn't need a Mac.
- **Byte-identical reproduction of a *captured* message isn't guaranteed** — only *decode-correctness*. A rebuilt URL always decrypts to identical bytes (which is what the recipient parses), but the app's outer percent-escaping is content-dependent and not reproduced verbatim.
- **A few per-field *semantics* are inferred**, and flagged in each game module:
  - `cup_pong`: the ball-trajectory samples are kept as opaque 6-char tokens (exact numeric decode unconfirmed) — they round-trip exactly, but aren't decoded to coordinates.
  - `darts`: the bull (25/50) encoding is a best-guess (never appeared in captures).
  - Various `state` tuples (archery/sea_battle) are positionally inferred; the *encoding* is exact and reversible.
- **Photon sending happens in Node**, through `spectrum-ts` — Photon is a gRPC SDK, not a REST API. OpenPigeon gives you the exact `customizedMiniApp(...)` args (`op.Photon.balloon`), not the socket.
- **You bring the account + host.** OpenPigeon is the codec + adapters; you supply a Linq or Photon account and (for Linq) a public webhook endpoint. Add Linq **HMAC signature verification** before exposing a webhook publicly.
- **Not affiliated with GamePigeon.** OpenPigeon is an independent, interoperable reimplementation of a wire format, built from static analysis for interoperability. It ships **no** GamePigeon code or assets.

---

## How it works

Full reverse-engineered protocol spec — balloon identity, the length-seeded
anagram cipher, the state envelope, the turn rule — in
[docs/PROTOCOL.md](docs/PROTOCOL.md).

## Develop

```bash
npm test                # all game codecs (byte-exact vs real captures) + receive paths
node examples/quickstart.ts
npm run build           # tsc -> dist/
```

Requires Node ≥ 22 (runs `.ts` directly via type-stripping; builds with tsc 5.7+).

## Legal

Independent, interoperable reimplementation of a wire format, built from static
analysis for interoperability. Ships no GamePigeon code or assets. "GamePigeon"
is a trademark of its owner; this project is not affiliated with or endorsed by
them. MIT — see [LICENSE](LICENSE).
