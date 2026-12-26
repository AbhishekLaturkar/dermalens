# Which patient details raised or lowered the result
import joblib
import pandas as pd
import shap

from app.config import CLINICAL_MODEL_PATH

saved = joblib.load(CLINICAL_MODEL_PATH)
model, columns = saved["model"], saved["columns"]
explainer = shap.TreeExplainer(model)

def explain_patient(patient):
    row = pd.DataFrame(0, index=[0], columns=columns)
    for key, value in patient.items():
        if key == "region":
            name = f"region_{value.upper()}"
            if name in columns:
                row[name] = 1
        else:
            row[key] = value

    probs = model.predict_proba(row)[0]
    best = probs.argmax()
    raw_shap = explainer.shap_values(row)
    values = raw_shap[best][0] if isinstance(raw_shap, list) else raw_shap[0, :, best]

    reasons = {}
    for name, value in zip(columns, values):
        key = "region" if name.startswith("region_") else name
        reasons[key] = reasons.get(key, 0) + float(value)

    return {
        "prediction": str(model.classes_[best]),
        "probabilities": {str(c): round(float(p), 3) for c, p in zip(model.classes_, probs)},
        "reasons": sorted(reasons.items(), key=lambda r: abs(r[1]), reverse=True),
    }

if __name__ == "__main__":
    sample = {"age": 65, "region": "FACE", "itch": 1, "grew": 1,
              "hurt": 0, "changed": 0, "bleed": 1, "elevation": 1}
    print(explain_patient(sample))