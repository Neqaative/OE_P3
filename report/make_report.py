"""Buduje Sprawozdanie P3 (.docx) z results/main, results/extra.json i report/figures."""
import json
import sys
from pathlib import Path

from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.text import WD_BREAK

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_helpers import bullets, figure, new_document, para, table  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
A = json.loads((ROOT / "report" / "analysis.json").read_text(encoding="utf-8"))
X = json.loads((ROOT / "results" / "extra.json").read_text(encoding="utf-8"))
FIG = ROOT / "report" / "figures"
FUN = {"griewank": "Griewank", "cec2014_f9": "CEC 2014 F9"}
TASK_ORDER = [("griewank", "10"), ("griewank", "20"), ("cec2014_f9", "10"), ("cec2014_f9", "20")]
tasks = {(t["function"], str(t["dimensions"])): t for t in A["tasks"]}
marg = {(m["function"], str(m["dimensions"]), m["representation"], m["factor"]): m["values"] for m in A["marginals"]}


def fmt(v, f):
    return f"{v:.4f}" if f == "griewank" else f"{v:.3f}"


def op(r):
    return f"{r['selection']} / {r['crossover']} / {r['mutation']}"


fig_no = [0]


def fig(doc, path, text, width=16.5):
    fig_no[0] += 1
    figure(doc, path, f"Rysunek {fig_no[0]}. {text}", width)


doc = new_document()

# ---------- Strona tytułowa ----------
for _ in range(5):
    para(doc, "")
para(doc, "OBLICZENIA EWOLUCYJNE", size=14, align="center", after=2)
para(doc, "Sprawozdanie projekt nr. 3", bold=True, size=24, align="center", after=4)
para(doc, "Algorytm genetyczny z biblioteką PyGAD", size=14, align="center", after=2)
para(doc, "Optymalizacja funkcji Griewanka i CEC 2014 F9 - reprezentacja binarna i rzeczywista",
     italic=True, size=11.5, align="center", after=60)
for line in ("Autorzy: Filip Kożuch, Jakub Francuz", "Kierunek: Informatyka", "Specjalność: Data Science",
             "Grupa: L01"):
    para(doc, line, size=12, align="center", after=2)
doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)

# ---------- 1 ----------
doc.add_heading("1. Cel i zakres projektu", level=1)
para(doc, "Celem projektu jest wykorzystanie biblioteki PyGAD do optymalizacji funkcji badanych w projektach "
     "nr 1 i 2. W odróżnieniu od poprzednich projektów pętla algorytmu genetycznego (selekcja, krzyżowanie, "
     "mutacja, elityzm, wymiana populacji) nie jest implementowana samodzielnie - realizuje ją klasa pygad.GA. "
     "Własną częścią programu są: kodowanie i dekodowanie osobnika binarnego, funkcja celu, operatory dla "
     "reprezentacji rzeczywistej przeniesione z projektu nr 2 oraz moduł eksperymentów.", align="justify")
para(doc, "Badano minimalizację funkcji Griewanka i CEC 2014 F9 (Shifted and Rotated Rastrigin) dla D=10 i D=20 "
     "zmiennych, w dwóch reprezentacjach. Porównano wszystkie kombinacje metod selekcji (tournament, rws, random), "
     "krzyżowania i mutacji wskazanych w instrukcji. Program jest aplikacją konsolową; konfiguracja odbywa się "
     "przez argumenty wiersza poleceń, bez menu.", align="justify")

