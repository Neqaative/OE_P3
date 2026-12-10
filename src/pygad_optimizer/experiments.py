"""Seria eksperymentów: wszystkie kombinacje operatorów x funkcje x powtórzenia."""
from __future__ import annotations

import csv
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
from statistics import mean, pstdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .runner import (BINARY_CROSSOVERS, BINARY_MUTATIONS, REAL_CROSSOVERS, REAL_MUTATIONS,
                     SELECTIONS, RunConfig, RunResult, run_once)


def build_plan(functions, dimensions, repetitions, base_seed, base: RunConfig) -> list[RunConfig]:
    plan = []
    for function, dim in product(functions, dimensions):
        variants = [("binary", s, c, m) for s, c, m in product(SELECTIONS, BINARY_CROSSOVERS, BINARY_MUTATIONS)]
        variants += [("real", s, c, m) for s, c, m in product(SELECTIONS, REAL_CROSSOVERS, REAL_MUTATIONS)]
        for representation, selection, crossover, mutation in variants:
            for rep in range(repetitions):
                plan.append(replace(base, function=function, dimensions=dim, representation=representation,
                                    selection=selection, crossover=crossover, mutation=mutation,
                                    seed=base_seed + rep))
    return plan


def _worker(cfg: RunConfig) -> RunResult:
    return run_once(cfg)


def run_plan(plan: list[RunConfig], out: Path, workers: int) -> list[RunResult]:
    out.mkdir(parents=True, exist_ok=True)
    results: list[RunResult] = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_worker, cfg): cfg for cfg in plan}
        for done, future in enumerate(as_completed(futures), 1):
            results.append(future.result())
            if done % 25 == 0 or done == len(plan):
                print(f"  ukończono {done}/{len(plan)} przebiegów", flush=True)
    results.sort(key=lambda r: (r.config["function"], r.config["dimensions"], r.config["representation"],
                                r.config["selection"], r.config["crossover"], r.config["mutation"], r.config["seed"]))
    save_results(results, out)
    return results


def _key(cfg: dict) -> tuple:
    return (cfg["function"], cfg["dimensions"], cfg["representation"],
            cfg["selection"], cfg["crossover"], cfg["mutation"])


def save_results(results: list[RunResult], out: Path) -> list[dict]:
    with (out / "runs.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["function", "dimensions", "representation", "selection", "crossover", "mutation",
                         "seed", "best_value", "error", "duration_seconds", "evaluations"])
        for r in results:
            writer.writerow([*_key(r.config), r.config["seed"], r.best_value, r.error,
                             r.duration_seconds, r.evaluations])

    groups: dict[tuple, list[RunResult]] = {}
    for r in results:
        groups.setdefault(_key(r.config), []).append(r)
    summary = []
    for key, runs in groups.items():
        values = [r.best_value for r in runs]
        best_run = min(runs, key=lambda r: r.best_value)
        summary.append(dict(zip(("function", "dimensions", "representation", "selection", "crossover", "mutation"), key),
                            repetitions=len(runs), mean=mean(values), std=pstdev(values), best=min(values),
                            worst=max(values), f_star=runs[0].f_star, mean_error=mean(r.error for r in runs),
                            mean_time=mean(r.duration_seconds for r in runs),
                            mean_evaluations=mean(r.evaluations for r in runs), best_seed=best_run.config["seed"]))
        # Historia najlepszego przebiegu danej konfiguracji (do wykresów best/mean/std).
        name = "__".join(str(k) for k in key)
        (out / "histories").mkdir(exist_ok=True)
        (out / "histories" / f"{name}.json").write_text(json.dumps(asdict(best_run)), encoding="utf-8")
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    return summary


def plot_history(result: dict, path: Path, title: str) -> None:
    gens = range(len(result["generation_best"]))
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), dpi=130)
    for ax, key, label in zip(axes, ("generation_best", "generation_mean", "generation_std"),
                              ("Najlepsza wartość f", "Średnia wartość f", "Odchylenie std f")):
        ax.plot(gens, result[key], color="#2a6fb0", linewidth=1.4)
        ax.set_xlabel("Generacja (0 = populacja początkowa)")
        ax.set_ylabel(label)
        ax.grid(alpha=0.25)
        if key != "generation_best" and max(result[key]) > 20 * (min(result[key]) + 1e-12) and min(result[key]) > 0:
            ax.set_yscale("log")
    fig.suptitle(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
