"""Funkcje testowe z projektów 1 i 2 (benchmark_functions oraz opfunu)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import benchmark_functions as bf
import numpy as np
from opfunu.cec_based import cec2014


@dataclass(frozen=True)
class Benchmark:
    key: str
    label: str
    lower: float
    upper: float
    evaluate: Callable[[np.ndarray], float]
    f_star: float
    x_star: list[float]


def create_benchmark(key: str, dimensions: int) -> Benchmark:
    """Zwraca funkcję celu z dziedziną i minimum odczytanymi z biblioteki."""
    key = key.lower()
    if key == "griewank":
        func = bf.Griewank(n_dimensions=dimensions)
        lower, upper = func.suggested_bounds()
        minimum = func.minimum()
        return Benchmark(key, "Griewank", float(lower[0]), float(upper[0]),
                         lambda x: float(func(list(map(float, x)))),
                         float(minimum.score), list(minimum.position))
    if key == "schwefel":
        func = bf.Schwefel(n_dimensions=dimensions)
        lower, upper = func.suggested_bounds()
        minimum = func.minimum()
        return Benchmark(key, "Schwefel", float(lower[0]), float(upper[0]),
                         lambda x: float(func(list(map(float, x)))),
                         float(minimum.score), list(minimum.position))
    if key == "cec2014_f9":
        func = cec2014.F92014(ndim=dimensions)
        bounds = np.asarray(func.bounds, dtype=float)
        return Benchmark(key, "CEC 2014 F9 (Shifted and Rotated Rastrigin)",
                         float(bounds[0, 0]), float(bounds[0, 1]),
                         lambda x: float(func.evaluate(np.asarray(x, dtype=float))),
                         float(func.f_global), func.x_global.tolist())
    raise ValueError(f"Nieznana funkcja: {key}")


FUNCTIONS = ("griewank", "cec2014_f9", "schwefel")
