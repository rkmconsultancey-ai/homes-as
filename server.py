# Author: Richard Muhoro
import csv
import io
import secrets
import sqlite3
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

app = FastAPI(title="Homes.As Backend API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DB_PATH = Path(__file__).parent / "homes_as.db"
ACTIVE_SESSIONS = {}

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                location TEXT NOT NULL,
                property_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'For Sale',
                price_kes INTEGER NOT NULL,
                specs TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM properties").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO properties (title, location, property_type, status, price_kes, specs) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("Modern 3-Bedroom Apartment", "Kilimani, Nairobi", "Apartment", "For Sale", 14500000, "3 Beds • 3 Baths • 165 sqm"),
                    ("4-Bedroom Maisonette + DSQ", "Thika, Kiambu", "House", "For Sale", 18000000, "4 Beds • 4 Baths • Gated Community"),
                    ("50x100 Serviced Residential Plot", "Ruiru, Eastern Bypass", "Land", "Ready Title", 3200000, "1/8 Acre • Freehold Title • Water & Power"),
                ],
            )

init_db()

class LoginRequest(BaseModel):
    email: str
    password: str
    role: str

class PropertyIn(BaseModel):
    title: str
    location: str
    property_type: str
    status: str = "For Sale"
    price_kes: int
    specs: str

def require_editor(authorization: Optional[str]):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in required")
    token = authorization.split(" ", 1)[1]
    user = ACTIVE_SESSIONS.get(token)
    if not user or user["role"] not in ("Property Agent", "Administrator"):
        raise HTTPException(status_code=403, detail="Agent or Administrator role required")
    return user

@app.get("/")
def serve_frontend():
    return FileResponse(Path(__file__).parent / "index.html")

@app.post("/api/login")
def login(payload: LoginRequest):
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    token = secrets.token_hex(24)
    ACTIVE_SESSIONS[token] = {"email": payload.email, "role": payload.role}
    return {"token": token, "email": payload.email, "role": payload.role}

@app.get("/api/properties")
def list_properties():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM properties ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

@app.post("/api/properties")
def create_property(item: PropertyIn, authorization: Optional[str] = Header(None)):
    require_editor(authorization)
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO properties (title, location, property_type, status, price_kes, specs) VALUES (?, ?, ?, ?, ?, ?)",
            (item.title, item.location, item.property_type, item.status, item.price_kes, item.specs),
        )
        return {"id": cur.lastrowid, **item.model_dump()}

@app.delete("/api/properties/{prop_id}")
def delete_property(prop_id: int, authorization: Optional[str] = Header(None)):
    require_editor(authorization)
    with get_db() as conn:
        conn.execute("DELETE FROM properties WHERE id = ?", (prop_id,))
    return {"deleted": prop_id}

@app.get("/api/export/csv")
def export_csv():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM properties ORDER BY id DESC").fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Title", "Location", "Type", "Status", "Price_KES", "Specs"])
    for r in rows:
        writer.writerow([r["id"], r["title"], r["location"], r["property_type"], r["status"], r["price_kes"], r["specs"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=homes_as_listings.csv"},
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
