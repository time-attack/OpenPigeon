# Game reference

Every game exposes `move.state` as a plain, JSON-serializable dict/list. This
file is generated from each game module's docstring (`openpigeon/games/`).

| friendly name | `game=` token(s) | state carried in |
|---|---|---|
| `anagrams` | `anagrams` | envelope |
| `archery` | `archery` | replay |
| `basketball` | `basketball` | replay |
| `connect4` | `connect` | replay |
| `cup_pong` | `beer` | replay |
| `darts` | `darts` | replay |
| `mini_golf` | `golf` | replay |
| `pool` | `pool`, `pool2`, `pool3` | replay |
| `sea_battle` | `sea` | envelope + replay |
| `word_hunt` | `hunt` | envelope |
| `wordbites` | `wordbites` | envelope |

## anagrams  (`anagrams`)

```
Anagrams (game=anagrams) — scramble a letter pool into words.

State lives in ENVELOPE fields (replay is empty). Inner sep %7C='|'.
  * letters      the scramble pool (e.g. "EKAWLY").
  * lang         language pack.
  * game_name/caption/start  invite metadata (percent-encoded text).
  * score1/2, words1/2, words_list1/2  per-player results (words joined by '|').
  * winner       winner marker.

state = {
  "letters": str,
  "lang": str,
  "players": [ {"score": int, "count": int, "words": [str, ...]}, {...} ],
  "winner": str,
}
to_env() re-encodes the word lists back to the exact envelope form. CONFIRMED
reversible on fixtures.
```

## archery  (`archery`)

```
Archery (game=archery).

replay = "state:<S>|move:<M>|move:<M>|...|state:<S>"
  * leading state = the 5-int state BEFORE this turn's throws.
  * trailing state = the 5-int state AFTER.
  * each move = one arrow: "<player>,<x>,<y>,<z>" (player int; x,y,z floats, %f).
    x,y = aim offsets; z = draw/distance (clusters at -14.4, -26.4 ... per range).

state = {
  "state_before": [int, int, int, int, int],
  "state_after":  [int, int, int, int, int],
  "throws": [ {"player": int, "x": float, "y": float, "z": float}, ... ]
}
The 5-int state tuple is preserved verbatim; positionally it tracks round /
scores / turn flags (exact semantics inferred, encoding is exact). CONFIRMED
reversible.
```

## basketball  (`basketball`)

```
Basketball (game=basketball).

replay = "|"-joined shot records, each "<t>,<arc>,<spin>,<made>":
  * t     int   — sample/time tick (monotonic within the animation).
  * arc   float — release arc/angle (fixed 3 decimals on the wire).
  * spin  int   — spin flag (0 in all captures).
  * made  int   — 1 = basket made, 0 = missed.

The envelope also carries replay2/replay3/replay4 (same record format) for the
other shot sets/rounds; these ride along in the envelope untouched on reply and
are surfaced read-only under state["extra"]. score1/score2/round/winner live in
the envelope too.

state = {
  "shots": [ {"t": int, "arc": float, "spin": int, "made": int}, ... ],
  "extra": { "replay2": [shots...], "replay3": [...], "replay4": [...] }  # read-only
}
CONFIRMED reversible for the main replay.
```

## connect4  (`connect`)

```
Connect 4 / Four in a Row (game=connect).

replay = "board:<cells>|move:<col>,<row>,<player>"
  * cells: flat comma list of 42 ints (0=empty, 1=player1, 2=player2), laid out
    ROW-MAJOR on a 7-column x 6-row board (index = row*7 + col).
  * move: the disc to drop THIS turn — col, row, player. The board is the state
    *before* this move (the move cell is empty in `cells`; confirmed 19/19).
    Note: `size` in the envelope is the win length (4 = "connect 4"), NOT a
    board dimension.

state = {
  "cells":  [int, ...],          # flat board (row-major), exactly as on the wire
  "cols":   7, "rows": 6,        # grid dimensions (confirmed from move columns)
  "grid":   [[int]*7]*6,         # convenience 2D view, row 0 = top
  "move":   {"col": int, "row": int, "player": int} | None  # the drop to apply
}
CONFIRMED reversible (byte-exact) and grid orientation confirmed against 19/19
fixtures.
```

## cup_pong  (`beer`)

