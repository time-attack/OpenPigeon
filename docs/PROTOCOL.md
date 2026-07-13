# The GamePigeon iMessage protocol

Reverse-engineered by static analysis of GamePigeon 2.2.6
(`com.gamerdelights.gamepigeon`) and validated against thousands of real
messages. This is the spec OpenPigeon implements.

## Balloon identity

Every game rides one Messages app-extension balloon. To render on the
recipient's device, a message part must carry:

| field | value |
|---|---|
| team id | `EWFNLB79LQ` |
| bundle id | `com.gamerdelights.gamepigeon.ext` |
| app store id | `1124197642` |
| plugin id | `com.apple.messages.MSMessageExtensionBalloonPlugin:EWFNLB79LQ:com.gamerdelights.gamepigeon.ext` |

## Two kinds of URL

1. **New-game invite** — plaintext, no cipher:
   ```
   https://gamepigeonapp.com/?game=<token>&version=5&tver=5&ver=9999&build=9999&num=0&ios=1&player=1&id=<16>&player_id_new=<20>
   ```
   `ver=9999&build=9999` is the "any version" sentinel — without it a recipient
   on a newer build sees "opponent needs to update".

2. **In-game move** — encrypted:
   ```
   data:?ver=52&data=<percent-encoded ciphertext>
   ```
   GamePigeon reads `ver`/`data` from the query via `NSURLComponents`, so the
   scheme/host don't matter — the same state on
   `https://gamepigeonapp.com/?ver=52&data=...` renders identically. That https
   form is what the Photon provider needs (it drops custom schemes on-device).
   Use `openpigeon.to_https(url)` or `Move.reply(..., https=True)`.

## The cipher

The move ciphertext is a **length-seeded anagram** — a permutation of the
plaintext, no key beyond the length:

```
srand48(len * 239)                 # POSIX LCG: a=0x5DEECE66D, c=0xB, mod 2^48
out = []
src = list(plaintext)
for _ in range(len):
    idx = floor(drand48() * len(src))
    out.append(src.pop(idx))       # pop from the shrinking list
ciphertext = "".join(out)
```

Decryption replays the identical index sequence to invert the permutation.
Round-trips all captured moves (`ver` 51 and 52) byte-for-byte.

## The state envelope

Decrypting a move yields a query string. Common fields:

```
sender, player1, player2, game, id, player (=whose turn is next),
num (=move counter), replay, version, tver, ios, avatar1, avatar2, build, ...
```

Two encoding layers:

* **Outer** (`data=` param): escape `% & = ? #`; everything else literal. Any
  valid percent-encoding decodes correctly — byte-identical reproduction of a
  capture is neither guaranteed nor required.
* **Inner** (`replay` value inside the plaintext): `&`→`%26`, `#`→`%23`,
  `|`→`%7C`; `:` and `,` stay literal.

## Turn rule

The incoming `player` names whose turn is next — i.e. the recipient (your bot).
To reply:

1. `player{that slot}` = your bot id (claim your slot),
2. `sender` = your bot id,
3. `player` = the other slot (hand the turn back),
4. `num` = num + 1.

**Gotcha:** the recipient only loads mid-game state when BOTH `player1` and
`player2` are present. The break message has only `player1`; your first reply
must establish `player2`. OpenPigeon's `Move.reply()` does all of this.

## Per-game `replay` layout

Only the `game=` token and the `replay`/envelope layout differ per game — see
[GAMES.md](GAMES.md), generated from each game module.

## Trust model

Turn-based, no server, no physics referee. The sending client is authoritative
over its turn's outcome, so a well-formed state is accepted as-is. OpenPigeon
gives you read/write of that state; it does not choose moves.
