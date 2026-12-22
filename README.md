# Auditing an inflated metric: Random Forest on CICIDS2017

*Where data and metrics mislead: here, a model that scored 100 % accuracy.*

![Flows per class before and after removing repeated flows, and accuracy vs macro-F1 per model](figures/audit_summary.png)

**Question.** An intrusion-detection model trained on CICIDS2017 network traffic scored
100 % accuracy. Can that number be trusted?

**Result.** Not as a measure of detecting new attacks. 24.9 % of the flows repeat the same model
features (547,557 → 411,103), but removing them, and even removing near-duplicates, barely moves
macro-F1 (0.9986 → 0.9921). The real limit is elsewhere: all DDoS and all Portscan flows come
from a single attacker → victim pair each. The model learns those two machines, and no split
inside this file can test it on others.

**What is not here.** No OT/SCADA data. The Lambda architecture (Kafka, Spark) is only a proposal.

**How.** Python, scikit-learn. To reproduce: `python src/model_audit.py --data data/friday.csv.zip`,
then `python src/near_duplicates.py --data data/friday.csv.zip`.

*Master's course project (VIU, March 2026), audited in December 2026. Full version in Spanish below.*

---

# Versión en español

*Dónde engañan los datos y las métricas: aquí, un modelo con 100 % de accuracy.*

Proyecto de la asignatura *Gestión de Información Masiva* del Máster en Data Analytics (VIU), marzo 2026.
Auditado y corregido en diciembre de 2026.

> **Qué es y qué no es.** CICIDS2017 es tráfico de red IT de laboratorio, no datos OT/SCADA.
> La arquitectura Lambda (Kafka, Spark, HDFS) es una **propuesta en papel**: no hay nada implementado.
> Las menciones a NIS2 son el contexto del trabajo del máster, no un sistema de cumplimiento.

## Pregunta de negocio

Un Random Forest para detectar intrusiones en tráfico de red daba **100 % de accuracy**.
Antes de confiar en un modelo así hay que preguntar: ¿esa cifra mide lo que el modelo hará
con tráfico nuevo, o un defecto de la evaluación?

## Resultado

- **El 100 % no mide si el modelo detectaría ataques nuevos.** Hay dos motivos, y el segundo pesa mucho más:
  1. El 24,9 % de los flujos repiten exactamente las 10 variables del modelo (de 547.557 a 411.103).
     Con un split aleatorio, copias caen en entrenamiento y en prueba.
  2. Todo el DDoS sale de **un solo par atacante → víctima**, y todo el Portscan también.
     El modelo aprende a reconocer esas dos máquinas.
- **Tras deduplicar y comparar con baselines** (partición estratificada 80/20 sobre los datos deduplicados):

| Modelo | Accuracy | Macro-F1 |
|---|---:|---:|
| DummyClassifier (baseline) | 0,6039 | 0,1506 |
| LogisticRegression | 0,9649 | 0,6816 |
| RandomForest (default) | 0,9993 | 0,9969 |
| **RandomForest (balanced)** | **0,9993** | **0,9975** |

  Random Forest por defecto en validación cruzada estratificada k=5: macro-F1 **0,9986 ± 0,0007**
  (pliegues: 0,9974 · 0,9994 · 0,9987 · 0,9993 · 0,9981).
- **Quitar también los casi duplicados apenas cambia la cifra** ([`src/near_duplicates.py`](src/near_duplicates.py)):

| Datos | Flujos | Macro-F1 (validación cruzada k=5) |
|---|---:|---:|
| Iguales en las 10 variables (notebook 02) | 411.103 | 0,9986 ± 0,0007 |
| Iguales a 3 cifras significativas | 282.156 | 0,9973 ± 0,0011 |
| Iguales a 2 cifras significativas | 182.926 | 0,9921 ± 0,0062 |

  Los duplicados no explican la cifra alta. La explica que cada ataque venga de una sola máquina.
- **No se puede corregir dentro de este archivo.** Un split temporal no es posible: la columna
  `Timestamp` solo tiene minutos y segundos, y las filas no están en orden. Un split por sesión
  tampoco: con un solo par de IPs, toda la clase DDoS (o Portscan) caería en un lado. La única
  prueba real es evaluar el modelo con otro dataset.

## Cómo lo hice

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

**Modelo.** Random Forest (scikit-learn, 100 árboles, `random_state=42`).
- **Features (10):** `Flow Duration`, `Total Fwd/Bwd Packets`, `Flow Bytes/s`, `Flow Packets/s`, `Packet Length Mean`, `Protocol`, `Dst Port`, `Fwd/Bwd Packet Length Mean`.

**Auditoría** (`notebooks/02_model_audit.ipynb` y `src/model_audit.py`):
deduplicación exacta, baselines (DummyClassifier y regresión logística) evaluados en una partición
estratificada 80/20, y validación cruzada estratificada k=5 del Random Forest, todo sobre los datos deduplicados.

## Calidad del dato: qué se comprobó

