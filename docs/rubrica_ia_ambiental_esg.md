# Rúbrica de Evaluación — IA Ambiental y Gobernanza ESG

| Criterio | Peso | Sobresaliente (9–10) | Aprobado (5–6) | Insuficiente (<5) |
|---|---:|---|---|---|
| **Trazabilidad y ETL** | 25% | Verifica SHA-256, documenta `8,739` huecos reales y pasa `8/8` aserciones SQL sin filas sintéticas. | Carga los CSV correctamente pero sin aserciones ni cuarentena explícita. | Imputa la variable objetivo o mezcla train/test temporalmente. |
| **Detección de fuga** | 20% | Cuantifica con exactitud el sesgo de `pm10_t6, co_t6, no2_t6` frente a un baseline limpio y persistencia. | Menciona la fuga de forma teórica sin medirla en métricas. | Presenta el modelo contaminado como resultado desplegable. |
| **Calibración y conformal** | 20% | Justifica Platt vs PAVA y demuestra la mejora de cobertura minoritaria (`y=1`) con Mondrian HITL. | Reporta solo `ROC-AUC` y añade un breve comentario de calibración. | Ignora calibración probabilística y umbrales operativos. |
| **Equidad y coste ilustrativo** | 20% | Audita las 12 estaciones (`ΔFPR`/`ΔTPR`), mitiga con Equal-FPR y advierte explícitamente que los costes en € son ilustrativos. | Evalúa métricas globales y solo dos zonas agregadas. | Mezcla datos reales con supuestos económicos sin advertencia. |
| **Reproducibilidad y código** | 15% | `pytest` en verde, ledger SHA-256 intacto y demo offline/API funcionando sin rutas absolutas locales. | Script reproducible con ajustes manuales menores. | Resultados copiados a mano sin trazabilidad. |
