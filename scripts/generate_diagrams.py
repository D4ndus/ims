#!/usr/bin/env python3
"""
Jednoduche cernosede technicke diagramy (matplotlib, PDF + PNG):
  1) results/plots/schema_modelu.{pdf,png}  - koncepcni blokove schema modelu
  2) results/plots/petriho_sit.{pdf,png}    - casovana Petriho sit se strazemi
"""
import math
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

OUT_DIR = "results/plots"
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

BLK = "#111111"
GRY = "#555555"
LGRY = "#888888"


def box(ax, x, y, w, h, title, sub="", fc="#ffffff", ec=BLK, lw=1.25, ls="-",
        ts=9.0, ss=7.6, bold=True, zorder=3):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                           linewidth=lw, linestyle=ls, zorder=zorder))
    cx, cy = x + w / 2.0, y + h / 2.0
    if sub:
        ax.text(cx, cy + 0.16 * h, title, ha="center", va="center",
                fontsize=ts, fontweight="bold" if bold else "normal",
                color=BLK, zorder=zorder + 1)
        ax.text(cx, cy - 0.18 * h, sub, ha="center", va="center",
                fontsize=ss, color="#333333", linespacing=1.18, zorder=zorder + 1)
    else:
        ax.text(cx, cy, title, ha="center", va="center",
                fontsize=ts, fontweight="bold" if bold else "normal",
                color=BLK, linespacing=1.18, zorder=zorder + 1)


def arrow(ax, p1, p2, color=BLK, lw=1.15, ls="-", style="-|>", ms=9.5, rad=0.0, zorder=2):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle=style, mutation_scale=ms,
        linewidth=lw, linestyle=ls, color=color,
        connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0, zorder=zorder
    ))


def ortho(ax, pts, color=BLK, lw=1.15, ls="-", ms=9.5, zorder=2):
    if len(pts) > 2:
        ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]],
                color=color, lw=lw, ls=ls, solid_capstyle="butt",
                solid_joinstyle="miter", zorder=zorder)
    arrow(ax, pts[-2], pts[-1], color=color, lw=lw, ls=ls, ms=ms, zorder=zorder)