**Por qué el 100 % engaña.** CICIDS2017 presenta un sesgo documentado (Engelen, Vanhoef & Rimmer, 2021): un único ataque genera miles de flujos casi idénticos en ventanas de milisegundos. Un split aleatorio reparte flujos cuasi-duplicados entre train y test, inflando la métrica artificialmente.

- **Duplicados en las variables del modelo:** 136.454 flujos (24,9 %) repiten exactamente las 10 variables
  y la etiqueta de otro flujo. Se eliminan antes de evaluar. Comparando la fila entera, solo hay 2
  duplicados: los flujos se distinguen en columnas que el modelo no usa (IPs, puertos de origen, hora).
  No se reparten por igual:

| Clase | Antes | Después | Duplicados |
|---|---:|---:|---:|
| BENIGN | 288.544 | 248.251 | 14 % |
| Portscan | 159.066 | 66.570 | 58 % |
| DDoS | 95.144 | 94.770 | 0,4 % |
| Botnet - Attempted | 4.067 | 776 | 81 % |
| Botnet | 736 | 736 | 0 % |

  Más de la mitad de los escaneos de puertos y 4 de cada 5 intentos de botnet eran copias.
- **Origen de cada ataque** (pares de IP atacante → víctima):

| Clase | Flujos | Pares de IP |
|---|---:|---:|
| BENIGN | 288.544 | 17.725 |
| Portscan | 159.066 | 1 |
| DDoS | 95.144 | 1 |
| Botnet - Attempted | 4.067 | 5 |
| Botnet | 736 | 5 |

- **Baselines:** un clasificador que siempre predice la clase mayoritaria ya tiene 0,60 de accuracy,
  pero 0,15 de macro-F1. Por eso el resultado se da en macro-F1 y no en accuracy.
- **Afirmaciones del notebook original revisadas:** el notebook 01 empieza con una nota que enumera
  lo que su texto afirma y el código no hace (datos OT, Kafka/Spark, latencias, NIS2).
  Detalle en [`docs/audit_report.md`](docs/audit_report.md).

## Limitaciones

| Limitación | Por qué importa | Trabajo futuro |
|---|---|---|
| Dataset estático de 2017 | Ataques han evolucionado | Evaluar sobre CSE-CIC-IDS2018 y UNSW-NB15 |
| Cada ataque viene de una sola máquina | La métrica mide reconocer esas máquinas, no detectar ataques nuevos | Evaluar el modelo entrenado aquí con otro dataset |
| Desbalance Botnet (0,1 %) | Accuracy engaña, F1 por clase es clave | SMOTE, `class_weight="balanced"`, focal loss |
| Sin medición real de latencia | Los tiempos del notebook 01 son supuestos, no medidos | Medir solo si se implementa el pipeline |
| Split temporal y por sesión imposibles en este archivo | Sin hora completa ni varias sesiones por ataque | Usar un dataset con marcas de tiempo completas |
| Sin detección de anomalías | Zero-days no vistos escapan al supervisado | Isolation Forest / Autoencoder |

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

# 5) Segundo paso: casi duplicados y origen de cada ataque (unos 3 minutos)
python src/near_duplicates.py --data data/friday.csv.zip
```

> **Comprobado (2026-12-22)** con `friday.csv` de Kaggle (versión 2 del dataset): 547.557 flujos;
> `near_duplicates.py` reproduce el 0,9986 ± 0,0007 del notebook 02.

> Los notebooks funcionan en local y en Google Colab (en Colab, subir el archivo a `/content/`).
> `notebooks/01_cicids2017_lambda_nis2.ipynb` es el notebook original del máster y solo corre en Colab.

## Archivos

```
notebooks/01_cicids2017_lambda_nis2.ipynb  notebook original del máster (con nota de revisión al inicio)
notebooks/02_model_audit.ipynb             auditoría: deduplicación, baselines, validación cruzada
src/model_audit.py                         la misma auditoría como script
src/near_duplicates.py                     segundo paso: casi duplicados y origen de cada ataque
docs/audit_report.md                       por qué el 100 % no es fiable y qué falta comprobar
scripts/make_figure.py                     dibuja figures/audit_summary.png desde las salidas del notebook 02
figures/audit_summary.png                  gráfico resumen del README
requirements.txt                           dependencias de Python
```

## Referencias

- Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*. ICISSP.
- Engelen, G., Vanhoef, M., & Rimmer, V. (2021). *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*. IEEE S&P Workshops.
- Directiva (UE) 2022/2555 (NIS2) — Parlamento Europeo y Consejo.
- IEC 62443 — *Industrial communication networks – IT security*.

## Autora

Betzabeth Querales · Data Quality / Validación de datos · Máster en Data Analytics (VIU) · [LinkedIn](https://www.linkedin.com/in/betzabeth-querales)

## Licencia

Este repositorio se publica bajo licencia MIT (ver `LICENSE`). El dataset CICIDS2017 se distribuye bajo los términos de su propia licencia en Kaggle / UNB.
