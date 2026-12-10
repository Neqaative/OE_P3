"""Konfiguracja i pojedyncze uruchomienie pygad.GA dla reprezentacji binarnej lub rzeczywistej."""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from time import perf_counter

import numpy as np
import pygad

from . import real_operators
from .binary import BinaryCodec, bits_for_precision
from .functions import create_benchmark

SELECTIONS = ("tournament", "rws", "random")
BINARY_CROSSOVERS = ("single_point", "two_points", "uniform")
BINARY_MUTATIONS = ("random", "swap")
REAL_CROSSOVERS = tuple(real_operators.REAL_CROSSOVERS)
REAL_MUTATIONS = ("random", "gaussian")


@dataclass
class RunConfig:
    function: str = "griewank"
    dimensions: int = 10
    representation: str = "binary"          # binary | real
    selection: str = "tournament"           # tournament | rws | random
    crossover: str = "single_point"         # binarne: single_point|two_points|uniform; rzeczywiste: REAL_CROSSOVERS
    mutation: str = "random"                # binarne: random|swap; rzeczywiste: random|gaussian
    precision: float = 0.01                 # krok siatki binarnej -> liczba bitów na zmienną
    bits: int | None = None                 # jawna liczba bitów na zmienną (nadpisuje precision)
    num_generations: int = 200
    sol_per_pop: int = 100
    num_parents_mating: int = 50
    mutation_num_genes: int = 1
    keep_elitism: int = 1
    k_tournament: int = 3
    alpha: float = 0.5
    beta: float = 0.25
    sigma: float = 0.05                     # odchylenie mutacji Gaussa jako część szerokości dziedziny
    random_mutation_range: float = 0.05     # mutacja random (real): ±tyle szerokości dziedziny
    parallel: int = 0                       # 0 = bez równoległości; >0 = parallel_processing=['thread', n]
    seed: int = 42

    def label(self) -> str:
        return f"{self.representation}/{self.selection}/{self.crossover}/{self.mutation}"


@dataclass
class RunResult:
    config: dict
    best_value: float
    best_solution: list[float]
    f_star: float
    error: float
    duration_seconds: float
    evaluations: int
    generation_best: list[float] = field(default_factory=list)
    generation_mean: list[float] = field(default_factory=list)
    generation_std: list[float] = field(default_factory=list)


