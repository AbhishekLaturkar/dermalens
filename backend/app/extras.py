
import json
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException

from app.auth import current_user
from app.config import METRICS_PATH
from app.db import connect

router = APIRouter()


# Create notes table if it does not exist
with connect() as con:
    con.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            record_id INTEGER PRIMARY KEY,
            verdict TEXT NOT NULL,
            note TEXT NOT NULL
        )
    """)


# Check whether the record belongs to the logged-in user
def check_record(con, record_id, user_id):
    if not con.execute("""
        SELECT 1
        FROM records
        JOIN patients ON patients.id = records.patient_id
        WHERE records.id = ? AND patients.user_id = ?
    """, (record_id, user_id)).fetchone():

        raise HTTPException(404, "Record not found")


# GET note for a particular record
@router.get("/records/{record_id}/notes")
def get_note(
    record_id: int,
    user_id: int = Depends(current_user)
):
    with connect() as con:
        check_record(con, record_id, user_id)

        row = con.execute("""
            SELECT verdict, note
            FROM notes
            WHERE record_id = ?
        """, (record_id,)).fetchone()

    return dict(row) if row else {
        "verdict": "Not reviewed",
        "note": ""
    }


# SAVE note for a particular record
@router.post("/records/{record_id}/notes")
def save_note(
    record_id: int,
    verdict: str = Form(..., max_length=20),
    note: str = Form("", max_length=1000),
    user_id: int = Depends(current_user)
):
    with connect() as con:
        check_record(con, record_id, user_id)

        con.execute("""
            INSERT OR REPLACE INTO notes
            VALUES (?, ?, ?)
        """, (record_id, verdict, note))

    return {"ok": True}


# GET model evaluation metrics
@router.get("/metrics")
def metrics(user_id: int = Depends(current_user)):
    if not METRICS_PATH.exists():
        raise HTTPException(
            404,
            "Run backend/training/evaluate.py first"
        )

    return json.loads(METRICS_PATH.read_text())


# GET dashboard statistics
@router.get("/stats")
def stats(user_id: int = Depends(current_user)):

    with connect() as con:

        # Total patients
        patients = con.execute("""
            SELECT COUNT(*)
            FROM patients
            WHERE user_id = ?
        """, (user_id,)).fetchone()[0]

        # Get all records and their review status
        rows = con.execute("""
            SELECT
                records.created,
                records.data,
                patients.name,
                patients.id AS patient_id,
                notes.verdict

            FROM records

            JOIN patients
                ON patients.id = records.patient_id

            LEFT JOIN notes
                ON notes.record_id = records.id

            WHERE patients.user_id = ?

            ORDER BY records.id DESC
        """, (user_id,)).fetchall()

    # Risk level counters
    levels = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    # Last 7 days
    per_day = {
        str(date.today() - timedelta(days=n)): 0
        for n in range(6, -1, -1)
    }

    conditions = {}
    recent = []
    pending = []

    reviewed = 0

    # Process each record
    for row in rows:

        data = json.loads(row["data"])

        level = data["risk"]["level"]
        name = data["condition"]["name"]

        done = row["verdict"] in ("Agree", "Disagree")

        item = {
            "name": row["name"],
            "patient_id": row["patient_id"],
            "created": row["created"],
            "level": level,
            "condition": name
        }

        # Count risk levels
        if level in levels:
            levels[level] += 1

        # Count conditions
        conditions[name] = conditions.get(name, 0) + 1

        # Count reviewed records
        reviewed += done

        # Count records per day
        day = row["created"][:10]

        if day in per_day:
            per_day[day] += 1

        # Latest 5 records
        if len(recent) < 5:
            recent.append(item)

        # High-risk records awaiting review
        if level == "High" and not done:
            pending.append(item)

    # Load saved model metrics
    saved = (
        json.loads(METRICS_PATH.read_text())
        if METRICS_PATH.exists()
        else {}
    )

    accuracy = {
        key: value["balanced_accuracy"]
        for key, value in saved.items()
        if "balanced_accuracy" in value
    }

    return {
        "patients": patients,
        "checks": len(rows),
        "reviewed": reviewed,
        "levels": levels,
        "recent": recent,
        "pending": pending[:5],
        "pending_total": len(pending),
        "per_day": per_day,
        "conditions": conditions,
        "accuracy": accuracy
    }
