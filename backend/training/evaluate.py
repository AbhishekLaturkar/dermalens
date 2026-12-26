import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             classification_report, confusion_matrix)

CLASSES = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]

df = pd.read_csv("data/metadata.csv")
for col in ["itch", "grew", "hurt", "changed", "bleed", "elevation"]:
    df[col] = df[col].astype(str).str.upper().map({"TRUE": 1, "FALSE": 0}).fillna(-1)

split = json.loads(Path("models/split.json").read_text())
test = df[df.patient_id.isin(split["test"])].reset_index(drop=True)

def score(truth, probs):
    pred = [CLASSES[i] for i in probs.argmax(axis=1)]
    report = classification_report(truth, pred, labels=CLASSES,
                                   output_dict=True, zero_division=0)
    return {
        "samples": len(truth),
        "accuracy": accuracy_score(truth, pred),
        "balanced_accuracy": balanced_accuracy_score(truth, pred),
        "classes": {c: report[c] for c in CLASSES},
        "matrix": confusion_matrix(truth, pred, labels=CLASSES).tolist(),
    }

saved = joblib.load("models/clinical_model.joblib")
model = saved["model"]
X = pd.get_dummies(test, columns=["region"], dtype=int).reindex(columns=saved["columns"], fill_value=0)
clinical = pd.DataFrame(model.predict_proba(X), columns=model.classes_).reindex(columns=CLASSES, fill_value=0).values
results = {"Patient-data model": score(test.diagnostic, clinical)}

# Photo model results were calculated on Kaggle, where all the photos are
saved_photo = Path("models/photo_metrics.json")
if saved_photo.exists():
    results["Photo model"] = json.loads(saved_photo.read_text())

Path("models/metrics.json").write_text(json.dumps(results))
print("Saved models/metrics.json:", ", ".join(results))