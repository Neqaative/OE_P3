"""Operatory dla reprezentacji rzeczywistej z projektu 2, dostosowane do PyGAD.

PyGAD wywołuje własne krzyżowanie jako f(parents, offspring_size, ga_instance), a mutację
jako f(offspring, ga_instance). Krzyżowanie musi zwrócić tablicę offspring_size[0] potomków.
Losowanie odbywa się generatorem ga_instance.numpy_random_generator, więc wynik zależy
wyłącznie od random_seed.
"""
from __future__ import annotations

import numpy as np

# Parametry ustawiane przez runner przed startem algorytmu (zgodnie z P2).
SETTINGS = {"lower": -1.0, "upper": 1.0, "alpha": 0.5, "beta": 0.25, "sigma": 0.05,
            "objective": None}


def _clip(x: np.ndarray) -> np.ndarray:
    return np.clip(x, SETTINGS["lower"], SETTINGS["upper"])


def _pairs(parents: np.ndarray, offspring_size, ga_instance):
    """Kolejne pary rodziców jak w przykładzie PyGAD: (k, k+1) modulo liczba rodziców.

    Dla BLX-α-β i krzyżowania linearnego potrzebna jest jakość rodziców; bierzemy ją
    z last_generation_fitness i indeksów wybranych rodziców (bez dodatkowych ocen).
    """
    fitness = None
    indices = getattr(ga_instance, "last_generation_parents_indices", None)
    if indices is not None and ga_instance.last_generation_fitness is not None:
        fitness = np.asarray(ga_instance.last_generation_fitness, dtype=float)[indices]
    n = parents.shape[0]
    for k in range(offspring_size[0]):
        i, j = k % n, (k + 1) % n
        yield k, parents[i].astype(float), parents[j].astype(float), \
            (None if fitness is None else (fitness[i], fitness[j]))


def arithmetic_crossover(parents, offspring_size, ga_instance):
    rng = ga_instance.numpy_random_generator
    offspring = np.empty(offspring_size, dtype=float)
    for k, a, b, _ in _pairs(parents, offspring_size, ga_instance):
        w = rng.random_sample()
        # Para dzieci z P2: w*a+(1-w)*b oraz (1-w)*a+w*b; naprzemiennie bierzemy jedno z nich.
        offspring[k] = w * a + (1 - w) * b if k % 2 == 0 else (1 - w) * a + w * b
    return _clip(offspring)


def linear_crossover(parents, offspring_size, ga_instance):
    """Trzech kandydatów: (a+b)/2, 1.5a-0.5b, -0.5a+1.5b; zostaje najlepszy z nich."""
    objective = SETTINGS["objective"]
    offspring = np.empty(offspring_size, dtype=float)
    for k, a, b, _ in _pairs(parents, offspring_size, ga_instance):
        candidates = _clip(np.array([(a + b) / 2, 1.5 * a - 0.5 * b, -0.5 * a + 1.5 * b]))
        scores = [objective(c) for c in candidates]
        offspring[k] = candidates[int(np.argmin(scores))]
    return offspring


def blx_alpha_crossover(parents, offspring_size, ga_instance):
    rng, alpha = ga_instance.numpy_random_generator, SETTINGS["alpha"]
    offspring = np.empty(offspring_size, dtype=float)
    for k, a, b, _ in _pairs(parents, offspring_size, ga_instance):
        d = np.abs(a - b)
        offspring[k] = rng.uniform(np.minimum(a, b) - alpha * d, np.maximum(a, b) + alpha * d)
    return _clip(offspring)


def blx_alpha_beta_crossover(parents, offspring_size, ga_instance):
    """Przedział rozszerzony o α·d od strony lepszego rodzica i o β·d od strony gorszego."""
    rng, alpha, beta = ga_instance.numpy_random_generator, SETTINGS["alpha"], SETTINGS["beta"]
    offspring = np.empty(offspring_size, dtype=float)
    for k, a, b, fit in _pairs(parents, offspring_size, ga_instance):
        if fit is not None and fit[1] > fit[0]:  # PyGAD maksymalizuje fitness
            a, b = b, a  # a = lepszy rodzic
        d = np.abs(a - b)
        low = np.where(a <= b, a - alpha * d, b - beta * d)
        high = np.where(a <= b, b + beta * d, a + alpha * d)
        offspring[k] = rng.uniform(low, high)
    return _clip(offspring)


def average_crossover(parents, offspring_size, ga_instance):
    offspring = np.empty(offspring_size, dtype=float)
    for k, a, b, _ in _pairs(parents, offspring_size, ga_instance):
        offspring[k] = (a + b) / 2
    return offspring


def gaussian_mutation(offspring, ga_instance):
    """Mutacja Gaussa wg szablonu z instrukcji: w każdym potomku mutation_num_genes
    losowych współrzędnych dostaje szum N(0, sigma*(upper-lower)). Tyle samo genów
    zmienia wbudowana mutacja random, dlatego obie mutacje można porównać wprost."""
    rng = ga_instance.numpy_random_generator
    count = max(1, int(getattr(ga_instance, "mutation_num_genes", 1) or 1))
    scale = SETTINGS["sigma"] * (SETTINGS["upper"] - SETTINGS["lower"])
    offspring = np.asarray(offspring, dtype=float)
    for idx in range(offspring.shape[0]):
        genes = rng.choice(offspring.shape[1], size=min(count, offspring.shape[1]), replace=False)
        offspring[idx, genes] += rng.normal(0.0, scale, size=genes.shape[0])
    return _clip(offspring)


REAL_CROSSOVERS = {
    "arithmetic": arithmetic_crossover,
    "linear": linear_crossover,
    "blx_alpha": blx_alpha_crossover,
    "blx_alpha_beta": blx_alpha_beta_crossover,
    "average": average_crossover,
}
