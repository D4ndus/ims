#!/usr/bin/env python3
"""
Spousteni vsech simulacnich experimentu pro IMS projekt T9 (CR)
a generovani grafu (matplotlib) + CSV tabulek pro studii v Overleafu.
"""
import subprocess
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BIN = "./gas_sim"
RES_DIR = "results"
PLOT_DIR = "results/plots"
os.makedirs(PLOT_DIR, exist_ok=True)

COLS = [
    "seed", "total_demand", "total_deficit", "max_daily_deficit",
    "deficit_days", "volume_deficit_days", "power_deficit_days",
    "first_deficit_day", "min_pzp_pct", "end_pzp_pct",
    "reliability_pct", "tankers_arrived", "avg_tanker_wait", "lng_starvation_days"
]

SEEDS = [(104729 + i * 7919 * 10007) % 2147483647 for i in range(80)]  # 80 nekorelovanych seedu pro SIMLIB LCG

plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
})

def run_scenario(extra_args, seeds=SEEDS):
    rows = []
    for s in seeds:
        cmd = [BIN, "--seed", str(s), "--csv"] + extra_args
        out = subprocess.check_output(cmd, text=True).strip()
        vals = [float(x) for x in out.split(",")]
        rows.append(dict(zip(COLS, vals)))
    return pd.DataFrame(rows)

def nonneg_yerr(means, errs):
    lower = np.minimum(means, errs)
    return np.vstack([lower, errs])

def summarize(df, label):
    # Pro first_deficit_day pocitame prumer jen tam, kde deficit nastal (jinak sim_days)
    surv = df["first_deficit_day"].apply(lambda x: 90.0 if x < 0 else x)
    return {
        "scenar": label,
        "spotreba_TWh": df["total_demand"].mean() / 1000.0,
        "deficit_GWh": df["total_deficit"].mean(),
        "deficit_GWh_std": df["total_deficit"].std(),
        "deficit_GWh_ci95": 1.96 * df["total_deficit"].std() / np.sqrt(len(df)),
        "deficit_dny": df["deficit_days"].mean(),
        "objemovy_def_dny": df["volume_deficit_days"].mean(),
        "vykonovy_def_dny": df["power_deficit_days"].mean(),
        "spolehlivost_pct": df["reliability_pct"].mean(),
        "min_pzp_pct": df["min_pzp_pct"].mean(),
        "end_pzp_pct": df["end_pzp_pct"].mean(),
        "vydrz_dny": surv.mean(),
        "cekani_tanker_dny": df["avg_tanker_wait"].mean(),
        "lng_prazdna_dny": df["lng_starvation_days"].mean(),
    }

# ============================================================================
# 0. Graf rocniho rytmu (validace zakladniho scenare)
# ============================================================================
print("0) Generuji graf rocniho rytmu...")
subprocess.check_call([BIN, "--seed", "42", "--trace", f"{RES_DIR}/baseline_trace.csv"], stdout=subprocess.DEVNULL)
tr = pd.read_csv(f"{RES_DIR}/baseline_trace.csv")

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
ax1.plot(tr["day"], tr["demand_gwh"], label="Denní spotřeba ČR [GWh/d]", color="#d62728", alpha=0.85)
ax1.plot(tr["day"], tr["import_gwh"], label="Dostupný dovoz celkem [GWh/d]", color="#1f77b4", lw=1.5)
ax1.set_ylabel("Tok / spotřeba [GWh/d]")
ax1.set_title("Roční rytmus spotřeby, dovozu a plnění/vyprazdňování PZP ČR (duben–březen)")
ax1.legend(loc="upper left")

ax2.fill_between(tr["day"], tr["pzp_pct"], color="#2ca02c", alpha=0.25)
ax2.plot(tr["day"], tr["pzp_pct"], label="Náplň PZP ČR [%]", color="#2ca02c", lw=2)
ax2.set_ylabel("Náplň PZP [%]")
ax2.set_xlabel("Den plynárenského roku (0 = 1. dubna, 183 = 1. října, 275 = 1. ledna)")
ax2.set_ylim(0, 105)
ax2.axvline(183, color="gray", ls="--", alpha=0.7, label="Začátek zimy (1. 10.)")
ax2.legend(loc="lower left")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/00_rocni_rytmus.png")
plt.close()

