# IMS Projekt T9: Přeprava, úprava a skladování ropy a zemního plynu

**Autoři:** Daniel Čapka (`xcapkad00`), Miroslav Krystýn (`xkrystm00`)

Diskrétní simulační model zásobování České republiky zemním plynem (systém hromadné obsluhy) implementovaný v jazyce C++17 s knihovnou **SIMLIB**.

## Požadavky
- Překladač `g++` (podpora C++17), `make`, `zip`
- Nainstalovaná knihovna **SIMLIB** (`simlib.h`, `-lsimlib`)
- Pro vyhodnocení experimentů a generování grafů (volitelné, mimo samotný model): `python3`, `pandas`, `matplotlib`

## Struktura projektu
- `src/model.cpp` – komentovaný zdrojový kód simulačního modelu (C++17 + SIMLIB)
- `Makefile` – překlad, spouštění simulace a tvorba odevzdávacího archivu
- `scripts/run_experiments.py` – spouštění série experimentů (80 replikací) a generování grafů
- `results/` – CSV výstupy experimentů a vygenerované grafy (`results/plots/`)
- `dokumentace.pdf` – simulační studie ve formátu PDF

## Překlad a spuštění

Překlad simulačního modelu:
```bash
make
```

Spuštění jednoho základního běhu (plynárenský rok ČR 1. 4. – 31. 3.) s uložením denního průběhu do `results/baseline_trace.csv`:
```bash
make run
```

Spuštění všech 6 experimentů (80 replikací na scénář) a vygenerování grafů do `results/plots/`:
```bash
make experiments
```

Vytvoření odevzdávacího archivu `09_xcapkad00_xkrystm00.zip` (včetně `dokumentace.pdf`):
```bash
make zip
```

Úklid přeložených souborů a výstupů:
```bash
make clean
```

## Vybrané přepínače binárky `./gas_sim`
- `--seed <N>` – počáteční seed generátoru SIMLIB (nastavuje se jednou na startu běhu)
- `--days <D>` – délka simulace ve dnech (výchozí `365`)
- `--start-day <D>` – počáteční den plynárenského roku (`0` = 1. dubna, `183` = 1. října, `275` = 1. ledna)
- `--pzp-cap <GWh>`, `--pzp-init <0..1>`, `--pzp-withd <GWh/d>` – parametry podzemních zásobníků plynu
- `--mode <cz|gates>`, `--num-gates <N>`, `--total-cap <GWh/d>` – konfigurace vstupních bran
- `--outage1 <trasa> <start> <trvani>`, `--outage2 <trasa> <start> <trvani>` – plánované výpadky tras (`0` = Brandov, `1` = LNG, `2` = Lanžhot)
- `--lng-as-pipeline`, `--lng-delay <dny>`, `--lng-tank <GWh>` – nastavení LNG větve
- `--frost <start> <trvani> <delta_C>` – vložení mrazové vlny
- `--trace <soubor.csv>` – export denního průběhu stavových veličin
- `--csv` – jednořádkový souhrnný CSV výstup pro dávkové zpracování
