#!/usr/bin/env python3
"""
Generovani vektorovych (PDF) a rastrovych (PNG) diagramu v matplotlib:
  1) results/plots/schema_modelu.{pdf,png}  - koncepcni blokove schema modelu
  2) results/plots/petriho_sit.{pdf,png}    - casovana Petriho sit se strazemi
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, FancyArrowPatch

OUT_DIR = "results/plots"
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#ffffff", ec="#2c3e50",
             lw=1.35, ls="-", title_size=9.0, sub_size=7.3, title_bold=True,
             radius=0.14, zorder=3):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zorder
    )
    ax.add_patch(patch)
    cx = x + w / 2.0
    cy = y + h / 2.0
    if subtitle:
        n_sub = subtitle.count("\n") + 1
        shift = 0.16 * h if n_sub == 1 else 0.21 * h
        ax.text(cx, cy + shift, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold" if title_bold else "normal",
                color="#1c2833", zorder=zorder + 1)
        ax.text(cx, cy - (0.17 * h if n_sub == 1 else 0.14 * h), subtitle,
                ha="center", va="center", fontsize=sub_size, color="#34495e",
                linespacing=1.22, zorder=zorder + 1)
    else:
        ax.text(cx, cy, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold" if title_bold else "normal",
                color="#1c2833", linespacing=1.2, zorder=zorder + 1)
    return patch


def draw_arrow(ax, p1, p2, color="#2c3e50", lw=1.35, ls="-", style="-|>",
               ms=11, rad=0.0, zorder=2):
    arr = FancyArrowPatch(
        p1, p2,
        arrowstyle=style,
        mutation_scale=ms,
        linewidth=lw,
        linestyle=ls,
        color=color,
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=0, shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arr)
    return arr


def draw_ortho_arrow(ax, pts, color="#2c3e50", lw=1.35, ls="-", ms=11, zorder=2):
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    if len(pts) > 2:
        ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="round",
                solid_joinstyle="round", zorder=zorder)
    draw_arrow(ax, pts[-2], pts[-1], color=color, lw=lw, ls=ls, ms=ms, zorder=zorder)


def build_schema_modelu():
    fig, ax = plt.subplots(figsize=(13.6, 6.2))
    ax.set_xlim(0, 16.0)
    ax.set_ylim(0, 7.3)
    ax.axis("off")

    # Skupinove ramecky na pozadi
    grp_lng = FancyBboxPatch(
        (0.25, 2.35), 4.95, 2.75,
        boxstyle="round,pad=0.04,rounding_size=0.18",
        facecolor="#f2f9fc", edgecolor="#7fb3d5", lw=1.0, ls="--", zorder=0
    )
    ax.add_patch(grp_lng)
    ax.text(0.45, 4.92, "LNG terminál (sdílený provoz)", fontsize=8.0,
            fontweight="bold", color="#21618c", ha="left", va="top")

    grp_cor = FancyBboxPatch(
        (5.55, 0.72), 3.15, 4.65,
        boxstyle="round,pad=0.04,rounding_size=0.18",
        facecolor="#f4f6fb", edgecolor="#85929e", lw=1.0, ls="--", zorder=0
    )
    ax.add_patch(grp_cor)
    ax.text(5.73, 5.20, "Zdrojové dodávkové koridory", fontsize=8.0,
            fontweight="bold", color="#2c3e50", ha="left", va="top")

    # LNG vetev
    draw_box(ax, 0.45, 3.15, 1.38, 1.12, "Tankery\nČR + cizí",
             "Event (3/8 : 5/8)", fc="#d6eef8", ec="#2471a3",
             title_size=8.3, sub_size=6.8)
    draw_box(ax, 2.13, 3.15, 1.38, 1.12, "Rejda +\nkotviště",
             "Store (kap. 1)\ntimeout 14 d", fc="#d6eef8", ec="#2471a3",
             title_size=8.3, sub_size=6.6)
    draw_box(ax, 3.81, 3.15, 1.22, 1.12, "Nádrž LNG",
             "2 500 GWh\n(FSRU 1 280)", fc="#d6eef8", ec="#2471a3",
             title_size=8.3, sub_size=6.6)

    # Presmerovane tankery pod rejdou
    draw_box(ax, 1.97, 1.15, 1.70, 0.78, "Přesměrováno",
             "čekání ≥ 14 d [GWh]", fc="#f8f9f9", ec="#7f8c8d",
             ls="--", lw=1.05, title_size=7.9, sub_size=6.6)

    # Koridory
    draw_box(ax, 5.75, 4.02, 2.75, 0.88, "SZ potrubní koridor",
             "105 GWh/d | 4 komp. (Store)", fc="#dce9f7", ec="#1f618d",
             title_size=8.5, sub_size=6.9)
    draw_box(ax, 5.75, 2.97, 2.75, 0.88, "LNG koridor",
             "75 GWh/d | 3 odpař. (Store)", fc="#d6eef8", ec="#1f618d",
             title_size=8.5, sub_size=6.9)
    draw_box(ax, 5.75, 1.92, 2.75, 0.88, "JV/J potrubní koridor",
             "45 GWh/d | 3 komp. (Store)", fc="#dce9f7", ec="#1f618d",
             title_size=8.5, sub_size=6.9)
    draw_box(ax, 5.75, 0.90, 2.75, 0.82, "Volitelný 4. koridor PL",
             "+45 GWh/d | 3 komp. (Store)", fc="#eef0f2", ec="#5d6d7e",
             ls="--", lw=1.15, title_size=8.2, sub_size=6.7)

    # Poruchy a vypadky nahore
    draw_box(ax, 5.35, 5.85, 3.55, 0.96, "Poruchy jednotek a výpadky",
             "UnitFailureProcess (MTBF 90 d, MTTR 2 d)\nvýpadky koridorů (active_outages)",
             fc="#f2f3f4", ec="#566573", lw=1.15, title_size=8.3, sub_size=6.7)

    # Pocasi nad bilanci
    draw_box(ax, 9.65, 5.85, 2.75, 0.96, "Teplota ČHMÚ + AR(1)",
             "předgenerované řady (CRN)\n→ denní poptávka D(T)",
             fc="#fef9e7", ec="#b7950b", lw=1.25, title_size=8.4, sub_size=6.7)

    # Denni bilance
    draw_box(ax, 9.65, 2.40, 2.75, 2.15, "Denní bilance",
             "DailyBalanceEvent\nkrok Δt = 1 den\nomezení přebytku\npři plném PZP",
             fc="#fdebd0", ec="#ca6f1e", lw=1.6, title_size=9.6, sub_size=7.2)

    # PZP pod bilanci
    draw_box(ax, 9.40, 0.72, 3.25, 1.04, "PZP ČR (8 zásobníků)",
             "38,36 TWh | 8 linek těžby a sušení (Store)\nW_max(f), I_max = 490,9 GWh/d",
             fc="#d4efdf", ec="#1e8449", lw=1.45, title_size=8.7, sub_size=6.7)

    # Vystupy vpravo
    draw_box(ax, 13.30, 3.72, 2.38, 0.92, "Pokrytá spotřeba",
             "kumulativní dodávka [GWh]",
             fc="#e9f7ef", ec="#1e8449", lw=1.25, title_size=8.5, sub_size=6.8)
    draw_box(ax, 13.30, 2.38, 2.38, 0.96, "Deficit (ztrátový čítač)",
             "objemový / výkonový\n[GWh, počet dní]",
             fc="#fdedec", ec="#b03a2e", lw=1.25, title_size=8.4, sub_size=6.8)
    draw_box(ax, 13.30, 1.05, 2.38, 0.80, "Omezený přebytek",
             "při 100 % PZP [GWh]",
             fc="#f8f9f9", ec="#7f8c8d", ls="--", lw=1.05,
             title_size=8.0, sub_size=6.7)

    # Sipky LNG
    draw_arrow(ax, (1.85, 3.71), (2.11, 3.71), color="#2471a3")
    draw_arrow(ax, (3.53, 3.71), (3.79, 3.71), color="#2471a3")
    draw_arrow(ax, (5.05, 3.41), (5.73, 3.41), color="#2471a3")
    ax.text(5.39, 3.55, "LNG", fontsize=6.6, ha="center", color="#21618c",
            bbox=dict(fc="white", ec="none", pad=0.7))

    # Presmerovani z rejdy
    draw_arrow(ax, (2.82, 3.13), (2.82, 1.95), color="#7f8c8d", ls="--", lw=1.15)
    ax.text(2.90, 2.65, "timeout", fontsize=6.6, color="#566573", ha="left")

    # Sipky z koridoru do bilance
    draw_ortho_arrow(ax, [(8.52, 4.46), (9.02, 4.46), (9.02, 4.02), (9.63, 4.02)], color="#1f618d")
    draw_arrow(ax, (8.52, 3.41), (9.63, 3.41), color="#1f618d")
    draw_ortho_arrow(ax, [(8.52, 2.36), (9.02, 2.36), (9.02, 2.95), (9.63, 2.95)], color="#1f618d")
    draw_ortho_arrow(ax, [(8.52, 1.31), (9.22, 1.31), (9.22, 2.62), (9.63, 2.62)],
                     color="#5d6d7e", ls="--", lw=1.2)

    # Pocasi -> bilance
    draw_arrow(ax, (11.02, 5.83), (11.02, 4.57), color="#9a7d0a", lw=1.4)

    # Poruchy -> koridory & PZP
    draw_arrow(ax, (7.12, 5.83), (7.12, 5.39), color="#566573", ls=":", lw=1.35)
    draw_ortho_arrow(ax, [(8.92, 6.20), (9.34, 6.20), (9.34, 1.24), (9.38, 1.24)],
                     color="#566573", ls=":", lw=1.15, ms=9)
    # Popisek u vetve k PZP
    ax.text(9.30, 5.42, "poruchy\nPZP", fontsize=6.1, color="#566573", ha="right", va="top")

    # Bilance <-> PZP
    draw_arrow(ax, (11.02, 2.38), (11.02, 1.78), color="#1e8449", lw=1.55, style="<|-|>", ms=10.5)
    ax.text(11.12, 2.08, "vtláčení /\nvytláčení", fontsize=6.9, color="#196f3d",
            ha="left", va="center")

    # Bilance -> vystupy
    draw_ortho_arrow(ax, [(12.42, 4.18), (13.28, 4.18)], color="#1e8449")
    draw_ortho_arrow(ax, [(12.42, 2.86), (13.28, 2.86)], color="#b03a2e")
    draw_ortho_arrow(ax, [(12.42, 2.52), (12.88, 2.52), (12.88, 1.45), (13.28, 1.45)],
                     color="#7f8c8d", ls="--", lw=1.1)

    # Legenda dole
    ly = 0.25
    draw_arrow(ax, (0.5, ly), (1.15, ly), color="#1f618d", lw=1.35, ms=9)
    ax.text(1.25, ly, "tok plynu / pohyb entit", fontsize=7.5, va="center", color="#2c3e50")
    draw_arrow(ax, (4.0, ly), (4.65, ly), color="#5d6d7e", lw=1.2, ls="--", ms=9)
    ax.text(4.75, ly, "volitelná větev / přesměrování / omezení", fontsize=7.5, va="center", color="#2c3e50")
    draw_arrow(ax, (9.05, ly), (9.70, ly), color="#566573", lw=1.3, ls=":", ms=9)
    ax.text(9.80, ly, "poruchy strojních jednotek a výpadky", fontsize=7.5, va="center", color="#2c3e50")
    draw_arrow(ax, (13.65, ly), (14.30, ly), color="#1e8449", lw=1.4, style="<|-|>", ms=8.5)
    ax.text(14.40, ly, "obousměrný tok", fontsize=7.5, va="center", color="#2c3e50")

    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT_DIR, "schema_modelu.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "schema_modelu.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


# --- Pomocne funkce pro Petriho sit ---
def pn_place(ax, cx, cy, r=0.31, label="", label_pos="bottom", tokens=0,
             token_text=None, fc="#ffffff", ec="#1c2833", lw=1.45, dy=0.14):
    c = Circle((cx, cy), r, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=4)
    ax.add_patch(c)
    if token_text is not None:
        ax.text(cx, cy, token_text, ha="center", va="center", fontsize=8.4,
                fontweight="bold", color="#1c2833", zorder=5)
    elif tokens == 1:
        ax.add_patch(Circle((cx, cy), r * 0.25, facecolor="#1c2833", zorder=5))
    elif tokens == 2:
        ax.add_patch(Circle((cx - r * 0.30, cy), r * 0.20, facecolor="#1c2833", zorder=5))
        ax.add_patch(Circle((cx + r * 0.30, cy), r * 0.20, facecolor="#1c2833", zorder=5))

    if label:
        if label_pos == "bottom":
            ax.text(cx, cy - r - dy, label, ha="center", va="top",
                    fontsize=7.0, color="#1c2833", linespacing=1.15)
        elif label_pos == "top":
            ax.text(cx, cy + r + dy, label, ha="center", va="bottom",
                    fontsize=7.0, color="#1c2833", linespacing=1.15)
        elif label_pos == "left":
            ax.text(cx - r - dy, cy, label, ha="right", va="center",
                    fontsize=7.0, color="#1c2833", linespacing=1.15)
        elif label_pos == "right":
            ax.text(cx + r + dy, cy, label, ha="left", va="center",
                    fontsize=7.0, color="#1c2833", linespacing=1.15)


def pn_trans(ax, cx, cy, timed=True, w=None, h=0.66, label="", label_pos="top",
             guard="", guard_pos="bottom", ec="#1c2833", dy=0.11):
    if w is None:
        w = 0.24 if timed else 0.13
    fc = "#ffffff" if timed else "#1c2833"
    rect = Rectangle((cx - w / 2.0, cy - h / 2.0), w, h,
                     facecolor=fc, edgecolor=ec, linewidth=1.45, zorder=4)
    ax.add_patch(rect)
    if label:
        y = cy + h / 2.0 + dy if label_pos == "top" else cy - h / 2.0 - dy
        va = "bottom" if label_pos == "top" else "top"
        ax.text(cx, y, label, ha="center", va=va, fontsize=6.9,
                fontweight="bold", color="#1c2833", linespacing=1.15)
    if guard:
        if guard_pos == "bottom":
            ax.text(cx, cy - h / 2.0 - dy, guard, ha="center", va="top",
                    fontsize=6.3, color="#21618c", style="italic", linespacing=1.12)
        else:
            ax.text(cx, cy + h / 2.0 + dy, guard, ha="center", va="bottom",
                    fontsize=6.3, color="#21618c", style="italic", linespacing=1.12)
    return w, h


def draw_inhibitor(ax, p1, p2, color="#922b21", lw=1.25, ls="-", r_dot=0.075):
    import math
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    end_x, end_y = p2[0] - ux * (r_dot * 2.0), p2[1] - uy * (r_dot * 2.0)
    dot_x, dot_y = p2[0] - ux * r_dot, p2[1] - uy * r_dot
    ax.plot([p1[0], end_x], [p1[1], end_y], color=color, lw=lw, ls=ls, zorder=3)
    ax.add_patch(Circle((dot_x, dot_y), r_dot, facecolor="#ffffff",
                        edgecolor=color, lw=lw, zorder=5))


def build_petriho_sit():
    fig, ax = plt.subplots(figsize=(14.0, 8.0))
    ax.set_xlim(0, 16.4)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    # --- Ramecek A: LNG terminal ---
    ax.add_patch(FancyBboxPatch(
        (0.25, 3.72), 15.90, 5.18,
        boxstyle="round,pad=0.04,rounding_size=0.18",
        facecolor="#f7fbfe", edgecolor="#7fb3d5", lw=1.05, ls="--", zorder=0
    ))
    ax.text(0.45, 8.73, "A) Paralelní obsluha českých (3/8) a cizích (5/8) tankerů na sdíleném kotvišti LNG",
            fontsize=8.7, fontweight="bold", color="#1b4f72", ha="left", va="top")

    # Horni vetev: CZ tankery (y = 6.95)
    y_cz = 6.95
    r = 0.30
    pn_place(ax, 1.00, y_cz, r, "P1\nGen. ČR", "bottom", tokens=1, fc="#eaf2f8")
    pn_trans(ax, 2.25, y_cz, timed=True, label="T1\n13,73 d", label_pos="top")
    pn_place(ax, 3.55, y_cz, r, "P2\nNa moři", "bottom")
    pn_trans(ax, 4.90, y_cz, timed=True, label="T2\nExp(2,5 / 6,0 d)", label_pos="top")
    pn_place(ax, 6.30, y_cz, r, "P3\nRejda ČR", "bottom")

    # Presmerovani nahore (y = 8.10)
    pn_trans(ax, 7.80, 8.08, timed=False, h=0.44, label="T3", label_pos="top",
             guard="[ček. ≥ 14 d]", guard_pos="bottom", dy=0.06)
    pn_place(ax, 9.65, 8.08, r=0.27, label="P4: Přesměrováno\n(lng_diverted_gwh)",
             label_pos="right", fc="#fdedec", ec="#922b21", dy=0.14)

    # Pokracovani hlavni vetve CZ
    pn_trans(ax, 8.05, y_cz, timed=False, label="T4\nrezervace", label_pos="top",
             guard="[volné místo\n≥ 1 050 GWh]", guard_pos="bottom", dy=0.08)
    pn_place(ax, 9.65, y_cz, r, "P5\nFronta ČR", "top", dy=0.10)
    pn_trans(ax, 11.15, y_cz, timed=False, label="T5\nEnter", label_pos="top",
             guard="[out = 0]", guard_pos="bottom", dy=0.08)
    pn_place(ax, 12.60, y_cz, r, "P6\nVykládka ČR", "top", dy=0.10)
    pn_trans(ax, 14.05, y_cz, timed=True, label="T6\nN(1,25; 0,2) d", label_pos="top",
             guard="4 kroky\n(+cargo)", guard_pos="bottom", dy=0.08)
    pn_place(ax, 15.40, y_cz, r, "P7\nOdplutí ČR", "bottom", fc="#e9f7ef")

    # Poznamka k nouzovemu presmerovani po odstávce behem cekani ve fronte
    ax.text(12.85, 8.08, "(při odstávce po Enter → uvolnění Pk a P4)", fontsize=6.0,
            color="#922b21", ha="left", va="center", style="italic")

    # Sdilene misto: Kotviste (y = 5.70, x = 12.60)
    y_k = 5.70
    pn_place(ax, 12.60, y_k, r=0.33, label="Pk: Kotviště volné\n(lng_berths_store)",
             label_pos="left", tokens=1, fc="#fef5e7", ec="#b9770e", lw=1.8, dy=0.16)

    # Dolni vetev: Cizi tankery (y = 4.52)
    y_bg = 4.52
    pn_place(ax, 6.30, y_bg, r, "P8\nGen. cizí", "bottom", tokens=1, fc="#eaf2f8")
    pn_trans(ax, 7.90, y_bg, timed=True, label="T7\nExp(8,24 d)", label_pos="bottom")
    pn_place(ax, 9.65, y_bg, r, "P9\nFronta cizí", "bottom")
    pn_trans(ax, 11.15, y_bg, timed=False, label="T8\nEnter", label_pos="bottom")
    pn_place(ax, 12.60, y_bg, r, "P10\nVykládka cizí", "bottom")
    pn_trans(ax, 14.05, y_bg, timed=True, label="T9\nN(1,25; 0,2) d", label_pos="bottom")
    pn_place(ax, 15.40, y_bg, r, "P11\nOdplutí cizí", "bottom", fc="#e9f7ef")

    # Pomocny odkaz na P_out pro inhibicni hranu do T4
    pn_place(ax, 4.85, 5.40, r=0.25, label="P_out (LNG)\n(viz část C)",
             label_pos="left", token_text="0", fc="#fdedec", ec="#922b21", lw=1.25, dy=0.10)
    draw_inhibitor(ax, (5.09, 5.49), (7.97, 6.72), color="#922b21", lw=1.25, r_dot=0.075)
    ax.text(6.48, 5.88, "inhibiční\n(out = 0)", fontsize=6.0, color="#922b21",
            ha="center", va="center", rotation=21)

    # Hrany horni vetev CZ
    draw_arrow(ax, (1.30, y_cz), (2.12, y_cz))
    draw_arrow(ax, (2.25, y_cz - 0.34), (1.00, y_cz - 0.31), rad=-0.48, lw=1.15, ms=9.5)
    draw_arrow(ax, (2.38, y_cz), (3.24, y_cz))
    draw_arrow(ax, (3.85, y_cz), (4.77, y_cz))
    draw_arrow(ax, (5.03, y_cz), (5.99, y_cz))
    draw_arrow(ax, (6.60, y_cz), (7.97, y_cz))
    # Vetev presmerovani
    draw_ortho_arrow(ax, [(6.48, y_cz + 0.24), (6.92, 8.08), (7.72, 8.08)],
                     color="#922b21", lw=1.15, ls="--", ms=9.5)
    draw_arrow(ax, (7.88, 8.08), (9.37, 8.08), color="#922b21", lw=1.15, ls="--", ms=9.5)
    draw_arrow(ax, (8.13, y_cz), (9.34, y_cz))
    draw_arrow(ax, (9.95, y_cz), (11.07, y_cz))
    draw_arrow(ax, (11.23, y_cz), (12.29, y_cz))
    draw_arrow(ax, (12.90, y_cz), (13.92, y_cz))
    draw_arrow(ax, (14.18, y_cz), (15.09, y_cz))

    # Hrany sdilene kotviste Pk (vzajemne vylouceni)
    draw_arrow(ax, (12.32, y_k + 0.19), (11.23, y_cz - 0.22), color="#b9770e", lw=1.45, ms=10)
    draw_arrow(ax, (13.94, y_cz - 0.34), (12.88, y_k + 0.19), color="#b9770e", lw=1.45, ms=10)
    draw_arrow(ax, (12.32, y_k - 0.19), (11.23, y_bg + 0.22), color="#b9770e", lw=1.45, ms=10)
    draw_arrow(ax, (13.94, y_bg + 0.34), (12.88, y_k - 0.19), color="#b9770e", lw=1.45, ms=10)

    # Hrany dolni vetev cizi
    draw_arrow(ax, (6.60, y_bg), (7.77, y_bg))
    draw_arrow(ax, (7.90, y_bg + 0.34), (6.30, y_bg + 0.31), rad=0.45, lw=1.15, ms=9.5)
    draw_arrow(ax, (8.03, y_bg), (9.34, y_bg))
    draw_arrow(ax, (9.95, y_bg), (11.07, y_bg))
    draw_arrow(ax, (11.23, y_bg), (12.29, y_bg))
    draw_arrow(ax, (12.90, y_bg), (13.92, y_bg))
    draw_arrow(ax, (14.18, y_bg), (15.09, y_bg))

    # --- Ramecek B: Poruchy strojnych jednotek ---
    ax.add_patch(FancyBboxPatch(
        (0.25, 0.72), 6.10, 2.66,
        boxstyle="round,pad=0.04,rounding_size=0.18",
        facecolor="#f8f9fa", edgecolor="#85929e", lw=1.05, ls="--", zorder=0
    ))
    ax.text(0.45, 3.22, "B) Poruchy strojních jednotek (UnitFailureProcess)",
            fontsize=8.3, fontweight="bold", color="#2c3e50", ha="left", va="top")

    pn_place(ax, 1.50, 1.84, r=0.31, label="Pu1: Funkční jednotky\n(K = 4, 3, 3 nebo 8)",
             label_pos="bottom", token_text="K", fc="#e9f7ef", ec="#1e8449", dy=0.10)
    pn_trans(ax, 3.30, 2.32, timed=True, h=0.44, label="Tu1: porucha\nExp(90 d)",
             label_pos="top", dy=0.06)
    pn_place(ax, 5.10, 1.84, r=0.31, label="Pu2: V opravě\n(obsazeno ve Store)",
             label_pos="bottom", token_text="0", fc="#fdedec", ec="#b03a2e", dy=0.10)
    pn_trans(ax, 3.30, 1.36, timed=True, h=0.44, label="Tu2: oprava\nExp(2 d)",
             label_pos="bottom", dy=0.06)

    draw_arrow(ax, (1.80, 1.94), (3.17, 2.30), lw=1.35)
    draw_arrow(ax, (3.43, 2.30), (4.80, 1.94), lw=1.35)
    draw_arrow(ax, (4.80, 1.74), (3.43, 1.38), lw=1.35)
    draw_arrow(ax, (3.17, 1.38), (1.80, 1.74), lw=1.35)

    # --- Ramecek C: Soubeh vypadku koridoru (symetricke rovinne rozlozeni bez krizeni) ---
    ax.add_patch(FancyBboxPatch(
        (6.70, 0.72), 9.45, 2.66,
        boxstyle="round,pad=0.04,rounding_size=0.18",
        facecolor="#fdf8f7", edgecolor="#cd6155", lw=1.05, ls="--", zorder=0
    ))
    ax.text(6.90, 3.22, "C) Souběh náhodného a plánovaného výpadku koridoru (čítač active_outages)",
            fontsize=8.3, fontweight="bold", color="#78281f", ha="left", va="top")

    # Levy cyklus: nahodny vypadek
    pn_place(ax, 7.65, 1.88, r=0.26, label="Po1\nNáh. provoz", label_pos="bottom", tokens=1, fc="#eaf2f8", dy=0.09)
    pn_trans(ax, 9.35, 2.40, timed=True, h=0.38, label="To1: Exp(MTBF)", label_pos="top", dy=0.06)
    pn_place(ax, 9.35, 1.78, r=0.24, label="Po2\nNáh. výp.", label_pos="left", dy=0.08)
    pn_trans(ax, 9.35, 1.18, timed=True, h=0.38, label="To2: Exp(MTTR)", label_pos="bottom", dy=0.05)

    draw_arrow(ax, (7.90, 1.97), (9.22, 2.38), lw=1.25)
    draw_arrow(ax, (9.35, 2.20), (9.35, 2.03), lw=1.25, ms=9)
    draw_arrow(ax, (9.35, 1.53), (9.35, 1.38), lw=1.25, ms=9)
    draw_arrow(ax, (9.22, 1.22), (7.90, 1.78), lw=1.25)

    # Centralni citac P_out
    pn_place(ax, 11.45, 1.78, r=0.33, label="P_out: active_outages\n(provoz ⇔ M = 0)",
             label_pos="bottom", token_text="0", fc="#fdedec", ec="#922b21", lw=1.75, dy=0.11)

    draw_arrow(ax, (9.48, 2.38), (11.13, 1.89), color="#922b21", lw=1.3, ms=9.5)
    draw_arrow(ax, (11.13, 1.67), (9.48, 1.20), color="#922b21", lw=1.3, ms=9.5)

    # Pravy blok: planovany vypadek (zrcadlove symetricky, zadne krizeni)
    pn_trans(ax, 13.55, 2.40, timed=True, h=0.38, label="To3: start_t", label_pos="top", dy=0.06)
    pn_place(ax, 13.55, 1.78, r=0.24, label="Po4\nPlán. výp.", label_pos="right", dy=0.08)
    pn_trans(ax, 13.55, 1.18, timed=True, h=0.38, label="To4: dur_t", label_pos="bottom", dy=0.05)
    pn_place(ax, 15.20, 2.40, r=0.25, label="Po3\nPlán. čeká", label_pos="bottom", tokens=1, fc="#eaf2f8", dy=0.07)
    pn_place(ax, 15.20, 1.18, r=0.25, label="Po5\nKonec", label_pos="bottom", fc="#e9f7ef", dy=0.06)

    draw_arrow(ax, (14.94, 2.40), (13.68, 2.40), lw=1.25)
    draw_arrow(ax, (13.55, 2.20), (13.55, 2.03), lw=1.25, ms=9)
    draw_arrow(ax, (13.55, 1.53), (13.55, 1.38), lw=1.25, ms=9)
    draw_arrow(ax, (13.68, 1.18), (14.94, 1.18), lw=1.25)
    draw_arrow(ax, (13.42, 2.38), (11.77, 1.89), color="#922b21", lw=1.3, ms=9.5)
    draw_arrow(ax, (11.77, 1.67), (13.42, 1.20), color="#922b21", lw=1.3, ms=9.5)

    # --- Legenda dole ---
    ly = 0.28
    pn_place(ax, 0.70, ly, r=0.16, tokens=1, lw=1.2)
    ax.text(0.97, ly, "místo (s tokenem)", fontsize=7.6, va="center", color="#1c2833")

    ax.add_patch(Rectangle((3.10, ly - 0.16), 0.10, 0.32, fc="#1c2833", ec="#1c2833", lw=1.2))
    ax.text(3.32, ly, "okamžitý přechod", fontsize=7.6, va="center", color="#1c2833")

    ax.add_patch(Rectangle((5.55, ly - 0.16), 0.18, 0.32, fc="#ffffff", ec="#1c2833", lw=1.2))
    ax.text(5.85, ly, "časovaný přechod", fontsize=7.6, va="center", color="#1c2833")

    draw_arrow(ax, (8.10, ly), (8.75, ly), color="#1c2833", lw=1.25, ms=9)
    ax.text(8.88, ly, "orientovaná hrana", fontsize=7.6, va="center", color="#1c2833")

    draw_inhibitor(ax, (11.15, ly), (11.82, ly), color="#922b21", lw=1.25, r_dot=0.065)
    ax.text(11.95, ly, "inhibiční hrana (M = 0)", fontsize=7.6, va="center", color="#1c2833")

    ax.text(14.35, ly, "[podmínka] = stráž", fontsize=7.5, va="center",
            color="#21618c", style="italic")

    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT_DIR, "petriho_sit.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "petriho_sit.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    build_schema_modelu()
    build_petriho_sit()
    print(f"Diagramy ulozeny do {OUT_DIR}/schema_modelu.{{pdf,png}} a {OUT_DIR}/petriho_sit.{{pdf,png}}")
