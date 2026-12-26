import base64
import io
import json
import tempfile
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

from app.auth import current_user
from app.auth import router as auth_router
from app.config import ALLOWED_ORIGINS, IMAGE_MODEL_PATH
from app.db import connect
from app.extras import router as extras_router
from app.reasons import explain_condition
from app.risk import assess_risk
from app.shap_explain import columns, explain_patient

# The photo model is used only if it has been trained
explain_image = None
if IMAGE_MODEL_PATH.exists():
    from app.gradcam import explain_image

REGIONS = [c.removeprefix("region_") for c in columns if c.startswith("region_")]

app = FastAPI(title="DermaLens")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(extras_router)


@app.get("/")
def root():
    return {"status": "ok", "service": "DermaLens"}


@app.get("/health")
def health():
    return {"status": "ok", "image_model_loaded": explain_image is not None}

def check_owner(con, patient_id, user_id):
    if not con.execute("SELECT 1 FROM patients WHERE id = ? AND user_id = ?",
                       (patient_id, user_id)).fetchone():
        raise HTTPException(404, "Patient not found")

def data_url(raw, kind):
    return f"data:image/{kind};base64," + base64.b64encode(raw).decode()

@app.get("/patients")
def list_patients(user_id: int = Depends(current_user)):
    with connect() as con:
        rows = con.execute("SELECT id, name FROM patients WHERE user_id = ? ORDER BY name",
                           (user_id,)).fetchall()
    return [dict(r) for r in rows]

@app.post("/patients")
def add_patient(name: str = Form(..., max_length=80), user_id: int = Depends(current_user)):
    if not name.strip():
        raise HTTPException(400, "Enter a patient name")
    with connect() as con:
        cur = con.execute("INSERT INTO patients (user_id, name) VALUES (?, ?)",
                          (user_id, name.strip()))
    return {"id": cur.lastrowid, "name": name.strip()}

@app.get("/patients/{patient_id}/history")
def history(patient_id: int, user_id: int = Depends(current_user)):
    with connect() as con:
        check_owner(con, patient_id, user_id)
        rows = con.execute("SELECT id, created, data FROM records WHERE patient_id = ? ORDER BY id DESC",
                           (patient_id,)).fetchall()
    return [{"id": r["id"], "created": r["created"], **json.loads(r["data"])} for r in rows]

@app.post("/predict")
def predict(
    patient_id: int = Form(...),
    age: int = Form(..., ge=0, le=120),
    region: str = Form(...),
    itch: int = Form(0, ge=0, le=1),
    grew: int = Form(0, ge=0, le=1),
    hurt: int = Form(0, ge=0, le=1),
    changed: int = Form(0, ge=0, le=1),
    bleed: int = Form(0, ge=0, le=1),
    elevation: int = Form(0, ge=0, le=1),
    photo: UploadFile | None = File(None),
    user_id: int = Depends(current_user),
):
    with connect() as con:
        check_owner(con, patient_id, user_id)

    region = region.strip().upper()
    if region not in REGIONS:
        raise HTTPException(400, f"Region must be one of: {', '.join(REGIONS)}")

    patient = {"age": age, "region": region, "itch": itch, "grew": grew, "hurt": hurt,
               "changed": changed, "bleed": bleed, "elevation": elevation}
    clinical = explain_patient(patient)

    picture, image, photo_url, heatmap = None, None, None, None
    if photo:
        try:
            picture = Image.open(photo.file).convert("RGB")
        except OSError:
            raise HTTPException(400, "Please upload a valid photo")
        small = picture.copy()
        small.thumbnail((400, 400))
        buffer = io.BytesIO()
        small.save(buffer, "JPEG")
        photo_url = data_url(buffer.getvalue(), "jpeg")

    if picture and explain_image:
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "photo.png", Path(folder) / "heatmap.png"
            picture.save(source)
            image = explain_image(source, target)
            heatmap = data_url(target.read_bytes(), "png")

    probs = clinical["probabilities"]
    risk = assess_risk(probs, patient, image["probabilities"] if image else None)
    if image:
        probs = {c: (probs[c] + image["probabilities"][c]) / 2 for c in probs}

    result = {
        "inputs": patient,
        "probabilities": probs,
        "condition": explain_condition(max(probs, key=probs.get)),
        "risk": risk,
        "reasons": clinical["reasons"],
        "reasons_for": clinical["prediction"],
        "photo": photo_url,
        "heatmap": heatmap,
        "heatmap_for": image["prediction"] if image else None,
    }
    with connect() as con:
        cur = con.execute("INSERT INTO records (patient_id, data) VALUES (?, ?)",
                          (patient_id, json.dumps(result)))
    result["id"] = cur.lastrowid
    return result