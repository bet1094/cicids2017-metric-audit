"""Second audit step: near-duplicates and where each attack comes from.

The first audit (notebooks/02_model_audit.ipynb) removed flows that are identical in the
10 model features plus the label, and got macro-F1 0.9986 in 5-fold CV. This script asks
two more questions:

1. Near-duplicates: how many flows are almost identical (same features when rounded to
   3 or 2 significant figures), and how much does macro-F1 drop when they are removed?
2. Sessions: how many attacker -> victim IP pairs does each attack class have? If a class
   comes from a single pair, a split by session is impossible inside this file.

Usage (from the repository root):
    python src/near_duplicates.py --data data/friday.csv.zip
"""
import argparse

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder

FEATURES = [
    "Flow Duration", "Total Fwd Packet", "Total Bwd packets",
    "Flow Bytes/s", "Flow Packets/s", "Packet Length Mean",
    "Protocol", "Dst Port", "Fwd Packet Length Mean",
    "Bwd Packet Length Mean",
]


def round_sig(col, digits):
    """Round every non-zero value to `digits` significant figures."""
    x = col.astype(float).to_numpy()
    out = x.copy()
    nz = x != 0
    mag = np.floor(np.log10(np.abs(x[nz])))
    factor = 10.0 ** (digits - 1 - mag)
    out[nz] = np.round(x[nz] * factor) / factor
    return out


def cv_macro_f1(data):
    """Same evaluation as notebook 02: default Random Forest, stratified 5-fold CV."""
    X = data[FEATURES]
    y = LabelEncoder().fit_transform(data["Label"])
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    return cross_val_score(rf, X, y, cv=skf, scoring="f1_macro", n_jobs=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/friday.csv.zip")
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    df = df.replace([np.inf, -np.inf], np.nan).fillna(0)

    print("1) Sessions: attacker -> victim IP pairs per class")
    pairs = df.groupby("Label")[["Src IP dec", "Dst IP dec"]].apply(lambda g: len(g.drop_duplicates()))
    for label, n in pairs.items():
        print(f"   {label:<20} {int((df['Label'] == label).sum()):>8,} flows from {n:>6,} IP pairs")

    print("\n2) Near-duplicates and macro-F1 (default Random Forest, stratified 5-fold CV)")
    base = df.drop_duplicates(subset=FEATURES + ["Label"]).reset_index(drop=True)
    versions = {"identical in the 10 features (notebook 02)": base}
    for digits in (3, 2):
        r = base[FEATURES].apply(lambda c: round_sig(c, digits))
        r["Label"] = base["Label"]
        keep = ~r.duplicated()
        versions[f"same at {digits} significant figures"] = base[keep].reset_index(drop=True)

    for name, data in versions.items():
        scores = cv_macro_f1(data)
        counts = data["Label"].value_counts()
        print(f"   {name:<44} {len(data):>8,} flows | macro-F1 {scores.mean():.4f} ± {scores.std():.4f}")
        print("      " + ", ".join(f"{k}: {v:,}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
