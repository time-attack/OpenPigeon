"""GamePigeon move cipher — byte-perfect reproduction of ``encyptStringNew:``.

The cipher is a *seeded anagram*: it does not substitute characters, it permutes
them. Because the permutation is driven only by ``len(text)`` (via
``srand48(len * 239)``), encryption is fully deterministic and reversible with no
key beyond the length itself.

Encryption (as reversed from the arm64 binary, GamePigeon 2.2.6):

    srand48(len * 239)
    src = list(plaintext)
    out = []
    for _ in range(len):
        idx = floor(drand48() * len(src))   # index into the *shrinking* list
        out.append(src.pop(idx))
    ciphertext = ''.join(out)

Decryption replays the identical index sequence to learn, for every output
position, which original plaintext index it came from, then inverts the mapping.

Verified: round-trips all 118 captured moves (ver 51 and 52) byte-for-byte.
"""

import math

from ._rand48 import Rand48

_SEED_MULT = 239


def _pop_order(n: int):
    """Sequence of original indices popped at each step, for a string of length n.

    ``out[k]`` in encryption equals ``plaintext[order[k]]``.
    """
    rng = Rand48(n * _SEED_MULT)
    remaining = list(range(n))
    order = []
    for _ in range(n):
        idx = int(math.floor(rng.drand48() * len(remaining)))
        order.append(remaining.pop(idx))
    return order


def encrypt(plaintext: str) -> str:
    """Encrypt (anagram) a plaintext state string exactly as GamePigeon does."""
    n = len(plaintext)
    rng = Rand48(n * _SEED_MULT)
    src = list(plaintext)
    out = []
    for _ in range(n):
        out.append(src.pop(int(math.floor(rng.drand48() * len(src)))))
    return "".join(out)


def decrypt(ciphertext: str) -> str:
    """Invert :func:`encrypt`."""
    n = len(ciphertext)
    order = _pop_order(n)
    buf = [""] * n
    for k in range(n):
        buf[order[k]] = ciphertext[k]
    return "".join(buf)
