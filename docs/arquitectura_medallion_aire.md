# Arquitectura Medallion SQLite — Calidad del Aire (UCI #501)

## Flujo Bronze → Silver → Gold

1. **Ingesta verificada:** lectura directa del archivo oficial `beijing_air_quality_uci501.zip` (`8,192,212` bytes, SHA-256 `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4`) sin descompresión manual ni filas sintéticas.
2. **Capa Bronze (`bronze_station_summary`):** resume las **12 estaciones** (`8` urbanas y `4` suburbanas), cada una con exactamente `35,064` registros horarios (`420,768` en total) entre `2013-03-01` y `2017-02-28`.
3. **Capa Silver (`silver_outage_quarantine`):** aísla los **`8,739` huecos reales de `PM2.5` (`2.08%`)** causados por paradas de sensor o mantenimiento. Ningún hueco de la variable objetivo se imputa artificialmente.
4. **Capa Gold (`gold_causal_6h`):** construye ventanas estrictamente causales (`t → t+6h`) con:
   - Retardos: `pm25_lag6h`, `pm25_lag24h`, `pm25_delta6h`, `pm25_roll6h_mean`.
   - Dirección de viento circular (`wd_sin`, `wd_cos`) y diferencial psicrométrico (`dewpoint_spread = TEMP - DEWP`).
   - Partición cronológica fija: `train <= 2015`, `cal = 2016 H1`, `test = 2016 H2 + 2017`.
   - Las columnas futuras `pm10_t6, co_t6, no2_t6` se guardan **exclusivamente** para el experimento didáctico de fuga de co-contaminantes.

## 8 Aserciones SQL automáticas

El pipeline bloquea cualquier ejecución si falla una sola comprobación:
- Total Bronze exacto (`420,768`).
- `12` estaciones con `35,064` horas cada una.
- Cuarentena Silver exacta (`8,739` ausentes de `PM2.5`).
- Alertas Rojas totales Bronze (`63,412` con `PM2.5 >= 150 µg/m³`).
- `0` concentraciones negativas.
- Más de `370,000` filas Gold causales válidas.
- Separación cronológica estricta `max(train) < min(cal) <= max(cal) < min(test)`.
- Zonificación íntegra `8 + 4 = 12`.
