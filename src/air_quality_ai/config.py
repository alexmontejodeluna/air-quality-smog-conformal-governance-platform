"""Core constants, paths, and domain parameters for air_quality_ai."""

from __future__ import annotations

from pathlib import Path

RAW_ZIP_NAME = "beijing_air_quality_uci501.zip"
EXPECTED_ZIP_SHA256 = "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
EXPECTED_ZIP_BYTES = 8_192_212
DATASET_DOI = "10.24432/C5RK5G"
DATASET_NAME = "UCI #501 Beijing Multi-Site Air Quality"

RESULTS_DIR = Path("results")
ASSETS_DIR = Path("assets")
DOCS_DIR = Path("docs")
DATA_RAW_DIR = Path("data/raw")
WAREHOUSE_FILENAME = "air_quality_warehouse.sqlite"
LEDGER_FILENAME = "audit_ledger.sqlite"
METRICS_FILENAME = "metrics.json"
DOSSIER_FILENAME = "eu_aqd_2024_2881_dossier.md"
STUDIO_FILENAME = "index.html"

RED_ALERT_THRESHOLD_UG_M3 = 150.0
SEVERE_SMOG_THRESHOLD_UG_M3 = 250.0
HORIZON_HOURS = 6
CONFORMAL_ALPHA = 0.10

# Illustrative operational health-economics parameters aligned with preventive
# EU Air Quality Directive (EU) 2024/2881 & WHO AQG planning principles.
FN_EXPOSURE_COST_EUR_PER_H = 1200.0
FP_MITIGATION_COST_EUR_PER_H = 140.0
HITL_REVIEW_COST_EUR_PER_H = 25.0
HITL_CATCH_RATE = 0.65
HITL_FP_CONFIRM_RATE = 0.20

URBAN_STATIONS = (
    "Aotizhongxin",
    "Dongsi",
    "Guanyuan",
    "Gucheng",
    "Nongzhanguan",
    "Tiantan",
    "Wanliu",
    "Wanshouxigong",
)
SUBURBAN_STATIONS = (
    "Changping",
    "Dingling",
    "Huairou",
    "Shunyi",
)
ALL_STATIONS = URBAN_STATIONS + SUBURBAN_STATIONS

# Ordered feature schema used strictly for causal t+6h forecasting.
CLEAN_FEATURES = (
    "pm25_t0",
    "pm10_t0",
    "so2_t0",
    "no2_t0",
    "co_t0",
    "o3_t0",
    "temp_t0",
    "pres_t0",
    "dewp_t0",
    "dewpoint_spread",
    "rain_t0",
    "wspm_t0",
    "wd_sin",
    "wd_cos",
    "hour_sin",
    "hour_cos",
    "month_sin",
    "month_cos",
    "pm25_lag6h",
    "pm25_lag24h",
    "pm25_delta6h",
    "pm25_roll6h_mean",
    "is_urban",
)

CLEAN_LABELS_ES = (
    "PM2.5 actual (t0)",
    "PM10 actual (t0)",
    "SO2 actual (t0)",
    "NO2 actual (t0)",
    "CO actual (t0)",
    "O3 actual (t0)",
    "Temperatura (t0)",
    "Presion atmosf. (t0)",
    "Punto rocio (t0)",
    "Diferencial T-Td",
    "Lluvia horaria (t0)",
    "Viento WSPM (t0)",
    "Direccion viento sin",
    "Direccion viento cos",
    "Hora ciclo sin",
    "Hora ciclo cos",
    "Mes ciclo sin",
    "Mes ciclo cos",
    "PM2.5 lag 6h",
    "PM2.5 lag 24h",
    "Cambio PM2.5 6h",
    "Media movil PM2.5 6h",
    "Estacion urbana (0/1)",
)

# Meteorology-only features (no pollutant readings) for sensor-failure fallback.
METEO_ONLY_FEATURES = (
    "temp_t0",
    "pres_t0",
    "dewp_t0",
    "dewpoint_spread",
    "rain_t0",
    "wspm_t0",
    "wd_sin",
    "wd_cos",
    "hour_sin",
    "hour_cos",
    "month_sin",
    "month_cos",
    "is_urban",
)

# Same-hour co-pollutant leakage trap (ONLY used to demonstrate target leakage).
LEAK_FEATURES = CLEAN_FEATURES + ("pm10_t6", "co_t6", "no2_t6")

COMPASS_DEG = {
    "N": 0.0,
    "NNE": 22.5,
    "NE": 45.0,
    "ENE": 67.5,
    "E": 90.0,
    "ESE": 112.5,
    "SE": 135.0,
    "SSE": 157.5,
    "S": 180.0,
    "SSW": 202.5,
    "SW": 225.0,
    "WSW": 247.5,
    "W": 270.0,
    "WNW": 292.5,
    "NW": 315.0,
    "NNW": 337.5,
}
