from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sqlite3
import os

app = FastAPI(title="Clinic Demo SaaS - Basra")

def init_db():
    conn = sqlite3.connect("clinic.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            clinic_id TEXT,
            patient_name TEXT,
            patient_phone TEXT,
            preferred_day TEXT,
            visit_type TEXT,
            notes TEXT,
            status TEXT DEFAULT 'قيد الانتظار'
        )
    """)
    conn.commit()
    conn.close()

init_db()

class AppointmentCreate(BaseModel):
    clinic_id: str
    patient_name: str
    patient_phone: str
    preferred_day: str
    visit_type: str
    notes: str = ""

@app.get("/")
def serve_home():
    return FileResponse("front/index.html")

@app.get("/secretary")
def serve_secretary():
    return FileResponse("front/secretary.html")

@app.get("/qr")
def serve_qr():
    return FileResponse("front/qr.html")

@app.post("/api/appointments")
def create_appointment(app_data: AppointmentCreate):
    try:
        conn = sqlite3.connect("clinic.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO appointments (clinic_id, patient_name, patient_phone, preferred_day, visit_type, notes, status)
            VALUES (?, ?, ?, ?, ?, ?, 'قيد الانتظار')
        """, (app_data.clinic_id, app_data.patient_name, app_data.patient_phone, app_data.preferred_day, app_data.visit_type, app_data.notes))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return {"success": True, "appointment": {"id": new_id, **app_data.dict()}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/appointments/{clinic_id}")
def get_appointments(clinic_id: str):
    conn = sqlite3.connect("clinic.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM appointments WHERE clinic_id = ? ORDER BY id DESC", (clinic_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

class StatusUpdate(BaseModel):
    status: str

@app.put("/api/appointments/{appointment_id}/status")
def update_status(appointment_id: int, data: StatusUpdate):
    conn = sqlite3.connect("clinic.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE appointments SET status = ? WHERE id = ?", (data.status, appointment_id))
    conn.commit()
    conn.close()
    return {"success": True}

class PinCheck(BaseModel):
    pin: str

@app.post("/api/verify-pin")
def verify_pin(data: PinCheck):
    if data.pin == "1234":
        return {"success": True}
    return {"success": False}