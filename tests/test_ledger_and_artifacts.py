"""Audit ledger integrity, charts, dossier, and offline Studio checks."""

from __future__ import annotations

import json
from pathlib import Path

from air_quality_ai.governance.ledger import AuditLedger

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_audit_ledger_hash_chain_valid() -> None:
    led = AuditLedger(ROOT / "results" / "audit_ledger.sqlite").verify()
    assert led["valid"] is True
    assert led["rows"] >= 60


def test_charts_and_dossier_exist_and_nonempty() -> None:
    assert len(METRICS["charts"]) == 3
    for name in METRICS["charts"]:
        p = ROOT / "assets" / name
        assert p.exists() and p.stat().st_size > 40_000
    dossier = ROOT / "results" / "eu_aqd_2024_2881_dossier.md"
    assert dossier.exists() and dossier.stat().st_size > 1_000


def test_offline_studio_contains_seven_tabs() -> None:
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert html.count('data-tab="') == 7
    assert "Alejandro Montejo de Luna" in html
