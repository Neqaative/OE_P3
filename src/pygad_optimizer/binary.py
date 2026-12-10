"""Reprezentacja binarna: chromosom 0/1 złożony z bloków po `bits` genów na zmienną."""
from __future__ import annotations

from math import ceil, log2

import numpy as np


def bits_for_precision(lower: float, upper: float, precision: float) -> int:
    """Najmniejsza liczba bitów, dla której krok siatki nie przekracza `precision`."""
    return max(1, ceil(log2((upper - lower) / precision + 1)))


class BinaryCodec:
    def __init__(self, lower: float, upper: float, dimensions: int, bits: int) -> None:
        self.lower, self.upper = lower, upper
        self.dimensions, self.bits = dimensions, bits
        self.num_genes = dimensions * bits
        # Wagi pozycji w bloku: pierwszy bit jest najbardziej znaczący.
        self._weights = 2 ** np.arange(bits - 1, -1, -1, dtype=np.float64)
        self._max_value = 2 ** bits - 1

    def decodeInd(self, individual) -> np.ndarray:
        """Dzieli osobnika na `dimensions` bloków po `bits` bitów i mapuje je na [lower, upper].

        Np. dla 60 bitów i 3 zmiennych: bity 0-19 to x1, 20-39 to x2, 40-59 to x3.
        """
        genes = np.asarray(individual, dtype=np.float64).reshape(self.dimensions, self.bits)
        genes = np.clip(np.rint(genes), 0, 1)  # zabezpieczenie: gen musi być 0 lub 1
        integers = genes @ self._weights
        return self.lower + integers / self._max_value * (self.upper - self.lower)

    @property
    def step(self) -> float:
        return (self.upper - self.lower) / self._max_value