# ============================================================================
# 1. Experiment 1: Vypadek hlavni trasy (VIP Brandov, 90 dni) v ruznych obdobich
# ============================================================================
print("1) Spoustim Experiment 1 (vypadek hlavni trasy podle rocniho obdobi)...")
exp1_configs = [
    ("Bez výpadku", []),
    ("Jaro (duben–červen)", ["--outage1", "0", "10", "90"]),
    ("Léto (červenec–září)", ["--outage1", "0", "95", "90"]),
    ("Podzim (říjen–prosinec)", ["--outage1", "0", "185", "90"]),
    ("Zima (leden–březen)", ["--outage1", "0", "275", "90"]),
]
exp1_rows = [summarize(run_scenario(args), lbl) for lbl, args in exp1_configs]
df1 = pd.DataFrame(exp1_rows)
df1.to_csv(f"{RES_DIR}/exp1_sezony.csv", index=False)

fig, ax1 = plt.subplots(figsize=(8.5, 4.8))
x = np.arange(len(df1))
bars = ax1.bar(x, df1["deficit_GWh"], yerr=nonneg_yerr(df1["deficit_GWh"], df1["deficit_GWh_ci95"]), capsize=4, color="#d62728", alpha=0.8, label="Nepokrytá poptávka [GWh] (95% CI)")
ax1.set_ylim(bottom=0)
ax1.set_xticks(x)
ax1.set_xticklabels(df1["scenar"], rotation=15, ha="right")
ax1.set_ylabel("Průměrný roční deficit [GWh]", color="#d62728")
ax1.set_title("Experiment 1: 90denní výpadek hlavní trasy (VIP Brandov) podle ročního období")
ax2 = ax1.twinx()
ax2.plot(x, df1["min_pzp_pct"], color="#1f77b4", marker="o", lw=2, label="Min. náplň PZP [%]")
ax2.set_ylabel("Minimální náplň PZP [%]", color="#1f77b4")
ax2.set_ylim(0, 100)
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/01_vypadek_podle_sezony.png")
plt.close()

# ============================================================================
# 2. Experiment 2: Pocatecni napln PZP na zacatku zimy vs. limit vykonu vytlaceni
# ============================================================================
print("2) Spoustim Experiment 2 (pocatecni napln PZP a limit vytlaceni)...")
# Zima 1.10.-31.3. (182 dni), vypadek Brandova v lednu (45 dni) + 14denni mraz (-10 C navic)
base_winter = ["--start-day", "183", "--days", "182", "--outage1", "0", "92", "45", "--frost", "95", "14", "-10.0"]
fills = [0.20, 0.35, 0.50, 0.65, 0.80, 0.95]

exp2_norm = []
exp2_lowpow = []
for f in fills:
    r_n = summarize(run_scenario(base_winter + ["--pzp-init", str(f)]), f"{int(f*100)}%")
    r_n["fill_pct"] = int(f * 100)
    r_n["typ"] = "Reálný výkon PZP (638 GWh/d)"
    exp2_norm.append(r_n)

    r_l = summarize(run_scenario(base_winter + ["--pzp-init", str(f), "--pzp-withd", "320"]), f"{int(f*100)}%")
    r_l["fill_pct"] = int(f * 100)
    r_l["typ"] = "Omezený výkon PZP (320 GWh/d)"
    exp2_lowpow.append(r_l)

df2 = pd.DataFrame(exp2_norm + exp2_lowpow)
df2.to_csv(f"{RES_DIR}/exp2_napln_vykon.csv", index=False)

d2_n = df2[df2["typ"].str.startswith("Reálný")]
d2_l = df2[df2["typ"].str.startswith("Omezený")]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.5), sharey=True)
w = 5.0
ax1.bar(d2_n["fill_pct"] - w/2, d2_n["objemovy_def_dny"], width=w, label="Objemový deficit (prázdný PZP)", color="#d62728")
ax1.bar(d2_n["fill_pct"] + w/2, d2_n["vykonovy_def_dny"], width=w, label="Výkonový deficit (PZP má plyn!)", color="#ff7f0e")
ax1.set_title("Reálný výkon PZP (638 GWh/d)")
ax1.set_xlabel("Počáteční náplň PZP 1. října [%]")
ax1.set_ylabel("Průměrný počet dní s deficitem")
ax1.set_xticks([int(f*100) for f in fills])
ax1.legend()

ax2.bar(d2_l["fill_pct"] - w/2, d2_l["objemovy_def_dny"], width=w, label="Objemový deficit (prázdný PZP)", color="#d62728")
ax2.bar(d2_l["fill_pct"] + w/2, d2_l["vykonovy_def_dny"], width=w, label="Výkonový deficit (PZP má plyn!)", color="#ff7f0e")
ax2.set_title("Poloviční výkon vytláčení (320 GWh/d)")
ax2.set_xlabel("Počáteční náplň PZP 1. října [%]")
ax2.set_xticks([int(f*100) for f in fills])
ax2.legend()
fig.suptitle("Experiment 2: Objem vs. vytlačovací výkon PZP při mrazivé zimě a výpadku trasy")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/02_napln_vs_vykon_pzp.png")
plt.close()