def build_schema_modelu():
    # Pomer blizky sirce A4 sazby (16,2 cm), aby pismo po vlozeni zustalo velke a citelne
    fig, ax = plt.subplots(figsize=(9.4, 4.4))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 5.9)
    ax.axis("off")

    # Jednoduche skupinove ramecky
    ax.add_patch(Rectangle((0.18, 1.95), 4.18, 2.05, fc="#f7f7f7", ec=LGRY, lw=0.9, ls="--", zorder=0))
    ax.text(0.30, 3.88, "LNG terminál", fontsize=8.4, fontweight="bold", color="#333333", va="top")

    ax.add_patch(Rectangle((4.62, 0.72), 2.52, 3.55, fc="#f7f7f7", ec=LGRY, lw=0.9, ls="--", zorder=0))
    ax.text(4.74, 4.15, "Dodávkové koridory", fontsize=8.4, fontweight="bold", color="#333333", va="top")

    # LNG vetev
    box(ax, 0.34, 2.48, 1.12, 0.92, "Tankery", "ČR 3/8\ncizí 5/8", ts=8.8, ss=7.4)
    box(ax, 1.71, 2.48, 1.12, 0.92, "Kotviště", "Store (1)\n+ rejda", ts=8.8, ss=7.4)
    box(ax, 3.08, 2.48, 1.12, 0.92, "Nádrž LNG", "2 500 /\n1 280 GWh", ts=8.8, ss=7.4)
    box(ax, 1.56, 0.92, 1.42, 0.64, "Přesměrováno", "čekání ≥ 14 d", fc="#ffffff",
        ec=GRY, lw=1.0, ls="--", ts=8.0, ss=7.1, bold=False)

    # Koridory
    box(ax, 4.78, 3.22, 2.20, 0.66, "SZ potrubí", "105 GWh/d (4 komp.)", ts=8.7, ss=7.3)
    box(ax, 4.78, 2.42, 2.20, 0.66, "LNG větev", "75 GWh/d (3 odpař.)", ts=8.7, ss=7.3)
    box(ax, 4.78, 1.62, 2.20, 0.66, "JV/J potrubí", "45 GWh/d (3 komp.)", ts=8.7, ss=7.3)
    box(ax, 4.78, 0.86, 2.20, 0.60, "4. koridor PL", "+45 GWh/d (volit.)",
        ec=GRY, lw=1.0, ls="--", ts=8.3, ss=7.1, bold=False)

    # Horni vstupy
    box(ax, 4.62, 4.82, 2.52, 0.78, "Poruchy a výpadky", "stroje: 90 d / 2 d\nkoridory: active_outages",
        fc="#f0f0f0", ec=GRY, lw=1.1, ts=8.5, ss=7.1)
    box(ax, 7.82, 4.82, 2.24, 0.78, "Počasí a poptávka", "ČHMÚ + AR(1) → D(T)",
        fc="#f0f0f0", ec=BLK, lw=1.15, ts=8.5, ss=7.2)

    # Denni bilance + PZP
    box(ax, 7.82, 2.15, 2.24, 1.72, "Denní bilance", "DailyBalanceEvent\nkrok = 1 den",
        fc="#e8e8e8", ec=BLK, lw=1.6, ts=9.8, ss=7.7)
    box(ax, 7.66, 0.72, 2.56, 0.84, "PZP ČR (8 zásob.)", "38,36 TWh | 638,1 GWh/d\n8 linek (těžba + sušení)",
        fc="#efefef", ec=BLK, lw=1.35, ts=8.8, ss=7.2)

    # Vystupy
    box(ax, 10.68, 3.16, 1.72, 0.70, "Pokrytá spotřeba", "[GWh]", ts=8.5, ss=7.4)
    box(ax, 10.68, 2.16, 1.72, 0.70, "Deficit", "objem. / výkon.", fc="#f0f0f0", ts=8.7, ss=7.3)
    box(ax, 10.68, 0.92, 1.72, 0.64, "Přebytek", "omezeno [GWh]",
        ec=GRY, lw=1.0, ls="--", ts=8.2, ss=7.1, bold=False)

    # Sipky LNG
    arrow(ax, (1.46, 2.94), (1.71, 2.94))
    arrow(ax, (2.83, 2.94), (3.08, 2.94))
    arrow(ax, (4.20, 2.75), (4.78, 2.75))
    arrow(ax, (2.27, 2.48), (2.27, 1.56), color=GRY, ls="--", lw=1.05)

    # Sipky koridory -> bilance
    ortho(ax, [(6.98, 3.55), (7.38, 3.55), (7.38, 3.40), (7.82, 3.40)])
    arrow(ax, (6.98, 2.75), (7.82, 2.75))
    ortho(ax, [(6.98, 1.95), (7.38, 1.95), (7.38, 2.52), (7.82, 2.52)])
    ortho(ax, [(6.98, 1.16), (7.52, 1.16), (7.52, 2.28), (7.82, 2.28)],
          color=GRY, ls="--", lw=1.05)

    # Horni sipky
    arrow(ax, (5.88, 4.82), (5.88, 4.27), color=GRY, ls=":", lw=1.25)
    ortho(ax, [(7.14, 5.14), (7.60, 5.14), (7.60, 1.14), (7.66, 1.14)],
          color=GRY, ls=":", lw=1.05, ms=8.0)
    arrow(ax, (8.94, 4.82), (8.94, 3.87))

    # Bilance <-> PZP
    arrow(ax, (8.94, 2.15), (8.94, 1.56), style="<|-|>", lw=1.35, ms=9.0)
    ax.text(9.04, 1.86, "vtláčení /\nvytláčení", fontsize=7.2, color="#222222", va="center")

    # Bilance -> vystupy
    arrow(ax, (10.06, 3.51), (10.68, 3.51))
    arrow(ax, (10.06, 2.51), (10.68, 2.51))
    ortho(ax, [(10.06, 2.28), (10.36, 2.28), (10.36, 1.24), (10.68, 1.24)],
          color=GRY, ls="--", lw=1.05)

    # Strucna legenda
    ly = 0.25
    arrow(ax, (0.45, ly), (1.02, ly), lw=1.15, ms=8.0)
    ax.text(1.12, ly, "tok plynu / entit", fontsize=7.8, va="center", color=BLK)
    arrow(ax, (3.65, ly), (4.22, ly), color=GRY, ls="--", lw=1.05, ms=8.0)
    ax.text(4.32, ly, "volitelná větev / přebytek / přesměrování", fontsize=7.8, va="center", color=BLK)
    arrow(ax, (8.55, ly), (9.12, ly), color=GRY, ls=":", lw=1.2, ms=8.0)
    ax.text(9.22, ly, "poruchy a výpadky", fontsize=7.8, va="center", color=BLK)

    fig.tight_layout(pad=0.18)
    fig.savefig(os.path.join(OUT_DIR, "schema_modelu.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "schema_modelu.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


# --- Petriho sit (klasicky cernobily/sedy styl) ---
def pn_place(ax, cx, cy, r=0.25, label="", lpos="bottom", tok=0, tok_txt=None,
             fc="#ffffff", lw=1.3, dy=0.09, fs=7.7):
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec=BLK, lw=lw, zorder=4))
    if tok_txt is not None:
        ax.text(cx, cy, tok_txt, ha="center", va="center", fontsize=8.2,
                fontweight="bold", color=BLK, zorder=5)
    elif tok == 1:
        ax.add_patch(Circle((cx, cy), r * 0.27, fc=BLK, zorder=5))
    if label:
        if lpos == "bottom":
            ax.text(cx, cy - r - dy, label, ha="center", va="top", fontsize=fs, color=BLK, linespacing=1.14)
        elif lpos == "top":
            ax.text(cx, cy + r + dy, label, ha="center", va="bottom", fontsize=fs, color=BLK, linespacing=1.14)
        elif lpos == "left":
            ax.text(cx - r - dy, cy, label, ha="right", va="center", fontsize=fs, color=BLK, linespacing=1.14)
        elif lpos == "right":
            ax.text(cx + r + dy, cy, label, ha="left", va="center", fontsize=fs, color=BLK, linespacing=1.14)


