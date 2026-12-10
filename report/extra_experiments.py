"""Eksperymenty dodatkowe: (1) wpływ skali mutacji rzeczywistej, (2) parallel_processing PyGAD."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pygad_optimizer.runner import RunConfig, run_once  # noqa: E402


def job(cfg):
    r = run_once(cfg)
    return cfg.function, cfg.dimensions, cfg.mutation, cfg.sigma, cfg.seed, r.best_value, r.duration_seconds


if __name__ == "__main__":
    out = {"sigma": [], "parallel": []}
    plan = []
    for f in ("griewank", "cec2014_f9"):
        for d in (10, 20):
            for mut in ("gaussian", "random"):
                for s in (0.05, 0.01, 0.002):
                    for seed in range(42, 52):
                        plan.append(RunConfig(function=f, dimensions=d, representation="real", selection="tournament",
                                              crossover="blx_alpha_beta", mutation=mut, sigma=s,
                                              random_mutation_range=s, seed=seed))
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(job, plan))
    groups = {}
    for f, d, m, s, seed, v, t in res:
        groups.setdefault((f, d, m, s), []).append(v)
    for (f, d, m, s), vals in groups.items():
        out["sigma"].append(dict(function=f, dimensions=d, mutation=m, sigma=s, mean=mean(vals), std=pstdev(vals),
                                 best=min(vals), worst=max(vals)))
        print(f, d, m, s, round(mean(vals), 4), round(min(vals), 4))
    # parallel_processing: ten sam przebieg (ziarna 42-46) bez wątków i z ['thread', 4], bez innego obciążenia.
    for f in ("griewank", "cec2014_f9"):
        for par in (0, 4):
            times, vals = [], []
            for seed in range(42, 47):
                r = run_once(RunConfig(function=f, representation="binary", crossover="two_points",
                                       mutation="random", parallel=par, seed=seed))
                times.append(r.duration_seconds); vals.append(r.best_value)
            out["parallel"].append(dict(function=f, threads=par, mean_time=mean(times), mean_value=mean(vals)))
            print("parallel", f, par, round(mean(times), 3), round(mean(vals), 4))
    (ROOT / "results" / "extra.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