# ============================================================================
# 3. Experiment 3: Pocet nezavislych vstupnich bran pri zachovani celkove kapacity
# ============================================================================
print("3) Spoustim Experiment 3 (pocet nezavislych vstupnich bran)...")
gates_list = [1, 2, 3, 4, 5, 6]
exp3_rows = []
for g in gates_list:
    r = summarize(run_scenario([
        "--mode", "gates", "--total-cap", "225", "--num-gates", str(g),
        "--random-outages", "--route-mtbf", "120", "--route-mttr", "21"
    ]), f"{g} brány" if g in (2, 3, 4) else (f"{g} brána" if g == 1 else f"{g} bran"))
    r["num_gates"] = g
    exp3_rows.append(r)
df3 = pd.DataFrame(exp3_rows)
df3.to_csv(f"{RES_DIR}/exp3_pocet_bran.csv", index=False)

fig, ax1 = plt.subplots(figsize=(8, 4.6))
ax1.bar(df3["num_gates"], df3["deficit_GWh"], yerr=nonneg_yerr(df3["deficit_GWh"], df3["deficit_GWh_ci95"]), capsize=4, color="#9467bd", alpha=0.8, width=0.55)
ax1.set_ylim(bottom=0)
ax1.set_xticks(gates_list)
ax1.set_xlabel("Počet nezávislých vstupních bran (celková kapacita stále 225 GWh/d)")
ax1.set_ylabel("Průměrný roční deficit [GWh]")
ax1.set_title("Experiment 3: Vliv počtu nezávislých bran při náhodných výpadcích tras")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/03_pocet_vstupnich_bran.png")
plt.close()

# ============================================================================
# 4. Experiment 4: Porovnani potrubni dodavky vs. LNG (75 GWh/d vetev)
# ============================================================================
print("4) Spoustim Experiment 4 (potrubi vs. LNG)...")
# Stresovy rok: 75denni vypadek Brandova v zime, porovname chovani 75 GWh/d vetve
exp4_base = ["--outage1", "0", "250", "75", "--frost", "275", "10", "-8.0"]
exp4_configs = [
    ("Potrubí (75 GWh/d)", exp4_base + ["--lng-as-pipeline"]),
    ("LNG standard (zpoždění 2,5 d)", exp4_base + ["--lng-delay", "2.5", "--lng-tank", "2500"]),
    ("LNG bouře (zpoždění 6 d)", exp4_base + ["--lng-delay", "6.0", "--lng-tank", "2500"]),
    ("LNG malá nádrž (1 300 GWh)", exp4_base + ["--lng-delay", "4.0", "--lng-tank", "1300"]),
]
exp4_rows = [summarize(run_scenario(args), lbl) for lbl, args in exp4_configs]
df4 = pd.DataFrame(exp4_rows)
df4.to_csv(f"{RES_DIR}/exp4_potrubi_vs_lng.csv", index=False)

fig, ax1 = plt.subplots(figsize=(8.5, 4.6))
x = np.arange(len(df4))
ax1.bar(x, df4["deficit_GWh"], yerr=nonneg_yerr(df4["deficit_GWh"], df4["deficit_GWh_ci95"]), capsize=4, color="#17becf", alpha=0.85, label="Nepokrytá poptávka [GWh] (95% CI)")
ax1.set_ylim(bottom=0)
ax1.set_xticks(x)
ax1.set_xticklabels(df4["scenar"], rotation=12, ha="right")
ax1.set_ylabel("Průměrný roční deficit [GWh]")
ax1.set_title("Experiment 4: Potrubní dodávka vs. LNG terminál při zimním stresu")
ax2 = ax1.twinx()
ax2.plot(x, df4["lng_prazdna_dny"], color="#d62728", marker="s", lw=2, label="Dny vyčerpání LNG nádrže")
ax2.set_ylabel("Dny bez zásoby v LNG nádrži [dny]", color="#d62728")
l1, lb1 = ax1.get_legend_handles_labels()
l2, lb2 = ax2.get_legend_handles_labels()
ax1.legend(l1 + l2, lb1 + lb2, loc="upper left")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/04_potrubi_vs_lng.png")
plt.close()

