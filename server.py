# Author: Richard Muhoro
import csv
import io
import secrets
import shutil
import sqlite3
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Homes.As Backend API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "homes_as.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

ACTIVE_SESSIONS = {}

COUNTY_SEED_DATA = [
    ("Baringo", "Kabarnet Town", "3-Bedroom Family Bungalow", "House", "For Sale", 7500000, "3 Beds • 2 Baths • 1/4 Acre Compound"),
    ("Bomet", "Bomet Town, Silibwet", "1/2 Acre Prime Tea-Zone Plot", "Land", "Ready Title", 2800000, "1/2 Acre • Freehold Title • Tarmac Access"),
    ("Bungoma", "Kanduyi, Bungoma", "4-Bedroom Executive Residence", "House", "For Sale", 11500000, "4 Beds • 3 Baths • Perimeter Wall"),
    ("Busia", "Malaba / Busia Town", "Modern 2-Bedroom Apartment", "Apartment", "For Sale", 5200000, "2 Beds • 2 Baths • Secure Parking"),
    ("Elgeyo-Marakwet", "Iten Viewpoint", "3-Bedroom Scenic Cottage", "House", "For Sale", 9800000, "3 Beds • Rift Valley View • Solar Backup"),
    ("Embu", "Kamiu, Embu Town", "4-Bedroom Maisonette + DSQ", "House", "For Sale", 12500000, "4 Beds • 4 Baths • Gated Court"),
    ("Garissa", "Garissa Township", "3-Bedroom Modern Villa", "House", "For Sale", 10500000, "3 Beds • 3 Baths • Borehole Water"),
    ("Homa Bay", "Homa Bay Pier Area", "Lakeside 3-Bedroom Bungalow", "House", "For Sale", 8900000, "3 Beds • 2 Baths • Lake Victoria Breeze"),
    ("Isiolo", "Isiolo Central", "50x100 Commercial-Residential Plot", "Land", "Ready Title", 2200000, "1/8 Acre • Ready Title • Power & Water"),
    ("Kajiado", "Kitengela, Kajiado", "50x100 Controlled Estate Plot", "Land", "Ready Title", 2400000, "1/8 Acre • Gated Court • Title Deed Ready"),
    ("Kakamega", "Milimani, Kakamega", "4-Bedroom Townhouse", "House", "For Sale", 13000000, "4 Beds • 3 Baths • Cabro Paved"),
    ("Kericho", "Kericho Green Gardens", "3-Bedroom Executive House", "House", "For Sale", 11000000, "3 Beds • 3 Baths • Mature Garden"),
    ("Kiambu", "Thika, Kiambu", "4-Bedroom Maisonette + DSQ", "House", "For Sale", 18000000, "4 Beds • 4 Baths • Gated Community"),
    ("Kilifi", "Watamu, Kilifi", "3-Bedroom Holiday Villa", "House", "For Sale", 26500000, "3 Beds • Private Pool • 500m to Beach"),
    ("Kirinyaga", "Kerugoya Town", "3-Bedroom Contemporary Bungalow", "House", "For Sale", 8500000, "3 Beds • 2 Baths • 1/8 Acre Plot"),
    ("Kisii", "Nyanchwa, Kisii", "Modern 3-Bedroom Apartment", "Apartment", "For Sale", 9200000, "3 Beds • 2 Baths • Balcony & Parking"),
    ("Kisumu", "Milimani, Kisumu", "Lakeside 3-Bedroom Villa", "House", "For Sale", 16000000, "3 Beds • Lake View • Backup Generator"),
    ("Kitui", "Kitui Town, Kalundu", "1/4 Acre Serviced Residential Plot", "Land", "Ready Title", 1850000, "1/4 Acre • Freehold Title • Water & Power"),
    ("Kwale", "Diani Beach, Kwale", "2-Bedroom Coastal Apartment", "Apartment", "For Sale", 15500000, "2 Beds • Pool Access • 300m to Beach"),
    ("Laikipia", "Nanyuki, Burguret", "3-Bedroom Mount Kenya View Home", "House", "For Sale", 17500000, "3 Beds • 1/2 Acre • Solar & Rainwater"),
    ("Lamu", "Shela / Lamu Island", "3-Bedroom Swahili Courtyard House", "House", "For Sale", 24000000, "3 Beds • Rooftop Terrace • Ocean Breeze"),
    ("Machakos", "Syokimau / Katani", "1 Acre Prime Residential Plot", "Land", "Ready Title", 6500000, "1 Acre • Perimeter Fence • Ready Title"),
    ("Makueni", "Wote Town", "3-Bedroom Family Home", "House", "For Sale", 6800000, "3 Beds • 2 Baths • 1/4 Acre Compound"),
    ("Mandera", "Mandera Town", "50x100 Serviced Town Plot", "Land", "Ready Title", 1900000, "1/8 Acre • All-Weather Access • Title Ready"),
    ("Marsabit", "Marsabit Central", "3-Bedroom Stone Bungalow", "House", "For Sale", 7200000, "3 Beds • 2 Baths • Water Tank & Solar"),
    ("Meru", "Makutano, Meru", "4-Bedroom Maisonette", "House", "For Sale", 13800000, "4 Beds • 3 Baths • Secure Estate"),
    ("Migori", "Migori Town", "3-Bedroom Modern Bungalow", "House", "For Sale", 7900000, "3 Beds • 2 Baths • Gated Compound"),
    ("Mombasa", "Nyali, Mombasa", "3-Bedroom Beachfront Apartment", "Apartment", "For Sale", 22000000, "3 Beds • Ocean View • Swimming Pool"),
    ("Murang'a", "Kenol / Murang'a", "50x100 Controlled Residential Plot", "Land", "Ready Title", 2100000, "1/8 Acre • Near Thika-Kenol Highway"),
    ("Nairobi", "Kilimani, Nairobi", "Modern 3-Bedroom Apartment", "Apartment", "For Sale", 14500000, "3 Beds • 3 Baths • 165 sqm"),
    ("Nakuru", "Milimani, Nakuru", "4-Bedroom Executive Bungalow", "House", "For Sale", 13500000, "4 Beds • 1/4 Acre Compound • Solar"),
    ("Nandi", "Kapsabet Town", "3-Bedroom Country Home", "House", "For Sale", 8400000, "3 Beds • 2 Baths • 1/4 Acre Plot"),
    ("Narok", "Narok Town, Lenana", "1/4 Acre Prime Residential Plot", "Land", "Ready Title", 2600000, "1/4 Acre • Freehold Title • Graded Road"),
    ("Nyamira", "Nyamira Town", "3-Bedroom Executive Bungalow", "House", "For Sale", 7600000, "3 Beds • 2 Baths • Fenced Compound"),
    ("Nyandarua", "Ol Kalou / Nyahururu", "1/2 Acre Scenic Residential Plot", "Land", "Ready Title", 2300000, "1/2 Acre • Ready Title • Piped Water"),
    ("Nyeri", "Ring Road, Nyeri", "4-Bedroom Family Maisonette", "House", "For Sale", 14200000, "4 Beds • 3 Baths • Mount Kenya View"),
    ("Samburu", "Maralal Town", "1/4 Acre Serviced Plot", "Land", "Ready Title", 1600000, "1/4 Acre • Ready Title • Town Proximity"),
    ("Siaya", "Bondo / Siaya Town", "3-Bedroom Modern Bungalow", "House", "For Sale", 7400000, "3 Beds • 2 Baths • 1/8 Acre Plot"),
    ("Taita-Taveta", "Voi Town", "50x100 Serviced Plot near SGR", "Land", "Ready Title", 1750000, "1/8 Acre • Freehold Title • Water & Power"),
    ("Tana River", "Hola / Bura", "1/4 Acre Residential Plot", "Land", "Ready Title", 1400000, "1/4 Acre • Ready Title • Easy Road Access"),
    ("Tharaka-Nithi", "Chuka Town", "3-Bedroom Modern Bungalow", "House", "For Sale", 8200000, "3 Beds • 2 Baths • Near Chuka University"),
    ("Trans Nzoia", "Milimani, Kitale", "4-Bedroom Executive Residence", "House", "For Sale", 12800000, "4 Beds • 3 Baths • 1/4 Acre Garden"),
    ("Turkana", "Lodwar Town", "50x100 Serviced Town Plot", "Land", "Ready Title", 1650000, "1/8 Acre • Solar & Water Access • Title Ready"),
    ("Uasin Gishu", "Elgon View, Eldoret", "1/4 Acre Prime Residential Plot", "Land", "Ready Title", 4800000, "1/4 Acre • Tarmac Access • Water & Power"),
    ("Vihiga", "Mbale / Chavakali", "3-Bedroom Family Bungalow", "House", "For Sale", 7800000, "3 Beds • 2 Baths • Tarmac Frontage"),
    ("Wajir", "Wajir Town", "50x100 Residential Plot", "Land", "Ready Title", 1700000, "1/8 Acre • Ready Title • Secure Neighborhood"),
    ("West Pokot", "Kapenguria Town", "3-Bedroom Contemporary Bungalow", "House", "For Sale", 7300000, "3 Beds • 2 Baths • 1/4 Acre Compound"),
]

