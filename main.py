
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from typing import Annotated

from supabase import create_client, Client


# ==========================================
# 1. KONFIGURASI ENVIRONMENT
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
DEVICE_API_KEY = os.getenv("DEVICE_API_KEY")


# ==========================================
# 2. VALIDASI KONFIGURASI
# ==========================================

if not SUPABASE_URL:
    raise RuntimeError("SUPABASE_URL belum diatur.")

if not SUPABASE_KEY:
    raise RuntimeError("SUPABASE_KEY belum diatur.")

if not DEVICE_API_KEY:
    raise RuntimeError("DEVICE_API_KEY belum diatur.")


# ==========================================
# 3. KONEKSI SUPABASE
# ==========================================

supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ==========================================
# 4. INISIALISASI FASTAPI
# ==========================================

app = FastAPI(
    title="Smart Irrigation API",
    description="Backend monitoring dan penyiraman otomatis berbasis ESP32 dan LSTM",
    version="1.0.0"
)


# ==========================================
# 5. MODEL DATA SENSOR
# ==========================================

class SensorData(BaseModel):
    soil_moisture: float = Field(ge=0, le=100)
    soil_temperature: float
    air_temperature: float
    air_humidity: float = Field(ge=0, le=100)
    light_intensity: float = Field(ge=0)


# ==========================================
# 6. ENDPOINT BERANDA
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Smart Irrigation API aktif",
        "status": "running",
        "version": "1.0.0"
    }


# ==========================================
# 7. ENDPOINT HEALTH CHECK
# ==========================================

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "configured"
    }


# ==========================================
# 8. ENDPOINT MENERIMA DATA SENSOR
# ==========================================

@app.post("/api/sensor")
def receive_sensor(
    data: SensorData,
    x_device_token: Annotated[str | None, Header()] = None
):

    # Pemeriksaan token perangkat
    if x_device_token != DEVICE_API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Token perangkat tidak valid"
        )

    try:
        # Mengubah data sensor menjadi dictionary
        sensor_data = data.model_dump()

        # Menyimpan data ke Supabase
        result = (
            supabase
            .table("sensor_readings")
            .insert(sensor_data)
            .execute()
        )

        return {
            "status": "success",
            "message": "Data sensor berhasil disimpan",
            "data": result.data
        }

    except Exception as e:
        print("ERROR SUPABASE:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Gagal menyimpan data sensor ke database."
        )
