# Train the patient-data model, same split
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import GroupShuffleSplit

df = pd.read_csv("data/metadata.csv")

# Yes/no answers become 1 / 0, unknown becomes -1
symptoms = ["itch", "grew", "hurt", "changed", "bleed", "elevation"]
for col in symptoms:
    df[col] = df[col].astype(str).str.upper().map({"TRUE": 1, "FALSE": 0}).fillna(-1)

X = pd.get_dummies(df[["age", "region"] + symptoms], columns=["region"], dtype=int)
y = df["diagnostic"]
groups = df["patient_id"]

# Split by patient: about 70% train, 15% validation, 15% test
outer = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=42)
rest, test = next(outer.split(X, y, groups))
inner = GroupShuffleSplit(n_splits=1, test_size=0.176, random_state=42)
tr, va = next(inner.split(X.iloc[rest], y.iloc[rest], groups.iloc[rest]))
train, val = rest[tr], rest[va]

model = RandomForestClassifier(
    n_estimators=300, min_samples_leaf=5,
    class_weight="balanced", random_state=42,
)
model.fit(X.iloc[train], y.iloc[train])

print(classification_report(y.iloc[val], model.predict(X.iloc[val]), zero_division=0))

Path("models").mkdir(exist_ok=True)
joblib.dump({"model": model, "columns": list(X.columns)}, "models/clinical_model.joblib")

# The image model must use this same split
split = {name: sorted(set(groups.iloc[idx]))
         for name, idx in [("train", train), ("val", val), ("test", test)]}
Path("models/split.json").write_text(json.dumps(split))
print("Saved model and split")