# ============================================================================
# 5. Experiment 5: Soucasny vypadek dvou tras v zime (od 1. ledna, PZP 70 %)
# ============================================================================
print("5) Spoustim Experiment 5 (soucasny vypadek dvou tras)...")
# Zaciname 1. ledna (--start-day 275), simulace 90 dni zimy, PZP na zacatku ledna 70 %
exp5_base = ["--start-day", "275", "--days", "90", "--pzp-init", "0.70"]
exp5_configs = [
    ("Výpadek Brandov + LNG\n(zbývá Lanžhot 45 GWh/d)", exp5_base + ["--outage1", "0", "0", "90", "--outage2", "1", "0", "90"]),
    ("Výpadek Brandov + Lanžhot\n(zbývá LNG 75 GWh/d)", exp5_base + ["--outage1", "0", "0", "90", "--outage2", "2", "0", "90"]),
    ("Výpadek LNG + Lanžhot\n(zbývá Brandov 105 GWh/d)", exp5_base + ["--outage1", "1", "0", "90", "--outage2", "2", "0", "90"]),
]
exp5_rows = [summarize(run_scenario(args), lbl.replace("\n", " ")) for lbl, args in exp5_configs]
df5 = pd.DataFrame(exp5_rows)
df5.to_csv(f"{RES_DIR}/exp5_vypadek_dvou_tras.csv", index=False)

fig, ax = plt.subplots(figsize=(8.5, 4.6))
x = np.arange(len(df5))
colors = ["#d62728", "#ff7f0e", "#2ca02c"]
bars = ax.bar(x, df5["vydrz_dny"], color=colors, alpha=0.85, width=0.55)
for b, val in zip(bars, df5["vydrz_dny"]):
    ax.text(b.get_x() + b.get_width()/2, val + 1.5, f"{val:.1f} dní", ha="center", fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels([c[0] for c in exp5_configs])
ax.set_ylim(0, 102)
ax.set_ylabel("Výdrž regionu bez deficitu [dny]")
ax.set_title("Experiment 5: Kolik dní ČR vydrží při současném výpadku 2 tras od 1. ledna (PZP 70 %)")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/05_vypadek_dvou_tras.png")
plt.close()

# ============================================================================
# 6. Experiment 6: Investicni doporuceni (objem vs. vykon PZP vs. nova brana)
# ============================================================================
print("6) Spoustim Experiment 6 (investicni doporuceni)...")
# Krizovy rok: 90denni vypadek Brandova v zime + 14denni extremni mraz (-10 C) + nahodne vypadky
inv_stress = ["--outage1", "0", "250", "90", "--frost", "275", "14", "-10.0", "--random-outages", "--route-mtbf", "180", "--route-mttr", "14"]
exp6_configs = [
    ("Současný stav ČR", inv_stress),
    ("Investice A:\n+30 % objem PZP", inv_stress + ["--pzp-cap", "49868"]),
    ("Investice B:\n+30 % výkon PZP", inv_stress + ["--pzp-withd", "829.4"]),
    ("Investice C:\nNová 4. brána (+60 GWh/d)", inv_stress + ["--extra-gate", "60"]),
]
exp6_rows = [summarize(run_scenario(args), lbl.replace("\n", " ")) for lbl, args in exp6_configs]
df6 = pd.DataFrame(exp6_rows)
df6.to_csv(f"{RES_DIR}/exp6_investice.csv", index=False)

fig, ax = plt.subplots(figsize=(8.5, 4.6))
x = np.arange(len(df6))
bars = ax.bar(x, df6["deficit_GWh"], yerr=nonneg_yerr(df6["deficit_GWh"], df6["deficit_GWh_ci95"]), capsize=4, color=["#7f7f7f", "#1f77b4", "#ff7f0e", "#2ca02c"], alpha=0.85, width=0.55)
ax.set_ylim(bottom=0)
ax.set_xticks(x)
ax.set_xticklabels([c[0] for c in exp6_configs])
ax.set_ylabel("Průměrný roční deficit v krizovém roce [GWh]")
ax.set_title("Experiment 6: Srovnání efektivity investic při krizové zimě")
plt.tight_layout()
plt.savefig(f"{PLOT_DIR}/06_investicni_doporuceni.png")
plt.close()

print("\n=== SOUHRN VYSLEDKU ===")
for name, df in [("Exp 1 (Sezony)", df1), ("Exp 2 (Napln/Vykon)", df2),
                 ("Exp 3 (Pocet bran)", df3), ("Exp 4 (Potrubi vs LNG)", df4),
                 ("Exp 5 (2 trasy)", df5), ("Exp 6 (Investice)", df6)]:
    print(f"\n--- {name} ---")
    cols_show = ["scenar", "deficit_GWh", "deficit_dny", "objemovy_def_dny", "vykonovy_def_dny", "min_pzp_pct", "vydrz_dny"]
    print(df[cols_show].to_string(index=False))
