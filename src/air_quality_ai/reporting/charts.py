"""Generate three 180-dpi 4-panel Matplotlib figures (zero synthetic points)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

NAVY = "#0F172A"
SLATE = "#334155"
MUTED = "#64748B"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
CRIMSON = "#DC2626"
PURPLE = "#7C3AED"
BG = "#F8FAFC"
GRID = "#E2E8F0"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.titlesize": 10.8,
        "axes.titleweight": "bold",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": BG,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
    }
)


def _footer(fig: plt.Figure, text: str) -> None:
    fig.text(0.5, 0.012, text, ha="center", va="bottom", fontsize=7.8, color=MUTED)


def _chart1_leakage_and_spatial(metrics: dict[str, Any], out_path: Path) -> None:
    bm = metrics["benchmark"]
    m = bm["models"]
    bt = bm["expanding_backtest"]
    sp = bm["spatial_leave4out"]
    se = bm["seasonal"]

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.6))
    fig.suptitle(
        "Alerta Roja PM2.5 (t+6h): Auditoría de Fuga, Backtest y Salto Espacial",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.97,
    )
    fig.text(
        0.5,
        0.935,
        "UCI #501 Beijing Multi-Site Air Quality (420,768 lecturas reales, 12 estaciones, 2013–2017 · 0 filas sintéticas)",
        ha="center",
        fontsize=9.5,
        color=SLATE,
    )

    # Panel A: ROC-AUC & PR-AUC comparison (Leakage trap vs clean models)
    ax = axes[0, 0]
    order = [
        ("same_hour_copollutant_trap", "Trampa leak\n(t+6h co-poll.)"),
        ("causal_6h_gbt_platt", "GBT limpio\n+ Platt"),
        ("causal_6h_irls_clean", "IRLS limpio\n(causal)"),
        ("persistence_t0", "Persistencia\nPM2.5(t0)"),
        ("meteorology_only_irls", "Solo meteo\n(sin sensor)"),
    ]
    labels = [lbl for _, lbl in order]
    rocs = [m[k]["roc_auc"] for k, _ in order]
    prs = [m[k]["pr_auc"] for k, _ in order]
    x = np.arange(len(order))
    w = 0.36
    b1 = ax.bar(x - w / 2, rocs, w, label="ROC-AUC", color=[CRIMSON, TEAL, BLUE, SLATE, AMBER])
    b2 = ax.bar(x + w / 2, prs, w, label="PR-AUC", color="#94A3B8", alpha=0.88)
    for bar, v in zip(b1, rocs):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=NAVY)
    for bar, v in zip(b2, prs):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=7.4, color=SLATE)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.1)
    ax.set_ylim(0, 1.24)
    ax.grid(axis="y", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title("A. Trampa de fuga vs modelos causales t+6h")
    ax.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", fontsize=8.2)
    ax.set_ylabel("Puntuación (test 2016 H2–2017)")

    # Panel B: Expanding backtest 2014 -> 2015 -> 2016-2017
    ax = axes[0, 1]
    periods = [r["period"] for r in bt]
    b_roc = [r["roc_auc"] for r in bt]
    b_pr = [r["pr_auc"] for r in bt]
    b_prev = [r["prevalence_pct"] for r in bt]
    xp = np.arange(len(periods))
    ax.plot(xp, b_roc, marker="o", linewidth=2.3, color=TEAL, label="ROC-AUC")
    ax.plot(xp, b_pr, marker="s", linewidth=2.3, color=BLUE, label="PR-AUC")
    for xi, r, p in zip(xp, b_roc, b_pr):
        ax.text(xi, r + 0.025, f"{r:.3f}", ha="center", fontsize=8.2, fontweight="bold", color=TEAL)
        ax.text(xi, p - 0.055, f"{p:.3f}", ha="center", fontsize=8.0, fontweight="bold", color=BLUE)
    ax2 = ax.twinx()
    ax2.bar(xp, b_prev, width=0.35, alpha=0.22, color=AMBER, label="Prevalencia Alerta Roja (%)")
    ax2.set_ylim(0, 38)
    ax2.set_ylabel("Prevalencia (%)", color=AMBER, fontsize=8.5)
    ax2.tick_params(axis="y", labelcolor=AMBER, labelsize=8)
    ax.set_xticks(xp)
    ax.set_xticklabels(periods, fontsize=9)
    ax.set_ylim(0.50, 1.09)
    ax.grid(axis="y", alpha=0.8)
    ax.set_title("B. Backtest temporal expansivo (sin fuga)")
    ax.set_ylabel("AUC")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", ncol=3, fontsize=7.6, frameon=True, facecolor="#FFFFFF")

    # Panel C: Leave-4-Stations-Out (8 Urban -> 4 Suburban)
    ax = axes[1, 0]
    cats = ["Urbano\n(in-domain)", "Suburbano\n(sin recalib.)", "Suburbano\n(+Platt local)"]
    vals_roc = [
        sp["urban_test"]["roc_auc"],
        sp["suburban_raw"]["roc_auc"],
        sp["suburban_local_platt"]["roc_auc"],
    ]
    vals_ece = [
        sp["urban_test"]["ece"],
        sp["suburban_raw"]["ece"],
        sp["suburban_local_platt"]["ece"],
    ]
    xc = np.arange(3)
    b_r = ax.bar(xc - 0.18, vals_roc, 0.34, color=[BLUE, AMBER, TEAL], label="ROC-AUC (eje izq.)")
    for bar, v in zip(b_r, vals_roc):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", fontsize=8.2, fontweight="bold", color=NAVY)
    ax.set_ylim(0.75, 1.07)
    ax.set_ylabel("ROC-AUC")
    ax.set_xticks(xc)
    ax.set_xticklabels(cats, fontsize=8.6)
    ax.grid(axis="y", alpha=0.8)
    ax.set_axisbelow(True)
    ax2 = ax.twinx()
    b_e = ax2.bar(xc + 0.18, vals_ece, 0.34, color=CRIMSON, alpha=0.72, label="ECE calibración (eje der.)")
    for bar, v in zip(b_e, vals_ece):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.002, f"{v:.3f}", ha="center", fontsize=7.9, color=CRIMSON, fontweight="bold")
    ax2.set_ylim(0, max(vals_ece) * 1.9 + 0.02)
    ax2.set_ylabel("ECE (menor = mejor)", color=CRIMSON, fontsize=8.5)
    ax2.tick_params(axis="y", labelcolor=CRIMSON, labelsize=8)
    ax.set_title("C. Leave-4-Stations-Out: 8 Urbanas → 4 Suburbanas")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2, fontsize=7.8, frameon=True, facecolor="#FFFFFF")

    # Panel D: Winter vs Non-Winter regime
    ax = axes[1, 1]
    s_labels = [
        f"Invierno (Nov–Feb)\nPrev. {se['winter_nov_feb']['prevalence_pct']:.1f}%",
        f"Resto año (Mar–Oct)\nPrev. {se['non_winter_mar_oct']['prevalence_pct']:.1f}%",
    ]
    w_m = se["winter_nov_feb"]["gbt_platt"]
    nw_m = se["non_winter_mar_oct"]["gbt_platt"]
    xs = np.arange(2)
    w_b = 0.25
    b_roc_s = ax.bar(xs - w_b, [w_m["roc_auc"], nw_m["roc_auc"]], w_b, color=BLUE, label="ROC-AUC")
    b_pr_s = ax.bar(xs, [w_m["pr_auc"], nw_m["pr_auc"]], w_b, color=TEAL, label="PR-AUC")
    b_f1_s = ax.bar(xs + w_b, [w_m["f1"], nw_m["f1"]], w_b, color=PURPLE, label="F1 (thr=0.5)")
    for bars in (b_roc_s, b_pr_s, b_f1_s):
        for bar in bars:
            v = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", fontsize=8.0, fontweight="bold", color=NAVY)
    ax.set_xticks(xs)
    ax.set_xticklabels(s_labels, fontsize=8.9)
    ax.set_ylim(0, 1.24)
    ax.grid(axis="y", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title("D. Régimen estacional (GBT causal + Platt)")
    ax.legend(loc="upper center", ncol=3, fontsize=8.0, frameon=True, facecolor="#FFFFFF")
    ax.set_ylabel("Métrica")

    _footer(fig, "Autor: Alejandro Montejo de Luna · air-quality-smog-conformal-governance-platform v1.0.0 · UCI #501 (DOI: 10.24432/C5RK5G)")
    plt.tight_layout(rect=[0, 0.03, 1, 0.92])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _chart2_conformal_and_economics(metrics: dict[str, Any], out_path: Path) -> None:
    bm = metrics["benchmark"]
    cal = bm["calibration_curves"]
    cm = bm["conformal"]["marginal"]
    cd = bm["conformal"]["mondrian"]
    ec = metrics["health_economics"]
    pol = ec["policies"]
    sw = ec["threshold_sweep"]

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.6))
    fig.suptitle(
        "Calibración, Garantías Conformales Mondrian y Economía de Salud (Ilustrativa)",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.97,
    )
    fig.text(
        0.5,
        0.935,
        "Objetivo cobertura 90% (α=0.10) · Tarifas operativas ilustrativas Directiva (UE) 2024/2881 / OMS AQG",
        ha="center",
        fontsize=9.5,
        color=SLATE,
    )

    # Panel A: Reliability diagram (Raw vs Platt vs PAVA)
    ax = axes[0, 0]
    ax.plot([0, 1], [0, 1], "--", color="#94A3B8", linewidth=1.2, label="Calibración perfecta")
    for key, lbl, clr, mk in (
        ("raw", "GBT bruto", AMBER, "^"),
        ("platt", "GBT + Platt", TEAL, "o"),
        ("pava", "GBT + PAVA", BLUE, "s"),
    ):
        pts = cal[key]
        ax.plot(
            [p["mean_pred"] for p in pts],
            [p["empirical_rate"] for p in pts],
            marker=mk,
            linewidth=2.0,
            markersize=5.2,
            color=clr,
            label=f"{lbl} (ECE {bm['models'][f'causal_6h_gbt_{key}']['ece']:.4f})",
        )
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.15)
    ax.grid(True, alpha=0.8)
    ax.set_xlabel("Probabilidad predicha media")
    ax.set_ylabel("Frecuencia empírica Alerta Roja")
    ax.set_title("A. Diagrama de fiabilidad (test 2016 H2–2017)")
    ax.legend(loc="upper left", fontsize=7.8, frameon=True, facecolor="#FFFFFF")

    # Panel B: Marginal vs Mondrian coverage by class
    ax = axes[0, 1]
    groups = ["Cobertura\nglobal", "Clase y=0\n(normal)", "Clase y=1\n(Alerta Roja)", "Abstención\nHITL (%)"]
    marg_vals = [cm["marginal_coverage"] * 100, cm["coverage_y0"] * 100, cm["coverage_y1"] * 100, cm["abstain_hitl_pct"]]
    mond_vals = [cd["marginal_coverage"] * 100, cd["coverage_y0"] * 100, cd["coverage_y1"] * 100, cd["abstain_hitl_pct"]]
    xg = np.arange(4)
    w = 0.36
    b1 = ax.bar(xg - w / 2, marg_vals, w, color=SLATE, label="Marginal (global)")
    b2 = ax.bar(xg + w / 2, mond_vals, w, color=TEAL, label="Mondrian (por clase)")
    ax.axhline(90.0, color=CRIMSON, linestyle="--", linewidth=1.2, label="Objetivo 90%")
    for bars in (b1, b2):
        for bar in bars:
            v = bar.get_height()
            if 82.0 <= v <= 91.5:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    v - 3.5,
                    f"{v:.1f}%",
                    ha="center",
                    va="top",
                    fontsize=7.6,
                    fontweight="bold",
                    color="#FFFFFF",
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    v + 2.0,
                    f"{v:.1f}%",
                    ha="center",
                    va="bottom",
                    fontsize=7.6,
                    fontweight="bold",
                    color=NAVY,
                )
    ax.set_xticks(xg)
    ax.set_xticklabels(groups, fontsize=8.4)
    ax.set_ylim(0, 126)
    ax.grid(axis="y", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("Porcentaje (%)")
    ax.set_title("B. Cobertura conformal: Marginal vs Mondrian")
    ax.legend(loc="upper center", ncol=3, fontsize=7.7, frameon=True, facecolor="#FFFFFF")

    # Panel C: Policy cost comparison (EUR millions)
    ax = axes[1, 0]
    p_order = [
        ("no_warning", "Sin alerta"),
        ("always_mitigate", "Mitigar 100%"),
        ("gbt_thr_050", "GBT thr 0.50"),
        ("persistence_t0", "Persistencia t0"),
        ("gbt_bayes_optimal", "GBT Bayes ópt."),
        ("mondrian_hitl", "Mondrian+HITL"),
    ]
    y_pos = np.arange(len(p_order))
    costs_m = [pol[k]["total_cost_eur"] / 1e6 for k, _ in p_order]
    colors = [CRIMSON, SLATE, AMBER, BLUE, PURPLE, TEAL]
    bars = ax.barh(y_pos, costs_m, color=colors, height=0.62)
    max_c = max(costs_m)
    for bar, (k, _) in zip(bars, p_order):
        v = bar.get_width()
        cr = pol[k]["catch_rate_pct"]
        ax.text(v + max_c * 0.02, bar.get_y() + bar.get_height() / 2, f"€{v:.2f}M ({cr:.1f}%)", va="center", fontsize=7.8, fontweight="bold", color=NAVY)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([lbl for _, lbl in p_order], fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, max_c * 1.40)
    ax.grid(axis="x", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Coste total ilustrativo (€ millones)")
    ax.set_title("C. Comparativa de políticas (% captura Alerta Roja)")

    # Panel D: Threshold sweep curve
    ax = axes[1, 1]
    thrs = [r["threshold"] for r in sw]
    c_m = [r["total_cost_eur"] / 1e6 for r in sw]
    catches = [r["catch_rate_pct"] for r in sw]
    ax.plot(thrs, c_m, marker="o", color=BLUE, linewidth=2.2, label="Coste total (€M)")
    ax.axvline(ec["assumptions"]["bayes_optimal_threshold"], color=TEAL, linestyle="--", linewidth=1.4, label=f"Bayes ópt. ({ec['assumptions']['bayes_optimal_threshold']:.3f})")
    ax.set_xlabel("Umbral de probabilidad Alerta Roja")
    ax.set_ylabel("Coste total (€ millones)", color=BLUE)
    ax.tick_params(axis="y", labelcolor=BLUE)
    ax.set_ylim(0, max(c_m) * 1.28)
    ax.grid(True, alpha=0.8)
    ax2 = ax.twinx()
    ax2.plot(thrs, catches, marker="s", color=CRIMSON, linewidth=1.8, linestyle="-.", label="Captura (%)")
    ax2.set_ylabel("Captura (%)", color=CRIMSON)
    ax2.tick_params(axis="y", labelcolor=CRIMSON)
    ax2.set_ylim(0, 118)
    ax.set_title("D. Curva coste-captura según umbral operativo")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", ncol=3, fontsize=7.5, frameon=True, facecolor="#FFFFFF")

    _footer(fig, "Autor: Alejandro Montejo de Luna · Valores monetarios ilustrativos (€1,200/h FN, €140/h FP, €25/h HITL) · Datos reales UCI #501")
    plt.tight_layout(rect=[0, 0.03, 1, 0.92])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _chart3_stations_and_explain(metrics: dict[str, Any], out_path: Path) -> None:
    eq = metrics["station_equity"]
    ex = metrics["explainability"]
    st_list = sorted(eq["stations"], key=lambda x: x["raw_fpr_pct"], reverse=True)
    case = ex["severe_smog_case"]

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.8))
    fig.suptitle(
        "Equidad Espacial (12 Estaciones) y Explicabilidad de Episodios Graves",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.97,
    )
    fig.text(
        0.5,
        0.935,
        f"Umbral global ΔFPR {eq['raw_delta_fpr_pp']:.2f} pp ({eq['raw_verdict']}) → Equal-FPR {eq['mit_delta_fpr_pp']:.2f} pp ({eq['mit_verdict']})",
        ha="center",
        fontsize=9.5,
        color=SLATE,
    )

    # Panel A: FPR across 12 stations (global vs Equal-FPR)
    ax = axes[0, 0]
    names = [f"{s['station'][:15]} ({'U' if s['zone']=='urban' else 'S'})" for s in st_list]
    y_pos = np.arange(len(st_list))
    raw_fpr = [s["raw_fpr_pct"] for s in st_list]
    mit_fpr = [s["mit_fpr_pct"] for s in st_list]
    h = 0.36
    ax.barh(y_pos - h / 2, raw_fpr, h, color=CRIMSON, alpha=0.82, label="FPR umbral global 0.25")
    ax.barh(y_pos + h / 2, mit_fpr, h, color=TEAL, alpha=0.88, label="FPR mitigado Equal-FPR")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=7.8)
    ax.set_ylim(len(st_list) - 0.3, -1.8)
    ax.set_xlim(0, max(max(raw_fpr), max(mit_fpr)) * 1.25)
    ax.grid(axis="x", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Tasa de falsos positivos (%)")
    ax.set_title("A. FPR por estación: Global vs Equal-FPR")
    ax.legend(loc="upper center", ncol=2, fontsize=7.6, frameon=True, facecolor="#FFFFFF")

    # Panel B: TPR across 12 stations
    ax = axes[0, 1]
    raw_tpr = [s["raw_tpr_pct"] for s in st_list]
    mit_tpr = [s["mit_tpr_pct"] for s in st_list]
    ax.barh(y_pos - h / 2, raw_tpr, h, color=BLUE, alpha=0.80, label="TPR umbral global 0.25")
    ax.barh(y_pos + h / 2, mit_tpr, h, color=PURPLE, alpha=0.85, label="TPR mitigado Equal-FPR")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=7.8)
    ax.set_ylim(len(st_list) - 0.3, -1.8)
    ax.set_xlim(0, 114)
    ax.grid(axis="x", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Tasa de verdaderos positivos / sensibilidad (%)")
    ax.set_title("B. TPR por estación tras mitigación Equal-FPR")
    ax.legend(loc="upper center", ncol=2, fontsize=7.6, frameon=True, facecolor="#FFFFFF")

    # Panel C: Top-10 Permutation importance (GBT)
    ax = axes[1, 0]
    p10 = ex["permutation_top10"]
    labels_p = [r["label_es"][:26] for r in p10]
    drops = [r["roc_auc_drop"] for r in p10]
    yp = np.arange(len(p10))
    bars = ax.barh(yp, drops, color=BLUE, height=0.64)
    max_d = max(drops) if drops else 0.01
    for bar, v in zip(bars, drops):
        ax.text(v + max_d * 0.025, bar.get_y() + bar.get_height() / 2, f"{v:.4f}", va="center", fontsize=7.6, color=NAVY)
    ax.set_yticks(yp)
    ax.set_yticklabels(labels_p, fontsize=8.0)
    ax.invert_yaxis()
    ax.set_xlim(0, max_d * 1.28)
    ax.grid(axis="x", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Caída de ROC-AUC al permutar variable")
    ax.set_title(f"C. Importancia por permutación (n={ex['permutation_sample_size']:,})")

    # Panel D: Exact IRLS log-odds waterfall on 1 real severe-smog episode
    ax = axes[1, 1]
    wf = case["waterfall_top10"]
    wf_labels = [f"{r['label_es'][:22]} ({r['raw_value']})" for r in wf]
    wf_vals = [r["log_odds"] for r in wf]
    wf_colors = [CRIMSON if v >= 0 else TEAL for v in wf_vals]
    yw = np.arange(len(wf))
    bars = ax.barh(yw, wf_vals, color=wf_colors, height=0.62)
    ax.axvline(0, color=SLATE, linewidth=0.9)
    span = max(abs(v) for v in wf_vals) if wf_vals else 1.0
    for bar, v in zip(bars, wf_vals):
        ha = "left" if v >= 0 else "right"
        off = span * 0.03 if v >= 0 else -span * 0.03
        ax.text(v + off, bar.get_y() + bar.get_height() / 2, f"{v:+.2f}", va="center", ha=ha, fontsize=7.5, color=NAVY)
    ax.set_yticks(yw)
    ax.set_yticklabels(wf_labels, fontsize=7.8)
    ax.invert_yaxis()
    ax.set_xlim(-span * 1.38, span * 1.38)
    ax.grid(axis="x", alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Contribución log-odds (IRLS causal)")
    ax.set_title(
        f"D. Caso real: {case['station']} ({case['timestamp_t0']})\n"
        f"PM2.5 t0={case['pm25_t0_ug_m3']} → t+6h={case['pm25_t6_actual_ug_m3']} µg/m³ · P={case['gbt_platt_prob']*100:.1f}%"
    )

    _footer(fig, "Autor: Alejandro Montejo de Luna · U=Urbana (8), S=Suburbana (4) · Contribución exacta log-odds sobre caso real UCI #501")
    plt.tight_layout(rect=[0, 0.03, 1, 0.92])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def generate_all_charts(metrics: dict[str, Any], assets_dir: Path) -> list[str]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    names = [
        "air_smog_leakage_and_spatial.png",
        "air_conformal_and_health_pnl.png",
        "air_stations_and_explain.png",
    ]
    _chart1_leakage_and_spatial(metrics, assets_dir / names[0])
    _chart2_conformal_and_economics(metrics, assets_dir / names[1])
    _chart3_stations_and_explain(metrics, assets_dir / names[2])
    return names
