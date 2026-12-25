# Fuente de datos (UCI #501 — Beijing Multi-Site Air Quality)

- **Archivo local:** `data/raw/beijing_air_quality_uci501.zip` (`8,192,212` bytes)
- **SHA-256 verificado:** `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4`
- **DOI:** `10.24432/C5RK5G` (CC BY 4.0)
- **URL oficial:** https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data
- **Referencia:** Zhang, S., Guo, B., Dong, A., He, J., Xu, Z., & Chen, S. X. (2017). Cautionary tales on air-quality improvement in Beijing. *Proceedings of the Royal Society A*, 473(2205), 20170457.
- **Volumen real:** `420,768` observaciones horarias reales (`12` estaciones × `35,064` horas, `2013-03-01` → `2017-02-28`). **0 filas sintéticas.**
- **Zonificación:** `8` estaciones urbanas (`Aotizhongxin`, `Dongsi`, `Guanyuan`, `Gucheng`, `Nongzhanguan`, `Tiantan`, `Wanliu`, `Wanshouxigong`) y `4` suburbanas/rurales (`Changping`, `Dingling`, `Huairou`, `Shunyi`).
- **Objetivo causal (`t+6h`):** Alerta Roja de material particulado fino `PM2.5(t+6h) >= 150.0 µg/m³` (umbral operativo de episodio grave).
- **Cuarentena real:** `8,739` lecturas con `PM2.5` ausente (`2.08%`) se auditan en `silver_outage_quarantine`.
- **Nota de honestidad:** Las tarifas económicas (`€1,200/h` exposición FN, `€140/h` mitigación FP, `€25/h` revisión Duty Officer HITL) son **parámetros operativos ilustrativos** alineados con la filosofía preventiva de la Directiva Europea de Calidad del Aire **(UE) 2024/2881** y las guías OMS (AQG); no representan liquidaciones oficiales.
