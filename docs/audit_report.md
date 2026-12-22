# Informe de auditoría técnica del modelo

**Autora:** Betzabeth Querales
**Revisión:** autocrítica previa a publicación en portafolio
**Fecha:** Marzo 2026

---

## 1. Resumen ejecutivo

El modelo Random Forest entrenado en el notebook principal reporta **1,00 de accuracy** y **1,00 de macro-F1** sobre 109 512 flujos de test. Esta métrica es técnicamente correcta sobre el split ejecutado, pero **no es representativa** de la capacidad de generalización del modelo en producción real, por los motivos que se detallan en este informe.

Publicar el proyecto sin este informe sería deshonesto intelectualmente. Publicarlo con este informe convierte la "debilidad" en un ejercicio de rigor analítico.

## 2. Causas identificadas del 100 %

### 2.1. Duplicación de flujos entre train y test

El dataset CICIDS2017 contiene sesiones de ataque (especialmente PortScan y DDoS) que generan **miles de flujos casi idénticos en milisegundos**. Al aplicar un `train_test_split` aleatorio estratificado, esos flujos cuasi-gemelos quedan distribuidos entre los dos conjuntos, de modo que el modelo se evalúa mayoritariamente sobre datos que **ya ha visto en otra forma**.

Este fenómeno está descrito en:

> Engelen, G., Vanhoef, M., & Rimmer, V. (2021). *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*. IEEE Security & Privacy Workshops.

### 2.2. El feature `Protocol` actúa como atajo

El análisis exploratorio demostró que el 100 % de los ataques observados utilizan TCP. Al incluir `Protocol` como variable, el modelo dispone de una pista casi determinista. No es leakage estricto, pero **simplifica artificialmente el problema**.

### 2.3. Separación natural muy elevada entre clases

Las distribuciones de `Flow Duration` y `Fwd/Bwd Packet Length Mean` difieren varios órdenes de magnitud entre clases. Random Forest con 100 árboles y 438 k muestras memoriza esos límites sin esfuerzo.

## 3. Protocolo de evaluación correctivo

Protocolo propuesto. Los puntos 1, 3, 4 y 5 están implementados (`notebooks/02_model_audit.ipynb` y `src/near_duplicates.py`); el punto 2 no se puede hacer con este archivo:

1. **Deduplicación** antes del split: exacta en las 10 variables del modelo (notebook 02) y aproximada a 3 y 2 cifras significativas (`src/near_duplicates.py`).
2. **No es posible: split temporal o por sesión.** `Timestamp` solo tiene minutos y segundos y las filas no están en orden; y todo el DDoS y todo el Portscan vienen de un solo par de IPs cada uno, así que un split por sesión deja la clase entera en un lado.
3. **Validación cruzada estratificada k=5** como métrica principal.
4. **Baseline de referencia**: `DummyClassifier(strategy="most_frequent")` y `LogisticRegression`.
5. **Métricas por clase**: precision, recall, F1 y matriz de confusión.
6. **Reporte honesto**: si el macro-F1 cae tras la corrección, se publica la caída.

## 4. Próximos pasos

- [x] Ejecutar `02_model_audit.ipynb` con deduplicación exacta, baselines y validación cruzada k=5 (resultados en el README).
- [x] Comparar con regresión logística y un baseline trivial.
- [x] Deduplicación aproximada: macro-F1 0,9986 → 0,9973 (3 cifras) → 0,9921 (2 cifras).
- [x] Origen de cada ataque: DDoS y Portscan vienen de un solo par de IPs cada uno.
- [ ] ~~Split temporal o GroupKFold por sesión~~: no es posible con este archivo (ver punto 2).
- [ ] Reportar F1 por clase en el README (no solo el agregado).
- [ ] Evaluar sobre un dataset distinto (CSE-CIC-IDS2018) para medir transferencia.