def pn_trans(ax, cx, cy, timed=True, w=None, h=0.52, label="", lpos="top",
             guard="", gpos="bottom", dy=0.08, fs=7.5):
    if w is None:
        w = 0.20 if timed else 0.11
    fc = "#ffffff" if timed else BLK
    ax.add_patch(Rectangle((cx - w / 2.0, cy - h / 2.0), w, h, fc=fc, ec=BLK, lw=1.3, zorder=4))
    if label:
        y = cy + h / 2.0 + dy if lpos == "top" else cy - h / 2.0 - dy
        va = "bottom" if lpos == "top" else "top"
        ax.text(cx, y, label, ha="center", va=va, fontsize=fs, fontweight="bold",
                color=BLK, linespacing=1.13)
    if guard:
        y = cy - h / 2.0 - dy if gpos == "bottom" else cy + h / 2.0 + dy
        va = "top" if gpos == "bottom" else "bottom"
        ax.text(cx, y, guard, ha="center", va=va, fontsize=fs - 0.5, color="#333333",
                style="italic", linespacing=1.12)


def inhibitor(ax, p1, p2, r_dot=0.068, lw=1.15):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.hypot(dx, dy)
    ux, uy = dx / d, dy / d
    ax.plot([p1[0], p2[0] - ux * 2 * r_dot], [p1[1], p2[1] - uy * 2 * r_dot],
            color=BLK, lw=lw, zorder=3)
    ax.add_patch(Circle((p2[0] - ux * r_dot, p2[1] - uy * r_dot), r_dot,
                        fc="#ffffff", ec=BLK, lw=lw, zorder=5))