# ---------- 2 ----------
doc.add_heading("2. Technologie i wymagania środowiska", level=1)
table(doc, ["Element", "Zastosowanie"], [
    ["Python 3.11", "Implementacja aplikacji konsolowej (argparse)"],
    ["PyGAD 3.9.2", "Klasa pygad.GA: selekcja, krzyżowanie i mutacja binarna, elityzm, pętla generacji"],
    ["NumPy", "Reprezentacja populacji, własne operatory rzeczywiste"],
    ["benchmark-functions 1.1.4", "Funkcja Griewanka (oraz Schwefela) z dziedziną i minimum"],
    ["opfunu 1.0.4", "CEC 2014 F9 z wektorem przesunięcia i macierzą obrotu"],
    ["Matplotlib", "Wykresy przebiegów i porównań operatorów"],
    ["concurrent.futures", "Równoległe uruchamianie niezależnych przebiegów eksperymentu"],
    ["unittest", "Testy dekodowania, operatorów i powtarzalności"],
], widths_cm=[5, 11.5])
para(doc, "Dokładne wersje zależności zapisano w requirements-lock.txt. Każdy przebieg ma ustalone ziarno "
     "(random_seed PyGAD); własne operatory losują wyłącznie generatorem ga_instance.numpy_random_generator, "
     "dlatego wyniki są powtarzalne niezależnie od kolejności wykonywania przebiegów w puli procesów.",
     align="justify")

# ---------- 3 ----------
doc.add_heading("3. Implementacja", level=1)
para(doc, "Kod podzielono na moduły: functions.py (funkcje testowe), binary.py (kodowanie binarne i decodeInd), "
     "real_operators.py (operatory rzeczywiste w formacie PyGAD), runner.py (konfiguracja pygad.GA i pojedynczy "
     "przebieg), experiments.py (seria eksperymentów i zapis CSV/JSON) oraz main.py (interfejs konsolowy).",
     align="justify")
doc.add_heading("3.1. Konfiguracja pygad.GA", level=2)
para(doc, "Obiekt GA tworzony jest zgodnie ze szkieletem z example_02.py. Parametry wspólne dla obu reprezentacji:",
     align="justify")
table(doc, ["Parametr PyGAD", "Wartość", "Znaczenie"], [
    ["num_generations", "200", "Liczba generacji (pokoleń)"],
    ["sol_per_pop", "100", "Rozmiar populacji"],
    ["num_parents_mating", "50", "Liczba rodziców wybieranych w każdej generacji"],
    ["parent_selection_type", "tournament / rws / random", "Badana metoda selekcji"],
    ["K_tournament", "3", "Rozmiar turnieju"],
    ["keep_elitism", "1", "Najlepszy osobnik przechodzi bez zmian"],
    ["mutation_num_genes", "1", "Liczba mutowanych genów w każdym potomku"],
    ["fitness_func", "-f(x)", "PyGAD maksymalizuje fitness, a zadanie to minimalizacja"],
    ["parallel_processing", "None (porównanie z ['thread', 4] w p. 7.3)", "Ocena populacji w wątkach"],
    ["random_seed", "42-51", "Ziarno przebiegu"],
], widths_cm=[4.2, 5.3, 7])
para(doc, "Funkcja przystosowania zwraca -f(x). Dla selekcji turniejowej i losowej liczy się tylko porządek "
     "osobników. Selekcja ruletkowa w PyGAD 3.9 przesuwa ujemne wartości fitness tak, by najgorszy osobnik "
     "miał wartość 0, więc nie trzeba stosować przekształcenia 1/f.", align="justify")

doc.add_heading("3.2. Reprezentacja binarna", level=2)
para(doc, "Zgodnie z instrukcją geny są liczbami całkowitymi z init_range_low=0, init_range_high=2 i "
     "gene_type=int, czyli bitami 0/1. Liczba bitów na zmienną wynika z wymaganej dokładności 0,01 "
     "(można ją też podać jawnie opcją --bits), a num_genes = D · bity. Dla Griewanka [-600, 600] daje to "
     "17 bitów (krok 0,0092), a dla CEC F9 [-100, 100] 15 bitów (krok 0,0061). Przy D=10 chromosom ma zatem "
     "170 lub 150 genów.", align="justify")
para(doc, "Funkcja decodeInd dzieli chromosom na D kolejnych bloków: bity 0..b-1 to x₁, bity b..2b-1 to x₂ itd. "
     "Każdy blok jest odczytywany jako liczba całkowita k (pierwszy bit najbardziej znaczący) i odwzorowywany "
     "liniowo: x = a + k·(b - a)/(2^bity - 1).", align="justify")
