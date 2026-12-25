"""End-to-end reproducible pipeline runner."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from air_quality_ai.config import (
    ASSETS_DIR,
    DATA_RAW_DIR,
    DATASET_DOI,
    DATASET_NAME,
    DOCS_DIR,
    DOSSIER_FILENAME,
    LEDGER_FILENAME,
    METRICS_FILENAME,
    RAW_ZIP_NAME,
    RESULTS_DIR,
    STUDIO_FILENAME,
    WAREHOUSE_FILENAME,
)
from air_quality_ai.data.ingest import build_warehouse
from air_quality_ai.evaluation.benchmark import run_benchmark
from air_quality_ai.evaluation.explain import run_explainability
from air_quality_ai.evaluation.health_economics import run_health_economics
from air_quality_ai.evaluation.station_audit import run_station_equity_audit
from air_quality_ai.governance.dossier import write_dossier
from air_quality_ai.governance.ledger import AuditLedger
from air_quality_ai.reporting.charts import generate_all_charts
from air_quality_ai.web.studio_builder import build_studio_html


def _write_csv_summaries(metrics: dict[str, Any], results_dir: Path) -> None:
    lines = ["station,zone,test_rows,prevalence_pct,roc_auc,raw_fpr_pct,mit_fpr_pct,raw_tpr_pct,mit_tpr_pct,equal_fpr_threshold"]
    for s in metrics["station_equity"]["stations"]:
        lines.append(
            f"{s['station']},{s['zone']},{s['test_rows']},{s['prevalence_pct']},"
            f"{s['roc_auc']},{s['raw_fpr_pct']},{s['mit_fpr_pct']},{s['raw_tpr_pct']},"
            f"{s['mit_tpr_pct']},{s['equal_fpr_threshold']}"
        )
    (results_dir / "station_equity_summary.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    mlines = ["model,roc_auc,pr_auc,brier,ece,tpr,fpr,f1"]
    for name, r in metrics["benchmark"]["models"].items():
        mlines.append(
            f"{name},{r['roc_auc']},{r['pr_auc']},{r['brier']},{r['ece']},{r['tpr']},{r['fpr']},{r['f1']}"
        )
    (results_dir / "model_benchmark_summary.csv").write_text("\n".join(mlines) + "\n", encoding="utf-8")


def run_pipeline(root: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    base = Path.cwd() if root is None else Path(root)
    zip_path = base / DATA_RAW_DIR / RAW_ZIP_NAME
    results_dir = base / RESULTS_DIR
    assets_dir = base / ASSETS_DIR
    docs_dir = base / DOCS_DIR
    results_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    ledger = AuditLedger(results_dir / LEDGER_FILENAME)
    ledger.reset()
    ledger.append("init", "pipeline_started", {"dataset": DATASET_NAME, "doi": DATASET_DOI})

    # 1. Medallion SQLite warehouse
    data = build_warehouse(zip_path, results_dir / WAREHOUSE_FILENAME, verify_hash=True)
    ledger.append(
        "warehouse",
        "uci501_verified",
        {"zip_sha256": data.zip_sha256, "zip_bytes": data.zip_bytes, "bronze_rows": data.raw_summary["bronze_rows"]},
    )
    for a in data.sql_assertions:
        ledger.append("sql_assertion", a["name"], {"value": a["value"], "passed": a["passed"]})
    for st in data.raw_summary["stations"]:
        ledger.append(
            "bronze_station",
            st["station"],
            {"zone": st["zone"], "rows": st["total_rows"], "missing_pm25": st["missing_pm25"], "red_pct": st["red_alert_pct"]},
        )

    # 2. Benchmark, calibration, conformal, backtest & spatial Leave-4-Stations-Out
    bundle = run_benchmark(data)
    for model_name, res in bundle.results["models"].items():
        ledger.append("model_benchmark", model_name, {"roc_auc": res["roc_auc"], "pr_auc": res["pr_auc"], "ece": res["ece"]})
    ledger.append("leakage_audit", "same_hour_copollutant_trap", bundle.results["leakage_audit"])
    for bt in bundle.results["expanding_backtest"]:
        ledger.append("expanding_backtest", bt["period"], {"roc_auc": bt["roc_auc"], "pr_auc": bt["pr_auc"], "ece": bt["ece"]})
    ledger.append(
        "spatial_shift",
        "leave_4_stations_out",
        {
            "urban_roc": bundle.results["spatial_leave4out"]["urban_test"]["roc_auc"],
            "suburban_roc": bundle.results["spatial_leave4out"]["suburban_local_platt"]["roc_auc"],
            "suburban_ece_change_pct": bundle.results["spatial_leave4out"]["suburban_local_platt_ece_change_pct"],
        },
    )
    ledger.append("conformal", "marginal", bundle.results["conformal"]["marginal"])
    ledger.append("conformal", "mondrian", bundle.results["conformal"]["mondrian"])

    # 3. Illustrative health economics
    te_mask = data.split == "test"
    economics = run_health_economics(data.y[te_mask], bundle)
    for pol_name, pval in economics["policies"].items():
        ledger.append("economics_policy", pol_name, {"total_cost_eur": pval["total_cost_eur"], "catch_rate_pct": pval["catch_rate_pct"]})

    # 4. 12-station spatial equity audit
    equity = run_station_equity_audit(data, bundle)
    ledger.append(
        "spatial_equity",
        "summary",
        {
            "raw_delta_fpr_pp": equity["raw_delta_fpr_pp"],
            "raw_verdict": equity["raw_verdict"],
            "mit_delta_fpr_pp": equity["mit_delta_fpr_pp"],
            "mit_verdict": equity["mit_verdict"],
        },
    )
    for st in equity["stations"]:
        ledger.append(
            "station_audit",
            st["station"],
            {"raw_fpr_pct": st["raw_fpr_pct"], "mit_fpr_pct": st["mit_fpr_pct"], "equal_thr": st["equal_fpr_threshold"]},
        )

    # 5. Explainability
    explain = run_explainability(data, bundle)
    for rank, item in enumerate(explain["permutation_top10"], start=1):
        ledger.append(
            "explainability_perm",
            f"rank_{rank}_{item['feature']}",
            {"roc_auc_drop": item["roc_auc_drop"]},
        )
    ledger.append(
        "explainability",
        "severe_smog_case",
        {
            "station": explain["severe_smog_case"]["station"],
            "timestamp_t0": explain["severe_smog_case"]["timestamp_t0"],
            "pm25_t6_actual": explain["severe_smog_case"]["pm25_t6_actual_ug_m3"],
        },
    )

    # Save portable inference artifact for FastAPI / CLI scoring
    model_artifact = {
        "scaler": bundle.scaler_clean.to_dict(),
        "irls": bundle.irls_clean.to_dict(),
        "platt": {"a": bundle.platt_gbt.a_, "b": bundle.platt_gbt.b_},
        "conformal_mondrian": {
            "alpha": bundle.conf_mondrian.alpha,
            "q0": bundle.conf_mondrian.q0_,
            "q1": bundle.conf_mondrian.q1_,
        },
        "equal_fpr_thresholds": {
            s["station"]: s["equal_fpr_threshold"] for s in equity["stations"]
        },
    }
    (results_dir / "serving_model.json").write_text(
        json.dumps(model_artifact, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    elapsed = round(time.perf_counter() - t0, 2)
    ledger.append("complete", "pipeline_finished", {"elapsed_seconds": elapsed})
    ledger_status = ledger.verify()

    metrics: dict[str, Any] = {
        "platform": "air-quality-smog-conformal-governance-platform",
        "version": "1.0.0",
        "author": "Alejandro Montejo de Luna",
        "dataset_name": DATASET_NAME,
        "dataset_doi": DATASET_DOI,
        "synthetic_rows": 0,
        "elapsed_seconds": elapsed,
        "dataset": data.raw_summary,
        "sql_assertions": data.sql_assertions,
        "benchmark": bundle.results,
        "health_economics": economics,
        "station_equity": equity,
        "explainability": explain,
        "ledger": ledger_status,
        "charts": [],
    }

    chart_names = generate_all_charts(metrics, assets_dir)
    metrics["charts"] = chart_names

    (results_dir / METRICS_FILENAME).write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_csv_summaries(metrics, results_dir)
    write_dossier(metrics, results_dir / DOSSIER_FILENAME)
    build_studio_html(metrics, docs_dir / STUDIO_FILENAME)

    # Also write real sample episode JSON for API/CLI demos
    ex_dir = base / "examples"
    ex_dir.mkdir(parents=True, exist_ok=True)
    case = explain["severe_smog_case"]
    sample_payload = {
        "station": case["station"],
        "timestamp_t0": case["timestamp_t0"],
        "note": "Real UCI #501 winter severe-smog episode (PM2.5 t+6h actual = "
        f"{case['pm25_t6_actual_ug_m3']} ug/m3).",
        "features": case["features"],
    }
    (ex_dir / "sample_winter_smog_hour.json").write_text(
        json.dumps(sample_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return metrics
