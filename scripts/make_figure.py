"""Draw figures/audit_summary.png from the saved outputs of notebooks/02_model_audit.ipynb.

Every number is read from the notebook outputs (cells that print the label counts
before and after deduplication, and the results table). Nothing is typed by hand.

Usage (from the repository root):
    python scripts/make_figure.py
"""
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
NB = ROOT / "notebooks" / "02_model_audit.ipynb"
OUT = ROOT / "figures" / "audit_summary.png"


def outputs(nb):
    for cell in nb["cells"]:
        for o in cell.get("outputs", []):
            yield "".join(o.get("text", "")) + "".join(o.get("data", {}).get("text/plain", ""))


def label_counts(text):
    block = text.split("Label", 1)[1]
    return {m[0].strip(): int(m[1]) for m in re.findall(r"^([A-Za-z][A-Za-z \-]+?)\s+(\d+)$", block, re.M)}


nb = json.loads(NB.read_text(encoding="utf-8"))
before = after = None
results = []
for text in outputs(nb):
    if "Filas iniciales" in text:
        before = label_counts(text)
    elif "Nueva distribución por clase" in text:
        after = label_counts(text)
    elif "Accuracy" in text and "Macro-F1" in text:
        for m in re.findall(r"^\d+\s+(.+?)\s+([\d.]+)\s+([\d.]+)$", text, re.M):
            results.append((m[0].strip(), float(m[1]), float(m[2])))
assert before and after and len(results) == 4, "notebook outputs not found"

INK, MUTED, ACCENT, GRID = "#1a1a1a", "#9a9a9a", "#c0392b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.15, 1]})
fig.patch.set_facecolor("white")

# Left: flows per class before and after removing exact duplicates
classes = sorted(before, key=before.get)
y = range(len(classes))
a1.barh([i + 0.2 for i in y], [before[c] for c in classes], height=0.38, color=MUTED, label="Before")
a1.barh([i - 0.2 for i in y], [after[c] for c in classes], height=0.38, color=INK, label="After removing repeats")
for i, c in enumerate(classes):
    dup = 100 * (before[c] - after[c]) / before[c]
    if dup >= 1:
        a1.text(before[c] + 4000, i + 0.2, f"{dup:.0f} % repeated", va="center", fontsize=10,
                color=ACCENT if dup > 50 else INK, fontweight="bold" if dup > 50 else "normal")
a1.set_yticks(list(y), classes)
a1.set_xlim(0, max(before.values()) * 1.32)
a1.xaxis.set_major_formatter(lambda v, _: f"{v/1000:.0f}k")
tot_b, tot_a = sum(before.values()), sum(after.values())
a1.set_title(f"Flows per class: {tot_b:,} → {tot_a:,} ({100*(tot_b-tot_a)/tot_b:.1f} % removed)",
             loc="left", fontsize=12, fontweight="bold")
a1.legend(frameon=False, loc="lower right", fontsize=10)

# Right: accuracy vs macro-F1 on the deduplicated data
pretty = {"DummyClassifier": "Dummy\n(baseline)", "LogisticRegression": "Logistic\nRegression",
          "RandomForest (default)": "Random Forest\n(default)", "RandomForest (balanced)": "Random Forest\n(balanced)"}
names = [pretty.get(r[0], r[0]) for r in results]
x = range(len(results))
a2.bar([i - 0.2 for i in x], [r[1] for r in results], width=0.38, color=MUTED, label="Accuracy")
a2.bar([i + 0.2 for i in x], [r[2] for r in results], width=0.38, color=INK, label="Macro-F1")
for i, r in enumerate(results):
    a2.text(i + 0.2, r[2] + 0.02, f"{r[2]:.3f}", ha="center", fontsize=10)
a2.set_xticks(list(x), names, fontsize=9.5)
a2.set_ylim(0, 1.12)
a2.set_title("Accuracy flatters a useless baseline;\nmacro-F1 does not", loc="left", fontsize=12, fontweight="bold")
a2.legend(frameon=False, loc="upper left", fontsize=10, ncol=2)

for ax in (a1, a2):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x" if ax is a1 else "y", color=GRID)
    ax.set_axisbelow(True)

fig.suptitle("CICIDS2017: a quarter of the flows repeat the model's features; accuracy still hides the baseline",
             x=0.01, ha="left", fontsize=14, fontweight="bold")
fig.text(0.01, 0.005, "Source: saved outputs of notebooks/02_model_audit.ipynb. Repeated = identical in the 10 model features and the label. Right: stratified 80/20 split of the deduplicated data.",
         fontsize=8.5, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, dpi=150)
print(f"saved {OUT.relative_to(ROOT)}")
