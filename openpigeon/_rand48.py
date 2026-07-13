"""POSIX srand48/drand48 linear congruential generator.

GamePigeon's move cipher (``encyptStringNew:``) seeds ``srand48(len * 239)`` and
pulls ``drand48()`` values to drive a deterministic anagram shuffle. This module
reproduces the C library's 48-bit LCG exactly so the shuffle is byte-perfect.

State recurrence:  X = (a * X + c) mod 2^48   with  a = 0x5DEECE66D, c = 0xB.
srand48(seed):     X = (seed << 16) | 0x330E
drand48():         advance, then return X / 2^48   (a double in [0, 1)).
"""

_A = 0x5DEECE66D
_C = 0xB
_MASK = (1 << 48) - 1
_TWO48 = float(1 << 48)


class Rand48:
    """Deterministic reproduction of glibc srand48/drand48."""

    __slots__ = ("state",)

    def __init__(self, seed: int):
        self.srand48(seed)

    def srand48(self, seed: int) -> None:
        self.state = ((int(seed) << 16) | 0x330E) & _MASK

    def _next(self) -> int:
        self.state = (_A * self.state + _C) & _MASK
        return self.state

    def drand48(self) -> float:
        return self._next() / _TWO48
