# Combine both predictions into low / medium / high
CANCERS = ["BCC", "MEL", "SCC"]

def assess_risk(clinical_probs, patient, image_probs=None):
    if image_probs:
        probs = {c: (clinical_probs[c] + image_probs[c]) / 2 for c in clinical_probs}
    else:
        probs = clinical_probs

    cancer = sum(probs[c] for c in CANCERS)
    warning = any(patient.get(k) == 1 for k in ["bleed", "grew", "changed"])

    if cancer >= 0.5 or probs["MEL"] >= 0.2:
        level, advice = "High", "See a dermatologist as soon as possible."
    elif cancer >= 0.2 or probs["ACK"] >= 0.4 or warning:
        level, advice = "Medium", "Book a dermatologist visit soon."
    else:
        level, advice = "Low", "See a doctor if it grows, bleeds or changes."

    return {"level": level, "cancer_score": round(cancer, 3), "advice": advice}

if __name__ == "__main__":
    probs = {"ACK": 0.1, "BCC": 0.5, "MEL": 0.05, "NEV": 0.1, "SCC": 0.15, "SEK": 0.1}
    print(assess_risk(probs, {"bleed": 1}))