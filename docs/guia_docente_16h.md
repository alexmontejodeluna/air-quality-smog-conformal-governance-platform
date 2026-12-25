# Guía Docente (16 h) — IA Ambiental, Fuga Espaciotemporal y Gobernanza

Pensada para **FP Superior en IA y Big Data** (módulos 5071–5075), másteres de analítica y formación ejecutiva en ESG/IA aplicada.

## Estructura recomendada (4 bloques × 4 h)

| Bloque | Duración | Actividad práctica | Evidencia evaluable |
|---|---:|---|---|
| **1. Ingeniería Medallion & SQL** | 4 h | Verificar SHA-256 de UCI #501, inspeccionar `silver_outage_quarantine` y validar las 8 aserciones SQL en `air_quality_warehouse.sqlite`. | Informe de calidad de sensores y por qué no imputar la variable objetivo `PM2.5(t+6h)`. |
| **2. Fuga de co-contaminantes & backtest** | 4 h | Comparar `same_hour_copollutant_trap` vs `causal_6h_irls_clean` y `causal_6h_gbt_platt`, más el backtest expansivo `2014 → 2015 → 2016–17`. | Tabla comparativa ROC/PR/Brier/ECE explicando la fuga de `pm10_t6, co_t6, no2_t6`. |
| **3. Generalización espacial & conformal** | 4 h | Ejecutar Leave-4-Stations-Out (`8 Urbanas → 4 Suburbanas`) y contrastar cobertura Split Conformal Marginal vs Mondrian (`α = 0.10`). | Recomendación de recalibración local Platt y protocolo de abstención HITL `{0,1}`. |
| **4. Equidad, economía y auditoría** | 4 h | Analizar `ΔFPR`/`ΔTPR` en las 12 estaciones, ajustar el simulador ilustrativo `docs/index.html` y verificar el ledger SHA-256 (`air-ai verify-saved`). | Dictamen ejecutivo de 2 páginas alineado con Directiva (UE) 2024/2881 y OMS AQG. |

## Preguntas de debate en aula
1. ¿Por qué un modelo con `ROC-AUC` altísimo puede ser inútil a las `08:00` para proteger colegios a las `14:00`?
2. ¿Cuándo compensa recalibrar un modelo en una nueva estación suburbana en vez de reentrenar desde cero?
3. Si las estaciones suburbanas presentan menos episodios graves, ¿es justo usar el mismo umbral de alerta que en el centro urbano?
4. ¿Cómo se documenta una tarifa ilustrativa de salud pública sin inducir a error ante dirección o reguladores?
