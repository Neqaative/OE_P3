"""Projekt 3 - optymalizacja funkcji algorytmem genetycznym z biblioteki PyGAD (aplikacja konsolowa).

Przykłady:
  python main.py run --function griewank --representation binary --selection tournament \
                     --crossover two_points --mutation random
  python main.py run --function cec2014_f9 --representation real --crossover blx_alpha --mutation gaussian
  python main.py experiments --repetitions 10 --workers 6
  python main.py library-demo
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pygad_optimizer.runner import RunConfig, make_logger, run_once  # noqa: E402

ROOT = Path(__file__).resolve().parent


def add_config_args(parser: argparse.ArgumentParser) -> None:
    d = RunConfig()
    parser.add_argument("--function", default=d.function, choices=["griewank", "cec2014_f9", "schwefel"])
    parser.add_argument("--dimensions", type=int, default=d.dimensions)
    parser.add_argument("--representation", default=d.representation, choices=["binary", "real"])
    parser.add_argument("--selection", default=d.selection, choices=["tournament", "rws", "random"])
    parser.add_argument("--crossover", default=None,
                        help="binary: single_point|two_points|uniform; real: arithmetic|linear|blx_alpha|blx_alpha_beta|average")
    parser.add_argument("--mutation", default=None, help="binary: random|swap; real: random|gaussian")
    parser.add_argument("--precision", type=float, default=d.precision, help="krok siatki binarnej")
    parser.add_argument("--bits", type=int, default=None, help="bity na zmienną (nadpisuje --precision)")
    parser.add_argument("--generations", type=int, default=d.num_generations)
    parser.add_argument("--population", type=int, default=d.sol_per_pop)
    parser.add_argument("--parents", type=int, default=d.num_parents_mating)
    parser.add_argument("--mutation-genes", type=int, default=d.mutation_num_genes)
    parser.add_argument("--elitism", type=int, default=d.keep_elitism)
    parser.add_argument("--k-tournament", type=int, default=d.k_tournament)
    parser.add_argument("--sigma", type=float, default=d.sigma)
    parser.add_argument("--parallel", type=int, default=d.parallel, help="liczba wątków PyGAD (0 = brak)")
    parser.add_argument("--seed", type=int, default=d.seed)


def config_from_args(args) -> RunConfig:
    binary = args.representation == "binary"
    return RunConfig(
        function=args.function, dimensions=args.dimensions, representation=args.representation,
        selection=args.selection,
        crossover=args.crossover or ("two_points" if binary else "blx_alpha"),
        mutation=args.mutation or ("random" if binary else "gaussian"),
        precision=args.precision, bits=args.bits, num_generations=args.generations,
        sol_per_pop=args.population, num_parents_mating=args.parents,
        mutation_num_genes=args.mutation_genes, keep_elitism=args.elitism,
        k_tournament=args.k_tournament, sigma=args.sigma, parallel=args.parallel, seed=args.seed)


def cmd_run(args) -> None:
    cfg = config_from_args(args)
    logger = make_logger(level=logging.INFO)
    print(f"Konfiguracja: {cfg}")
    result = run_once(cfg, logger, verbose_every=max(1, cfg.num_generations // 10))
    print(f"\nNajlepsza wartość f(x) = {result.best_value:.9f}   (minimum f* = {result.f_star})")
    print(f"Błąd |f - f*|           = {result.error:.9f}")
    print(f"x = {[round(v, 6) for v in result.best_solution]}")
    print(f"Czas: {result.duration_seconds:.2f} s, ocen funkcji: {result.evaluations}")


def cmd_experiments(args) -> None:
    from pygad_optimizer.experiments import build_plan, run_plan
    base = RunConfig(num_generations=args.generations, sol_per_pop=args.population,
                     num_parents_mating=args.parents)
    plan = build_plan(args.functions, args.dimensions, args.repetitions, args.seed, base)
    out = ROOT / "results" / args.name
    print(f"Plan: {len(plan)} przebiegów -> {out}")
    run_plan(plan, out, args.workers)
    print(f"Zapisano runs.csv, summary.csv i histories/ w {out}")


def cmd_library_demo(_args) -> None:
    """Fragment z instrukcji: odczyt dziedzin i minimów z bibliotek benchmarkowych."""
    import benchmark_functions as bf
    from opfunu import cec_based
    func = bf.Hyperellipsoid(n_dimensions=10)
    print("Hyperellipsoid bounds:", func.suggested_bounds())
    print("Hyperellipsoid minimum:", func.minimum())
    func = cec_based.cec2014.F32014(ndim=10)
    print("CEC2014 F3 bounds:", func.bounds[0], "...")
    print("CEC2014 F3 x_global:", func.x_global)
    print("CEC2014 F3 f_global:", func.f_global)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="pojedyncze uruchomienie GA")
    add_config_args(run)
    run.set_defaults(handler=cmd_run)
    exp = sub.add_parser("experiments", help="pełna seria eksperymentów")
    exp.add_argument("--functions", nargs="+", default=["griewank", "cec2014_f9"])
    exp.add_argument("--dimensions", nargs="+", type=int, default=[10])
    exp.add_argument("--repetitions", type=int, default=10)
    exp.add_argument("--generations", type=int, default=200)
    exp.add_argument("--population", type=int, default=100)
    exp.add_argument("--parents", type=int, default=50)
    exp.add_argument("--seed", type=int, default=42)
    exp.add_argument("--workers", type=int, default=4)
    exp.add_argument("--name", default="main")
    exp.set_defaults(handler=cmd_experiments)
    demo = sub.add_parser("library-demo", help="przykład z instrukcji: benchmark_functions i opfunu")
    demo.set_defaults(handler=cmd_library_demo)
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
