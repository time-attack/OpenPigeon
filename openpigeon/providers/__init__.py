"""Transport adapters. The codec is provider-agnostic; these just move URLs."""

from .linq import Linq
from .photon import Photon

__all__ = ["Linq", "Photon"]
