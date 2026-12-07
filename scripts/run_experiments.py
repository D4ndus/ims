#!/usr/bin/env python3
"""
Spousteni simulacnich experimentu pro IMS projekt T9 (CR),
statisticke vyhodnoceni (500 replikaci, 95% CI, median, 95. percentil, P(deficit > 0))
a vykresleni vektorovych (PDF) i rastrovych (PNG) grafu.

Pouziti:
  python3 scripts/run_experiments.py               # spusti simulace i grafy
  python3 scripts/run_experiments.py --no-plots    # pouze simulace a CSV (bez matplotlib)
  python3 scripts/run_experiments.py --plots-only  # pouze prekresli grafy z existujicich CSV
  python3 scripts/run_experiments.py --reps 500    # nastavi pocet replikaci
"""
import argparse
import concurrent.futures
import csv
import math
import os
import statistics
import subprocess
import sys

BIN = "./gas_sim"
RES_DIR = "results"
PLOT_DIR = os.path.join(RES_DIR, "plots")

COLS = [
    "seed", "total_demand", "total_deficit", "max_daily_deficit",
    "deficit_days", "volume_deficit_days", "power_deficit_days",
    "first_deficit_day", "min_pzp_pct", "max_pzp_pct", "end_pzp_pct",
    "reliability_pct", "tankers_arrived", "tankers_diverted",
    "avg_berth_wait", "avg_anchor_wait", "lng_starvation_days",
    "lng_diverted_gwh", "max_bal_err",
]


def make_seeds(n_reps):
    return [(104729 + i * 7919 * 10007) % 2147483647 for i in range(n_reps)]


def _run_one(task):
    seed, extra_args = task
    cmd = [BIN, "--seed", str(seed), "--csv"] + extra_args
    out = subprocess.check_output(cmd, text=True).strip()
    vals = [float(x) for x in out.split(",")]
    return dict(zip(COLS, vals))


def run_scenario(extra_args, seeds, workers):
    tasks = [(s, extra_args) for s in seeds]
    if workers <= 1:
        return [_run_one(t) for t in tasks]
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_run_one, tasks, chunksize=8))


def percentile(values, p):
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return s[lo]
    return s[lo] * (hi - k) + s[hi] * (k - lo)


def mean_std_ci95(values):
    n = len(values)
    m = sum(values) / n if n else 0.0
    sd = statistics.stdev(values) if n > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(n) if n > 1 else 0.0
    return m, sd, ci