table(doc, ["Mechanizm", "Warianty (PyGAD)", "Uwagi"], [
    ["Krzyżowanie", "single_point, two_points, uniform", "Implementacje biblioteczne"],
    ["Mutacja random", "random + mutation_by_replacement=True",
     "Gen zastępowany losową wartością z [0, 2) zrzutowaną na int, czyli losowym bitem; bit zmienia się z prawd. 1/2. "
     "Bez zastępowania mutacja dodawałaby liczbę z [min, max] i wychodziła poza {0, 1}"],
    ["Mutacja swap", "swap", "Zamiana miejscami dwóch losowych genów chromosomu"],
], widths_cm=[3.2, 5.3, 8])

doc.add_heading("3.3. Reprezentacja rzeczywista i własne operatory", level=2)
para(doc, "W wariancie rzeczywistym init_range_low/init_range_high to granice dziedziny funkcji, gene_type=float, "
     "a num_genes = D. PyGAD nie udostępnia krzyżowań rzeczywistych, dlatego operatory z projektu nr 2 "
     "przepisano do interfejsu biblioteki: crossover_func(parents, offspring_size, ga_instance) zwraca tablicę "
     "offspring_size[0] potomków. Kolejne pary rodziców dobierane są jak w przykładzie z instrukcji: "
     "(k mod n, (k+1) mod n). Potomkowie wychodzący poza dziedzinę są przycinani do jej granic.", align="justify")
table(doc, ["Operator", "Działanie w wersji PyGAD"], [
    ["arithmetic", "w·a + (1-w)·b lub (1-w)·a + w·b (naprzemiennie), w ~ U(0, 1)"],
    ["linear", "Trzej kandydaci: (a+b)/2, 1,5a-0,5b, -0,5a+1,5b; zostaje najlepszy. Wymaga 3 dodatkowych ocen funkcji na potomka"],
    ["blx_alpha", "Każda współrzędna z U(min - α·d, max + α·d), d = |a - b|, α = 0,5"],
    ["blx_alpha_beta", "Rozszerzenie o α·d od strony lepszego i β·d od strony gorszego rodzica (α = 0,5, β = 0,25). "
     "Lepszego rodzica wskazuje ga_instance.last_generation_fitness, bez dodatkowych ocen"],
    ["average", "(a + b) / 2"],
    ["mutacja gaussian", "Własna mutation_func(offspring, ga_instance): mutation_num_genes losowym genom każdego potomka "
     "dodaje N(0, σ·(b - a)), σ = 0,05"],
    ["mutacja random", "Wbudowana: do genu dodawana jest wartość z U(-δ, δ), δ = 0,05·(b - a); wynik przycinany do dziedziny"],
], widths_cm=[3.4, 13.1])
para(doc, "Skale obu mutacji dobrano tak samo (σ = δ = 5% szerokości dziedziny), aby ich porównanie dotyczyło "
     "kształtu rozkładu, a nie wielkości kroku. Wpływ samej skali zbadano osobno w punkcie 7.2.", align="justify")

# ---------- 4 ----------
doc.add_heading("4. Badane funkcje", level=1)
para(doc, "Wykorzystano te same funkcje co w projekcie nr 1. Dziedziny i minima odczytywane są z bibliotek "
     "(suggested_bounds()/minimum() dla benchmark_functions, bounds/x_global/f_global dla opfunu), zgodnie z "
     "przykładem z instrukcji. Polecenie main.py library-demo uruchamia fragment z instrukcji dla funkcji "
     "Hyperellipsoid i CEC 2014 F3.", align="justify")
table(doc, ["Funkcja", "Dziedzina", "Minimum f*", "Argument x*", "Charakter"], [
    ["Griewank", "[-600, 600]ᴰ", "0", "(0, …, 0)", "Wielomodalna, regularna siatka minimów lokalnych"],
    ["CEC 2014 F9", "[-100, 100]ᴰ", "900", "wektor przesunięcia o", "Rastrigin przesunięty i obrócony, silnie wielomodalny"],
], widths_cm=[2.7, 2.7, 2.2, 3.3, 5.6])

