# Rozbor problematiky a vstupní data pro model ČR (T9)

## 1. Jednotky a přepočet
V evropské plynárenské praxi (GIE AGSI+, NET4GAS, ERÚ) se kapacity a toky standardně vyjadřují v energetických jednotkách **GWh** (resp. **TWh** = 1 000 GWh) a výkony v **GWh/den**.
- Podle údajů ERÚ za rok 2025 činila spotřeba ČR 7 208 mil. m³ = 78,94 TWh.
- Přepočtový koeficient (spalné teplo zemního plynu): **1 mil. m³ ≈ 10,95 GWh** (1 m³ ≈ 10,95 kWh).

---

## 2. Spotřeba zemního plynu v ČR a teplotní profil

### Spotřeba (Zdroj: ERÚ – Roční zprávy o provozu plynárenské soustavy ČR)
| Ukazatel | Rok 2024 | Rok 2025 | Historické maximum |
| :--- | :--- | :--- | :--- |
| Roční spotřeba | 6,77 mld. m³ (74,3 TWh) | 7,21 mld. m³ (78,94 TWh) | 9,8 mld. m³ / 102,6 TWh (2001) |
| Maximální denní spotřeba | 45,95 mil. m³ (500,7 GWh/d) při −9,6 °C (9. 1. 2024) | 41,85 mil. m³ (454,2 GWh/d) při −5,9 °C (17. 2. 2025) | 67,6 mil. m³ / 713,3 GWh/d (2006) |
| Minimální denní spotřeba (léto) | ~6,7 mil. m³ (~73 GWh/d) | ~6–7 mil. m³ (~70 GWh/d) | — |
| Poměr zimní špička / letní minimum | 6,9 : 1 | ~6,5 : 1 | — |

### Teplotní normály ČR 1991–2020 (Zdroj: ČHMÚ)
Průměrné měsíční teploty [°C] (celoroční průměr 8,3 °C):
- Led: −1,4 | Úno: −0,4 | Bře: 3,2 | Dub: 8,5 | Kvě: 13,1 | Čvn: 16,5
- Čvc: 18,3 | Srp: 17,9 | Zář: 13,0 | Říj: 8,2 | Lis: 3,5 | Pro: −0,5

**Modelový vztah spotřeby na teplotě:**
- Základní (neteplotní) spotřeba (průmysl, vaření, teplá voda): ~**75–85 GWh/d** (při $T \ge 15\,^\circ\text{C}$).
- Otopová složka roste zhruba lineárně s poklesem teploty pod topnou mez $T_0 \approx 15\,^\circ\text{C}$: cca **+17 až +18 GWh/d na každý 1 °C poklesu** (kontrola: při $-9{,}6\,^\circ\text{C}$ je $\Delta T = 24{,}6\,^\circ\text{C} \Rightarrow 80 + 24{,}6 \times 17{,}1 \approx 501\,\text{GWh/d}$, což přesně odpovídá 9. 1. 2024!).

---

## 3. Podzemní zásobníky plynu (PZP) v ČR (Zdroj: GIE AGSI+, stav k 2. 12. 2026)

| Provozovatel | Zásobníky | Pracovní objem [TWh] | Max. vtláčení [GWh/d] | Max. vytláčení [GWh/d] |
| :--- | :--- | :---: | :---: | :---: |
| **Gas Storage CZ** | Háje, Třanovice, Štramberk, Tvrdonice, Dolní Dunajovice, Lobodice | 29,60 | 363,90 | 451,12 |
| **MND Energy Storage** | Uhřice | 3,71 | 61,00 | 99,00 |
| **MND Gas Storage** | Dambořice | 5,06 | 66,00 | 88,00 |
| **SPP Storage** | Dolní Bojanovice *(primárně napojen na SK/CZ)* | 6,94 | 73,43 | 95,58 |
| **ČR celkem (všechny PZP)** | **9 zásobníků** | **45,31 TWh** (~4,14 mld. m³) | **564,33 GWh/d** | **733,70 GWh/d** |
| **ČR bez Dolních Bojanovic** | **8 zásobníků (čistě soustava ČR)** | **38,36 TWh** (~3,50 mld. m³) | **490,90 GWh/d** | **638,12 GWh/d** |

**Fyzikální omezení vytláčení (klíčový jev zadání):**
- Uváděný maximální výkon (638–734 GWh/d) platí při vysokém tlaku v ložisku (naplnění 70–100 %).
- S klesajícím naplněním klesá ložiskový tlak a s ním i dostupný denní těžební výkon (např. při 30 % naplnění je dostupných jen ~40–50 % jmenovitého výkonu, při 10 % jen ~20–30 %).
- V modelu to lze realisticky vyjádřit křivkou $W_{\max}(f) = W_{\text{nom}} \cdot \left(0{,}2 + 0{,}8 \cdot \sqrt{f}\right)$ nebo po částech lineární funkcí stavu naplnění $f \in [0, 1]$.

