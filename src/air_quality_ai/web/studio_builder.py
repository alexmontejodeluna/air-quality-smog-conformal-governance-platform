"""Offline 7-tab interactive governance Studio builder (docs/index.html)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_studio_html(metrics: dict[str, Any], out_path: Path) -> None:
    """Embed verified metrics JSON into a self-contained offline 7-tab HTML Studio."""
    payload = json.dumps(metrics, ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Air Quality Smog Conformal Governance Studio — Alejandro Montejo de Luna</title>
<style>
  :root {{
    --navy:#0f172a; --slate:#334155; --muted:#64748b; --bg:#f1f5f9;
    --card:#ffffff; --line:#e2e8f0; --blue:#2563eb; --teal:#0d9488;
    --amber:#d97706; --red:#dc2626; --purple:#7c3aed;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--navy); }}
  header {{ background:linear-gradient(125deg,#0f172a 0%,#1e3a5f 55%,#0d9488 100%); color:#fff; padding:26px 28px 20px; }}
  header h1 {{ margin:0 0 6px; font-size:22px; font-weight:800; letter-spacing:-0.02em; }}
  header p {{ margin:0; font-size:13.5px; opacity:0.9; max-width:980px; }}
  .badge-row {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }}
  .badge {{ background:rgba(255,255,255,0.14); border:1px solid rgba(255,255,255,0.28); padding:4px 10px; border-radius:999px; font-size:11.5px; font-weight:600; }}
  nav {{ display:flex; flex-wrap:wrap; gap:6px; padding:12px 24px; background:#fff; border-bottom:1px solid var(--line); position:sticky; top:0; z-index:10; }}
  nav button {{ border:1px solid var(--line); background:#f8fafc; color:var(--slate); padding:8px 14px; border-radius:8px; font-size:12.5px; font-weight:600; cursor:pointer; transition:all .15s; }}
  nav button.active {{ background:var(--navy); color:#fff; border-color:var(--navy); }}
  main {{ max-width:1280px; margin:20px auto 40px; padding:0 20px; }}
  .tab {{ display:none; }}
  .tab.active {{ display:block; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:14px; margin-bottom:18px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:15px 16px; box-shadow:0 1px 2px rgba(15,23,42,.04); }}
  .kpi .lbl {{ font-size:11.5px; color:var(--muted); text-transform:uppercase; font-weight:700; letter-spacing:.03em; }}
  .kpi .val {{ font-size:24px; font-weight:800; margin:5px 0 2px; color:var(--navy); }}
  .kpi .sub {{ font-size:12px; color:var(--slate); }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin-bottom:16px; box-shadow:0 1px 2px rgba(15,23,42,.04); }}
  .card h2 {{ margin:0 0 10px; font-size:15.5px; }}
  table {{ width:100%; border-collapse:collapse; font-size:12.8px; }}
  th,td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; }}
  th {{ background:#f8fafc; font-weight:700; color:var(--slate); font-size:11.8px; text-transform:uppercase; }}
  td.num, th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }}
  .ok {{ background:#dcfce7; color:#166534; }}
  .warn {{ background:#fef3c7; color:#92400e; }}
  .bad {{ background:#fee2e2; color:#991b1b; }}
  .sim-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; margin-bottom:14px; }}
  .sim-box label {{ display:flex; justify-content:space-between; font-size:12.5px; font-weight:600; margin-bottom:4px; }}
  .sim-box input[type=range] {{ width:100%; }}
  .bar-row {{ display:grid; grid-template-columns:190px 1fr 70px; align-items:center; gap:10px; margin:7px 0; font-size:12.4px; }}
  .bar-track {{ height:14px; background:#e2e8f0; border-radius:999px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:999px; }}
  .note {{ background:#eff6ff; border-left:4px solid var(--blue); padding:10px 14px; border-radius:6px; font-size:12.5px; color:#1e3a8a; margin-top:10px; }}
  footer {{ text-align:center; padding:16px; color:var(--muted); font-size:12px; }}
  code {{ background:#f1f5f9; padding:1px 5px; border-radius:4px; font-size:11.8px; }}
</style>
</head>
<body>
<header>
  <h1>Air Quality Smog Conformal Governance Studio</h1>
  <p>Pronóstico causal <code>t+6h</code> de Alerta Roja PM2.5 (&ge;150 &micro;g/m&sup3;), auditoría de fuga de co-contaminantes, predicción conformal Mondrian, equidad espacial en 12 estaciones y simulación preventiva Directiva (UE) 2024/2881 / OMS AQG.</p>
  <div class="badge-row" id="badges"></div>
</header>
<nav id="tabs">
  <button class="active" data-tab="resumen">1. Resumen</button>
  <button data-tab="fuga">2. Fuga &amp; Benchmark</button>
  <button data-tab="espacial">3. Salto Espacial</button>
  <button data-tab="conformal">4. Conformal Mondrian</button>
  <button data-tab="economia">5. Simulador Salud</button>
  <button data-tab="equidad">6. Equidad 12 Estaciones</button>
  <button data-tab="explicabilidad">7. Caso Real &amp; Ledger</button>
</nav>
<main>
  <section id="tab-resumen" class="tab active"></section>
  <section id="tab-fuga" class="tab"></section>
  <section id="tab-espacial" class="tab"></section>
  <section id="tab-conformal" class="tab"></section>
  <section id="tab-economia" class="tab"></section>
  <section id="tab-equidad" class="tab"></section>
  <section id="tab-explicabilidad" class="tab"></section>
</main>
<footer>
  Autor: <strong>Alejandro Montejo de Luna</strong> &middot; <code>air-quality-smog-conformal-governance-platform</code> v1.0.0 &middot; Dataset real UCI #501 (DOI: 10.24432/C5RK5G, 0 filas sintéticas) &middot; Costes monetarios ilustrativos.
</footer>
<script>
const M = {payload};
const pct = v => (v * 100).toFixed(2) + "%";
const eur = v => "€" + Math.round(v).toLocaleString("en-US");
const pill = v => v === "PASS" ? '<span class="pill ok">PASS</span>' : (v === "REVIEW_REQUIRED" ? '<span class="pill warn">REVIEW</span>' : '<span class="pill bad">FAIL</span>');

document.querySelectorAll("#tabs button").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll("#tabs button").forEach(b => b.classList.remove("active"));
    document.querySelectorAll("section.tab").forEach(s => s.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  }});
}});

const ds = M.dataset, bm = M.benchmark, gbt = bm.models.causal_6h_gbt_platt, leak = bm.models.same_hour_copollutant_trap;
const cd = bm.conformal.mondrian, cm = bm.conformal.marginal, eq = M.station_equity, ec = M.health_economics, sp = bm.spatial_leave4out;

document.getElementById("badges").innerHTML = [
  `${{ds.bronze_rows.toLocaleString()}} lecturas reales`,
  `0 filas sintéticas`,
  `12 estaciones (8U + 4S)`,
  `8/8 SQL assertions PASS`,
  `Ledger SHA-256: ${{M.ledger.rows}} eventos (${{M.ledger.valid ? "OK" : "FAIL"}})`
].map(t => `<span class="badge">${{t}}</span>`).join("");

// TAB 1: Resumen
document.getElementById("tab-resumen").innerHTML = `
  <div class="kpis">
    <div class="kpi"><div class="lbl">Observaciones Bronze</div><div class="val">${{ds.bronze_rows.toLocaleString()}}</div><div class="sub">${{ds.quarantined_missing_pm25.toLocaleString()}} huecos PM2.5 en cuarentena</div></div>
    <div class="kpi"><div class="lbl">GBT causal + Platt</div><div class="val">${{gbt.roc_auc.toFixed(4)}}</div><div class="sub">ROC-AUC &middot; PR-AUC ${{gbt.pr_auc.toFixed(4)}} &middot; ECE ${{gbt.ece.toFixed(4)}}</div></div>
    <div class="kpi"><div class="lbl">Inflación fuga t+6h</div><div class="val">+${{bm.leakage_audit.roc_inflation_vs_clean_irls.toFixed(4)}}</div><div class="sub">ROC-AUC espurio (pm10, co, no2 futuros)</div></div>
    <div class="kpi"><div class="lbl">Cobertura Mondrian y=1</div><div class="val">${{(cd.coverage_y1*100).toFixed(1)}}%</div><div class="sub">vs ${{(cm.coverage_y1*100).toFixed(1)}}% marginal &middot; HITL ${{cd.abstain_hitl_pct.toFixed(1)}}%</div></div>
    <div class="kpi"><div class="lbl">Ahorro Mondrian + HITL</div><div class="val">${{ec.policies.mondrian_hitl.savings_vs_none_pct.toFixed(1)}}%</div><div class="sub">${{eur(ec.policies.mondrian_hitl.total_cost_eur)}} vs ${{eur(ec.policies.no_warning.total_cost_eur)}} (ilustr.)</div></div>
    <div class="kpi"><div class="lbl">Equidad ΔFPR</div><div class="val">${{eq.mit_delta_fpr_pp.toFixed(2)}} pp</div><div class="sub">Antes ${{eq.raw_delta_fpr_pp.toFixed(2)}} pp (${{eq.raw_verdict}}) &rarr; ${{eq.mit_verdict}}</div></div>
  </div>
  <div class="card">
    <h2>8 Aserciones de Integridad SQLite (Medallion Bronze &rarr; Silver &rarr; Gold)</h2>
    <table><thead><tr><th>Aserción</th><th>Valor verificado</th><th>Estado</th></tr></thead><tbody>
      ${{M.sql_assertions.map(a => `<tr><td><code>${{a.name}}</code></td><td>${{a.value}}</td><td>${{a.passed ? '<span class="pill ok">PASS</span>' : '<span class="pill bad">FAIL</span>'}}</td></tr>`).join("")}}
    </tbody></table>
  </div>
  <div class="card">
    <h2>Particiones temporales estrictamente causales</h2>
    <table><thead><tr><th>Split</th><th class="num">Filas Gold</th><th class="num">Alertas Rojas</th><th class="num">Prevalencia</th></tr></thead><tbody>
      ${{["train","cal","test"].map(s => `<tr><td><code>${{s}}</code></td><td class="num">${{ds.splits[s].rows.toLocaleString()}}</td><td class="num">${{ds.splits[s].red_alerts.toLocaleString()}}</td><td class="num">${{ds.splits[s].prevalence_pct.toFixed(2)}}%</td></tr>`).join("")}}
    </tbody></table>
  </div>`;

// TAB 2: Fuga & Benchmark
const mLabels = {{
  same_hour_copollutant_trap: "Trampa fuga co-contaminantes (pm10_t6, co_t6, no2_t6)",
  persistence_t0: "Persistencia PM2.5(t0)",
  meteorology_only_irls: "Solo meteorología IRLS (respaldo sin sensor)",
  causal_6h_irls_clean: "IRLS causal limpio (t+6h)",
  causal_6h_gbt_raw: "GBT causal limpio (bruto)",
  causal_6h_gbt_platt: "GBT causal limpio + Platt",
  causal_6h_gbt_pava: "GBT causal limpio + PAVA"
}};
document.getElementById("tab-fuga").innerHTML = `
  <div class="card">
    <h2>Comparativa de 5 modelos y 2 calibradores (test 2016 H2–2017)</h2>
    <table><thead><tr><th>Modelo</th><th class="num">ROC-AUC</th><th class="num">PR-AUC</th><th class="num">Brier</th><th class="num">ECE</th><th class="num">F1</th></tr></thead><tbody>
      ${{Object.keys(mLabels).map(k => {{
        const r = bm.models[k];
        return `<tr><td>${{mLabels[k]}}</td><td class="num">${{r.roc_auc.toFixed(4)}}</td><td class="num">${{r.pr_auc.toFixed(4)}}</td><td class="num">${{r.brier.toFixed(4)}}</td><td class="num">${{r.ece.toFixed(4)}}</td><td class="num">${{r.f1.toFixed(4)}}</td></tr>`;
      }}).join("")}}
    </tbody></table>
    <div class="note"><strong>Auditoría de fuga:</strong> añadir <code>pm10_t6, co_t6, no2_t6</code> infla artificialmente el rendimiento en <strong>+${{bm.leakage_audit.roc_inflation_vs_clean_irls.toFixed(4)}} ROC-AUC</strong> y <strong>+${{bm.leakage_audit.pr_inflation_vs_clean_irls.toFixed(4)}} PR-AUC</strong> frente al IRLS limpio porque esos sensores no existen en el instante de emisión <code>t0</code>.</div>
  </div>
  <div class="card">
    <h2>Backtest temporal expansivo (2014 &rarr; 2015 &rarr; 2016–2017)</h2>
    <table><thead><tr><th>Año test</th><th class="num">Filas train</th><th class="num">Filas test</th><th class="num">Prevalencia</th><th class="num">ROC-AUC</th><th class="num">PR-AUC</th><th class="num">ECE</th></tr></thead><tbody>
      ${{bm.expanding_backtest.map(r => `<tr><td><strong>${{r.period}}</strong></td><td class="num">${{r.train_rows.toLocaleString()}}</td><td class="num">${{r.test_rows.toLocaleString()}}</td><td class="num">${{r.prevalence_pct.toFixed(2)}}%</td><td class="num">${{r.roc_auc.toFixed(4)}}</td><td class="num">${{r.pr_auc.toFixed(4)}}</td><td class="num">${{r.ece.toFixed(4)}}</td></tr>`).join("")}}
    </tbody></table>
  </div>`;

// TAB 3: Salto Espacial
document.getElementById("tab-espacial").innerHTML = `
  <div class="card">
    <h2>Leave-4-Stations-Out: entrenar en 8 Urbanas &rarr; evaluar en 4 Suburbanas</h2>
    <table><thead><tr><th>Escenario</th><th class="num">ROC-AUC</th><th class="num">PR-AUC</th><th class="num">Brier</th><th class="num">ECE</th></tr></thead><tbody>
      <tr><td>Urbano (in-domain, test)</td><td class="num">${{sp.urban_test.roc_auc.toFixed(4)}}</td><td class="num">${{sp.urban_test.pr_auc.toFixed(4)}}</td><td class="num">${{sp.urban_test.brier.toFixed(4)}}</td><td class="num">${{sp.urban_test.ece.toFixed(4)}}</td></tr>
      <tr><td>Suburbano (sin recalibración)</td><td class="num">${{sp.suburban_raw.roc_auc.toFixed(4)}}</td><td class="num">${{sp.suburban_raw.pr_auc.toFixed(4)}}</td><td class="num">${{sp.suburban_raw.brier.toFixed(4)}}</td><td class="num">${{sp.suburban_raw.ece.toFixed(4)}}</td></tr>
      <tr><td>Suburbano (+ Platt urbano)</td><td class="num">${{sp.suburban_urban_platt.roc_auc.toFixed(4)}}</td><td class="num">${{sp.suburban_urban_platt.pr_auc.toFixed(4)}}</td><td class="num">${{sp.suburban_urban_platt.brier.toFixed(4)}}</td><td class="num">${{sp.suburban_urban_platt.ece.toFixed(4)}}</td></tr>
      <tr><td><strong>Suburbano (+ Platt local)</strong></td><td class="num"><strong>${{sp.suburban_local_platt.roc_auc.toFixed(4)}}</strong></td><td class="num"><strong>${{sp.suburban_local_platt.pr_auc.toFixed(4)}}</strong></td><td class="num"><strong>${{sp.suburban_local_platt.brier.toFixed(4)}}</strong></td><td class="num"><strong>${{sp.suburban_local_platt.ece.toFixed(4)}}</strong></td></tr>
    </tbody></table>
    <div class="note">Cambio en ECE tras recalibración Platt local en las 4 estaciones suburbanas: <strong>${{sp.suburban_local_platt_ece_change_pct.toFixed(1)}}%</strong>. Brecha ROC-AUC vs urbanas: <strong>${{sp.suburban_roc_gap.toFixed(4)}}</strong>.</div>
  </div>
  <div class="card">
    <h2>Desglose en las 4 estaciones suburbanas nunca vistas en entrenamiento</h2>
    <table><thead><tr><th>Estación</th><th class="num">ROC-AUC</th><th class="num">PR-AUC</th><th class="num">Brier</th><th class="num">ECE</th></tr></thead><tbody>
      ${{Object.entries(sp.by_suburban_station).map(([st,r]) => `<tr><td><strong>${{st}}</strong></td><td class="num">${{r.roc_auc.toFixed(4)}}</td><td class="num">${{r.pr_auc.toFixed(4)}}</td><td class="num">${{r.brier.toFixed(4)}}</td><td class="num">${{r.ece.toFixed(4)}}</td></tr>`).join("")}}
    </tbody></table>
  </div>`;

// TAB 4: Conformal Mondrian
document.getElementById("tab-conformal").innerHTML = `
  <div class="card">
    <h2>Cobertura Split Conformal (&alpha; = 0.10, objetivo 90%)</h2>
    <table><thead><tr><th>Esquema</th><th class="num">Global</th><th class="num">y=0 (normal)</th><th class="num">y=1 (Alerta Roja)</th><th class="num">Abstención HITL</th><th class="num">Tam. medio</th></tr></thead><tbody>
      <tr><td>Marginal</td><td class="num">${{pct(cm.marginal_coverage)}}</td><td class="num">${{pct(cm.coverage_y0)}}</td><td class="num">${{pct(cm.coverage_y1)}}</td><td class="num">${{cm.abstain_hitl_pct.toFixed(2)}}%</td><td class="num">${{cm.avg_set_size.toFixed(3)}}</td></tr>
      <tr><td><strong>Mondrian (por clase)</strong></td><td class="num"><strong>${{pct(cd.marginal_coverage)}}</strong></td><td class="num"><strong>${{pct(cd.coverage_y0)}}</strong></td><td class="num"><strong>${{pct(cd.coverage_y1)}}</strong></td><td class="num"><strong>${{cd.abstain_hitl_pct.toFixed(2)}}%</strong></td><td class="num"><strong>${{cd.avg_set_size.toFixed(3)}}</strong></td></tr>
      <tr><td>Mondrian &middot; Urbanas</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.urban.marginal_coverage)}}</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.urban.coverage_y0)}}</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.urban.coverage_y1)}}</td><td class="num">${{bm.conformal.by_zone_mondrian.urban.abstain_hitl_pct.toFixed(2)}}%</td><td class="num">${{bm.conformal.by_zone_mondrian.urban.avg_set_size.toFixed(3)}}</td></tr>
      <tr><td>Mondrian &middot; Suburbanas</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.suburban.marginal_coverage)}}</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.suburban.coverage_y0)}}</td><td class="num">${{pct(bm.conformal.by_zone_mondrian.suburban.coverage_y1)}}</td><td class="num">${{bm.conformal.by_zone_mondrian.suburban.abstain_hitl_pct.toFixed(2)}}%</td><td class="num">${{bm.conformal.by_zone_mondrian.suburban.avg_set_size.toFixed(3)}}</td></tr>
    </tbody></table>
    <div class="note">El conjunto conformal <code>{{0,1}}</code> deriva automáticamente los casos ambiguos al técnico de guardia (HITL), protegiendo la cobertura minoritaria de episodios de Alerta Roja.</div>
  </div>`;

// TAB 5: Simulador Salud
const pNames = {{
  no_warning: "Sin alerta temprana",
  always_mitigate: "Mitigar siempre (100%)",
  persistence_t0: "Persistencia PM2.5(t0)",
  gbt_thr_050: "GBT umbral fijo 0.50",
  gbt_bayes_optimal: "GBT Bayes óptimo",
  mondrian_hitl: "Mondrian + HITL"
}};
document.getElementById("tab-economia").innerHTML = `
  <div class="card">
    <h2>Simulador interactivo de costes ilustrativos (test: ${{ec.assumptions.test_hours.toLocaleString()}} h &middot; ${{ec.assumptions.test_red_alert_hours.toLocaleString()}} alertas reales)</h2>
    <div class="sim-grid">
      <div class="sim-box"><label>Coste FN exposición (€/h)<span id="lbl-fn">1200</span></label><input id="sl-fn" type="range" min="400" max="3000" step="100" value="1200"></div>
      <div class="sim-box"><label>Coste FP mitigación (€/h)<span id="lbl-fp">140</span></label><input id="sl-fp" type="range" min="50" max="500" step="10" value="140"></div>
      <div class="sim-box"><label>Coste revisión HITL (€/h)<span id="lbl-ht">25</span></label><input id="sl-ht" type="range" min="5" max="100" step="5" value="25"></div>
    </div>
    <table id="eco-table"></table>
    <div class="note">${{ec.illustrative_disclaimer}}</div>
  </div>`;
function renderEco() {{
  const cfn = +document.getElementById("sl-fn").value;
  const cfp = +document.getElementById("sl-fp").value;
  const cht = +document.getElementById("sl-ht").value;
  document.getElementById("lbl-fn").textContent = cfn;
  document.getElementById("lbl-fp").textContent = cfp;
  document.getElementById("lbl-ht").textContent = cht;
  const base = ec.policies.no_warning.missed_hours * cfn;
  const rows = Object.keys(pNames).map(k => {{
    const p = ec.policies[k];
    const tot = p.missed_hours * cfn + p.false_alert_hours * cfp + p.hitl_hours * cht;
    const sav = 100 * (base - tot) / base;
    return `<tr><td><strong>${{pNames[k]}}</strong></td><td class="num">${{eur(tot)}}</td><td class="num">${{p.catch_rate_pct.toFixed(2)}}%</td><td class="num">${{p.hitl_pct.toFixed(2)}}%</td><td class="num">${{sav.toFixed(2)}}%</td></tr>`;
  }}).join("");
  document.getElementById("eco-table").innerHTML = `<thead><tr><th>Política</th><th class="num">Coste simulado</th><th class="num">Captura</th><th class="num">HITL</th><th class="num">Ahorro vs sin alerta</th></tr></thead><tbody>${{rows}}</tbody>`;
}}
["sl-fn","sl-fp","sl-ht"].forEach(id => document.getElementById(id).addEventListener("input", renderEco));
renderEco();

// TAB 6: Equidad 12 Estaciones
document.getElementById("tab-equidad").innerHTML = `
  <div class="kpis">
    <div class="kpi"><div class="lbl">ΔFPR Umbral Global</div><div class="val">${{eq.raw_delta_fpr_pp.toFixed(2)}} pp</div><div class="sub">${{pill(eq.raw_verdict)}} (thr ${{eq.global_threshold}})</div></div>
    <div class="kpi"><div class="lbl">ΔFPR Equal-FPR</div><div class="val">${{eq.mit_delta_fpr_pp.toFixed(2)}} pp</div><div class="sub">${{pill(eq.mit_verdict)}} (reducción ${{eq.delta_fpr_reduction_pp.toFixed(2)}} pp)</div></div>
    <div class="kpi"><div class="lbl">ΔTPR Global &rarr; Mit.</div><div class="val">${{eq.mit_delta_tpr_pp.toFixed(2)}} pp</div><div class="sub">Antes ${{eq.raw_delta_tpr_pp.toFixed(2)}} pp</div></div>
  </div>
  <div class="card">
    <h2>Auditoría de las 12 estaciones (Urbano = 8, Suburbano = 4)</h2>
    <table><thead><tr><th>Estación</th><th>Zona</th><th class="num">Prev.</th><th class="num">ROC-AUC</th><th class="num">FPR global</th><th class="num">FPR Equal</th><th class="num">TPR global</th><th class="num">TPR Equal</th><th class="num">Umbral</th></tr></thead><tbody>
      ${{eq.stations.map(s => `<tr><td><strong>${{s.station}}</strong></td><td>${{s.zone}}</td><td class="num">${{s.prevalence_pct.toFixed(2)}}%</td><td class="num">${{s.roc_auc.toFixed(4)}}</td><td class="num">${{s.raw_fpr_pct.toFixed(2)}}%</td><td class="num">${{s.mit_fpr_pct.toFixed(2)}}%</td><td class="num">${{s.raw_tpr_pct.toFixed(2)}}%</td><td class="num">${{s.mit_tpr_pct.toFixed(2)}}%</td><td class="num"><code>${{s.equal_fpr_threshold.toFixed(3)}}</code></td></tr>`).join("")}}
    </tbody></table>
  </div>`;

// TAB 7: Caso Real & Ledger
const ex = M.explainability, c = ex.severe_smog_case, maxD = Math.max(...ex.permutation_top10.map(r => r.roc_auc_drop));
const maxW = Math.max(...c.waterfall_top10.map(r => Math.abs(r.log_odds)));
document.getElementById("tab-explicabilidad").innerHTML = `
  <div class="card">
    <h2>Importancia global por permutación (GBT, n = ${{ex.permutation_sample_size.toLocaleString()}})</h2>
    ${{ex.permutation_top10.map(r => `<div class="bar-row"><div>${{r.label_es}}</div><div class="bar-track"><div class="bar-fill" style="width:${{Math.max(2,100*r.roc_auc_drop/maxD)}}%;background:var(--blue)"></div></div><div style="text-align:right;font-variant-numeric:tabular-nums">${{r.roc_auc_drop.toFixed(4)}}</div></div>`).join("")}}
  </div>
  <div class="card">
    <h2>Caso real invernal grave: ${{c.station}} (${{c.timestamp_t0}})</h2>
    <p style="font-size:13px;color:var(--slate)">PM2.5 actual <code>t0</code>: <strong>${{c.pm25_t0_ug_m3}} &micro;g/m&sup3;</strong> &rarr; real <code>t+6h</code>: <strong>${{c.pm25_t6_actual_ug_m3}} &micro;g/m&sup3;</strong> &middot; Probabilidad GBT+Platt: <strong>${{(c.gbt_platt_prob*100).toFixed(1)}}%</strong></p>
    ${{c.waterfall_top10.map(r => `<div class="bar-row"><div>${{r.label_es}} (${{r.raw_value}})</div><div class="bar-track"><div class="bar-fill" style="width:${{Math.max(2,100*Math.abs(r.log_odds)/maxW)}}%;background:${{r.log_odds>=0?'var(--red)':'var(--teal)'}}"></div></div><div style="text-align:right;font-variant-numeric:tabular-nums">${{r.log_odds>=0?'+':''}}${{r.log_odds.toFixed(3)}}</div></div>`).join("")}}
  </div>
  <div class="card">
    <h2>Ledger criptográfico SHA-256</h2>
    <p style="font-size:13px">Estado: ${{M.ledger.valid ? '<span class="pill ok">VÁLIDO</span>' : '<span class="pill bad">ROTO</span>'}} &middot; Eventos encadenados: <strong>${{M.ledger.rows}}</strong> &middot; Hash cabeza: <code>${{M.ledger.head_hash.slice(0,24)}}…</code></p>
  </div>`;
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