def make_logger(name: str = "pygad_optimizer", level: int = logging.WARNING) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def run_once(cfg: RunConfig, logger: logging.Logger | None = None, verbose_every: int = 0) -> RunResult:
    logger = logger or make_logger()
    bench = create_benchmark(cfg.function, cfg.dimensions)
    width = bench.upper - bench.lower
    evaluations = 0

    if cfg.representation == "binary":
        if cfg.crossover not in BINARY_CROSSOVERS or cfg.mutation not in BINARY_MUTATIONS:
            raise ValueError(f"Niedozwolony operator binarny: {cfg.crossover}/{cfg.mutation}")
        bits = cfg.bits or bits_for_precision(bench.lower, bench.upper, cfg.precision)
        codec = BinaryCodec(bench.lower, bench.upper, cfg.dimensions, bits)
        decode = codec.decodeInd
        num_genes = codec.num_genes
        representation_kwargs = dict(
            init_range_low=0, init_range_high=2, gene_type=int,
            crossover_type=cfg.crossover,
            mutation_type=cfg.mutation,
            random_mutation_min_val=0, random_mutation_max_val=2,
            # Mutacja random zastępuje gen liczbą z [0, 2) rzutowaną na int, czyli losowym bitem
            # 0/1 (z prawd. 1/2 bit się zmienia). Bez zastępowania dodawałaby wartość i wyszła poza {0,1}.
            mutation_by_replacement=True,
        )
    elif cfg.representation == "real":
        if cfg.crossover not in REAL_CROSSOVERS or cfg.mutation not in REAL_MUTATIONS:
            raise ValueError(f"Niedozwolony operator rzeczywisty: {cfg.crossover}/{cfg.mutation}")
        codec = None
        decode = lambda individual: np.asarray(individual, dtype=float)
        num_genes = cfg.dimensions
        def counted_objective(x):
            # Krzyżowanie linearne ocenia 3 kandydatów - te oceny też liczymy do budżetu.
            nonlocal evaluations
            evaluations += 1
            return bench.evaluate(x)

        real_operators.SETTINGS.update(lower=bench.lower, upper=bench.upper, alpha=cfg.alpha,
                                       beta=cfg.beta, sigma=cfg.sigma, objective=counted_objective)
        delta = cfg.random_mutation_range * width
        representation_kwargs = dict(
            init_range_low=bench.lower, init_range_high=bench.upper, gene_type=float,
            crossover_type=real_operators.REAL_CROSSOVERS[cfg.crossover],
            mutation_type=real_operators.gaussian_mutation if cfg.mutation == "gaussian" else "random",
            random_mutation_min_val=-delta, random_mutation_max_val=delta,
        )
    else:
        raise ValueError("representation musi być 'binary' albo 'real'")

    def objective(individual) -> float:
        x = decode(individual)
        if codec is None:
            x = np.clip(x, bench.lower, bench.upper)  # po mutacji random gen może wyjść poza dziedzinę
        return bench.evaluate(x)

    def fitness_func(ga_instance, solution, solution_idx):
        # PyGAD maksymalizuje fitness, a my minimalizujemy f, więc fitness = -f(x).
        nonlocal evaluations
        evaluations += 1
        return -objective(solution)

    history_best: list[float] = []
    history_mean: list[float] = []
    history_std: list[float] = []

    def record(values: np.ndarray) -> None:
        history_best.append(float(values.min()))
        history_mean.append(float(values.mean()))
        history_std.append(float(values.std()))

    def on_start(ga_instance):
        # Generacja 0: populacja początkowa (przed pierwszą selekcją).
        record(np.array([objective(s) for s in ga_instance.population]))

    def on_generation(ga_instance):
        values = -np.asarray(ga_instance.last_generation_fitness, dtype=float)
        record(values)
        if verbose_every and ga_instance.generations_completed % verbose_every == 0:
            logger.info(f"gen {ga_instance.generations_completed:4d}  best={values.min():.6f}  "
                        f"mean={values.mean():.6f}  std={values.std():.6f}")

    ga_instance = pygad.GA(
        num_generations=cfg.num_generations,
        sol_per_pop=cfg.sol_per_pop,
        num_parents_mating=cfg.num_parents_mating,
        num_genes=num_genes,
        fitness_func=fitness_func,
        mutation_num_genes=cfg.mutation_num_genes,
        parent_selection_type=cfg.selection,
        keep_elitism=cfg.keep_elitism,
        K_tournament=cfg.k_tournament,
        logger=logger,
        on_start=on_start,
        on_generation=on_generation,
        parallel_processing=['thread', cfg.parallel] if cfg.parallel else None,
        random_seed=cfg.seed,
        suppress_warnings=True,
        **representation_kwargs,
    )

    started = perf_counter()
    ga_instance.run()
    duration = perf_counter() - started

    solution, _, _ = ga_instance.best_solution(ga_instance.last_generation_fitness)
    x_best = decode(solution)
    if codec is None:
        x_best = np.clip(x_best, bench.lower, bench.upper)
    best_value = float(bench.evaluate(x_best))
    # Najlepszy wynik z całego przebiegu (elityzm=1 gwarantuje, że to też wynik ostatniej populacji).
    best_value = min(best_value, min(history_best))
    return RunResult(
        config=asdict(cfg), best_value=best_value, best_solution=[float(v) for v in x_best],
        f_star=bench.f_star, error=abs(best_value - bench.f_star), duration_seconds=duration,
        evaluations=evaluations, generation_best=history_best,
        generation_mean=history_mean, generation_std=history_std,
    )
