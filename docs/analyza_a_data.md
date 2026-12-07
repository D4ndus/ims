# Rozbor problematiky a ověřená vstupní data pro model ČR (T9)

## 1. Jednotky a přepočet
V evropské plynárenské praxi (GIE AGSI+, NET4GAS, ERÚ) se kapacity a toky vyjadřují v energetických jednotkách **GWh** (resp. **TWh** = 1 000 GWh) a výkony v **GWh/den**.
- Podle roční zprávy ERÚ za rok 2025 činila spotřeba ČR 7 208 mil. m³ = 78 936 GWh (78,94 TWh).
- Přepočtový koeficient (spalné teplo): **1 mil. m³ ≈ 10,95 GWh** (`78 936 / 7 208 = 10,951`).

## 2. Spotřeba zemního plynu v ČR a teplotní profil

### Spotřeba (ERÚ – Roční zprávy 2024 a 2025)
| Ukazatel | Rok 2024 | Rok 2025 | Historické maximum |
| :--- | :--- | :--- | :--- |
| Roční spotřeba | 6 767 mil. m³ (73,81 TWh) | 7 208 mil. m³ (78,94 TWh) | 9,8 mld. m³ / 102,6 TWh (2001) |
| Maximální denní spotřeba | 500,7 GWh/d při −9,6 °C (9. 1. 2024) | 454,2 GWh/d při −5,9 °C (17. 2. 2025) | 67,6 mil. m³ / 713,3 GWh/d (2006) |
| Minimální denní spotřeba (léto) | ~73 GWh/d | ~70 GWh/d | — |
| Domácí těžba | ~1,5–2 % roční spotřeby (~110–120 mil. m³) | ~1,5–2 % roční spotřeby | — |

### Teplotní normály ČR 1991–2020 (ČHMÚ)
Územní průměry měsíčních teplot [°C] (roční průměr ~8,3 °C):
- Led: −1,4 | Úno: −0,4 | Bře: 3,2 | Dub: 8,5 | Kvě: 13,1 | Čvn: 16,5
- Čvc: 18,3 | Srp: 17,9 | Zář: 13,0 | Říj: 8,2 | Lis: 3,5 | Pro: −0,5

Modelový vztah spotřeby na teplotě:
- Základní neteplotní složka: **80 GWh/d** (při $T \ge 15\,^\circ\text{C}$).
- Otopový sklon: **+17,1 GWh/d na 1 °C** pod 15 °C (kontrola pro 9. 1. 2024, $T = -9{,}6\,^\circ\text{C}$: $80 + 24{,}6 \cdot 17{,}1 = 500{,}7\text{ GWh/d}$; pro 17. 2. 2025, $T = -5{,}9\,^\circ\text{C}$: $437{,}4\text{ GWh/d}$ vs. reálných $454{,}2\text{ GWh/d}$).

## 3. Podzemní zásobníky plynu (PZP) v ČR (GIE AGSI+, stav k 2. 12. 2026)

| Provozovatel | Zásobníky | Pracovní objem [TWh] | Max. vtláčení [GWh/d] | Max. vytláčení [GWh/d] |
| :--- | :--- | :---: | :---: | :---: |
| **Gas Storage CZ** | Háje, Třanovice, Štramberk, Tvrdonice, Dolní Dunajovice, Lobodice | 29,60 | 363,90 | 451,12 |
| **MND Energy Storage** | Uhřice | 3,71 | 61,00 | 99,00 |
| **MND Gas Storage** | Dambořice | 5,06 | 66,00 | 88,00 |
| **SPP Storage** | Dolní Bojanovice *(napojen primárně na SK)* | 6,94 | 73,43 | 95,58 |
| **ČR celkem (9 PZP)** | všechny na území ČR | **45,31** | **564,33** | **733,70** |
| **Soustava ČR (8 PZP)** | bez Dolních Bojanovic (použito v modelu) | **38,36** | **490,90** | **638,12** |

Tlaková křivka vytláčení:
- PZP Uhřice (3 707 GWh, max. 99 GWh/d) vykazuje při 57 % naplnění výkon **82,52 GWh/d** (`83,4 %` jmenovitého výkonu).
- Modelová křivka $W_{\max}(f) = W_{\text{nom}} \cdot r_{\text{pumps}} \cdot (0{,}20 + 0{,}80 \sqrt{f})$ dává při $f = 0{,}57$ hodnotu **80,4 %** (`79,6 GWh/d` pro Uhřice, odchylka cca 3,5 % na konzervativní stranu).

## 4. Přepravní soustava a dodávkové koridory (NET4GAS)
- Technické vstupní kapacity hraničních bodů (GWh/d): **VIP Brandov** ~2 546 (pevná FZK z německé oblasti THE výrazně nižší, ~269 GWh/d), **IP Lanžhot** ~1 640, **VIP Waidhaus** ~120, **IP Cieszyn** primárně výstupní do Polska.
- Důležité topologické rozlišení: LNG z nizozemského Eemshavenu vstupuje do ČR přes německou síť (VIP Brandov / Waidhaus). Model proto v režimu `cz` nepracuje se třemi izolovanými hraničními ventily, ale se **třemi zdrojovými/dodávkovými koridory**: SZ potrubní (105 GWh/d), LNG koridor (75 GWh/d) a JV/J potrubní koridor (45 GWh/d), celkem zkalibrovaných **225 GWh/d**.

## 5. LNG terminály pro ČR (ČEZ, EemsEnergyTerminal, GIIGNL)
- **Eemshaven (Nizozemsko, FSRU – EemsEnergyTerminal):** celková kapacita ~8 mld. m³/rok; podíl ČEZ **3 mld. m³/rok** (cca 90 GWh/d max.). Za 4 roky provozu (2022–2026) odbavil ČEZ **92 tankerů** s **8,2 mld. m³** plynu (~23 lodí/rok, průměr ~976 GWh/loď, ~61,5 GWh/d). Celková skladovací kapacita obou FSRU jednotek (*Golar/Energos Igloo* ~170 tis. m³ + *Eemshaven LNG* ~26 tis. m³) je **~196 tis. m³ LNG ≈ 1 280 GWh** pro všechny uživatele.
- **Stade (Německo, pevninský terminál):** rezervovaná kapacita ČEZ **2 mld. m³/rok** (na 15 let). Pevninské terminály disponují výrazně většími nádržemi (řádově 2 500–3 000 GWh).
- **Parametry LNG tankerů (GIIGNL):** standardní kapacity cca 138–266 tis. m³ LNG (zmenšení objemu ~1:600 při −162 °C), pobyt u kotviště 24–36 hodin.

## 6. Ropná infrastruktura (kontext, mimo simulační model)
- Ropovody TAL / IKL (po projektu TAL-PLUS kapacita TAL 48 mil. t/rok, až 8 mil. t/rok pro ČR; IKL 11 mil. t/rok, 347,4 km; od dubna 2025 nezávislost ČR na Družbě s kapacitou 9 mil. t/rok).
- Síť produktovodů ČEPRO: cca 1 200 km, 15 skladů, celkový objem 1,76 mil. m³.
