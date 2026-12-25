"""Command-line interface for air-quality-smog-conformal-governance-platform."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from air_quality_ai.config import CLEAN_FEATURES, LEDGER_FILENAME, METRICS_FILENAME, RESULTS_DIR
from air_quality_ai.governance.ledger import AuditLedger
from air_quality_ai.pipeline import run_pipeline


def _load_metrics(root: Path) -> dict[str, Any]:
    path = root / RESULTS_DIR / METRICS_FILENAME
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run 'air-ai run' first.")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="air-ai",
        description="Air Quality Smog Conformal Governance Platform CLI (UCI #501)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Run full warehouse, models, audits, charts, dossier, and Studio")
    sub.add_parser("verify-saved", help="Verify saved metrics, SQL assertions, charts, and SHA-256 ledger")
    sub.add_parser("summary", help="Print key verified metrics")
    sub.add_parser("leakage", help="Print co-pollutant leakage audit")
    sub.add_parser("spatial", help="Print Leave-4-Stations-Out spatial generalization")
    sub.add_parser("equity", help="Print 12-station spatial equity summary")
    sub.add_parser("economics", help="Print illustrative EU AQD 2024/2881 policy economics")
    p_sc = sub.add_parser("score", help="Score a JSON payload with the saved portable model")
    p_sc.add_argument("json_path", type=Path)

    args = parser.parse_args()
    root = Path.cwd()

    if args.cmd == "run":
        m = run_pipeline(root)
        print(
            json.dumps(
                {
                    "status": "ok",
                    "bronze_rows": m["dataset"]["bronze_rows"],
                    "gold_causal_rows": m["dataset"]["gold_causal_rows"],
                    "gbt_platt_roc": m["benchmark"]["models"]["causal_6h_gbt_platt"]["roc_auc"],
                    "gbt_platt_pr": m["benchmark"]["models"]["causal_6h_gbt_platt"]["pr_auc"],
                    "ledger_rows": m["ledger"]["rows"],
                    "ledger_valid": m["ledger"]["valid"],
                    "elapsed_seconds": m["elapsed_seconds"],
                },
                indent=2,
            )
        )
        return

    if args.cmd == "verify-saved":
        m = _load_metrics(root)
        led = AuditLedger(root / RESULTS_DIR / LEDGER_FILENAME).verify()
        assert m["synthetic_rows"] == 0, "Expected 0 synthetic rows"
        assert m["dataset"]["bronze_rows"] == 420_768, "Unexpected Bronze row count"
        assert all(a["passed"] for a in m["sql_assertions"]), "SQL assertions failed"
        assert led["valid"] and led["rows"] >= 60, f"Invalid ledger: {led}"
        for chart in m["charts"]:
            assert (root / "assets" / chart).exists(), f"Missing chart: {chart}"
        assert (root / "docs" / "index.html").exists(), "Missing docs/index.html"
        print(json.dumps({"verified": True, "bronze_rows": m["dataset"]["bronze_rows"], "ledger": led}, indent=2))
        return

    m = _load_metrics(root)
    if args.cmd == "summary":
        print(
            json.dumps(
                {
                    "dataset": m["dataset"]["bronze_rows"],
                    "gold_causal": m["dataset"]["gold_causal_rows"],
                    "gbt_platt": m["benchmark"]["models"]["causal_6h_gbt_platt"],
                    "mondrian": m["benchmark"]["conformal"]["mondrian"],
                    "equity_verdict": f"{m['station_equity']['raw_verdict']} -> {m['station_equity']['mit_verdict']}",
                },
                indent=2,
            )
        )
    elif args.cmd == "leakage":
        print(json.dumps(m["benchmark"]["leakage_audit"], indent=2))
    elif args.cmd == "spatial":
        print(json.dumps(m["benchmark"]["spatial_leave4out"], indent=2))
    elif args.cmd == "equity":
        print(json.dumps(m["station_equity"], indent=2))
    elif args.cmd == "economics":
        print(json.dumps(m["health_economics"], indent=2))
    elif args.cmd == "score":
        art = json.loads((root / RESULTS_DIR / "serving_model.json").read_text(encoding="utf-8"))
        payload = json.loads(args.json_path.read_text(encoding="utf-8"))
        feats = payload["features"]
        x = np.asarray([float(feats[f]) for f in CLEAN_FEATURES], dtype=np.float64)
        xz = np.clip(
            (x - np.asarray(art["scaler"]["median"])) / np.asarray(art["scaler"]["scale"]),
            -float(art["scaler"]["clip"]),
            float(art["scaler"]["clip"]),
        )
        logit = float(art["irls"]["intercept"] + xz @ np.asarray(art["irls"]["coef"]))
        p = 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, logit))))
        print(json.dumps({"station": payload.get("station"), "prob_t6": round(p, 4), "log_odds": round(logit, 4)}, indent=2))


if __name__ == "__main__":
    main()
