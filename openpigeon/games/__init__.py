"""Import every game module so its GameSpec registers on package import.

Each module is independent; a broken/absent one only disables that one game.
"""

import importlib

_MODULES = [
    "pool", "cup_pong", "darts", "sea_battle", "basketball", "archery",
    "mini_golf", "connect4", "word_hunt", "anagrams", "wordbites",
]

for _m in _MODULES:
    try:
        importlib.import_module("." + _m, __name__)
    except Exception as _e:  # pragma: no cover - keep other games working
        import sys
        print("gamepigeon: game module %r failed to load: %s" % (_m, _e),
              file=sys.stderr)