```
Cup Pong / Beer Pong (game token = "beer").

A cup-pong turn's ``replay`` is a "|"-joined list of segments. In every
captured sample the order is:  one starting board, one or more throws, one
ending board:

    board:<cups1>&<cups2> | move:<path><status?>&<markers> | ... | board:<cups1>&<cups2>

CONFIRMED (fully decoded, byte-exact):
  * board:<cups1>&<cups2>
      Two comma-separated lists of the cup indices STILL STANDING, one per
      player. Cups are numbered 0..9 (a 10-cup rack). An empty side is "".
      e.g. "board:0,1,2,3,4,5,6,7,8,9&0,2,3,4,5,6,7,8,9" -> p1 has all 10,
      p2 is missing cup 1.
  * move: trailing "&<markers>" -> ``markers`` is a list of ints (comma
      separated). These are increasing frame/tick indices at which events
      (bounces / cup hits) occurred during the throw. [meaning INFERRED;
      values preserved exactly].
  * move: the ball trajectory ``path`` is a string of fixed 6-character
      records. Sometimes a single extra digit char follows the last record,
      just before "&"; that is captured as ``status`` (an int, else None).
      It appears to flag the throw outcome. [status meaning INFERRED].

INFERRED / NOT numerically decoded (kept as raw sub-strings):
  * Each 6-char path record appears to be three 2-char big-endian values
      (a sampled x/y[/z] position of the ball over time) in a custom ~74-symbol
      URL-safe digit alphabet. The exact base/offset could not be pinned from
      the captured data alone, so records are exposed VERBATIM as 6-char
      tokens rather than guessed floats. Concatenating them reproduces the
      path byte-for-byte.

state (friendly) = {
  "board_start": {"cups1": [int,...], "cups2": [int,...]},
  "throws": [
     {"records": ["6-char token", ...],  # raw trajectory samples (see above)
      "status":  int | None,             # trailing outcome digit, if present
      "markers": [int, ...]},            # trailing "&"-list (event ticks)
     ...
  ],
  "board_end": {"cups1": [int,...], "cups2": [int,...]},
  # Fallback used only for replays that don't match the board/move/board
  # layout (e.g. an empty replay): {"raw": "<full replay string>"}.
}
```

## darts  (`darts`)

```
Darts (game=darts).

replay = "state:A,B|move:R|move:R|...|move:R|state:A,B"
  * The leading  state:A,B  is the running score BEFORE this turn.
  * The trailing state:A,B  is the running score AFTER this turn.
  * Between them come this turn's throws (usually 3, sometimes fewer when the
    turn ends early on a win/bust). Each is one comma record.

state:A,B  (CONFIRMED)
  A = player1's remaining score, B = player2's remaining score.
  Darts is a countdown game: in mode 101/301/501 each player starts at that
  number and subtracts every throw; 0 == that player has finished (won).
  A bust (a turn that would take a player below 0) leaves the score unchanged,
  so before==after for the busting player. The slot that changes across a turn
  is the thrower's (env 'player' / the sender's player index).

throw record R = "i,x,y,points,segment,mult"  (6 fields)
  i        (CONFIRMED) throw/dart index — always 0 in all observed data;
           preserved verbatim as "index".
  x        (CONFIRMED) aim X, float in ~[-0.4, 0.4]. Horizontal aim offset.
  y        (CONFIRMED) aim Y, float in ~[0.0, 0.87]. Vertical aim offset.
  points   (CONFIRMED) points scored by this throw (0 == miss).
  segment  (CONFIRMED) dartboard wedge number hit, 0..20 (0 == miss/outside).
  mult     (CONFIRMED) ring multiplier: 0 = single (x1), 2 = double, 3 = triple.
           Bull (25/50) was not present in samples; if it exists it would most
           likely appear as segment=25 with mult 0/2. Invariant that holds for
           all observed data: points == segment * (mult if mult>0 else 1).

state (friendly) = {
  "scores":     [A, B],          # remaining scores BEFORE this turn (ints)
  "scores_end": [A, B],          # remaining scores AFTER this turn (ints)
  "throws": [                    # this turn's throws, in order
      {"index": int,             # raw field 0 (always 0)
       "x": float, "y": float,   # aim offsets
       "points": int,            # points scored
       "segment": int,           # wedge number hit (0 = miss)
       "mult": int,              # 0=single, 2=double, 3=triple
       "ring": str},             # friendly: "miss"/"single"/"double"/"triple"
      ...
  ],
}
env carries: mode (101/301/501 start score), style1/style2 (0 in samples).
```

## mini_golf  (`golf`)

```
Mini Golf (game token=``golf``).

Each turn's ``replay`` is the sending player's *complete stroke log so far*, one
entry per shot, grouped by hole:

    replay = "hole0 | hole1 | ..."          (holes separated by '|')
    hole   = "shot0 & shot1 & ..."          (shots separated by '&')
    shot   = "power,angle"

  * ``power`` — shot strength, float, observed range 0..300 (clamped at
    300.000000 = max backswing). Always printed with ``%f`` (6 decimals).
  * ``angle`` — aim direction in radians, float (observed roughly -3.14..3.14),
    ``%f`` formatted.

Holes accumulate across turns: turn N shows every hole the sender has completed
plus the one in progress, so the replay only ever grows. The two players keep
independent logs — the recipient/opponent's log lives in the ``replay2``
envelope field (same grammar but URL-inner-encoded: ``&``->``%26``,
``|``->``%7C``, and NOT decoded by the envelope layer). ``parse`` decodes it into
``opponent_holes`` for convenience; ``build`` reconstructs only ``replay`` (the
sender's log) — ``replay2`` is carried through the envelope untouched by
``reply()``.

state (friendly) = {
  "holes":          [ [ {"power":float, "angle":float}, ... ],  # hole 0 shots
                      ... ],                                     # from replay
  "opponent_holes": [ [ {"power":float, "angle":float}, ... ], ... ],  # replay2
}

CONFIRMED (byte-exact round-trip on all fixtures): grammar, the two floats per
shot, and ``%f`` formatting.
INFERRED (consistent with data, not proven from the binary): the semantic
meaning power=strength / angle=radians, the 0..300 power clamp, and that
``replay``/``replay2`` are the sender's vs opponent's stroke logs. ``seed`` and
``mode`` (=5 in every fixture) travel in the envelope and are not part of the
replay; they presumably pick the course/hole layout but are left as raw env
fields.
```