def summarize(rows, label, sim_days, extra=None):
    n = len(rows)
    dem = [r["total_demand"] / 1000.0 for r in rows]
    defs = [r["total_deficit"] for r in rows]
    ddays = [r["deficit_days"] for r in rows]
    vdays = [r["volume_deficit_days"] for r in rows]
    pdays = [r["power_deficit_days"] for r in rows]
    rel = [r["reliability_pct"] for r in rows]
    min_pzp = [r["min_pzp_pct"] for r in rows]
    max_pzp = [r["max_pzp_pct"] for r in rows]
    end_pzp = [r["end_pzp_pct"] for r in rows]
    berth_w = [r["avg_berth_wait"] for r in rows]
    anchor_w = [r["avg_anchor_wait"] for r in rows]
    starv = [r["lng_starvation_days"] for r in rows]
    div_gwh = [r["lng_diverted_gwh"] for r in rows]
    bal_err = [r["max_bal_err"] for r in rows]

    # Cenzorovana doba do prvniho deficitu (behy bez deficitu maji hodnotu sim_days)
    surv_cens = [float(sim_days) if r["first_deficit_day"] < 0 else r["first_deficit_day"] for r in rows]
    surv_cond = [r["first_deficit_day"] for r in rows if r["first_deficit_day"] >= 0]

    def_m, def_sd, def_ci = mean_std_ci95(defs)
    dd_m, _, dd_ci = mean_std_ci95(ddays)
    vd_m, _, vd_ci = mean_std_ci95(vdays)
    pd_m, _, pd_ci = mean_std_ci95(pdays)
    sc_m, sc_sd, sc_ci = mean_std_ci95(surv_cens)
    prob_def = 100.0 * sum(1 for x in defs if x > 1e-6) / n

    rec = {
        "scenar": label,
        "sim_days": sim_days,
        "n_reps": n,
        "spotreba_TWh": sum(dem) / n,
        "deficit_prob_pct": prob_def,
        "deficit_GWh": def_m,
        "deficit_GWh_std": def_sd,
        "deficit_GWh_ci95": def_ci,
        "deficit_GWh_median": percentile(defs, 50),
        "deficit_GWh_p95": percentile(defs, 95),
        "deficit_dny": dd_m,
        "deficit_dny_ci95": dd_ci,
        "objemovy_def_dny": vd_m,
        "objemovy_def_dny_ci95": vd_ci,
        "vykonovy_def_dny": pd_m,
        "vykonovy_def_dny_ci95": pd_ci,
        "spolehlivost_pct": sum(rel) / n,
        "min_pzp_pct": sum(min_pzp) / n,
        "max_pzp_pct": sum(max_pzp) / n,
        "end_pzp_pct": sum(end_pzp) / n,
        "vydrz_dny": sc_m,
        "vydrz_dny_std": sc_sd,
        "vydrz_dny_ci95": sc_ci,
        "vydrz_dny_cond": (sum(surv_cond) / len(surv_cond)) if surv_cond else float(sim_days),
        "cekani_kotviste_dny": sum(berth_w) / n,
        "cekani_nadrz_dny": sum(anchor_w) / n,
        "lng_prazdna_dny": sum(starv) / n,
        "lng_presmerovano_GWh": sum(div_gwh) / n,
        "max_bilancni_chyba_GWh": max(bal_err),
    }
    if extra:
        rec.update(extra)
    return rec


