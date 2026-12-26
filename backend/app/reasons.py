# Plain-language 'why this happens' text per condition
REASONS = {
    "ACK": ("Actinic keratosis", "Long-term sun damage. It can turn into skin cancer."),
    "BCC": ("Basal cell carcinoma", "Skin cancer mainly linked to UV exposure."),
    "MEL": ("Melanoma", "Serious skin cancer. UV exposure and family history raise the risk."),
    "NEV": ("Nevus (mole)", "A cluster of pigment cells, usually harmless."),
    "SCC": ("Squamous cell carcinoma", "Skin cancer often linked to long-term sun exposure."),
    "SEK": ("Seborrheic keratosis", "Harmless growth, more common with age."),
}

def explain_condition(code):
    name, why = REASONS[code]
    return {"name": name, "why": why}