## pool  (`pool`, `pool2`, `pool3`)

```
8-Ball / Pool (game=pool, pool2, pool3). Reference game module.

replay = "seg0|seg1"
  seg0 (the shot):   &d:<dur>&x:<aimX>&y:<aimY>&p:<power>&s:<spin>&balls:<blk0>
  seg1 (the result): balls:<blk1>&stripes:<k>
ball record = "x,y,rot,alpha,num,vx,vy,vz"
  alpha<1 => pocketed; num: 0=cue, 1-7 solids, 8=eight, 9-15 stripes.

The ball blocks use '#' between records, but the exact leading/trailing '#'
placement varies between segments and app versions, so we capture it verbatim
(state["_fmt"]) and reproduce it exactly — build is byte-exact regardless.

state = {
  "shot":    {"d","x","y","power","spin"},
  "initial": [ball,...],   # seg0 balls (entering the shot)
  "final":   [ball,...],   # seg1 balls (resulting layout)
  "stripes": int,
  "_fmt":    {...}          # internal: exact delimiter layout for byte-exact build
}
ball = {"x","y","rot","alpha","num","vx","vy","vz","pocketed":bool}
```

## sea_battle  (`sea`)

```
Sea Battle / Battleship (game=sea).

Most state lives in ENVELOPE fields (not the tiny replay). Inner separators are
percent-encoded in the envelope: %7C='|', %26='&', %20=' '.

Envelope fields:
  * size        board dimension (e.g. 10 => 10x10).
  * ships1/ships2   fleet, ships joined by '|'; each ship is
        "pos:<x>,<y>&num:<h0,h1,...>&rot:<r>"
        pos = origin cell; num = per-cell hit flags (1=hit,0=intact);
        rot = orientation (0/1). Ship length = len(num).
  * bullets1/bullets2  flat size*size grid of shots (0/1), comma-separated.
  * mode        fleet spec (e.g. "1,2,3,4" ship sizes).
  * skip_ships/skip_bullets  previous snapshot (same encoding).
replay = a '|'-separated list of shots, each "<col>,<row>" (may be a single shot
         or the full sequence of shots fired this game).

state = {
  "size": int,
  "shots": [[col, row], ...],   # all shots in the replay, in order
  "last_shot": [col, row] | None,
  "ships1": [ {"pos":[x,y], "hits":[int,...], "rot":int}, ... ],
  "ships2": [ ... ],
  "bullets1": [int, ...],   # flat shot grid
  "bullets2": [int, ...],
}
Ship + bullet codecs are reversible (see to_env). Full-message byte-exactness is
guaranteed by the envelope layer regardless. CONFIRMED reversible on fixtures.
```

## word_hunt  (`hunt`)

```
Word Hunt (game=hunt) — Boggle-style letter grid.

State lives in ENVELOPE fields (replay is empty). Inner sep %7C='|'.
  * letters      the grid letters as one string; 16 chars => 4x4 grid.
  * lang         language pack (e.g. "en", "gp_en2").
  * score1/2     each player's score.
  * words1/2     each player's word count.
  * words_list1/2  words found, joined by '|' (trailing '|' preserved).
  * winner       "<uuid>|<code>" winner marker.

state = {
  "letters": str,
  "grid": [[str]*cols]*rows,   # square grid if len(letters) is a perfect square
  "lang": str,
  "players": [ {"score": int, "count": int, "words": [str, ...]}, {...} ],
  "winner": str,
}
to_env() re-encodes the word lists back to the exact envelope form. CONFIRMED
reversible on fixtures.
```

## wordbites  (`wordbites`)

```
Word Bites (game=wordbites) — build words from letter tiles/pieces.

State lives in ENVELOPE fields (replay is empty). Inner seps %7C='|', %26='&'.
  * letters      loose letter pool (short string).
  * level        the tile pieces: pieces joined by '&'; each piece is
                 "<orient>|<x>|<y>|<letters>" (orient 1/2 = horizontal/vertical
                 pair; x,y = board cell; letters = the tile's characters).
  * lang, mode
  * score1/2, words1/2, words_list1/2  per-player results (words joined by '|').
  * winner

state = {
  "letters": str,
  "lang": str,
  "pieces": [ {"orient": int, "x": int, "y": int, "letters": str}, ... ],
  "players": [ {"score": int, "count": int, "words": [str, ...]}, {...} ],
  "winner": str,
}
`orient` semantics (1 vs 2) inferred; the encoding is exact. to_env() re-encodes
level + word lists. CONFIRMED reversible on fixtures.
```
