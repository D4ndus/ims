# IMS Projekt T9: Přeprava, úprava a skladování ropy a zemního plynu

**Autoři:** Daniel Čapka (`xcapkad00`), Miroslav Krystýn (`xkrystm00`)

Diskrétní simulační model zásobování České republiky zemním plynem v jazyce C++17 s knihovnou **SIMLIB**.

## Požadavky
- `g++` (C++17), `make`, `zip`
- knihovna **SIMLIB** (`simlib.h`, `-lsimlib`)
- pro dávkové spuštění experimentů: `python3` (čistá standardní knihovna pro `--no-plots`)
- pro vykreslení grafů (volitelné, mimo samotný model): `matplotlib`

## Struktura projektu
- `src/model.cpp` – zdrojový kód simulačního modelu (C++17 + SIMLIB, bez diakritiky)
- `Makefile` – překlad, spuštění základního běhu, experimentů a vytvoření archivu
- `scripts/run_experiments.py` – spouštění experimentů (výchozích 500 replikací na scénář) a generování grafů (PDF + PNG)
- `scripts/generate_diagrams.py` – generování blokového schématu a Petriho sítě v `matplotlib` (PDF + PNG)
- `results/` – CSV výstupy experimentů, souhrnné tabulky (`summary_tables.txt`), grafy a diagramy (`results/plots/`)
- `docs/` – zdrojové soubory studie (`main.tex`, `reference.bib`) a upravitelné diagramy v draw.io (`docs/diagrams/*.drawio`)
- `studie.pdf` (příp. `dokumentace.pdf`) – přeložená simulační studie ve formátu PDF

## Překlad a spuštění

```bash
make              # překlad ./gas_sim
make run          # jeden základní běh (1. 4. – 31. 3.) -> results/baseline_trace.csv
make experiments  # všechny experimenty (500 replikací) + grafy PDF/PNG
make plots        # pouze překreslení grafů z již uložených CSV
make zip          # zabalení odevzdávacího archivu 09_xcapkad00_xkrystm00.zip
make clean        # odstraní binárku a archiv (výsledky v results/ ponechá)
make clean-results # odstraní vygenerované CSV a grafy
```

Pokud na cílovém serveru chybí `matplotlib`, lze vygenerovat pouze CSV:
```bash
python3 scripts/run_experiments.py --no-plots
```

## Vybrané přepínače `./gas_sim`
Úplný seznam vypíše `./gas_sim --help`. Hlavní přepínače:
- `--seed <N>` – počáteční seed generátoru SIMLIB (nastaven jednou na startu běhu)
- `--days <D>`, `--start-day <D>` – délka simulace a počáteční den (`0` = 1. 4., `183` = 1. 10., `275` = 1. 1.)
- `--cap-nw`, `--cap-lng`, `--cap-se`, `--extra-gate` – denní kapacity koridorů v režimu `cz` [GWh/d]
- `--mode <cz|gates>`, `--num-gates <N>`, `--total-cap <GWh/d>` – konfigurace vstupních bran
- `--pzp-cap <GWh>`, `--pzp-init <0..1>`, `--pzp-init-gwh <GWh>`, `--pzp-withd <GWh/d>` – parametry PZP
- `--pzp-curve <base> <exp>`, `--no-pressure-curve` – tlaková křivka vytláčení PZP
- `--lng-as-pipeline`, `--lng-delay <dny>`, `--lng-tank <GWh>` – nastavení LNG koridoru
- `--outage1 <r> <t0> <dur>`, `--outage2 <r> <t0> <dur>` – plánované výpadky (`0` = SZ, `1` = LNG, `2` = JV/J)
- `--random-outages`, `--route-mtbf <dny>`, `--route-mttr <dny>` – zátěžové náhodné výpadky koridorů
- `--frost <t0> <dur> <dT>` – mrazová vlna (`dT < 0`)
- `--trace <soubor.csv>`, `--csv`, `--simlib-stats` – formát výstupu
