# Air Quality Smog Conformal Governance Platform (`v1.0.0`)

**Pronóstico causal `t+6h` de Alerta Roja `PM2.5` (`>= 150 µg/m³`), auditoría de fuga de co-contaminantes, predicción conformal Mondrian, equidad espacial en 12 estaciones y simulación preventiva alineada con la Directiva (UE) 2024/2881 y las guías OMS (AQG) — sobre `420,768` observaciones horarias reales (`0` filas sintéticas).**

[![Tests](https://github.com/alexmontejodeluna/air-quality-smog-conformal-governance-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/alexmontejodeluna/air-quality-smog-conformal-governance-platform/actions/workflows/tests.yml)
[![Interactive Studio](https://img.shields.io/badge/Interactive%20Studio-GitHub%20Pages-0d9488)](https://alexmontejodeluna.github.io/air-quality-smog-conformal-governance-platform/)
[![Dataset](https://img.shields.io/badge/Dataset-UCI%20%23501%20(420%2C768%20rows)-2563eb)](https://doi.org/10.24432/C5RK5G)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](LICENSE)

- **Interactive 7-Tab Studio (offline HTML, GitHub Pages):** https://alexmontejodeluna.github.io/air-quality-smog-conformal-governance-platform/
- **Author:** Alejandro Montejo de Luna
- **Dataset:** UCI #501 Beijing Multi-Site Air Quality (`DOI: 10.24432/C5RK5G`, CC BY 4.0) · SHA-256 `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4` (`8,192,212` bytes) · **`0` synthetic rows**

> **Honesty notice:** All forecasting, calibration, conformal, spatial-shift, and equity metrics come strictly from **real UCI #501 sensor observations** (`2013-03-01` → `2017-02-28`, `12` monitoring stations). Monetary tariffs used in the policy simulator (`€1,200/h` FN exposure, `€140/h` FP mitigation, `€25/h` Duty-Officer HITL review) are **illustrative planning parameters** aligned with preventive EU Air Quality Directive `(EU) 2024/2881` and WHO AQG principles — not official public-health settlements.

---

## Executive Highlights (verified from `results/metrics.json`)

| Dimension | Verified Result | Takeaway |
|---|---:|---|
| **Medallion SQLite warehouse** | `420,768` Bronze → `396,095` Gold causal | `8/8` SQL assertions PASS; `8,739` real `PM2.5` outages (`2.08%`) quarantined in Silver; `0` negative readings |
| **Co-pollutant leakage trap (`pm10_t6, co_t6, no2_t6`)** | `0.9908` ROC / `0.9612` PR | Inflates skill by **`+0.0565` ROC-AUC / `+0.1979` PR-AUC** over clean causal IRLS (`0.9343 / 0.7633`) |
| **Clean causal `t+6h` GBT + Platt** | **`0.9407` ROC / `0.7736` PR** | Brier `0.0671`, ECE `0.0135` (`PAVA` reaches `0.0117` ECE); beats persistence (`0.9259 / 0.7418`) & meteo-only (`0.8823 / 0.5998`) |
| **3-period expanding backtest** | `0.9356` / `0.9417` / `0.9409` ROC | Zero temporal leakage across `2014`, `2015`, and `2016–2017` (`PR 0.7564 / 0.7465 / 0.7433`) |
| **Leave-4-Stations-Out (`8 Urban → 4 Suburban`)** | `0.9447` vs `0.9381` ROC | Ranking transfers to unseen suburban stations (`+0.0066`); local Platt cuts suburban ECE **`54.5%`** (`0.0165 → 0.0075`)* |
| **Split Conformal (`α = 0.10`, 90% target)** | **`y=1`: `48.40%` → `92.95%`** | Marginal conformal fails on minority Red Alerts (`10.20%` empty sets); **Mondrian** eliminates empty sets (`0.00%`) with **`7.38%` HITL** |
| **Illustrative EU AQD policy cost** | **`€13.38M` → `€2.49M` (`−81.41%`)** | **Mondrian + HITL** captures **`91.46%`** of Red Alerts; naive fixed `thr=0.50` (`€4.77M`, `66.77%`) loses to persistence (`€4.36M`, `70.89%`) |
| **12-station spatial equity (`ΔFPR`)** | `4.45` → **`2.18 pp` (`PASS`)** | Equal-FPR halves cross-station FPR gap (`−2.27 pp`) with honest `ΔTPR` trade-off (`7.46 → 10.58 pp`) |
| **SHA-256 cryptographic ledger** | **`67` chained events (`valid=True`)** | Every SQL assertion, model, backtest, shift, conformal, equity, and explainability step tamper-checked |

*\*Honest note on calibration shift:* transferring the urban Platt calibrator directly to unseen suburban stations achieved `0.0069` ECE, slightly better than local suburban Platt fitted on `2016 H1` (`0.0075`), reflecting real seasonal prevalence drift between `2016 H1` (`9.1%`) and `2016 H2–2017` (`16.96%`).

---

## Visual Evidence (180 dpi, 4-panel figures)

### 1. Leakage Audit, Expanding Backtest & Leave-4-Stations-Out
![Air quality leakage audit, expanding backtest, Leave-4-Stations-Out, and seasonal regime](assets/air_smog_leakage_and_spatial.png)

### 2. Calibration, Mondrian Conformal Coverage & Illustrative Health Economics
![Calibration curves, Marginal vs Mondrian conformal coverage, and illustrative EU AQD policy costs](assets/air_conformal_and_health_pnl.png)

### 3. 12-Station Spatial Equity & Real Severe-Smog Explainability
![12-station FPR/TPR equity audit, permutation importance, and Wanshouxigong log-odds waterfall](assets/air_stations_and_explain.png)

---

## Benchmark Summary (test split: `2016 H2 – 2017`, `65,762` hours, `11,153` Red Alerts)

| Model | ROC-AUC | PR-AUC | Brier | ECE | F1 (`thr=0.50`) |
|---|---:|---:|---:|---:|---:|
| `same_hour_copollutant_trap` *(leakage demo only)* | `0.9908` | `0.9612` | `0.0271` | `0.0098` | `0.8879` |
| `persistence_t0` | `0.9259` | `0.7418` | `0.0789` | `0.0729` | `0.7064` |
| `meteorology_only_irls` *(sensor-outage fallback)* | `0.8823` | `0.5998` | `0.0946` | `0.0370` | `0.5464` |
| `causal_6h_irls_clean` | `0.9343` | `0.7633` | `0.0726` | `0.0327` | `0.6362` |
| `causal_6h_gbt_raw` | `0.9407` | `0.7736` | `0.0674` | `0.0147` | `0.7290` |
| **`causal_6h_gbt_platt`** | **`0.9407`** | **`0.7736`** | **`0.0671`** | **`0.0135`** | **`0.7136`** |
| `causal_6h_gbt_pava` | `0.9407` | `0.7716` | `0.0673` | `0.0117` | `0.7121` |

---

## Architecture & Teaching Resources

```text
src/air_quality_ai/
├── data/ingest.py              # Medallion SQLite (Bronze/Silver/Gold) + 8 SQL assertions
├── models/                     # Pure-NumPy scaler, IRLS, fast binned GBT, Platt/PAVA, Conformal
├── evaluation/                 # Benchmark, health economics, 12-station equity, explainability
├── governance/                 # SHA-256 chained audit ledger + EU AQD 2024/2881 dossier
├── reporting/charts.py         # 3 × 180-dpi 4-panel Matplotlib figures
├── web/studio_builder.py       # Offline 7-tab interactive HTML Studio (docs/index.html)
├── api/app.py                  # FastAPI service (15 endpoints)
├── cli/main.py                 # `air-ai` CLI (8 subcommands)
└── pipeline.py                 # End-to-end reproducible runner (~30s)
```

### Guías docentes y gobernanza (Español)
- [`docs/arquitectura_medallion_aire.md`](docs/arquitectura_medallion_aire.md) — Flujo Bronze/Silver/Gold y las 8 aserciones SQL.
- [`docs/guia_docente_16h.md`](docs/guia_docente_16h.md) — Planificación de 16 h (4 bloques × 4 h) para FP Superior IA y Big Data / formación ejecutiva ESG.
- [`docs/rubrica_ia_ambiental_esg.md`](docs/rubrica_ia_ambiental_esg.md) — Rúbrica ponderada de evaluación técnica y gobernanza ambiental.
- [`results/eu_aqd_2024_2881_dossier.md`](results/eu_aqd_2024_2881_dossier.md) — Dossier de cumplimiento y limitaciones operativas.

---

## Quickstart

```bash
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .

# Run full end-to-end pipeline (~20-30s on UCI #501)
air-ai run

# Verify saved metrics, SQL assertions, 3 PNGs, 7-tab Studio & 67-row SHA-256 ledger
air-ai verify-saved

# Score a real winter severe-smog episode (Wanshouxigong 2016-11-26 04:00)
air-ai score examples/sample_winter_smog_hour.json

# Run 6 pytest suites (20 tests)
python -m pytest -v

# Start FastAPI server (15 endpoints, Swagger at /docs)
uvicorn air_quality_ai.api.app:app --reload
```

### Docker
```bash
docker compose up --build
```

---

## License & Citation

MIT License — **Alejandro Montejo de Luna** (2026).  
Dataset citation: Zhang, S., Guo, B., Dong, A., He, J., Xu, Z., & Chen, S. X. (2017). *Cautionary tales on air-quality improvement in Beijing.* Proceedings of the Royal Society A, 473(2205), 20170457. UCI Machine Learning Repository (`DOI: 10.24432/C5RK5G`).