def build_petriho_sit():
    fig, ax = plt.subplots(figsize=(10.2, 5.95))
    ax.set_xlim(0, 13.6)
    ax.set_ylim(0, 8.0)
    ax.axis("off")

    # Ramecky podsystemu
    ax.add_patch(Rectangle((0.18, 3.22), 13.24, 4.60, fc="#fafafa", ec=LGRY, lw=0.9, ls="--", zorder=0))
    ax.text(0.32, 7.68, "A) LNG terminál – paralelní obsluha českých (3/8) a cizích (5/8) tankerů",
            fontsize=8.7, fontweight="bold", color=BLK, va="top")

    ax.add_patch(Rectangle((0.18, 0.62), 4.86, 2.34, fc="#fafafa", ec=LGRY, lw=0.9, ls="--", zorder=0))
    ax.text(0.32, 2.84, "B) Poruchy jednotek (Store)",
            fontsize=8.5, fontweight="bold", color=BLK, va="top")

    ax.add_patch(Rectangle((5.28, 0.62), 8.14, 2.34, fc="#fafafa", ec=LGRY, lw=0.9, ls="--", zorder=0))
    ax.text(5.42, 2.84, "C) Souběh výpadků koridoru (čítač active_outages)",
            fontsize=8.5, fontweight="bold", color=BLK, va="top")

    # --- A) Horni vetev: CZ tankery ---
    y_cz = 5.95
    r = 0.25
    pn_place(ax, 0.80, y_cz, r, "P1\nGen. ČR", "bottom", tok=1, dy=0.14)
    pn_trans(ax, 1.85, y_cz, True, label="T1\n13,7 d")
    pn_place(ax, 2.92, y_cz, r, "P2\nNa moři", "bottom")
    pn_trans(ax, 4.05, y_cz, True, label="T2\nExp(2,5/6 d)")
    pn_place(ax, 5.20, y_cz, r, "P3\nRejda", "bottom")

    # Presmerovani
    pn_trans(ax, 6.50, 6.92, False, h=0.38, label="T3", lpos="top", guard="[≥ 14 d]", dy=0.05)
    pn_place(ax, 8.00, 6.92, r=0.22, label="P4: Přesměrováno", lpos="right", fc="#efefef", dy=0.11)

    pn_trans(ax, 6.65, y_cz, False, label="T4", lpos="top", guard="[místo ≥ 1 050]", dy=0.07)
    pn_place(ax, 8.00, y_cz, r, "P5\nFronta ČR", "top")
    pn_trans(ax, 9.25, y_cz, False, label="T5\nEnter", lpos="top", dy=0.06)
    ax.text(9.12, y_cz - 0.34, "[out = 0]", ha="right", va="top",
            fontsize=7.0, color="#333333", style="italic")
    pn_place(ax, 10.45, y_cz, r, "P6\nVykládka", "top")
    pn_trans(ax, 11.65, y_cz, True, label="T6\nN(1,25; 0,2)", lpos="top")
    pn_place(ax, 12.80, y_cz, r, "P7\nOdplutí", "bottom")

    # Sdilene kotviste uprostred
    y_k = 4.92
    pn_place(ax, 10.45, y_k, r=0.28, label="Pk: Kotviště\nvolné", lpos="left",
             tok=1, fc="#e2e2e2", lw=1.7, dy=0.13)

    # Dolni vetev: cizi tankery
    y_bg = 3.90
    pn_place(ax, 5.20, y_bg, r, "P8\nGen. cizí", "bottom", tok=1)
    pn_trans(ax, 6.55, y_bg, True, label="T7\nExp(8,2 d)", lpos="bottom")
    pn_place(ax, 8.00, y_bg, r, "P9\nFronta cizí", "bottom")
    pn_trans(ax, 9.25, y_bg, False, label="T8\nEnter", lpos="bottom")
    pn_place(ax, 10.45, y_bg, r, "P10\nVykládka", "bottom")
    pn_trans(ax, 11.65, y_bg, True, label="T9\nN(1,25; 0,2)", lpos="bottom")
    pn_place(ax, 12.80, y_bg, r, "P11\nOdplutí", "bottom")

    # Odkaz P_out + inhibicni hrana do T4
    pn_place(ax, 3.95, 4.68, r=0.22, label="P_out\n(část C)", lpos="left",
             tok_txt="0", fc="#e8e8e8", dy=0.10)
    inhibitor(ax, (4.16, 4.76), (6.58, 5.76))

    # Hrany A
    arrow(ax, (1.05, y_cz), (1.75, y_cz))
    arrow(ax, (1.85, y_cz - 0.27), (0.80, y_cz - 0.26), rad=-0.46, lw=1.0, ms=8.0)
    arrow(ax, (1.95, y_cz), (2.67, y_cz))
    arrow(ax, (3.17, y_cz), (3.95, y_cz))
    arrow(ax, (4.15, y_cz), (4.95, y_cz))
    arrow(ax, (5.45, y_cz), (6.59, y_cz))
    ortho(ax, [(5.36, y_cz + 0.19), (5.72, 6.92), (6.44, 6.92)], color=GRY, ls="--", lw=1.05, ms=8.5)
    arrow(ax, (6.56, 6.92), (7.78, 6.92), color=GRY, ls="--", lw=1.05, ms=8.5)
    arrow(ax, (6.71, y_cz), (7.75, y_cz))
    arrow(ax, (8.25, y_cz), (9.19, y_cz))
    arrow(ax, (9.31, y_cz), (10.20, y_cz))
    arrow(ax, (10.70, y_cz), (11.55, y_cz))
    arrow(ax, (11.75, y_cz), (12.55, y_cz))

    # Hrany sdilene kotviste
    arrow(ax, (10.21, y_k + 0.16), (9.31, y_cz - 0.18), lw=1.35)
    arrow(ax, (11.56, y_cz - 0.27), (10.69, y_k + 0.16), lw=1.35)
    arrow(ax, (10.21, y_k - 0.16), (9.31, y_bg + 0.18), lw=1.35)
    arrow(ax, (11.56, y_bg + 0.27), (10.69, y_k - 0.16), lw=1.35)

    # Hrany cizi vetve
    arrow(ax, (5.45, y_bg), (6.45, y_bg))
    arrow(ax, (6.55, y_bg + 0.27), (5.20, y_bg + 0.26), rad=0.45, lw=1.0, ms=8.0)
    arrow(ax, (6.65, y_bg), (7.75, y_bg))
    arrow(ax, (8.25, y_bg), (9.19, y_bg))
    arrow(ax, (9.31, y_bg), (10.20, y_bg))
    arrow(ax, (10.70, y_bg), (11.55, y_bg))
    arrow(ax, (11.75, y_bg), (12.55, y_bg))

    # --- B) Poruchy jednotek ---
    pn_place(ax, 1.18, 1.66, r=0.27, label="Funkční\n(K = 4, 3, 8)", lpos="bottom", tok_txt="K")
    pn_trans(ax, 2.61, 2.08, True, h=0.38, label="Exp(90 d)", lpos="top", dy=0.06)
    pn_place(ax, 4.04, 1.66, r=0.27, label="V opravě", lpos="bottom", tok_txt="0", fc="#efefef")
    pn_trans(ax, 2.61, 1.24, True, h=0.38, label="Exp(2 d)", lpos="bottom", dy=0.06)

    arrow(ax, (1.44, 1.75), (2.51, 2.06))
    arrow(ax, (2.71, 2.06), (3.78, 1.75))
    arrow(ax, (3.78, 1.57), (2.71, 1.26))
    arrow(ax, (2.51, 1.26), (1.44, 1.57))

    # --- C) Soubeh vypadku (rovinne, symetricke, s rezervou od okraju) ---
    pn_place(ax, 6.10, 1.66, r=0.23, label="Náh.\nprovoz", lpos="bottom", tok=1)
    pn_trans(ax, 7.60, 2.16, True, h=0.34, label="Exp(MTBF)", lpos="top", dy=0.05)
    pn_place(ax, 7.60, 1.66, r=0.21, label="Náh.\nvýp.", lpos="left", dy=0.08)
    pn_trans(ax, 7.60, 1.16, True, h=0.34, label="Exp(MTTR)", lpos="bottom", dy=0.05)

    arrow(ax, (6.32, 1.74), (7.50, 2.13))
    arrow(ax, (7.60, 1.99), (7.60, 1.87), ms=8.0)
    arrow(ax, (7.60, 1.45), (7.60, 1.33), ms=8.0)
    arrow(ax, (7.50, 1.19), (6.32, 1.58))

    pn_place(ax, 9.35, 1.66, r=0.28, label="P_out\n(provoz: M = 0)", lpos="bottom",
             tok_txt="0", fc="#e2e2e2", lw=1.7, dy=0.09)

    arrow(ax, (7.70, 2.14), (9.08, 1.75), color=BLK, lw=1.2)
    arrow(ax, (9.08, 1.57), (7.70, 1.18), color=BLK, lw=1.2)

    pn_trans(ax, 11.10, 2.16, True, h=0.34, label="start_t", lpos="top", dy=0.05)
    pn_place(ax, 11.10, 1.66, r=0.21, label="Plán.\nvýp.", lpos="right", dy=0.08)
    pn_trans(ax, 11.10, 1.16, True, h=0.34, label="dur_t", lpos="bottom", dy=0.05)
    pn_place(ax, 12.55, 2.16, r=0.22, label="Čeká", lpos="top", tok=1, dy=0.06)
    pn_place(ax, 12.55, 1.16, r=0.22, label="Konec", lpos="bottom", fc="#efefef", dy=0.06)

    arrow(ax, (12.33, 2.16), (11.20, 2.16))
    arrow(ax, (11.10, 1.99), (11.10, 1.87), ms=8.0)
    arrow(ax, (11.10, 1.45), (11.10, 1.33), ms=8.0)
    arrow(ax, (11.20, 1.16), (12.33, 1.16))
    arrow(ax, (11.00, 2.14), (9.62, 1.75), color=BLK, lw=1.2)
    arrow(ax, (9.62, 1.57), (11.00, 1.18), color=BLK, lw=1.2)

    # Legenda
    ly = 0.24
    pn_place(ax, 0.65, ly, r=0.14, tok=1, lw=1.15)
    ax.text(0.90, ly, "místo (s tokenem)", fontsize=7.9, va="center", color=BLK)

    ax.add_patch(Rectangle((2.98, ly - 0.14), 0.09, 0.28, fc=BLK, ec=BLK, lw=1.15))
    ax.text(3.18, ly, "okamžitý přechod", fontsize=7.9, va="center", color=BLK)

    ax.add_patch(Rectangle((5.32, ly - 0.14), 0.16, 0.28, fc="#ffffff", ec=BLK, lw=1.15))
    ax.text(5.59, ly, "časovaný přechod", fontsize=7.9, va="center", color=BLK)

    arrow(ax, (7.72, ly), (8.28, ly), lw=1.15, ms=8.0)
    ax.text(8.40, ly, "hrana", fontsize=7.9, va="center", color=BLK)

    inhibitor(ax, (9.45, ly), (10.02, ly), r_dot=0.06)
    ax.text(10.14, ly, "inhibiční hrana (M = 0)", fontsize=7.9, va="center", color=BLK)

    ax.text(12.25, ly, "[podmínka] = stráž", fontsize=7.7, va="center", color="#333333", style="italic")

    fig.tight_layout(pad=0.18)
    fig.savefig(os.path.join(OUT_DIR, "petriho_sit.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "petriho_sit.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    build_schema_modelu()
    build_petriho_sit()
    print(f"OK: {OUT_DIR}/schema_modelu.{{pdf,png}} a {OUT_DIR}/petriho_sit.{{pdf,png}}")
