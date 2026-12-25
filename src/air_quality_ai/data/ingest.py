"""Medallion SQLite warehouse ingestion for UCI #501 Beijing Air Quality."""

from __future__ import annotations

import csv
import hashlib
import io
import math
import sqlite3
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from air_quality_ai.config import (
    ALL_STATIONS,
    CLEAN_FEATURES,
    COMPASS_DEG,
    EXPECTED_ZIP_BYTES,
    EXPECTED_ZIP_SHA256,
    HORIZON_HOURS,
    LEAK_FEATURES,
    METEO_ONLY_FEATURES,
    RED_ALERT_THRESHOLD_UG_M3,
    SUBURBAN_STATIONS,
    URBAN_STATIONS,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_float(raw: str | None) -> float:
    if raw is None:
        return math.nan
    s = raw.strip()
    if not s or s.upper() == "NA":
        return math.nan
    try:
        return float(s)
    except ValueError:
        return math.nan


def _split_for_ym(year: int, month: int) -> str:
    if year <= 2015:
        return "train"
    if year == 2016 and month <= 6:
        return "cal"
    return "test"


@dataclass
class AirQualityArrays:
    """Typed NumPy bundle extracted strictly from the Gold SQLite layer."""

    X_clean: np.ndarray
    X_leak: np.ndarray
    X_meteo: np.ndarray
    y: np.ndarray
    pm25_t0: np.ndarray
    pm25_t6: np.ndarray
    pm10_t6: np.ndarray
    co_t6: np.ndarray
    no2_t6: np.ndarray
    year: np.ndarray
    month: np.ndarray
    day: np.ndarray
    hour: np.ndarray
    split: np.ndarray
    station: np.ndarray
    zone: np.ndarray
    timestamp: np.ndarray
    raw_summary: dict[str, Any]
    sql_assertions: list[dict[str, Any]]
    warehouse_path: Path
    zip_sha256: str
    zip_bytes: int


def build_warehouse(
    zip_path: Path,
    warehouse_path: Path,
    verify_hash: bool = True,
) -> AirQualityArrays:
    """Build Bronze/Silver/Gold SQLite warehouse from UCI #501 outer zip."""
    if not zip_path.exists():
        raise FileNotFoundError(f"Missing UCI #501 archive: {zip_path}")

    zip_bytes = zip_path.stat().st_size
    zip_sha = sha256_file(zip_path)
    if verify_hash:
        if zip_bytes != EXPECTED_ZIP_BYTES:
            raise ValueError(f"Unexpected zip byte size: {zip_bytes} != {EXPECTED_ZIP_BYTES}")
        if zip_sha != EXPECTED_ZIP_SHA256:
            raise ValueError(f"SHA-256 mismatch: {zip_sha} != {EXPECTED_ZIP_SHA256}")

    warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    if warehouse_path.exists():
        warehouse_path.unlink()

    con = sqlite3.connect(warehouse_path)
    cur = con.cursor()
    cur.executescript(
        """
        PRAGMA journal_mode=OFF;
        PRAGMA synchronous=OFF;

        CREATE TABLE bronze_station_summary (
            station TEXT PRIMARY KEY,
            zone TEXT NOT NULL,
            total_rows INTEGER NOT NULL,
            missing_pm25 INTEGER NOT NULL,
            negative_pm25 INTEGER NOT NULL,
            red_alert_rows INTEGER NOT NULL,
            mean_pm25 REAL,
            p95_pm25 REAL,
            max_pm25 REAL,
            first_ts TEXT NOT NULL,
            last_ts TEXT NOT NULL
        );

        CREATE TABLE silver_outage_quarantine (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station TEXT NOT NULL,
            zone TEXT NOT NULL,
            ts TEXT NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            hour INTEGER NOT NULL,
            reason TEXT NOT NULL
        );

        CREATE TABLE gold_causal_6h (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station TEXT NOT NULL,
            zone TEXT NOT NULL,
            ts TEXT NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            day INTEGER NOT NULL,
            hour INTEGER NOT NULL,
            split TEXT NOT NULL,
            y_red_t6 INTEGER NOT NULL,
            pm25_t0 REAL NOT NULL,
            pm25_t6 REAL NOT NULL,
            pm10_t0 REAL NOT NULL,
            so2_t0 REAL NOT NULL,
            no2_t0 REAL NOT NULL,
            co_t0 REAL NOT NULL,
            o3_t0 REAL NOT NULL,
            temp_t0 REAL NOT NULL,
            pres_t0 REAL NOT NULL,
            dewp_t0 REAL NOT NULL,
            dewpoint_spread REAL NOT NULL,
            rain_t0 REAL NOT NULL,
            wspm_t0 REAL NOT NULL,
            wd_sin REAL NOT NULL,
            wd_cos REAL NOT NULL,
            hour_sin REAL NOT NULL,
            hour_cos REAL NOT NULL,
            month_sin REAL NOT NULL,
            month_cos REAL NOT NULL,
            pm25_lag6h REAL NOT NULL,
            pm25_lag24h REAL NOT NULL,
            pm25_delta6h REAL NOT NULL,
            pm25_roll6h_mean REAL NOT NULL,
            is_urban INTEGER NOT NULL,
            pm10_t6 REAL NOT NULL,
            co_t6 REAL NOT NULL,
            no2_t6 REAL NOT NULL
        );
        """
    )

    station_summary_rows: list[tuple[Any, ...]] = []
    quarantine_rows: list[tuple[Any, ...]] = []

    gold_num_rows: list[list[float]] = []
    gold_meta_ts: list[str] = []
    gold_meta_station: list[str] = []
    gold_meta_zone: list[str] = []
    gold_meta_split: list[str] = []
    gold_meta_y: list[int] = []
    gold_meta_year: list[int] = []
    gold_meta_month: list[int] = []
    gold_meta_day: list[int] = []
    gold_meta_hour: list[int] = []
    gold_db_batch: list[tuple[Any, ...]] = []

    total_bronze = 0
    total_neg_pm25 = 0
    total_missing_pm25 = 0
    total_red_all = 0
    total_missing_copoll = 0
    by_year: dict[int, int] = {}

    urban_set = set(URBAN_STATIONS)
    suburban_set = set(SUBURBAN_STATIONS)

    with zipfile.ZipFile(zip_path, "r") as outer:
        inner_name = [n for n in outer.namelist() if n.endswith(".zip")][0]
        inner_bytes = outer.read(inner_name)

    with zipfile.ZipFile(io.BytesIO(inner_bytes), "r") as inner:
        csv_names = sorted(n for n in inner.namelist() if n.endswith(".csv"))
        for csv_name in csv_names:
            with inner.open(csv_name, "r") as raw_f:
                text_f = io.TextIOWrapper(raw_f, encoding="utf-8")
                reader = csv.DictReader(text_f)
                rows = list(reader)

            station = rows[0]["station"].strip()
            zone = "urban" if station in urban_set else ("suburban" if station in suburban_set else "unknown")
            is_urban = 1 if zone == "urban" else 0
            n = len(rows)
            total_bronze += n

            # Sort strictly by timestamp tuple (year, month, day, hour)
            rows.sort(key=lambda r: (int(r["year"]), int(r["month"]), int(r["day"]), int(r["hour"])))

            # Parse raw columns to arrays for fast vectorized lag/lead & imputation
            years = np.fromiter((int(r["year"]) for r in rows), dtype=np.int32, count=n)
            months = np.fromiter((int(r["month"]) for r in rows), dtype=np.int32, count=n)
            days = np.fromiter((int(r["day"]) for r in rows), dtype=np.int32, count=n)
            hours = np.fromiter((int(r["hour"]) for r in rows), dtype=np.int32, count=n)

            pm25 = np.fromiter((_parse_float(r["PM2.5"]) for r in rows), dtype=np.float64, count=n)
            pm10 = np.fromiter((_parse_float(r["PM10"]) for r in rows), dtype=np.float64, count=n)
            so2 = np.fromiter((_parse_float(r["SO2"]) for r in rows), dtype=np.float64, count=n)
            no2 = np.fromiter((_parse_float(r["NO2"]) for r in rows), dtype=np.float64, count=n)
            co = np.fromiter((_parse_float(r["CO"]) for r in rows), dtype=np.float64, count=n)
            o3 = np.fromiter((_parse_float(r["O3"]) for r in rows), dtype=np.float64, count=n)
            temp = np.fromiter((_parse_float(r["TEMP"]) for r in rows), dtype=np.float64, count=n)
            pres = np.fromiter((_parse_float(r["PRES"]) for r in rows), dtype=np.float64, count=n)
            dewp = np.fromiter((_parse_float(r["DEWP"]) for r in rows), dtype=np.float64, count=n)
            rain = np.fromiter((_parse_float(r["RAIN"]) for r in rows), dtype=np.float64, count=n)
            wspm = np.fromiter((_parse_float(r["WSPM"]) for r in rows), dtype=np.float64, count=n)

            wd_sin = np.zeros(n, dtype=np.float64)
            wd_cos = np.zeros(n, dtype=np.float64)
            for i, r in enumerate(rows):
                wd = (r["wd"] or "").strip()
                if wd in COMPASS_DEG:
                    rad = math.radians(COMPASS_DEG[wd])
                    wd_sin[i] = math.sin(rad)
                    wd_cos[i] = math.cos(rad)

            for yr in years:
                yi = int(yr)
                by_year[yi] = by_year.get(yi, 0) + 1

            miss_mask = np.isnan(pm25)
            neg_mask = (~miss_mask) & (pm25 < 0.0)
            valid_pm = pm25[~miss_mask]
            n_miss = int(miss_mask.sum())
            n_neg = int(neg_mask.sum())
            n_red = int((valid_pm >= RED_ALERT_THRESHOLD_UG_M3).sum())

            total_missing_pm25 += n_miss
            total_neg_pm25 += n_neg
            total_red_all += n_red

            first_ts = f"{years[0]:04d}-{months[0]:02d}-{days[0]:02d} {hours[0]:02d}:00"
            last_ts = f"{years[-1]:04d}-{months[-1]:02d}-{days[-1]:02d} {hours[-1]:02d}:00"
            station_summary_rows.append(
                (
                    station,
                    zone,
                    n,
                    n_miss,
                    n_neg,
                    n_red,
                    float(np.mean(valid_pm)) if len(valid_pm) else None,
                    float(np.percentile(valid_pm, 95)) if len(valid_pm) else None,
                    float(np.max(valid_pm)) if len(valid_pm) else None,
                    first_ts,
                    last_ts,
                )
            )

            for idx in np.flatnonzero(miss_mask):
                ts = f"{years[idx]:04d}-{months[idx]:02d}-{days[idx]:02d} {hours[idx]:02d}:00"
                quarantine_rows.append(
                    (station, zone, ts, int(years[idx]), int(months[idx]), int(hours[idx]), "missing_pm25")
                )

            # Causal forward-fill ONLY for auxiliary sensor covariates (strictly past values)
            # Train-year medians used only as fallback before first observed reading.
            train_idx = years <= 2015
            for arr in (pm10, so2, no2, co, o3, temp, pres, dewp, rain, wspm):
                valid_tr = arr[train_idx & ~np.isnan(arr)]
                med = float(np.median(valid_tr)) if len(valid_tr) else 0.0
                if math.isnan(arr[0]):
                    arr[0] = med
                for i in range(1, n):
                    if math.isnan(arr[i]):
                        arr[i] = arr[i - 1]
                        if arr is pm10 or arr is co or arr is no2:
                            total_missing_copoll += 1

            # Build causal Gold pairs: index t has observed PM2.5(t), lag6, lag24, rolling6h,
            # and observed target PM2.5(t+6h) with no missing values in PM2.5 endpoints.
            hour_sin = np.sin(2.0 * math.pi * hours / 24.0)
            hour_cos = np.cos(2.0 * math.pi * hours / 24.0)
            month_sin = np.sin(2.0 * math.pi * (months - 1) / 12.0)
            month_cos = np.cos(2.0 * math.pi * (months - 1) / 12.0)
            dewpoint_spread = temp - dewp

            # Precompute simple strictly past rolling mean (t-5 .. t) for valid windows
            valid_idx_start = 24
            valid_idx_end = n - HORIZON_HOURS

            for i in range(valid_idx_start, valid_idx_end):
                p0 = pm25[i]
                p6 = pm25[i + HORIZON_HOURS]
                lag6 = pm25[i - 6]
                lag24 = pm25[i - 24]
                if math.isnan(p0) or math.isnan(p6) or math.isnan(lag6) or math.isnan(lag24):
                    continue
                window = pm25[i - 5 : i + 1]
                valid_w = window[~np.isnan(window)]
                roll6 = float(np.mean(valid_w)) if len(valid_w) else float(p0)

                yr = int(years[i])
                mo = int(months[i])
                dy = int(days[i])
                hr = int(hours[i])
                sp = _split_for_ym(yr, mo)
                y_val = 1 if p6 >= RED_ALERT_THRESHOLD_UG_M3 else 0
                ts = f"{yr:04d}-{mo:02d}-{dy:02d} {hr:02d}:00"
                delta6 = float(p0 - lag6)

                pm10_t6 = float(pm10[i + HORIZON_HOURS])
                co_t6 = float(co[i + HORIZON_HOURS])
                no2_t6 = float(no2[i + HORIZON_HOURS])

                feats = [
                    float(p0),
                    float(pm10[i]),
                    float(so2[i]),
                    float(no2[i]),
                    float(co[i]),
                    float(o3[i]),
                    float(temp[i]),
                    float(pres[i]),
                    float(dewp[i]),
                    float(dewpoint_spread[i]),
                    float(rain[i]),
                    float(wspm[i]),
                    float(wd_sin[i]),
                    float(wd_cos[i]),
                    float(hour_sin[i]),
                    float(hour_cos[i]),
                    float(month_sin[i]),
                    float(month_cos[i]),
                    float(lag6),
                    float(lag24),
                    delta6,
                    roll6,
                    float(is_urban),
                    float(p6),
                    pm10_t6,
                    co_t6,
                    no2_t6,
                ]
                gold_num_rows.append(feats)
                gold_meta_ts.append(ts)
                gold_meta_station.append(station)
                gold_meta_zone.append(zone)
                gold_meta_split.append(sp)
                gold_meta_y.append(y_val)
                gold_meta_year.append(yr)
                gold_meta_month.append(mo)
                gold_meta_day.append(dy)
                gold_meta_hour.append(hr)

                gold_db_batch.append(
                    (
                        station,
                        zone,
                        ts,
                        yr,
                        mo,
                        dy,
                        hr,
                        sp,
                        y_val,
                        float(p0),
                        float(p6),
                        float(pm10[i]),
                        float(so2[i]),
                        float(no2[i]),
                        float(co[i]),
                        float(o3[i]),
                        float(temp[i]),
                        float(pres[i]),
                        float(dewp[i]),
                        float(dewpoint_spread[i]),
                        float(rain[i]),
                        float(wspm[i]),
                        float(wd_sin[i]),
                        float(wd_cos[i]),
                        float(hour_sin[i]),
                        float(hour_cos[i]),
                        float(month_sin[i]),
                        float(month_cos[i]),
                        float(lag6),
                        float(lag24),
                        delta6,
                        roll6,
                        is_urban,
                        pm10_t6,
                        co_t6,
                        no2_t6,
                    )
                )

    cur.executemany(
        """
        INSERT INTO bronze_station_summary VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        station_summary_rows,
    )
    cur.executemany(
        """
        INSERT INTO silver_outage_quarantine (station, zone, ts, year, month, hour, reason)
        VALUES (?,?,?,?,?,?,?)
        """,
        quarantine_rows,
    )
    cur.executemany(
        """
        INSERT INTO gold_causal_6h (
            station, zone, ts, year, month, day, hour, split, y_red_t6,
            pm25_t0, pm25_t6, pm10_t0, so2_t0, no2_t0, co_t0, o3_t0,
            temp_t0, pres_t0, dewp_t0, dewpoint_spread, rain_t0, wspm_t0,
            wd_sin, wd_cos, hour_sin, hour_cos, month_sin, month_cos,
            pm25_lag6h, pm25_lag24h, pm25_delta6h, pm25_roll6h_mean,
            is_urban, pm10_t6, co_t6, no2_t6
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        gold_db_batch,
    )
    con.commit()

    # 8 mandatory SQL integrity assertions
    a1 = cur.execute("SELECT SUM(total_rows) FROM bronze_station_summary").fetchone()[0]
    a2_cnt, a2_min, a2_max = cur.execute(
        "SELECT COUNT(*), MIN(total_rows), MAX(total_rows) FROM bronze_station_summary"
    ).fetchone()
    a3 = cur.execute("SELECT COUNT(*) FROM silver_outage_quarantine").fetchone()[0]
    a4 = cur.execute("SELECT SUM(red_alert_rows) FROM bronze_station_summary").fetchone()[0]
    a5 = cur.execute("SELECT SUM(negative_pm25) FROM bronze_station_summary").fetchone()[0]
    a6 = cur.execute("SELECT COUNT(*) FROM gold_causal_6h").fetchone()[0]
    a7_tr_max = cur.execute("SELECT MAX(ts) FROM gold_causal_6h WHERE split='train'").fetchone()[0]
    a7_cal_min, a7_cal_max = cur.execute(
        "SELECT MIN(ts), MAX(ts) FROM gold_causal_6h WHERE split='cal'"
    ).fetchone()
    a7_te_min = cur.execute("SELECT MIN(ts) FROM gold_causal_6h WHERE split='test'").fetchone()[0]
    a8_urban = cur.execute(
        "SELECT COUNT(*) FROM bronze_station_summary WHERE zone='urban'"
    ).fetchone()[0]
    a8_sub = cur.execute(
        "SELECT COUNT(*) FROM bronze_station_summary WHERE zone='suburban'"
    ).fetchone()[0]
    con.close()

    sql_assertions = [
        {"name": "bronze_total_rows_420768", "value": int(a1), "passed": a1 == 420_768},
        {
            "name": "twelve_stations_35064_each",
            "value": f"{a2_cnt} stations ({a2_min}-{a2_max})",
            "passed": a2_cnt == 12 and a2_min == 35_064 and a2_max == 35_064,
        },
        {"name": "silver_outages_8739", "value": int(a3), "passed": a3 == 8_739},
        {"name": "bronze_red_alerts_63412", "value": int(a4), "passed": a4 == 63_412},
        {"name": "zero_negative_pm25", "value": int(a5), "passed": a5 == 0},
        {"name": "gold_causal_gt_370000", "value": int(a6), "passed": a6 > 370_000},
        {
            "name": "strict_chronological_splits",
            "value": f"tr<={a7_tr_max} < cal({a7_cal_min}..{a7_cal_max}) < te>={a7_te_min}",
            "passed": bool(a7_tr_max < a7_cal_min and a7_cal_max < a7_te_min),
        },
        {
            "name": "zones_8_urban_4_suburban",
            "value": f"{a8_urban}+{a8_sub}={a8_urban + a8_sub}",
            "passed": a8_urban == 8 and a8_sub == 4,
        },
    ]
    failed = [x for x in sql_assertions if not x["passed"]]
    if failed:
        raise AssertionError(f"SQL integrity assertions failed: {failed}")

    mat = np.asarray(gold_num_rows, dtype=np.float32)
    X_clean = mat[:, : len(CLEAN_FEATURES)].copy()
    pm25_t6 = mat[:, len(CLEAN_FEATURES)].astype(np.float64)
    pm10_t6 = mat[:, len(CLEAN_FEATURES) + 1].astype(np.float32)
    co_t6 = mat[:, len(CLEAN_FEATURES) + 2].astype(np.float32)
    no2_t6 = mat[:, len(CLEAN_FEATURES) + 3].astype(np.float32)
    X_leak = np.column_stack([X_clean, pm10_t6, co_t6, no2_t6]).astype(np.float32)

    meteo_idx = [CLEAN_FEATURES.index(c) for c in METEO_ONLY_FEATURES]
    X_meteo = X_clean[:, meteo_idx].copy()

    station_stats = [
        {
            "station": r[0],
            "zone": r[1],
            "total_rows": int(r[2]),
            "missing_pm25": int(r[3]),
            "missing_pct": round(100.0 * r[3] / r[2], 2),
            "red_alert_rows": int(r[5]),
            "red_alert_pct": round(100.0 * r[5] / (r[2] - r[3]), 2),
            "mean_pm25": round(float(r[6]), 2),
            "p95_pm25": round(float(r[7]), 2),
            "max_pm25": round(float(r[8]), 1),
        }
        for r in sorted(station_summary_rows, key=lambda x: x[0])
    ]

    split_arr = np.asarray(gold_meta_split)
    y_arr = np.asarray(gold_meta_y, dtype=np.int32)
    raw_summary = {
        "bronze_rows": int(total_bronze),
        "gold_causal_rows": int(len(y_arr)),
        "quarantined_missing_pm25": int(total_missing_pm25),
        "quarantined_missing_pct": round(100.0 * total_missing_pm25 / total_bronze, 2),
        "negative_pm25_rows": int(total_neg_pm25),
        "bronze_red_alert_rows": int(total_red_all),
        "bronze_red_alert_pct": round(100.0 * total_red_all / (total_bronze - total_missing_pm25), 2),
        "forward_filled_copollutant_cells": int(total_missing_copoll),
        "by_year_bronze": {str(k): int(v) for k, v in sorted(by_year.items())},
        "splits": {
            sp: {
                "rows": int((split_arr == sp).sum()),
                "red_alerts": int(y_arr[split_arr == sp].sum()),
                "prevalence_pct": round(100.0 * float(y_arr[split_arr == sp].mean()), 2),
            }
            for sp in ("train", "cal", "test")
        },
        "stations": station_stats,
        "urban_stations": list(URBAN_STATIONS),
        "suburban_stations": list(SUBURBAN_STATIONS),
        "features_clean": list(CLEAN_FEATURES),
        "features_leak": list(LEAK_FEATURES),
        "features_meteo": list(METEO_ONLY_FEATURES),
        "zip_sha256": zip_sha,
        "zip_bytes": int(zip_bytes),
    }

    return AirQualityArrays(
        X_clean=X_clean,
        X_leak=X_leak,
        X_meteo=X_meteo,
        y=y_arr,
        pm25_t0=X_clean[:, 0].astype(np.float64),
        pm25_t6=pm25_t6,
        pm10_t6=pm10_t6,
        co_t6=co_t6,
        no2_t6=no2_t6,
        year=np.asarray(gold_meta_year, dtype=np.int32),
        month=np.asarray(gold_meta_month, dtype=np.int32),
        day=np.asarray(gold_meta_day, dtype=np.int32),
        hour=np.asarray(gold_meta_hour, dtype=np.int32),
        split=split_arr,
        station=np.asarray(gold_meta_station),
        zone=np.asarray(gold_meta_zone),
        timestamp=np.asarray(gold_meta_ts),
        raw_summary=raw_summary,
        sql_assertions=sql_assertions,
        warehouse_path=warehouse_path,
        zip_sha256=zip_sha,
        zip_bytes=int(zip_bytes),
    )
