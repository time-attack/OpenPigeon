"""Validate every game codec against real captured fixtures (byte-exact)."""

import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpigeon as op  # noqa: E402
from openpigeon.registry import by_name  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")

REPLAY_GAMES = ["pool", "darts", "mini_golf", "connect4", "archery",
                "basketball", "cup_pong", "sea_battle"]
ENV_GAMES = {
    "sea_battle": ["ships1", "ships2"],
    "word_hunt":  ["words_list1", "words_list2", "score1", "score2", "letters"],
    "anagrams":   ["words_list1", "words_list2", "letters"],
    "wordbites":  ["words_list1", "words_list2", "level", "letters"],
}


def _moves(game):
    with open(os.path.join(FIX, game + ".json")) as f:
        return [x for x in json.load(f) if x["kind"] == "move"]


def _check_replay(game):
    sp = by_name(game)
    ok = tot = 0
    for it in _moves(game):
        m = op.read(it["url"])
        raw = m.raw_replay
        if raw == "" and game != "cup_pong":
            continue
        tot += 1
        ok += (sp.build(sp.parse(raw, m.env), m.env) == raw)
    return ok, tot


def _check_env(game, fields):
    sp = by_name(game)
    to_env = importlib.import_module("openpigeon.games." + game).to_env
    ok = tot = 0
    for it in _moves(game):
        m = op.read(it["url"])
        env = m.env
        out = to_env(sp.parse(m.raw_replay, env))
        tot += 1
        ok += all(out.get(f, env.get(f, "")) == env.get(f, "")
                  for f in fields if f in env)
    return ok, tot


def main():
    fails = 0
    print("replay round-trip  build(parse(raw)) == raw")
    for g in REPLAY_GAMES:
        ok, tot = _check_replay(g)
        print("  %-11s %2d/%2d %s" % (g, ok, tot, "OK" if ok == tot else "FAIL"))
        fails += (ok != tot)
    print("envelope reversibility  to_env(parse(...)) == env")
    for g, fields in ENV_GAMES.items():
        ok, tot = _check_env(g, fields)
        print("  %-11s %2d/%2d %s" % (g, ok, tot, "OK" if ok == tot else "FAIL"))
        fails += (ok != tot)
    if fails:
        print("\n%d FAILED" % fails); sys.exit(1)
    print("\nALL CODECS OK")


if __name__ == "__main__":
    main()