# ---------- 5 ----------
doc.add_heading("5. Metodyka eksperymentów", level=1)
para(doc, "Dla każdej funkcji i wymiaru D ∈ {10, 20} uruchomiono pełną siatkę operatorów: w reprezentacji binarnej "
     "3 selekcje × 3 krzyżowania × 2 mutacje = 18 konfiguracji, w rzeczywistej 3 × 5 × 2 = 30 konfiguracji. "
     "Każdą konfigurację powtórzono 10 razy z ziarnami 42-51, wspólnymi dla wszystkich wariantów. Łącznie "
     "2 funkcje × 2 wymiary × 48 konfiguracji × 10 powtórzeń = 1920 przebiegów (main.py experiments "
     "--dimensions 10 20 --repetitions 10).", align="justify")
para(doc, "Wynik przebiegu to najlepsza wartość f znaleziona w całym przebiegu. Dla każdej konfiguracji podano "
     "średnią, odchylenie standardowe, minimum i maksimum z 10 przebiegów oraz średni czas. Efekt operatora "
     "liczono jako średni błąd |f - f*| wszystkich konfiguracji zawierających dany operator (przy stałej "
     "reprezentacji), czyli uśredniony po pozostałych operatorach.", align="justify")
para(doc, "Budżet: 200 generacji × 99 nowych osobników ≈ 19 900 ocen funkcji. PyGAD nie ocenia ponownie "
     "osobników identycznych z członkami poprzedniej populacji, dlatego w reprezentacji binarnej, gdzie "
     "potomkowie często powtarzają rodziców, faktyczna liczba ocen była mniejsza (ok. 11-20 tys.). Krzyżowanie "
     "linearne wykonuje dodatkowe oceny kandydatów, łącznie ok. 79 300 ocen na przebieg. Jego wyniki "
     "porównujemy z tym zastrzeżeniem.", align="justify")

# ---------- 6 ----------
doc.add_heading("6. Wyniki badań", level=1)
para(doc, "Tabele pokazują po 5 najlepszych konfiguracji (wg średniego wyniku z 10 przebiegów) w każdej "
     "reprezentacji. Niższy wynik jest lepszy. Pełne zestawienie 192 konfiguracji zawiera dodatek A, a wykresy "
     "przebiegów - załącznik.", align="justify")
sec = 0
for f, d in TASK_ORDER:
    sec += 1
    t = tasks[(f, d)]
    doc.add_heading(f"6.{sec}. {FUN[f]}, D={d}", level=2)
    rows = []
    for rep, name in (("binary", "bin."), ("real", "rzecz.")):
        for r in t[rep][:5]:
            rows.append([name, op(r), fmt(r["mean"], f), fmt(r["std"], f), fmt(r["best"], f), fmt(r["worst"], f),
                         f"{r['mean_time']:.2f}"])
    table(doc, ["Repr.", "Selekcja / krzyżowanie / mutacja", "Średni", "Odch.", "Najlepszy", "Najgorszy", "Czas [s]"],
          rows, widths_cm=[1.4, 6.4, 1.9, 1.7, 1.9, 1.9, 1.4], font_size=8.5, highlight_rows=(0, 5))
    fig(doc, FIG / f"marginals_{f}_{d}.png",
        f"{FUN[f]}, D={d}: średni błąd |f - f*| konfiguracji zawierających dany operator (górny wiersz - "
        f"reprezentacja binarna, dolny - rzeczywista).")
    bb, rb = t["binary"][0], t["real"][0]
    worst_b, worst_r = t["binary"][-1], t["real"][-1]
    winner = "rzeczywista" if rb["mean"] < bb["mean"] else "binarna"
    para(doc, f"Najlepsza konfiguracja binarna: {op(bb)} (średnio {fmt(bb['mean'], f)}); najlepsza rzeczywista: "
         f"{op(rb)} (średnio {fmt(rb['mean'], f)}). Lepszy średni wynik dała reprezentacja {winner}. Najgorsze "
         f"konfiguracje to {op(worst_b)} ({fmt(worst_b['mean'], f)}) i {op(worst_r)} ({fmt(worst_r['mean'], f)}).",
         align="justify")

# ---------- 7 ----------
doc.add_heading("7. Analiza wyników", level=1)
doc.add_heading("7.1. Wpływ operatorów", level=2)


