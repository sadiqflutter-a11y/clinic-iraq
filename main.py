import sqlite3
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI(title="نظام إدارة عيادات شادو التخصصية - البصرة")

DB_PATH = "clinic.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            clinic_id TEXT NOT NULL,
            patient_name TEXT NOT NULL,
            patient_phone TEXT NOT NULL,
            age TEXT DEFAULT 'غير محدد',
            address TEXT DEFAULT 'غير محدد',
            occupation TEXT DEFAULT 'غير محدد',
            preferred_day TEXT NOT NULL,
            visit_type TEXT NOT NULL,
            notes TEXT,
            status TEXT DEFAULT 'قيد الانتظار'
        )
    """)
    
    cursor.execute("PRAGMA table_info(appointments)")
    existing_cols = [col[1] for col in cursor.fetchall()]
    if "age" not in existing_cols:
        cursor.execute("ALTER TABLE appointments ADD COLUMN age TEXT DEFAULT 'غير محدد'")
    if "address" not in existing_cols:
        cursor.execute("ALTER TABLE appointments ADD COLUMN address TEXT DEFAULT 'غير محدد'")
    if "occupation" not in existing_cols:
        cursor.execute("ALTER TABLE appointments ADD COLUMN occupation TEXT DEFAULT 'غير محدد'")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queue (
            clinic_id TEXT PRIMARY KEY,
            current_number INTEGER DEFAULT 0
        )
    """)
    cursor.execute("INSERT OR IGNORE INTO queue (clinic_id, current_number) VALUES ('demo_clinic', 0)")
    conn.commit()
    conn.close()

init_db()

class AppointmentCreate(BaseModel):
    clinic_id: str = "demo_clinic"
    patient_name: str
    patient_phone: str
    age: Optional[str] = "غير محدد"
    address: Optional[str] = "غير محدد"
    occupation: Optional[str] = "غير محدد"
    preferred_day: str
    visit_type: str
    notes: Optional[str] = ""

class AppointmentEdit(BaseModel):
    patient_name: str
    patient_phone: str
    age: str
    address: str
    occupation: str
    preferred_day: str
    visit_type: str

class StatusUpdate(BaseModel):
    status: str

class QueueUpdate(BaseModel):
    current_number: int

class PinVerify(BaseModel):
    pin: str

if os.path.exists("front"):
    app.mount("/front", StaticFiles(directory="front"), name="front")

@app.get("/")
def read_index():
    return FileResponse("front/index.html")

@app.get("/secretary")
def read_secretary():
    return FileResponse("front/secretary.html")

@app.get("/qr")
def read_qr():
    return FileResponse("front/qr.html")

@app.post("/api/verify-pin")
def verify_pin(data: PinVerify):
    if data.pin == "1234":
        return {"success": True}
    return {"success": False}

@app.post("/api/appointments")
def create_appointment(app_data: AppointmentCreate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO appointments (clinic_id, patient_name, patient_phone, age, address, occupation, preferred_day, visit_type, notes, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'قيد الانتظار')
    """, (
        app_data.clinic_id,
        app_data.patient_name,
        app_data.patient_phone,
        app_data.age or "غير محدد",
        app_data.address or "غير محدد",
        app_data.occupation or "غير محدد",
        app_data.preferred_day,
        app_data.visit_type,
        app_data.notes or ""
    ))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"success": True, "appointment": {"id": new_id}}

@app.put("/api/appointments/{app_id}")
def edit_appointment(app_id: int, edit_data: AppointmentEdit):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE appointments 
        SET patient_name = ?, patient_phone = ?, age = ?, address = ?, occupation = ?, preferred_day = ?, visit_type = ?
        WHERE id = ?
    """, (
        edit_data.patient_name,
        edit_data.patient_phone,
        edit_data.age,
        edit_data.address,
        edit_data.occupation,
        edit_data.preferred_day,
        edit_data.visit_type,
        app_id
    ))
    conn.commit()
    conn.close()
    return {"success": True}

@app.get("/api/appointments/{clinic_id}")
def get_appointments(clinic_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM appointments WHERE clinic_id = ? ORDER BY id ASC", (clinic_id,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

@app.put("/api/appointments/{app_id}/status")
def update_status(app_id: int, status_data: StatusUpdate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE appointments SET status = ? WHERE id = ?", (status_data.status, app_id))
    conn.commit()
    conn.close()
    return {"success": True}

@app.get("/api/queue/{clinic_id}")
def get_queue(clinic_id: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT current_number FROM queue WHERE clinic_id = ?", (clinic_id,))
    row = cursor.fetchone()
    conn.close()
    return {"current_number": row[0] if row else 0}

@app.put("/api/queue/{clinic_id}")
def update_queue(clinic_id: str, queue_data: QueueUpdate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE queue SET current_number = ? WHERE clinic_id = ?", (queue_data.current_number, clinic_id))
    conn.commit()
    conn.close()
    return {"success": True, "current_number": queue_data.current_number}

from fastapi.middleware.wsgi import WSGIMiddleware
# أو ببساطة عبر استيراد التطبيق وجعله متوافقاً:
from a2wsgi import ASGIMiddleware

# تأكد أن السطر بهذا الشكل المفرد بدون أي تداخل دالات:
wsgi_app = ASGIMiddleware(app)