---

## 4. Přepravní soustava a vstupní brány (Zdroj: NET4GAS)

| Vstupní bod (HPS / VIP) | Směr / soused | Technická vstupní kapacita [GWh/d] | Poznámka |
| :--- | :--- | :---: | :--- |
| **VIP Brandov** *(vč. Hora Sv. Kateřiny)* | Německo (sever/západ) | ~2 546 | Hlavní vstup z Německa (napojení na LNG Eemshaven/Stade a norské dodávky) |
| **VIP Waidhaus** | Německo (jihozápad / Bavorsko) | ~120 | Záložní / regionální západní vstup |
| **HPS Lanžhot** | Slovensko (východ/jih) | ~1 640 | Historický východní tranzit, dnes obousměrné propojení sever–jih |
| **HPS Cieszyn (Český Těšín)** | Polsko (severovýchod) | ~28–37 | Menší regionální propojovací bod (přístup k polskému LNG Świnoujście / Baltic Pipe) |

*Poznámka pro modelování:* Technická kapacita trubek na hranicích ČR je historicky naddimenzovaná kvůli mezinárodnímu tranzitu. V reálné krizové situaci (zima v Evropě) není úzkým hrdlem jen průměr českého potrubí, ale **efektivně dostupný smluvní/fyzický přítok** z okolních sítí a provoz kompresorových stanic (Kralice, Kouřim, Břeclav, Otvice). V modelu proto rozlišujeme technickou kapacitu a **efektivní dostupnou kapacitu dodávkových tras** (kalibrovanou tak, aby v běžném roce pokryla spotřebu ~79 TWh + letní plnění PZP).

---

## 5. LNG terminály pro ČR (Zdroj: ČEZ, GIE ALSI)

- **Eemshaven (Nizozemsko, FSRU – plovoucí terminál):**
  - Celková kapacita: ~8 mld. m³/rok; podíl ČEZ pro ČR: **3 mld. m³/rok** (~32,8 TWh/rok ≈ **90 GWh/d** průměrně).
  - Reálný provoz ČEZ: 92 tankerů za 4 roky (~23 tankerů/rok).
- **Stade (Německo, pevninský terminál, od 2027):**
  - Celková kapacita: ~13,3 mld. m³/rok; podíl ČEZ pro ČR: **2 mld. m³/rok** (~21,9 TWh/rok ≈ **60 GWh/d** průměrně).
- **Typické parametry LNG provozu pro SHO model:**
  - Kapacita standardního LNG tankeru: ~150–170 tis. m³ zkapalněného plynu (při −162 °C) ≈ **90–100 mil. m³ plynného plynu ≈ 1 000–1 100 GWh**.
  - Doba kotvení a vykládky tankeru: cca **24–36 hodin** (1–1,5 dne) u kotviště (`Facility`/`Store`).
  - Kapacita vyrovnávacích zásobníků LNG v terminálu: ekvivalent cca **2–3 tankerů** (~2 500–3 000 GWh).
  - Odpařovací jednotky (regasifikace): plynulý výkon omezený počtem funkčních odpařovačů (pro českou kvótu ~90–120 GWh/d).

---

## 6. Teoretický kontext ze zadání (pro kapitolu Rozbor problematiky v PDF)
- **Úprava zemního plynu (odsíření a sušení):** Surový plyn obsahuje vodní páru a $\text{H}_2\text{S}$ / $\text{CO}_2$. Sušení (např. glykolem) zabraňuje tvorbě hydrátů a korozi v potrubí; odsíření chrání zařízení a normy kvality. Sušení probíhá také po **vytlačení plynu z PZP** (podzemní ložiska plyn zvlhčují — v modelu jde o součást kapacity a spolehlivosti vytlačovací jednotky PZP).
- **Ropa, ropovody a stabilizace ropy:** V ČR jde zejména o ropovody **TAL / IKL** (ze západu z Terstu) a historicky **Družba** (z východu). **Stabilizace ropy** odstraňuje lehké těkavé uhlovodíky (metan, etan, propan) před přepravou a skladováním, aby nedocházelo ke ztrátám odparem a přetlaku v nádržích. **Produktovody** (např. síť ČEPRO) přepravují již hotové rafinované paliva (benzin, nafta).
