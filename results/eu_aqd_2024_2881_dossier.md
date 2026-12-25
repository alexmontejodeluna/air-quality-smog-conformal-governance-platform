# Dossier de Gobernanza IA Ambiental — Directiva (UE) 2024/2881 y OMS (AQG)

- **Plataforma:** `air-quality-smog-conformal-governance-platform` v1.0.0
- **Autor:** Alejandro Montejo de Luna
- **Dataset real:** UCI #501 Beijing Multi-Site Air Quality (`DOI: 10.24432/C5RK5G`, **420,768** observaciones horarias reales, **0 filas sintéticas**)
- **SHA-256 verificado:** `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4`
- **Ledger criptográfico:** `67` eventos SHA-256 encadenados (`valid=True`)

## 1. Integridad de datos (Medallion SQLite)

- **Bronze:** `420,768` filas (`12` estaciones × `35,064` h, `2013-03-01` → `2017-02-28`).
- **Silver (cuarentena real):** `8,739` huecos de `PM2.5` (`2.08%`).
- **Gold causal (`t+6h`):** `396,095` ventanas sin fuga temporal (`train <= 2015`, `cal = 2016 H1`, `test = 2016 H2 + 2017`).
- **Alertas Rojas totales (`PM2.5 >= 150 µg/m³`):** `63,412` (`15.39%`).

## 2. Auditoría de fuga de co-contaminantes y rendimiento causal

| Modelo | ROC-AUC | PR-AUC | Brier | ECE |
|---|---:|---:|---:|---:|
| Trampa co-contaminantes (`t+6h` leak) | 0.9908 | 0.9612 | 0.0271 | 0.0098 |
| Persistencia `PM2.5(t0)` | 0.9259 | 0.7418 | 0.0789 | 0.0729 |
| IRLS causal limpio (`t+6h`) | 0.9343 | 0.7633 | 0.0726 | 0.0327 |
| **GBT causal limpio + Platt (`t+6h`)** | **0.9407** | **0.7736** | **0.0671** | **0.0135** |

Inflación espuria por incluir `pm10_t6, co_t6, no2_t6`: **+0.0565 ROC-AUC** / **+0.1979 PR-AUC** respecto al IRLS causal limpio.

## 3. Garantías conformales (α = 0.10, objetivo 90%)

- **Split conformal marginal:** cobertura `y=0` = `92.18%`, cobertura `y=1` = `48.40%`, abstención HITL = `0.00%`.
- **Mondrian (condicional por clase):** cobertura `y=0` = `85.61%`, cobertura `y=1` = `92.95%`, abstención HITL = `7.38%`.

## 4. Generalización espacial (Leave-4-Stations-Out: 8 Urban → 4 Suburban)

- **Test Urbano (in-domain):** ROC-AUC `0.9381`, ECE `0.0185`.
- **Test Suburbano (sin recalibración):** ROC-AUC `0.9447`, ECE `0.0165`.
- **Test Suburbano (+ Platt local):** ROC-AUC `0.9447`, ECE `0.0075` (cambio ECE `54.5%`).

## 5. Equidad espacial (12 estaciones)

- **Umbral global (`0.25`):** `ΔFPR = 4.45 pp` (`PASS`), `ΔTPR = 7.46 pp`.
- **Mitigación Equal-FPR:** `ΔFPR = 2.18 pp` (`PASS`), `ΔTPR = 10.58 pp`.

## 6. Simulación económica ilustrativa (supervisión humana HITL)

> *Aviso honesto:* Tarifas operativas ilustrativas alineadas con la filosofia preventiva de la Directiva (UE) 2024/2881 y las guias OMS AQG; no representan liquidaciones oficiales.

| Política | Coste total (€) | Captura (%) | HITL (%) | Ahorro vs sin alerta |
|---|---:|---:|---:|---:|
| Sin alerta temprana | €13,383,600 | 0.00% | 0.00% | 0.00% |
| Mitigar siempre (100%) | €7,645,260 | 100.00% | 0.00% | 42.88% |
| Persistencia `PM2.5(t0)` | €4,361,760 | 70.89% | 0.00% | 67.41% |
| GBT umbral fijo `0.50` | €4,765,420 | 66.77% | 0.00% | 64.39% |
| GBT Bayes óptimo | €2,560,340 | 91.07% | 0.00% | 80.87% |
| **Mondrian + HITL** | €2,487,547 | 91.46% | 7.38% | 81.41% |

## 7. Limitaciones y gobierno responsable

1. Los datos pertenecen a la red histórica de Pekín (2013–2017); cualquier despliegue europeo requiere recalibración local y validación bajo la norma EN 12341 / Directiva (UE) 2024/2881.
2. El pronóstico `t+6h` excluye predicciones meteorológicas numéricas externas (NWP); incorporar vientos previstos reduciría falsas alarmas ante frentes de dispersión.
3. Las alertas automáticas nunca sustituyen al técnico de guardia en episodios de incertidumbre conformal (`{0, 1}`).