def mrow(rep, factor):
    out = []
    for f, d in TASK_ORDER:
        vals = marg[(f, d, rep, factor)]
        out.append(min(vals, key=vals.get))
    return out


rows = []
for rep, rname in (("binary", "binarna"), ("real", "rzeczywista")):
    for factor, fname in (("selection", "selekcja"), ("crossover", "krzyżowanie"), ("mutation", "mutacja")):
        rows.append([rname, fname, *mrow(rep, factor)])
table(doc, ["Repr.", "Czynnik", "Griewank D=10", "Griewank D=20", "CEC F9 D=10", "CEC F9 D=20"], rows,
      widths_cm=[2.2, 2.4, 3, 3, 3, 3], font_size=8.5)
para(doc, "Tabela podaje operator o najmniejszym średnim błędzie (efekt główny z rysunków w rozdziale 6).",
     italic=True, size=9)
sel = marg[("griewank", "20", "binary", "selection")]
mut = marg[("griewank", "20", "binary", "mutation")]
bullets(doc, [
    "Selekcja ma największy wpływ na wynik. Selekcja losowa (random) nie wywiera nacisku selekcyjnego i we "
    "wszystkich zadaniach dała zdecydowanie najgorsze rezultaty, np. dla Griewanka D=20 (binarnie) średni błąd "
    f"{sel['random']:.1f} wobec {sel['tournament']:.1f} dla turnieju. Turniej (K=3) był najlepszy lub równorzędny z ruletką; "
    "ruletka wygrywała jedynie w binarnym CEC F9 D=10, gdzie różnice są niewielkie.",
    "Wśród krzyżowań binarnych two_points i uniform były zwykle lepsze od single_point, ale różnice są mniejsze niż "
    "dla selekcji i mutacji. Krzyżowanie jednopunktowe rzadziej rozcina bloki genów w środku i słabiej miesza zmienne.",
    "Mutacja swap była wyraźnie gorsza od random w reprezentacji binarnej we wszystkich zadaniach (Griewank D=20: "
    f"{mut['swap']:.1f} wobec {mut['random']:.1f}). Swap jedynie przestawia istniejące bity - nie zmienia liczby jedynek w "
    "chromosomie - więc nie wprowadza nowego materiału genetycznego, gdy populacja się ujednolici.",
    "W reprezentacji rzeczywistej najlepsze efekty główne dały linear (kosztem ok. 4× większej liczby ocen) i "
    "blx_alpha_beta. BLX-α bez nacisku selekcyjnego (selekcja random) prowadzi do rozbiegania populacji - przedział "
    "losowania stale się rozszerza - stąd jego wysoki średni błąd. Z turniejem BLX-α jest jednym z najlepszych "
    "operatorów dla CEC F9.",
    "Mutacje random i gaussian w reprezentacji rzeczywistej dały zbliżone wyniki, ponieważ miały tę samą skalę kroku.",
])
doc.add_heading("7.2. Wpływ skali mutacji rzeczywistej", level=2)
para(doc, "Dla Griewanka reprezentacja rzeczywista wypadła gorzej od binarnej. Przyczyną okazała się skala mutacji: "
     "σ = 5% dziedziny to dla Griewanka 60 jednostek, co uniemożliwia dokładne dostrojenie rozwiązania. "
     "Sprawdzono to dodatkowym eksperymentem (report/extra_experiments.py) dla konfiguracji tournament / "
     "blx_alpha_beta przy σ = δ ∈ {0,05; 0,01; 0,002}, 10 ziaren.", align="justify")
rows = []
for f, d in TASK_ORDER:
    for m in ("gaussian", "random"):
        cells = [FUN[f], d, m]
        for s in (0.05, 0.01, 0.002):
            e = next(x for x in X["sigma"] if x["function"] == f and str(x["dimensions"]) == d
                     and x["mutation"] == m and abs(x["sigma"] - s) < 1e-12)
            cells.append(fmt(e["mean"], f))
        rows.append(cells)
table(doc, ["Funkcja", "D", "Mutacja", "σ = 0,05", "σ = 0,01", "σ = 0,002"], rows,
      widths_cm=[3, 1.2, 2.4, 3, 3, 3], font_size=8.5)
