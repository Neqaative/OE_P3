# Obliczenia ewolucyjne — projekt 3 (PyGAD)

Aplikacja konsolowa do optymalizacji funkcji algorytmem genetycznym z biblioteki **PyGAD**.
Optymalizowane są funkcje z projektów 1 i 2: **Griewank** (benchmark_functions) i **CEC 2014 F9**
(Shifted and Rotated Rastrigin, opfunu); dostępny jest też Schwefel. Wszystkie zadania to minimalizacja.

## Uruchomienie (PowerShell, katalog OE_P3)

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv311\Scripts\python.exe main.py run                       # domyślnie: Griewank, D=10, binarnie
.\.venv311\Scripts\python.exe main.py run --function cec2014_f9 --representation real --crossover blx_alpha_beta --mutation gaussian
.\.venv311\Scripts\python.exe main.py experiments --dimensions 10 20 --repetitions 10 --workers 4
.\.venv311\Scripts\python.exe main.py library-demo              # fragment z instrukcji (Hyperellipsoid, CEC F3)
.\.venv311\Scripts\python.exe -m unittest tests/test_p3.py
```

`python main.py run -h` wypisuje wszystkie parametry (liczba zmiennych, bity/precyzja, populacja,
generacje, liczba rodziców, elityzm, K turnieju, sigma, wątki PyGAD, ziarno).

## Reprezentacje

| | Binarna | Rzeczywista |
|---|---|---|
| geny | `init_range_low=0`, `init_range_high=2`, `gene_type=int` | `init_range_low/high` = dziedzina, `gene_type=float` |
| długość | `num_genes = D × bity` (bity z precyzji 0,01 lub `--bits`) | `num_genes = D` |
| dekodowanie | `BinaryCodec.decodeInd`: blok k-ty = zmienna k | brak (geny to współrzędne) |
| selekcja | tournament, rws, random (PyGAD) | tournament, rws, random (PyGAD) |
| krzyżowanie | single_point, two_points, uniform (PyGAD) | arithmetic, linear, blx_alpha, blx_alpha_beta, average (własne, z P2) |
| mutacja | random, swap (PyGAD) | random (PyGAD), gaussian (własna) |

PyGAD maksymalizuje funkcję przystosowania, dlatego `fitness = -f(x)`.

## Wyniki

`results/<nazwa>/runs.csv` — każdy przebieg; `summary.csv` — średnia/odchylenie/najlepszy/najgorszy dla
konfiguracji; `histories/` — przebieg best/mean/std najlepszego uruchomienia każdej konfiguracji.

## Pliki

- `main.py` — CLI (argparse), bez menu.
- `src/pygad_optimizer/functions.py` — funkcje testowe, dziedziny i minima z bibliotek.
- `src/pygad_optimizer/binary.py` — kodowanie binarne i `decodeInd`.
- `src/pygad_optimizer/real_operators.py` — krzyżowania z P2 i mutacja Gaussa w formacie PyGAD.
- `src/pygad_optimizer/runner.py` — konfiguracja `pygad.GA` i pojedynczy przebieg.
- `src/pygad_optimizer/experiments.py` — seria eksperymentów i zapis wyników.
