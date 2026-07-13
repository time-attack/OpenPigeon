# 🕊️ OpenPigeon

**Integrate GamePigeon into your iMessage agent in a few lines of TypeScript.**

OpenPigeon is a clean, reverse-engineered SDK for GamePigeon's iMessage games. It
does one job — *turn an incoming message into a readable game state, and turn
your move into a URL you send back* — and stays out of the way. Works with
[Linq](https://linqapp.com) (webhooks) and [Photon](https://photon.codes)
(message stream).

- ✅ **10+ games** decoded: 8-ball, cup pong, darts, sea battle, basketball,
  archery, mini golf, connect 4, word hunt, anagrams, word bites.
- ✅ **`move.state` is a plain object** — your agent reads the board directly.
- ✅ **Send + receive** adapters for Linq and Photon.
- ✅ **No AI, no SQLite, no Mac.** You receive from your provider's
  webhook/stream — never by scraping `chat.db`.
- ✅ **Zero runtime dependencies.** Ships ESM + type declarations.

```bash
npm install openpigeon
```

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

That's the whole idea. No cipher, no percent-encoding, no MSMessage plumbing —
`op.read()` / `Move.reply()` handle all of it.

---

## Receive: parse a webhook / stream message (never SQLite)

### Linq — a complete bot (Express)

```ts
import express from "express";
import * as op from "openpigeon";

const app = express();
app.use(express.json());
const linq = new op.Linq({ token: process.env.LINQ_TOKEN! });
const BOT_ID = "my-stable-bot-id";

app.post("/webhook", async (req, res) => {
  const inbound = op.fromWebhook(req.body);       // -> Inbound | null
  if (!inbound || inbound.move.isInvite) return res.sendStatus(204);

  const m = inbound.move;
  // ↓↓↓ your move selection goes here (OpenPigeon ships none) ↓↓↓
  const reply = m.reply({ botId: BOT_ID, state: m.state });
  await linq.send(reply, { to: inbound.replyTo!, chatId: inbound.chatId ?? undefined });
  res.sendStatus(200);
});

app.listen(8000);
```

Point your Linq webhook (event `message.received`) at `POST /webhook`. Full file:
[`examples/linq-express-bot.ts`](examples/linq-express-bot.ts).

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
  await space.send(customizedMiniApp(op.Photon.balloon(url, "Your move!")));
}
```

Full file: [`examples/photon-bot.ts`](examples/photon-bot.ts).

---

## Seeing the board

Every game turns its wire format into a documented, JSON-serializable `state`.
Connect 4, for instance:

```ts
import * as op from "openpigeon";
import { render } from "openpigeon/games/connect4";

const m = op.read(url);
console.log(render(m.state));
// . . O X X X O
// . . X O . . .
// . . . . . . .
// ...
m.state.move;   // { col: 5, row: 1, player: 2 }
```

Each game's exact `state` shape is in [docs/GAMES.md](docs/GAMES.md).

---

## API

| call | returns | what it does |
|---|---|---|
| `op.read(url)` | `Move` | decode any invite/move URL |
| `op.invite(game, opts?)` | `{ url, id, ... }` | build a fresh-game invite |
| `op.fromWebhook(body)` | `Inbound \| null` | parse a Linq webhook |
| `op.fromPhotonMessage(msg)` | `Inbound \| null` | parse a Photon message |
| `op.gameList()` | `{name: tokens[]}` | registered games |
| `m.reply({botId, state?, replay?, env?, https?})` | `string` | build your move URL |
| `new op.Linq({token}).send(url, {to, chatId?})` | `Promise` | send a balloon |
| `op.Photon.balloon(url, caption?)` | args for `customizedMiniApp()` | Photon send spec |

`Inbound` = `{ move, replyTo, chatId, provider, isInvite }`.

---

## Adding a game

One file in `src/games/`. Copy [`pool.ts`](src/games/pool.ts): export
`parse(replay, env) => state`, `build(state, env) => replay`, and
`register({ name, tokens, parse, build })`.

## How it works

Full reverse-engineered spec — balloon identity, the anagram cipher, the state
envelope, the turn rule — in [docs/PROTOCOL.md](docs/PROTOCOL.md).

## Trust model & scope

GamePigeon is turn-based with no server or physics referee, so the sending
client is authoritative over its turn. OpenPigeon reads and writes that state —
**it does not decide moves.** Bring your own strategy (or a human).

## Develop

```bash
npm test              # all game codecs (byte-exact vs real captures) + receive paths
node examples/quickstart.ts
npm run build         # tsc -> dist/
```

Requires Node ≥ 22 (runs `.ts` directly via type-stripping; builds with tsc 5.7+).

## Legal

Independent, interoperable reimplementation of a wire format, built from static
analysis for interoperability. Ships no GamePigeon code or assets. "GamePigeon"
is a trademark of its owner; this project is not affiliated with or endorsed by
them. MIT — see [LICENSE](LICENSE).