g = {(x["function"], str(x["dimensions"]), x["mutation"], x["sigma"]): x["mean"] for x in X["sigma"]}
para(doc, f"Zmniejszenie kroku mutacji poprawiło średni wynik dla Griewanka D=10 z {g[('griewank','10','gaussian',0.05)]:.3f} "
     f"do {g[('griewank','10','gaussian',0.002)]:.3f} (gaussian), co jest lepsze od najlepszej konfiguracji binarnej "
     f"({tasks[('griewank','10')]['binary'][0]['mean']:.3f}). Dla CEC F9 poprawa jest niewielka - tam ograniczeniem "
     "są minima lokalne przesuniętej funkcji Rastrigina, a nie precyzja. Dobór skali mutacji jest więc w reprezentacji "
     "rzeczywistej równie istotny jak wybór samego operatora.", align="justify")
doc.add_heading("7.3. Przetwarzanie równoległe w PyGAD", level=2)
p = {(x["function"], x["threads"]): x for x in X["parallel"]}
para(doc, "Instrukcja przewiduje parallel_processing=['thread', 4]. Porównano czas tej samej konfiguracji binarnej "
     "(tournament / two_points / random, D=10, 5 ziaren) bez wątków i z 4 wątkami: Griewank "
     f"{p[('griewank',0)]['mean_time']:.2f} s wobec {p[('griewank',4)]['mean_time']:.2f} s, CEC F9 "
     f"{p[('cec2014_f9',0)]['mean_time']:.2f} s wobec {p[('cec2014_f9',4)]['mean_time']:.2f} s. Wyniki optymalizacji "
     "były identyczne. Wątki spowolniły obliczenia, ponieważ ocena funkcji jest bardzo krótka, a blokada GIL "
     "uniemożliwia równoległe wykonywanie kodu Pythona; zysk pojawiłby się dopiero przy kosztownej funkcji celu. "
     "W eksperymentach zrównoleglono więc całe przebiegi (pula 4 procesów), a nie ocenę populacji.",
     align="justify")
doc.add_heading("7.4. Wymiar zadania i reprezentacja", level=2)
para(doc, "Zwiększenie wymiaru z 10 do 20 pogorszyło wyniki CEC F9 we wszystkich konfiguracjach. Dla Griewanka "
     "najlepsza konfiguracja binarna dała przy D=20 niższy średni wynik niż przy D=10; podobny efekt zaobserwowano "
     "w projekcie nr 1. Funkcja Griewanka staje się w wyższym wymiarze relatywnie łagodniejsza (iloczyn cosinusów "
     "słabiej modyfikuje składnik kwadratowy). Dla CEC F9 reprezentacja rzeczywista była lepsza od binarnej "
     "w obu wymiarach, a dla Griewanka - przy domyślnym σ - gorsza (p. 7.2). Wnioski dotyczą badanych "
     "konfiguracji i 10 ziaren; nie wykonywano testów istotności statystycznej.", align="justify")

# ---------- 8 ----------
doc.add_heading("8. Weryfikacja i ograniczenia", level=1)
bullets(doc, [
    "Testy jednostkowe (tests/test_p3.py) sprawdzają dekodowanie bloków bitów, liczbę bitów dla dokładności "
    "0,01, kształt i granice wyników wszystkich krzyżowań, zmianę dokładnie jednego genu przez mutację Gaussa, "
    "poprawność przebiegów obu reprezentacji oraz powtarzalność przy tym samym ziarnie.",
    "Tabele i wykresy generowane są skryptami report/make_figures.py i report/make_report.py bezpośrednio "
    "z results/main/summary.csv, runs.csv i histories/; liczby w sprawozdaniu nie były przepisywane ręcznie.",
    "Budżet ocen nie jest identyczny dla wszystkich wariantów (ponowne użycie fitness przez PyGAD w reprezentacji "
    "binarnej, dodatkowe oceny krzyżowania linearnego).",
    "W reprezentacji binarnej wynik ograniczony jest dyskretną siatką (krok 0,0092 lub 0,0061).",
    "Mutacja random dla bitów zmienia wartość tylko z prawdopodobieństwem 1/2 (losowanie z zastępowaniem).",
])

