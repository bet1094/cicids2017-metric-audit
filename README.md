# Auditoría de una métrica inflada: Random Forest sobre CICIDS2017

> Proyecto académico · Máster en Data Analytics · **VIU – Universidad Internacional de Valencia** · Asignatura: *Gestión de Información Masiva* · Marzo 2026

Un Random Forest para detectar intrusiones en tráfico de red (**CICIDS2017**) daba **100 % de accuracy**. Este repositorio documenta por qué esa cifra no es fiable y cuánto queda tras corregir la evaluación.

> **Qué es y qué no es.** CICIDS2017 es tráfico de red IT de laboratorio, no datos OT/SCADA. La arquitectura Lambda (Kafka, Spark, HDFS) es una **propuesta en papel**: no hay nada implementado. Las menciones a NIS2 son el contexto del trabajo del máster, no un sistema de cumplimiento.

---

## Tabla de contenido

1. [Contexto y motivación](#contexto-y-motivación)
2. [Datos](#datos)
3. [Arquitectura propuesta](#arquitectura-propuesta)
4. [Hallazgos del EDA](#hallazgos-del-eda)
5. [Modelo y resultados](#modelo-y-resultados)
6. [Limitaciones y trabajo futuro](#limitaciones-y-trabajo-futuro)
7. [Cómo reproducirlo](#cómo-reproducirlo)
8. [Referencias](#referencias)

---

## Contexto y motivación

El trabajo del máster partía de este contexto: las redes de infraestructuras críticas — plantas energéticas, fábricas, servicios esenciales — son atacadas de forma continua. La **Directiva NIS2** (UE 2022/2555, en vigor desde octubre de 2024) obliga a las empresas afectadas a:

- Detectar y clasificar incidentes en tiempo real.
- Notificar a las autoridades competentes en < 24 h.
- Mantener trazabilidad completa de cada incidente.

El trabajo **propone** (no implementa) un pipeline para detectar tráfico malicioso, clasificar su severidad y generar ese registro. Lo que sí está hecho y medido es el modelo y su auditoría.

---

## Datos

- **Dataset:** CICIDS2017 (Canadian Institute for Cybersecurity, Universidad de New Brunswick).
- **Archivo usado:** `friday.csv.zip` (54,4 MB).
- **Registros:** 547 557 flujos de red.
- **Variables:** 89 columnas (62 enteras · 25 decimales · 2 texto).
- **Nulos:** 0.
- **Distribución de la variable `Label`:**

| Clase | Flujos | % |
|---|---:|---:|
| BENIGN | 288 544 | 52,7 % |
| Portscan | 159 066 | 29,1 % |
| DDoS | 95 144 | 17,4 % |
| Botnet - Attempted | 4 067 | 0,7 % |
| Botnet | 736 | 0,1 % |

Fuente pública: <https://www.kaggle.com/datasets/bertvankeulen/cicids-2017>.

---

## Arquitectura propuesta (no implementada)

Arquitectura **Lambda** con capas de ingesta, almacenamiento, procesamiento batch/speed y consumo. Es un diseño en papel: el repositorio no contiene código de Kafka, Spark ni HDFS.

```
┌──────────┐   ┌──────────┐   ┌────────────────────┐   ┌──────────────┐
│ Ingesta  │──▶│ Almacén  │──▶│ Procesamiento       │──▶│ Consumo      │
│ Kafka    │   │ HDFS /S3 │   │ Spark Batch + Speed │   │ API / SOC UI │
│ SIEM/IDS │   │ Hive     │   │ Random Forest (ML)  │   │ Alertas NIS2 │
└──────────┘   └──────────┘   └────────────────────┘   └──────────────┘
```

**Marco normativo de referencia del diseño:** NIS2, ISO/IEC 27001, IEC 62443, GDPR. El proyecto no verifica el cumplimiento de ninguna.

---

## Hallazgos del EDA

1. **47,3 % del tráfico es malicioso** — la red simulada opera bajo ataque sostenido.
2. **Los ataques usan TCP; el tráfico legítimo predomina en UDP** — primer filtro barato.
3. **95 % de los ataques apuntan al puerto 80 (HTTP)** — alerta crítica si > 1 000 conexiones/minuto.
4. **La duración del flujo discrimina la clase**: BENIGN ≈ 15,3 s, DDoS ≈ 6,8 s, Portscan ≈ 0 s, Botnet ≈ 0,1 s (T-test de Welch, *p* ≈ 0, 95 % de confianza).

---

## Modelo y resultados

- **Algoritmo:** Random Forest (scikit-learn, 100 árboles, `random_state=42`).
- **Features (10):** `Flow Duration`, `Total Fwd/Bwd Packets`, `Flow Bytes/s`, `Flow Packets/s`, `Packet Length Mean`, `Protocol`, `Dst Port`, `Fwd/Bwd Packet Length Mean`.

### Resultado del notebook principal

El notebook `01_cicids2017_lambda_nis2.ipynb` aplica un `train_test_split` aleatorio 80/20 y reporta **accuracy 1,00 / macro-F1 1,00**. Esa cifra **no es representativa** y se acompaña de un análisis crítico documentado en `notebooks/02_model_audit.ipynb` y en `docs/audit_report.md`.

### Por qué el 100 % es engañoso

CICIDS2017 presenta un sesgo documentado (Engelen, Vanhoef & Rimmer, 2021): un único ataque genera miles de flujos casi idénticos en ventanas de milisegundos. Un split aleatorio reparte flujos cuasi-duplicados entre train y test, inflando la métrica artificialmente.

### Resultados reales tras auditoría

Tras aplicar **deduplicación exacta**, **baselines comparativos** y **validación cruzada estratificada k=5** sobre el dataset deduplicado:

| Modelo | Accuracy | Macro-F1 |
|---|---:|---:|
| DummyClassifier (baseline) | 0,6039 | 0,1506 |
| LogisticRegression | 0,9649 | 0,6816 |
| RandomForest (default) | 0,9993 | 0,9969 |
| **RandomForest (balanced)** | **0,9993** | **0,9975** |

**Validación cruzada k=5 (RandomForest balanced):**
macro-F1 = **0,9986 ± 0,0007** (folds: 0,9974 · 0,9994 · 0,9987 · 0,9993 · 0,9981)

**Impacto de la deduplicación:** el dataset pasa de **547.557 a 411.103 flujos (24,9 % de duplicados eliminados)**, lo que prueba que uno de cada cuatro flujos era redundante.

**Lectura final:** el modelo no estaba "equivocado", estaba **optimistamente evaluado**. La deduplicación exacta elimina una parte del problema, pero la validación sigue siendo aleatoria: los flujos casi idénticos (no exactos) de una misma sesión de ataque pueden seguir cayendo en train y en test. El 0,9986 es, por tanto, una **cota superior**. La prueba que falta es un split temporal o por sesión.

Detalle completo: `notebooks/02_model_audit.ipynb` · análisis técnico: `docs/audit_report.md`.

---

## Limitaciones y trabajo futuro

| Limitación | Por qué importa | Trabajo futuro |
|---|---|---|
| Dataset estático de 2017 | Ataques han evolucionado | Evaluar sobre CSE-CIC-IDS2018 y UNSW-NB15 |
| 100 % accuracy inflado por duplicados | Métrica no refleja generalización | Dedup + group-based split por `Timestamp` |
| Desbalance Botnet (0,1 %) | Accuracy engaña, F1 por clase es clave | SMOTE, `class_weight="balanced"`, focal loss |
| Sin medición real de latencia | Los tiempos del notebook 01 son supuestos, no medidos | Medir solo si se implementa el pipeline |
| Validación aún aleatoria | El 0,9986 puede seguir inflado por cuasi-duplicados | Split temporal o GroupKFold por sesión |
| Sin detección de anomalías | Zero-days no vistos escapan al supervisado | Isolation Forest / Autoencoder |

---

## Cómo reproducirlo

```bash
# 1) Clonar
git clone https://github.com/bet1094/cicids2017-metric-audit.git
cd cicids2017-metric-audit

# 2) Entorno
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt

# 3) Descargar el dataset de Kaggle (requiere credenciales)
kaggle datasets download -d bertvankeulen/cicids-2017 -p data/
# Del archivo descargado se usa friday.csv: guardarlo como data/friday.csv.zip

# 4a) Auditoría como script (deduplicación, baselines, validación cruzada k=5)
python src/model_audit.py --data data/friday.csv.zip

# 4b) O la misma auditoría como notebook
jupyter lab notebooks/02_model_audit.ipynb
```

> Los notebooks funcionan en local y en Google Colab (en Colab, subir el archivo a `/content/`).
> `notebooks/01_cicids2017_lambda_nis2.ipynb` es el notebook original del máster y solo corre en Colab.

### Archivos

```
notebooks/01_cicids2017_lambda_nis2.ipynb  notebook original del máster (con nota de revisión al inicio)
notebooks/02_model_audit.ipynb             auditoría: deduplicación, baselines, validación cruzada
src/model_audit.py                         la misma auditoría como script
docs/audit_report.md                       por qué el 100 % no es fiable y qué falta comprobar
requirements.txt                           dependencias de Python
```

---

## Referencias

- Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*. ICISSP.
- Engelen, G., Vanhoef, M., & Rimmer, V. (2021). *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*. IEEE S&P Workshops.
- Directiva (UE) 2022/2555 (NIS2) — Parlamento Europeo y Consejo.
- IEC 62443 — *Industrial communication networks – IT security*.

---

## Autora

**Betzabeth Querales** · Data Quality / Validación de datos · Máster en Data Analytics (VIU) · [LinkedIn](https://www.linkedin.com/in/betzabeth-querales)

## Licencia

Este repositorio se publica bajo licencia MIT (ver `LICENSE`). El dataset CICIDS2017 se distribuye bajo los términos de su propia licencia en Kaggle / UNB.
