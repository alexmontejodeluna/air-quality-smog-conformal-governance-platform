"""Generate EU Air Quality Directive 2024/2881 & WHO AQG compliance dossier."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def write_dossier(metrics: dict[str, Any], out_path: Path) -> None:
    ds = metrics["dataset"]
    bm = metrics["benchmark"]
    gbt = bm["models"]["causal_6h_gbt_platt"]
    leak = bm["models"]["same_hour_copollutant_trap"]
    pers = bm["models"]["persistence_t0"]
    irls = bm["models"]["causal_6h_irls_clean"]
    conf_m = bm["conformal"]["marginal"]
    conf_d = bm["conformal"]["mondrian"]
    sp = bm["spatial_leave4out"]
    ec = metrics["health_economics"]
    eq = metrics["station_equity"]
    led = metrics["ledger"]

    lines = [
        "# Dossier de Gobernanza IA Ambiental — Directiva (UE) 2024/2881 y OMS (AQG)",
        "",
        "- **Plataforma:** `air-quality-smog-conformal-governance-platform` v1.0.0",
        "- **Autor:** Alejandro Montejo de Luna",
        f"- **Dataset real:** UCI #501 Beijing Multi-Site Air Quality (`DOI: 10.24432/C5RK5G`, **{ds['bronze_rows']:,}** observaciones horarias reales, **0 filas sintéticas**)",
        f"- **SHA-256 verificado:** `{ds['zip_sha256']}`",
        f"- **Ledger criptográfico:** `{led['rows']}` eventos SHA-256 encadenados (`valid={led['valid']}`)",
        "",
        "## 1. Integridad de datos (Medallion SQLite)",
        "",
        f"- **Bronze:** `{ds['bronze_rows']:,}` filas (`12` estaciones × `35,064` h, `2013-03-01` → `2017-02-28`).",
        f"- **Silver (cuarentena real):** `{ds['quarantined_missing_pm25']:,}` huecos de `PM2.5` (`{ds['quarantined_missing_pct']:.2f}%`).",
        f"- **Gold causal (`t+6h`):** `{ds['gold_causal_rows']:,}` ventanas sin fuga temporal (`train <= 2015`, `cal = 2016 H1`, `test = 2016 H2 + 2017`).",
        f"- **Alertas Rojas totales (`PM2.5 >= 150 µg/m³`):** `{ds['bronze_red_alert_rows']:,}` (`{ds['bronze_red_alert_pct']:.2f}%`).",
        "",
        "## 2. Auditoría de fuga de co-contaminantes y rendimiento causal",
        "",
        "| Modelo | ROC-AUC | PR-AUC | Brier | ECE |",
        "|---|---:|---:|---:|---:|",
        f"| Trampa co-contaminantes (`t+6h` leak) | {leak['roc_auc']:.4f} | {leak['pr_auc']:.4f} | {leak['brier']:.4f} | {leak['ece']:.4f} |",
        f"| Persistencia `PM2.5(t0)` | {pers['roc_auc']:.4f} | {pers['pr_auc']:.4f} | {pers['brier']:.4f} | {pers['ece']:.4f} |",
        f"| IRLS causal limpio (`t+6h`) | {irls['roc_auc']:.4f} | {irls['pr_auc']:.4f} | {irls['brier']:.4f} | {irls['ece']:.4f} |",
        f"| **GBT causal limpio + Platt (`t+6h`)** | **{gbt['roc_auc']:.4f}** | **{gbt['pr_auc']:.4f}** | **{gbt['brier']:.4f}** | **{gbt['ece']:.4f}** |",
        "",
        f"Inflación espuria por incluir `pm10_t6, co_t6, no2_t6`: **+{bm['leakage_audit']['roc_inflation_vs_clean_irls']:.4f} ROC-AUC** / **+{bm['leakage_audit']['pr_inflation_vs_clean_irls']:.4f} PR-AUC** respecto al IRLS causal limpio.",
        "",
        "## 3. Garantías conformales (α = 0.10, objetivo 90%)",
        "",
        f"- **Split conformal marginal:** cobertura `y=0` = `{conf_m['coverage_y0']*100:.2f}%`, cobertura `y=1` = `{conf_m['coverage_y1']*100:.2f}%`, abstención HITL = `{conf_m['abstain_hitl_pct']:.2f}%`.",
        f"- **Mondrian (condicional por clase):** cobertura `y=0` = `{conf_d['coverage_y0']*100:.2f}%`, cobertura `y=1` = `{conf_d['coverage_y1']*100:.2f}%`, abstención HITL = `{conf_d['abstain_hitl_pct']:.2f}%`.",
        "",
        "## 4. Generalización espacial (Leave-4-Stations-Out: 8 Urban → 4 Suburban)",
        "",
        f"- **Test Urbano (in-domain):** ROC-AUC `{sp['urban_test']['roc_auc']:.4f}`, ECE `{sp['urban_test']['ece']:.4f}`.",
        f"- **Test Suburbano (sin recalibración):** ROC-AUC `{sp['suburban_raw']['roc_auc']:.4f}`, ECE `{sp['suburban_raw']['ece']:.4f}`.",
        f"- **Test Suburbano (+ Platt local):** ROC-AUC `{sp['suburban_local_platt']['roc_auc']:.4f}`, ECE `{sp['suburban_local_platt']['ece']:.4f}` (cambio ECE `{sp['suburban_local_platt_ece_change_pct']:.1f}%`).",
        "",
        "## 5. Equidad espacial (12 estaciones)",
        "",
        f"- **Umbral global (`{eq['global_threshold']:.2f}`):** `ΔFPR = {eq['raw_delta_fpr_pp']:.2f} pp` (`{eq['raw_verdict']}`), `ΔTPR = {eq['raw_delta_tpr_pp']:.2f} pp`.",
        f"- **Mitigación Equal-FPR:** `ΔFPR = {eq['mit_delta_fpr_pp']:.2f} pp` (`{eq['mit_verdict']}`), `ΔTPR = {eq['mit_delta_tpr_pp']:.2f} pp`.",
        "",
        "## 6. Simulación económica ilustrativa (supervisión humana HITL)",
        "",
        f"> *Aviso honesto:* {ec['illustrative_disclaimer']}",
        "",
        "| Política | Coste total (€) | Captura (%) | HITL (%) | Ahorro vs sin alerta |",
        "|---|---:|---:|---:|---:|",
    ]
    labels = {
        "no_warning": "Sin alerta temprana",
        "always_mitigate": "Mitigar siempre (100%)",
        "persistence_t0": "Persistencia `PM2.5(t0)`",
        "gbt_thr_050": "GBT umbral fijo `0.50`",
        "gbt_bayes_optimal": "GBT Bayes óptimo",
        "mondrian_hitl": "**Mondrian + HITL**",
    }
    for key in ("no_warning", "always_mitigate", "persistence_t0", "gbt_thr_050", "gbt_bayes_optimal", "mondrian_hitl"):
        p = ec["policies"][key]
        lines.append(
            f"| {labels[key]} | €{p['total_cost_eur']:,.0f} | {p['catch_rate_pct']:.2f}% | {p['hitl_pct']:.2f}% | {p['savings_vs_none_pct']:.2f}% |"
        )
    lines.extend(
        [
            "",
            "## 7. Limitaciones y gobierno responsable",
            "",
            "1. Los datos pertenecen a la red histórica de Pekín (2013–2017); cualquier despliegue europeo requiere recalibración local y validación bajo la norma EN 12341 / Directiva (UE) 2024/2881.",
            "2. El pronóstico `t+6h` excluye predicciones meteorológicas numéricas externas (NWP); incorporar vientos previstos reduciría falsas alarmas ante frentes de dispersión.",
            "3. Las alertas automáticas nunca sustituyen al técnico de guardia en episodios de incertidumbre conformal (`{0, 1}`).",
        ]
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