# ---------- 9 ----------
doc.add_heading("9. Podsumowanie", level=1)
rows = []
for f, d in TASK_ORDER:
    t = tasks[(f, d)]
    for rep, name in (("binary", "binarna"), ("real", "rzeczywista")):
        r = min(t[rep], key=lambda r: r["best"])
        rows.append([FUN[f], d, name, f"{r['f_star']:g}", f"{r['best']:.6f}", f"{abs(r['best'] - r['f_star']):.6f}", op(r)])
table(doc, ["Funkcja", "D", "Repr.", "f*", "Najlepszy wynik", "Błąd |f-f*|", "Konfiguracja"], rows,
      widths_cm=[2.3, 0.9, 2, 1.1, 2.4, 2.2, 5.6], font_size=8.5)
para(doc, "Biblioteka PyGAD pozwoliła zrealizować oba warianty algorytmu przy niewielkiej ilości własnego kodu: "
     "w wariancie binarnym wystarczyło dekodowanie osobnika i funkcja celu, a w rzeczywistym - operatory "
     "krzyżowania i mutacji w formacie wymaganym przez bibliotekę. Najważniejszym czynnikiem okazała się "
     "metoda selekcji: turniej był najlepszy, a selekcja losowa najgorsza. W reprezentacji binarnej lepsza "
     "była mutacja random niż swap, a w rzeczywistej najlepsze były krzyżowania linear i BLX-α-β. Dla CEC F9 "
     "korzystniejsza była reprezentacja rzeczywista, a dla Griewanka - po zmniejszeniu kroku mutacji - również. "
     "Żaden wariant nie osiągnął dokładnie minimum CEC F9 (900).", align="justify")

# ---------- Dodatek A ----------
doc.add_page_break()
doc.add_heading("Dodatek A. Pełne wyniki wszystkich konfiguracji", level=1)
para(doc, "Każdy wiersz: 10 przebiegów (ziarna 42-51), sortowanie wg średniego wyniku. Źródło: results/main/summary.csv.",
     italic=True, size=9)
for f, d in TASK_ORDER:
    t = tasks[(f, d)]
    for rep, name in (("binary", "binarna"), ("real", "rzeczywista")):
        doc.add_heading(f"{FUN[f]}, D={d}, reprezentacja {name}", level=2)
        rows = [[op(r), fmt(r["mean"], f), fmt(r["std"], f), fmt(r["best"], f), fmt(r["worst"], f),
                 f"{r['mean_time']:.2f}", f"{r['mean_evaluations']:.0f}"] for r in t[rep]]
        table(doc, ["Selekcja / krzyżowanie / mutacja", "Średni", "Odch.", "Najlepszy", "Najgorszy", "Czas [s]", "Ocen"],
              rows, widths_cm=[6.2, 1.9, 1.7, 1.9, 1.9, 1.4, 1.5], font_size=8)

# ---------- Załącznik ----------
doc.add_page_break()
doc.add_heading("Załącznik - wykresy przebiegów", level=1)
para(doc, "Dla najlepszej (wg średniej) konfiguracji każdej reprezentacji pokazano najlepszy z 10 przebiegów: "
     "najlepszą wartość, średnią i odchylenie standardowe f w populacji w kolejnych generacjach. Średnia i "
     "odchylenie dotyczą osobników jednej generacji - są to inne miary niż średnia i odchylenie wyników 10 "
     "uruchomień.", align="justify")
for f, d in TASK_ORDER:
    for rep, name in (("binary", "binarna"), ("real", "rzeczywista")):
        r = tasks[(f, d)][rep][0]
        fig(doc, FIG / f"history_{f}_{d}_{rep}.png",
            f"{FUN[f]}, D={d}, reprezentacja {name}, {op(r)}: najlepsza, średnia i odchylenie std wartości f.",
            width=17)

out = ROOT / "Sprawozdanie_Filip_Kożuch_Jakub_Francuz_OE_Projekt3.docx"
doc.save(out)
print("zapisano", out)
