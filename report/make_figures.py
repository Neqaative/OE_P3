"""Tworzy wykresy i tabele do sprawozdania z results/main (uruchamiać z venv projektu)."""
import csv, json, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pygad_optimizer.experiments import plot_history  # noqa: E402

RES = ROOT / "results" / "main"
FIG = ROOT / "report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

rows = list(csv.DictReader((RES / "summary.csv").open(encoding="utf-8")))
runs = list(csv.DictReader((RES / "runs.csv").open(encoding="utf-8")))
for r in rows:
    for k in ("mean", "std", "best", "worst", "f_star", "mean_error", "mean_time", "mean_evaluations"):
        r[k] = float(r[k])

FUN = {"griewank": "Griewank", "cec2014_f9": "CEC 2014 F9"}
out = {"tasks": [], "best_configs": [], "marginals": []}

# Wpływ operatora: średni błąd po wszystkich pozostałych kombinacjach (efekt główny).
for (f, d) in sorted({(r["function"], r["dimensions"]) for r in rows}):
    task = [r for r in rows if r["function"] == f and r["dimensions"] == d]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), dpi=130)
    for i, rep in enumerate(("binary", "real")):
        sub = [r for r in task if r["representation"] == rep]
        for j, factor in enumerate(("selection", "crossover", "mutation")):
            groups = defaultdict(list)
            for r in sub:
                groups[r[factor]].append(r["mean_error"])
            names = list(groups)
            vals = [mean(groups[n]) for n in names]
            out["marginals"].append({"function": f, "dimensions": d, "representation": rep, "factor": factor,
                                     "values": {n: v for n, v in zip(names, vals)}})
            ax = axes[i, j]
            ax.bar(range(len(names)), vals, color="#2a6fb0" if rep == "binary" else "#d07a2a")
            ax.set_xticks(range(len(names)))
            ax.set_xticklabels(names, rotation=20, fontsize=8)
            ax.set_title(f"{rep}: {factor}", fontsize=9)
            ax.set_ylabel("średni błąd |f-f*|", fontsize=8)
            ax.grid(axis="y", alpha=0.25)
    fig.suptitle(f"{FUN[f]}, D={d}: średni błąd wg operatora (uśrednione po pozostałych operatorach, 10 ziaren)", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / f"marginals_{f}_{d}.png")
    plt.close(fig)

    for rep in ("binary", "real"):
        sub = sorted([r for r in task if r["representation"] == rep], key=lambda r: r["mean"])
        best = sub[0]
        out["best_configs"].append(best)
        name = "__".join([f, d, rep, best["selection"], best["crossover"], best["mutation"]])
        hist = json.loads((RES / "histories" / f"{name}.json").read_text(encoding="utf-8"))
        plot_history(hist, FIG / f"history_{f}_{d}_{rep}.png",
                     f"{FUN[f]}, D={d}, {rep}: {best['selection']}/{best['crossover']}/{best['mutation']}, "
                     f"seed={hist['config']['seed']}, wynik={hist['best_value']:.6f}")
    out["tasks"].append({"function": f, "dimensions": d,
                         "binary": sorted([r for r in task if r["representation"] == "binary"], key=lambda r: r["mean"]),
                         "real": sorted([r for r in task if r["representation"] == "real"], key=lambda r: r["mean"])})

(ROOT / "report" / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print("ok", len(rows), "konfiguracji,", len(runs), "przebiegów")