def write_csv(path, records):
    if not records:
        return
    fieldnames = list(records[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            w.writerow(r)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in list(r.items()):
            if k in ("scenar", "typ"):
                continue
            try:
                r[k] = float(v)
            except (ValueError, TypeError):
                pass
    return rows


def run_all_simulations(n_reps, workers):
    os.makedirs(RES_DIR, exist_ok=True)
    seeds = make_seeds(n_reps)
    print(f"Spoustim experimenty ({n_reps} replikaci / scenar, {workers} vlaken)...")

    # 0a. Referencni denni prubeh (seed 42)
    print("0a) Referencni prubeh (baseline_trace.csv)...")
    subprocess.check_call(
        [BIN, "--seed", "42", "--trace", os.path.join(RES_DIR, "baseline_trace.csv")],
        stdout=subprocess.DEVNULL,
    )

    # 0b. Kalibracni experiment (srovnani 200, 225 a 270 GWh/d efektivniho dovozu)
    print("0b) Kalibrace celkoveho efektivniho dovozu (exp0_kalibrace.csv)...")
    cal_cfgs = [
        ("200 GWh/d (95/65/40)", ["--cap-nw", "95", "--cap-lng", "65", "--cap-se", "40"]),
        ("225 GWh/d (105/75/45)", ["--cap-nw", "105", "--cap-lng", "75", "--cap-se", "45"]),
        ("270 GWh/d (120/90/60)", ["--cap-nw", "120", "--cap-lng", "90", "--cap-se", "60"]),
    ]
    df0 = [summarize(run_scenario(a, seeds, workers), lbl, 365) for lbl, a in cal_cfgs]
    write_csv(os.path.join(RES_DIR, "exp0_kalibrace.csv"), df0)

    # 1. Experiment 1: 90denni vypadek hlavniho SZ koridoru v ruznych obdobich
    print("1) Experiment 1: Vypadek hlavniho koridoru podle sezony...")
    exp1_cfgs = [
        ("Bez vypadku", []),
        ("Jaro (duben-cerven)", ["--outage1", "0", "10", "90"]),
        ("Leto (cervenec-zari)", ["--outage1", "0", "95", "90"]),
        ("Podzim (rijen-prosinec)", ["--outage1", "0", "185", "90"]),
        ("Zima (leden-brezen)", ["--outage1", "0", "275", "90"]),
    ]
    df1 = [summarize(run_scenario(a, seeds, workers), lbl, 365) for lbl, a in exp1_cfgs]
    write_csv(os.path.join(RES_DIR, "exp1_sezony.csv"), df1)

    # 2. Experiment 2: Pocatecni napln PZP 1. 10. vs. limit vykonu vytlaceni
    print("2) Experiment 2: Pocatecni napln PZP vs. vykon vytlaceni...")
    base_winter = [
        "--start-day", "183", "--days", "182",
        "--outage1", "0", "92", "45",
        "--frost", "95", "14", "-10.0",
    ]
    fills = [0.20, 0.35, 0.50, 0.65, 0.80, 0.95]
    df2 = []
    for f in fills:
        rows_n = run_scenario(base_winter + ["--pzp-init", str(f)], seeds, workers)
        df2.append(summarize(rows_n, f"{int(f * 100)} %", 182,
                             {"fill_pct": int(f * 100), "typ": "real"}))
    for f in fills:
        rows_l = run_scenario(base_winter + ["--pzp-init", str(f), "--pzp-withd", "320"], seeds, workers)
        df2.append(summarize(rows_l, f"{int(f * 100)} %", 182,
                             {"fill_pct": int(f * 100), "typ": "half"}))
    write_csv(os.path.join(RES_DIR, "exp2_napln_vykon.csv"), df2)

    # 3. Experiment 3: Pocet nezavislych vstupnich bran (konstantni kapacita 225 GWh/d)
    print("3) Experiment 3: Pocet nezavislych vstupnich bran...")
    df3 = []
    for g in [1, 2, 3, 4, 5, 6]:
        args = [
            "--mode", "gates", "--total-cap", "225", "--num-gates", str(g),
            "--random-outages", "--route-mtbf", "120", "--route-mttr", "21",
        ]
        lbl = f"{g} brana" if g == 1 else (f"{g} brany" if g in (2, 3, 4) else f"{g} bran")
        df3.append(summarize(run_scenario(args, seeds, workers), lbl, 365, {"num_gates": g}))
    write_csv(os.path.join(RES_DIR, "exp3_pocet_bran.csv"), df3)

    # 4. Experiment 4: Potrubi vs. LNG (jednofaktorove srovnani pevninsky 2500 vs FSRU 1280 GWh)
    print("4) Experiment 4: Potrubi vs. LNG (pevninsky a FSRU)...")
    exp4_base = ["--outage1", "0", "250", "75", "--frost", "275", "10", "-8.0"]
    exp4_cfgs = [
        ("Potrubi (75 GWh/d)", exp4_base + ["--lng-as-pipeline"]),
        ("LNG 2500 GWh, zp. 2,5 d", exp4_base + ["--lng-tank", "2500", "--lng-delay", "2.5"]),
        ("LNG 2500 GWh, zp. 6,0 d", exp4_base + ["--lng-tank", "2500", "--lng-delay", "6.0"]),
        ("LNG FSRU 1280 GWh, zp. 2,5 d", exp4_base + ["--lng-tank", "1280", "--lng-delay", "2.5"]),
        ("LNG FSRU 1280 GWh, zp. 6,0 d", exp4_base + ["--lng-tank", "1280", "--lng-delay", "6.0"]),
    ]
    df4 = [summarize(run_scenario(a, seeds, workers), lbl, 365) for lbl, a in exp4_cfgs]
    write_csv(os.path.join(RES_DIR, "exp4_potrubi_vs_lng.csv"), df4)

    # 5. Experiment 5: Soucasny vypadek dvou koridoru v zime (od 1. ledna, 90 dni, PZP 70 %)
    print("5) Experiment 5: Soucasny vypadek dvou koridoru...")
    exp5_base = ["--start-day", "275", "--days", "90", "--pzp-init", "0.70"]
    exp5_cfgs = [
        ("Vypadek SZ + LNG (zbyva JV/J 45 GWh/d)",
         exp5_base + ["--outage1", "0", "0", "90", "--outage2", "1", "0", "90"]),
        ("Vypadek SZ + JV/J (zbyva LNG 75 GWh/d)",
         exp5_base + ["--outage1", "0", "0", "90", "--outage2", "2", "0", "90"]),
        ("Vypadek LNG + JV/J (zbyva SZ 105 GWh/d)",
         exp5_base + ["--outage1", "1", "0", "90", "--outage2", "2", "0", "90"]),
    ]
    df5 = [summarize(run_scenario(a, seeds, workers), lbl, 90) for lbl, a in exp5_cfgs]
    write_csv(os.path.join(RES_DIR, "exp5_vypadek_dvou_tras.csv"), df5)

    # 6. Experiment 6: Ferove srovnani investicnich variant v krizovem roce
    #    - A1: +30 % objem PZP se STEJNOU pocatecni zasobou 13 426 GWh (zadny plyn zdarma)
    #    - A2: +30 % objem PZP s predplnenim +4 028 GWh (35 % z nove kapacity)
    #    - B:  +30 % vykon vytlaceni PZP (829,5 GWh/d)
    #    - C1: 4. nezavisla brana pri STEJNE celkove kapacite 225 GWh/d (cista diverzifikace: 75/60/45/45)
    #    - C2: 4. nezavisla brana s NOVOU kapacitou +45 GWh/d (celkem 270 GWh/d)
    print("6) Experiment 6: Srovnani investicnich variant...")
    inv_stress = [
        "--outage1", "0", "250", "90",
        "--frost", "275", "14", "-10.0",
        "--random-outages", "--route-mtbf", "180", "--route-mttr", "14",
    ]
    base_init_gwh = 38360.0 * 0.35  # 13426 GWh
    exp6_cfgs = [
        ("Soucasny stav CR", inv_stress + ["--pzp-init-gwh", str(base_init_gwh)]),
        ("A1: +30 % objem PZP (stejna zasoba)",
         inv_stress + ["--pzp-cap", "49868", "--pzp-init-gwh", str(base_init_gwh)]),
        ("A2: +30 % objem PZP (+4 TWh zasoby)",
         inv_stress + ["--pzp-cap", "49868", "--pzp-init", "0.35"]),
        ("B: +30 % vykon vytlaceni PZP",
         inv_stress + ["--pzp-withd", "829.5", "--pzp-init-gwh", str(base_init_gwh)]),
        ("C1: 4. brana (stejnych 225 GWh/d)",
         inv_stress + ["--cap-nw", "75", "--cap-lng", "60", "--cap-se", "45",
                       "--extra-gate", "45", "--pzp-init-gwh", str(base_init_gwh)]),
        ("C2: 4. brana (+45 GWh/d nova kap.)",
         inv_stress + ["--extra-gate", "45", "--pzp-init-gwh", str(base_init_gwh)]),
    ]
    df6 = [summarize(run_scenario(a, seeds, workers), lbl, 365) for lbl, a in exp6_cfgs]
    write_csv(os.path.join(RES_DIR, "exp6_investice.csv"), df6)

    # Kontrola zachovani energie pres vsechny behy
    all_dfs = [
        ("Exp 0 (Kalibrace)", df0),
        ("Exp 1 (Sezony)", df1),
        ("Exp 2 (Napln/Vykon)", df2),
        ("Exp 3 (Pocet bran)", df3),
        ("Exp 4 (Potrubi vs LNG)", df4),
        ("Exp 5 (2 koridory)", df5),
        ("Exp 6 (Investice)", df6),
    ]
    max_err = max(r["max_bilancni_chyba_GWh"] for _, df in all_dfs for r in df)
    print(f"\nMaximalni chyba energeticke bilance napric vsemi behy: {max_err:.3e} GWh")

    summary_path = os.path.join(RES_DIR, "summary_tables.txt")
    with open(summary_path, "w", encoding="utf-8") as sf:
        for title, df in all_dfs:
            header = f"\n=== {title} ==="
            print(header)
            sf.write(header + "\n")
            line_hdr = (f"{'Scenar':38s} {'P>0%':>6s} {'Def[GWh]':>9s} {'CI95':>7s} "
                        f"{'Med':>7s} {'P95':>8s} {'Dny':>6s} {'Obj':>6s} {'Vyk':>6s} "
                        f"{'Min%':>6s} {'End%':>6s} {'Vydrz':>6s} {'V_CI':>5s} {'Starv':>6s}")
            print(line_hdr)
            sf.write(line_hdr + "\n")
            for r in df:
                ln = (f"{str(r['scenar']):38s} {r['deficit_prob_pct']:6.1f} "
                      f"{r['deficit_GWh']:9.1f} {r['deficit_GWh_ci95']:7.1f} "
                      f"{r['deficit_GWh_median']:7.1f} {r['deficit_GWh_p95']:8.1f} "
                      f"{r['deficit_dny']:6.2f} {r['objemovy_def_dny']:6.2f} "
                      f"{r['vykonovy_def_dny']:6.2f} {r['min_pzp_pct']:6.1f} "
                      f"{r['end_pzp_pct']:6.1f} {r['vydrz_dny']:6.1f} "
                      f"{r['vydrz_dny_ci95']:5.1f} {r['lng_prazdna_dny']:6.2f}")
                print(ln)
                sf.write(ln + "\n")


def cz_num(val, decimals=1):
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "\u202f").replace(".", ",")


def nonneg_yerr(means, errs):
    lower = [min(m, e) for m, e in zip(means, errs)]
    return [lower, list(errs)]


def save_fig(fig, stem):
    os.makedirs(PLOT_DIR, exist_ok=True)
    fig.savefig(os.path.join(PLOT_DIR, f"{stem}.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(PLOT_DIR, f"{stem}.png"), dpi=200, bbox_inches="tight")


def generate_plots():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.ticker import FuncFormatter, MultipleLocator
    except ImportError as exc:
        print(f"VAROVANI: matplotlib neni nainstalovan ({exc}), grafy preskoceny.", file=sys.stderr)
        return

    plt.rcParams.update({
        "font.size": 9.5,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "axes.spines.top": False,
        "axes.spines.right": True,
        "figure.facecolor": "white",
    })

    int_fmt = FuncFormatter(lambda x, _: cz_num(x, 0))
    dec1_fmt = FuncFormatter(lambda x, _: cz_num(x, 1))

    # 0. Rocni rytmus (bez interniho titulku - titulek je v \caption v LaTeXu)
    tr = read_csv(os.path.join(RES_DIR, "baseline_trace.csv"))
    days = [r["day"] for r in tr]
    dem = [r["demand_gwh"] for r in tr]
    imp = [r["import_used_gwh"] for r in tr]
    pzp = [r["pzp_pct"] for r in tr]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.2, 5.2), sharex=True)
    ax1.plot(days, dem, label="Denní spotřeba ČR", color="#c0392b", lw=1.2, alpha=0.9)
    ax1.plot(days, imp, label="Využitý dovoz celkem", color="#2471a3", lw=1.4)
    ax1.set_ylabel("Tok / spotřeba [GWh/den]")
    ax1.legend(loc="upper left", frameon=True)
    ax1.spines["right"].set_visible(False)

    ax2.fill_between(days, pzp, color="#27ae60", alpha=0.22)
    ax2.plot(days, pzp, label="Náplň PZP ČR", color="#1e8449", lw=1.8)
    ax2.axvline(183, color="#555555", ls="--", lw=1.0, label="Začátek zimy (1. 10.)")
    ax2.axvline(275, color="#888888", ls=":", lw=1.0, label="1. leden")
    ax2.set_ylabel("Náplň PZP [%]")
    ax2.set_xlabel("Den plynárenského roku (0 = 1. dubna)")
    ax2.set_ylim(0, 105)
    ax2.legend(loc="lower left", frameon=True)
    ax2.spines["right"].set_visible(False)
    fig.tight_layout()
    save_fig(fig, "00_rocni_rytmus")
    plt.close(fig)

    # 1. Experiment 1: Vypadek podle sezony
    df1 = read_csv(os.path.join(RES_DIR, "exp1_sezony.csv"))
    labels1 = [
        "Bez výpadku",
        "Jaro\n(duben–červen)",
        "Léto\n(červenec–září)",
        "Podzim\n(říjen–prosinec)",
        "Zima\n(leden–březen)",
    ]
    x = list(range(len(df1)))
    means = [r["deficit_GWh"] for r in df1]
    cis = [r["deficit_GWh_ci95"] for r in df1]
    end_pzp = [r["end_pzp_pct"] for r in df1]

    fig, ax1 = plt.subplots(figsize=(7.8, 4.2))
    ax1.bar(x, means, yerr=nonneg_yerr(means, cis), capsize=4, width=0.56,
            color="#c0392b", alpha=0.82, label="Průměrný roční deficit (95% CI)")
    ymax1 = max(m + c for m, c in zip(means, cis))
    ax1.set_ylim(0, max(3.5, math.ceil(ymax1 * 1.20 * 2.0) / 2.0))
    ax1.yaxis.set_major_locator(MultipleLocator(0.5 if ymax1 <= 4.5 else (1.0 if ymax1 <= 10.0 else 5.0)))
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels1)
    ax1.set_ylabel("Nepokrytá poptávka [GWh]", color="#c0392b")
    ax1.yaxis.set_major_formatter(dec1_fmt if max(means) < 30 else int_fmt)

    ax2 = ax1.twinx()
    ax2.plot(x, end_pzp, color="#2471a3", marker="o", lw=1.8, label="Náplň PZP na konci zimy (31. 3.)")
    ax2.set_ylabel("Konečná náplň PZP [%]", color="#2471a3")
    ax2.set_ylim(0, 100)
    ax2.grid(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True)
    fig.tight_layout()
    save_fig(fig, "01_vypadek_podle_sezony")
    plt.close(fig)

    # 2. Experiment 2: Napln vs vykon vytlaceni (vcetne 95% CI)
    df2 = read_csv(os.path.join(RES_DIR, "exp2_napln_vykon.csv"))
    d2_n = [r for r in df2 if r["typ"] == "real"]
    d2_l = [r for r in df2 if r["typ"] == "half"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.2), sharey=True)
    w = 5.2
    for ax, sub, sub_title in [
        (ax1, d2_n, "Reálný výkon PZP (638,1 GWh/den)"),
        (ax2, d2_l, "Omezený výkon PZP (320,0 GWh/den)"),
    ]:
        xs = [r["fill_pct"] for r in sub]
        vm = [r["objemovy_def_dny"] for r in sub]
        vc = [r["objemovy_def_dny_ci95"] for r in sub]
        pm = [r["vykonovy_def_dny"] for r in sub]
        pc = [r["vykonovy_def_dny_ci95"] for r in sub]
        ax.bar([v - w / 2 for v in xs], vm, yerr=nonneg_yerr(vm, vc), capsize=2.5,
               width=w, color="#c0392b", alpha=0.85, label="Objemový deficit (prázdný PZP)")
        ax.bar([v + w / 2 for v in xs], pm, yerr=nonneg_yerr(pm, pc), capsize=2.5,
               width=w, color="#d68910", alpha=0.88, label="Výkonový deficit (PZP obsahuje plyn)")
        ax.set_title(sub_title, fontsize=9.8)
        ax.set_xlabel("Počáteční náplň PZP k 1. říjnu [%]")
        ax.set_xticks(xs)
        ax.set_ylim(bottom=0)
        ax.spines["right"].set_visible(False)
        ax.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax1.set_ylabel("Průměrný počet deficitních dní (95% CI)")
    fig.tight_layout()
    save_fig(fig, "02_napln_vs_vykon_pzp")
    plt.close(fig)

    # 3. Experiment 3: Pocet nezavislych bran
    df3 = read_csv(os.path.join(RES_DIR, "exp3_pocet_bran.csv"))
    xs = [int(r["num_gates"]) for r in df3]
    means = [r["deficit_GWh"] for r in df3]
    cis = [r["deficit_GWh_ci95"] for r in df3]
    probs = [r["deficit_prob_pct"] for r in df3]

    fig, ax1 = plt.subplots(figsize=(7.6, 4.2))
    ax1.bar(xs, means, yerr=nonneg_yerr(means, cis), capsize=4, width=0.55,
            color="#6c5b7b", alpha=0.85, label="Průměrný roční deficit (95% CI)")
    ax1.set_ylim(bottom=0)
    ax1.set_xticks(xs)
    ax1.set_xlabel("Počet nezávislých vstupních bran (celkem 225 GWh/den)")
    ax1.set_ylabel("Nepokrytá poptávka [GWh]", color="#4a3f55")
    ax1.yaxis.set_major_formatter(int_fmt)

    ax2 = ax1.twinx()
    ax2.plot(xs, probs, color="#2471a3", marker="s", lw=1.7, label="Podíl let s deficitem > 0")
    ax2.set_ylabel("Pravděpodobnost deficitu [%]", color="#2471a3")
    ax2.set_ylim(0, max(50, max(probs) * 1.25))
    ax2.grid(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True)
    fig.tight_layout()
    save_fig(fig, "03_pocet_vstupnich_bran")
    plt.close(fig)

    # 4. Experiment 4: Potrubi vs LNG
    df4 = read_csv(os.path.join(RES_DIR, "exp4_potrubi_vs_lng.csv"))
    labels4 = [
        "Potrubí\n(75 GWh/d)",
        "LNG pevninský\n2 500 GWh\n(zp. 2,5 d)",
        "LNG pevninský\n2 500 GWh\n(zp. 6,0 d)",
        "LNG FSRU\n1 280 GWh\n(zp. 2,5 d)",
        "LNG FSRU\n1 280 GWh\n(zp. 6,0 d)",
    ]
    x = list(range(len(df4)))
    means = [r["deficit_GWh"] for r in df4]
    cis = [r["deficit_GWh_ci95"] for r in df4]
    starv = [r["lng_prazdna_dny"] for r in df4]

    fig, ax1 = plt.subplots(figsize=(8.2, 4.3))
    ax1.bar(x, means, yerr=nonneg_yerr(means, cis), capsize=4, width=0.55,
            color="#2e86ab", alpha=0.85, label="Průměrný roční deficit (95% CI)")
    ax1.set_ylim(bottom=0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels4, fontsize=8.8)
    ax1.set_ylabel("Nepokrytá poptávka [GWh]", color="#1b4f72")
    ax1.yaxis.set_major_formatter(int_fmt if max(means) >= 15 else dec1_fmt)

    ax2 = ax1.twinx()
    ax2.plot(x, starv, color="#c0392b", marker="s", lw=1.8, label="Dny s omezením z nádrže LNG")
    ax2.set_ylabel("Dny s nedostatkem LNG v nádrži [dny]", color="#c0392b")
    ax2.set_ylim(0, max(5.0, math.ceil(max(starv) * 1.25 / 5.0) * 5.0))
    ax2.yaxis.set_major_locator(MultipleLocator(5.0 if max(starv) >= 10.0 else 1.0))
    ax2.yaxis.set_major_formatter(int_fmt)
    ax2.grid(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True)
    fig.tight_layout()
    save_fig(fig, "04_potrubi_vs_lng")
    plt.close(fig)

    # 5. Experiment 5: Soucasny vypadek dvou koridoru (ceska carka + 95% CI)
    df5 = read_csv(os.path.join(RES_DIR, "exp5_vypadek_dvou_tras.csv"))
    labels5 = [
        "Výpadek SZ + LNG\n(zbývá JV/J: 45 GWh/d)",
        "Výpadek SZ + JV/J\n(zbývá LNG: 75 GWh/d)",
        "Výpadek LNG + JV/J\n(zbývá SZ: 105 GWh/d)",
    ]
    x = list(range(len(df5)))
    vals = [r["vydrz_dny"] for r in df5]
    cis = [r["vydrz_dny_ci95"] for r in df5]

    fig, ax = plt.subplots(figsize=(7.8, 4.1))
    bars = ax.bar(x, vals, yerr=nonneg_yerr(vals, cis), capsize=4, width=0.52,
                  color=["#c0392b", "#d68910", "#1e8449"], alpha=0.85)
    for b, v, c in zip(bars, vals, cis):
        ax.text(b.get_x() + b.get_width() / 2, v + c + 1.8,
                f"{cz_num(v, 1)} dne", ha="center", va="bottom", fontweight="bold", fontsize=9.2,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2, alpha=0.85))
    ax.axhline(90, color="#666666", ls="--", lw=0.9, label="Délka zimního okna (90 dní)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels5)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Doba do prvního deficitu [dny] (95% CI)")
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    save_fig(fig, "05_vypadek_dvou_tras")
    plt.close(fig)

    # 6. Experiment 6: Investicni varianty (ferove srovnani)
    df6 = read_csv(os.path.join(RES_DIR, "exp6_investice.csv"))
    labels6 = [
        "Současný\nstav ČR",
        "A1: +30 % objem\n(stejná zásoba)",
        "A2: +30 % objem\n(+4 TWh zásoby)",
        "B: +30 % výkon\nvytláčení PZP",
        "C1: 4. brána\n(225 GWh/d)",
        "C2: 4. brána\n(+45 GWh/d)",
    ]
    x = list(range(len(df6)))
    means = [r["deficit_GWh"] for r in df6]
    cis = [r["deficit_GWh_ci95"] for r in df6]
    colors6 = ["#7f8c8d", "#5499c7", "#2471a3", "#d68910", "#52be80", "#1e8449"]

    fig, ax = plt.subplots(figsize=(8.8, 4.3))
    bars = ax.bar(x, means, yerr=nonneg_yerr(means, cis), capsize=4, width=0.58,
                  color=colors6, alpha=0.88)
    for b, m, c in zip(bars, means, cis):
        ax.text(b.get_x() + b.get_width() / 2, m + c + max(means) * 0.02,
                cz_num(m, 0 if m >= 100 else 1), ha="center", va="bottom", fontsize=8.4)
    ax.set_ylim(0, max(m + c for m, c in zip(means, cis)) * 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels6, fontsize=8.6)
    ax.set_ylabel("Průměrný roční deficit [GWh] (95% CI)")
    ax.yaxis.set_major_formatter(int_fmt)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    save_fig(fig, "06_investicni_doporuceni")
    plt.close(fig)

    print(f"Grafy (PDF + PNG) ulozeny do {PLOT_DIR}/")


def main():
    ap = argparse.ArgumentParser(description="Experimenty IMS T9")
    ap.add_argument("--reps", type=int, default=500, help="Pocet replikaci na scenar (vychozi 500)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1),
                    help="Pocet paralelnich procesu")
    ap.add_argument("--no-plots", action="store_true", help="Spusti jen simulace a ulozi CSV")
    ap.add_argument("--plots-only", action="store_true", help="Vykresli grafy z existujicich CSV")
    args = ap.parse_args()

    if not args.plots_only:
        run_all_simulations(args.reps, args.workers)
    if not args.no_plots:
        generate_plots()


if __name__ == "__main__":
    main()
