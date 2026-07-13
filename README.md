# 🕊️ OpenPigeon

**Integrate GamePigeon into your iMessage agent in a few lines of Python.**

OpenPigeon is a clean, reverse-engineered SDK for GamePigeon's iMessage games.
It gives you one job — *turn an incoming message into a readable game state, and
turn your move into a URL you send back* — and gets out of the way. Works with
[Linq](https://linqapp.com) (webhooks) and [Photon](https://photon.codes)
(message stream).

- ✅ **10+ games** decoded: pool/8-ball, cup pong, darts, sea battle, basketball,
  archery, mini golf, connect 4, word hunt, anagrams, word bites.
- ✅ **`move.state` is a plain dict** — an agent can read the board directly.
- ✅ **Send + receive** adapters for Linq and Photon.
- ✅ **No AI, no SQLite, no Mac.** You receive from your provider's
  webhook/stream, not by scraping `chat.db`.
- ✅ **Zero dependencies** (stdlib only; examples optionally use Flask).

```bash
pip install openpigeon
```

## The entire API

```python
import openpigeon as op

# ── RECEIVE ── in your webhook / message handler ──────────────────────────
inbound = op.from_webhook(request.json)     # Linq webhook body   -> Inbound | None
inbound = op.from_photon(message_dict)      # Photon stream msg   -> Inbound | None

if inbound:
    m = inbound.move
    m.game        # "connect4"
    m.state       # {"grid": [...], "move": {...}, ...}  ← the board, as a dict
    m.turn        # whose turn is next

    # ── DECIDE ── your logic here (OpenPigeon ships none) ─────────────────
    m.state["move"] = {"col": 3, "row": 0, "player": 2}

    # ── REPLY ── build the move URL ───────────────────────────────────────
    reply_url = m.reply(bot_id="MY-STABLE-ID", state=m.state)

    # ── SEND ── via your provider ─────────────────────────────────────────
    op.Linq(token="linq_...").send(reply_url, to=inbound.reply_to,
                                   chat_id=inbound.chat_id)

# start a fresh game
op.invite("sea_battle")     # -> {"url": "...", "id": "...", ...}
```

That's the whole surface. No cipher, no percent-encoding, no MSMessage plumbing —
OpenPigeon handles all of it under `op.read()` / `Move.reply()`.

## Seeing the board

Every game turns its wire format into a documented, JSON-serializable `state`.
For example, Connect 4:

```python
m = op.read(url)
from openpigeon.games.connect4 import render
print(render(m.state))
# . . O X X X O
# . . X O . . .
# . . . . . . .
# ...
print(m.state["move"])   # {"col": 5, "row": 1, "player": 2}
```

Each game's exact `state` shape is documented in [docs/GAMES.md](docs/GAMES.md).

## Providers

### Linq (webhooks — pure Python, end to end)

```python
linq = op.Linq(token="linq_...")
inbound = op.from_webhook(request.json)          # message.received event
linq.send(reply_url, to=inbound.reply_to, chat_id=inbound.chat_id)
```

See [`examples/linq_flask_bot.py`](examples/linq_flask_bot.py) — a complete bot
in ~30 lines.

### Photon (message stream — Python decodes, Node sends)

Photon holds a gRPC stream via `spectrum-ts` (Node). OpenPigeon decodes the
message in Python and gives you the exact `customizedMiniApp(...)` args to send:

```python
inbound = op.from_photon(message_dict)           # richlink balloon
reply_url = inbound.move.reply(bot_id="ME", state=..., https=True)  # https carrier
op.Photon.balloon(reply_url)                     # -> args for spectrum-ts
```

See [`examples/photon_bridge.mjs`](examples/photon_bridge.mjs) +
[`examples/photon_service.py`](examples/photon_service.py).

## Adding a game

One file in `openpigeon/games/`. Copy [`pool.py`](openpigeon/games/pool.py):
implement `parse(replay, env) -> state`, `build(state, env) -> replay`, and
`register(GameSpec(...))`. That's it.

## How it works

See [docs/PROTOCOL.md](docs/PROTOCOL.md) for the full reverse-engineered spec
(balloon identity, the anagram cipher, the state envelope, the turn rule).

## Trust model & scope

GamePigeon is turn-based with no server or physics referee, so the sending
client is authoritative over its turn. OpenPigeon reads and writes that state —
**it does not decide moves.** Bring your own strategy (or a human).

## Tests

```bash
python tests/test_codec.py      # all game codecs, byte-exact vs real fixtures
python tests/test_inbound.py    # Linq + Photon receive paths
python examples/quickstart.py   # read/see-board/reply, no network
```

## Legal

OpenPigeon is an independent, interoperable reimplementation of a wire format,
built from static analysis for interoperability. It ships no GamePigeon code or
assets. "GamePigeon" is a trademark of its owner; this project is not affiliated
with or endorsed by them. MIT licensed — see [LICENSE](LICENSE).
