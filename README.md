# IMS Projekt T9: Přeprava, úprava a skladování ropy a zemního plynu

**Autoři:** Daniel Čapka (`xcapkad00`), Miroslav Krystýn (`xkrystm00`)

Diskrétní simulační model zásobování České republiky zemním plynem implementovaný v jazyce C++17 s knihovnou **SIMLIB**.

## Obsah archivu
- `src/model.cpp` – komentovaný zdrojový kód simulačního modelu (C++17 + SIMLIB)
- `Makefile` – překlad, spuštění základního běhu a úklid
- `README.md` – stručný návod k překladu a spuštění
- `results/*.csv` – data z referenčního běhu a provedených experimentů
- `studie.pdf` (příp. `dokumentace.pdf`) – simulační studie ve formátu PDF

## Požadavky
- Překladač `g++` s podporou C++17, `make`
- Nainstalovaná knihovna **SIMLIB** (`simlib.h`, `-lsimlib`)

## Překlad a spuštění

```bash
make        # překlad binárky ./gas_sim
make run    # spuštění referenčního plynárenského roku (1. 4. – 31. 3.)
make clean  # odstranění přeložené binárky
```

## Příklady spuštění vybraných scénářů

Úplný přehled přepínačů vypíše `./gas_sim --help`.

```bash
# Referenční běh s výpisem statistik SIMLIB a uložením denního průběhu
./gas_sim --seed 42 --simlib-stats --trace results/baseline_trace.csv

# Experiment 1: 90denní zimní výpadek SZ koridoru (od 1. 1.)
./gas_sim --seed 42 --outage1 0 275 90

# Experiment 2: zimní okno od 1. 10., 80 % PZP, 45d výpadek + 14d mráz (-10 C)
./gas_sim --seed 42 --start-day 183 --days 182 --pzp-init 0.80 \
          --outage1 0 92 45 --frost 95 14 -10.0

# Experiment 3: 4 nezávislé brány (celkem 225 GWh/d) při náhodných výpadcích
./gas_sim --seed 42 --mode gates --total-cap 225 --num-gates 4 \
          --random-outages --route-mtbf 120 --route-mttr 21

# Experiment 4: LNG FSRU (1 280 GWh) v bouřích (zpoždění 6 dní)
./gas_sim --seed 42 --outage1 0 250 75 --frost 275 10 -8.0 \
          --lng-tank 1280 --lng-delay 6.0

# Experiment 5: současný výpadek SZ + LNG od 1. 1. (90 dní, PZP 70 %)
./gas_sim --seed 42 --start-day 275 --days 90 --pzp-init 0.70 \
          --outage1 0 0 90 --outage2 1 0 90

# Experiment 6: varianta C1 (4. nezávislá brána při stejných 225 GWh/d)
./gas_sim --seed 42 --cap-nw 75 --cap-lng 60 --cap-se 45 --extra-gate 45 \
          --pzp-init-gwh 13426 --outage1 0 250 90 --frost 275 14 -10.0 \
          --random-outages --route-mtbf 180 --route-mttr 14
```