KENYA_COUNTIES = [item[0] for item in COUNTY_SEED_DATA]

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
                county TEXT NOT NULL DEFAULT 'Nairobi',
                location TEXT NOT NULL,
                property_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'For Sale',
                price_kes INTEGER NOT NULL,
                specs TEXT NOT NULL,
                image_url TEXT DEFAULT ''
            )
        """)
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(properties)").fetchall()]
        if "image_url" not in cols:
            conn.execute("ALTER TABLE properties ADD COLUMN image_url TEXT DEFAULT ''")
        if "county" not in cols:
            conn.execute("ALTER TABLE properties ADD COLUMN county TEXT NOT NULL DEFAULT 'Nairobi'")

        existing_counties = {
            r["county"] for r in conn.execute("SELECT DISTINCT county FROM properties").fetchall()
        }

        missing_rows = [
            (title, county, location, prop_type, status, price, specs, "")
            for (county, location, title, prop_type, status, price, specs) in COUNTY_SEED_DATA
            if county not in existing_counties
        ]

        if missing_rows:
            conn.executemany(
                "INSERT INTO properties (title, county, location, property_type, status, price_kes, specs, image_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                missing_rows,
            )

init_db()

class LoginRequest(BaseModel):
    email: str
    password: str
    role: str

class PropertyIn(BaseModel):
    title: str
    county: str = "Nairobi"
    location: str
    property_type: str
    status: str = "For Sale"
    price_kes: int
    specs: str
    image_url: str = ""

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
    return FileResponse(BASE_DIR / "index.html")

@app.get("/api/counties")
def list_counties():
    return KENYA_COUNTIES

@app.post("/api/login")
def login(payload: LoginRequest):
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    token = secrets.token_hex(24)
    ACTIVE_SESSIONS[token] = {"email": payload.email, "role": payload.role}
    return {"token": token, "email": payload.email, "role": payload.role}

@app.post("/api/upload")
async def upload_image(file: UploadFile = File(...), authorization: Optional[str] = Header(None)):
    require_editor(authorization)
    ext = Path(file.filename).suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, WEBP, or GIF images are allowed")
    safe_name = f"{secrets.token_hex(12)}{ext}"
    dest = UPLOAD_DIR / safe_name
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"image_url": f"/uploads/{safe_name}"}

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
            "INSERT INTO properties (title, county, location, property_type, status, price_kes, specs, image_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (item.title, item.county, item.location, item.property_type, item.status, item.price_kes, item.specs, item.image_url),
        )
        return {"id": cur.lastrowid, **item.model_dump()}

@app.put("/api/properties/{prop_id}")
def update_property(prop_id: int, item: PropertyIn, authorization: Optional[str] = Header(None)):
    require_editor(authorization)
    with get_db() as conn:
        cur = conn.execute(
            """
            UPDATE properties
            SET title = ?, county = ?, location = ?, property_type = ?, status = ?, price_kes = ?, specs = ?, image_url = ?
            WHERE id = ?
            """,
            (item.title, item.county, item.location, item.property_type, item.status, item.price_kes, item.specs, item.image_url, prop_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Property not found")
        return {"id": prop_id, **item.model_dump()}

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
    writer.writerow(["ID", "Title", "County", "Location", "Type", "Status", "Price_KES", "Specs", "Image_URL"])
    for r in rows:
        writer.writerow([r["id"], r["title"], r["county"], r["location"], r["property_type"], r["status"], r["price_kes"], r["specs"], r["image_url"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=homes_as_listings.csv"},
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
