# app/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
import pandas as pd, numpy as np, joblib, os
from pathlib import Path
from astral.sun import sun
from astral import LocationInfo

# Configuration for bias and safety margins (can be set via environment variables)
BIAS_START_MIN   = float(os.getenv("BIAS_START_MIN", "0.0"))
BIAS_END_MIN     = float(os.getenv("BIAS_END_MIN",   "-0.5"))
SAFETY_START_MIN = float(os.getenv("SAFETY_START_MIN","5.0"))
SAFETY_END_MIN   = float(os.getenv("SAFETY_END_MIN",  "4.0"))

X_COLS = ["temperature","clouds","fog","precipitation_sum","doy","dow","sin_doy","cos_doy"]

# Load models with proper absolute paths and error handling
BASE_DIR = Path(__file__).resolve().parent.parent  # Go up from app/ to project root
MODELS_DIR = BASE_DIR / "models"

# Try to load models with clear error messages if they fail
try:
    if not MODELS_DIR.exists():
        raise FileNotFoundError(
            f"Models directory not found at: {MODELS_DIR}\n"
            f"Please ensure the 'models/' directory exists and contains trained models."
        )
    
    start_model_path = MODELS_DIR / "solar_start_offset.joblib"
    end_model_path = MODELS_DIR / "solar_end_offset.joblib"
    
    if not start_model_path.exists():
        raise FileNotFoundError(
            f"Start offset model not found at: {start_model_path}\n"
            f"Please train the model using: python src/train_solar_window.py"
        )
    
    if not end_model_path.exists():
        raise FileNotFoundError(
            f"End offset model not found at: {end_model_path}\n"
            f"Please train the model using: python src/train_solar_window.py"
        )
    
    print(f"Loading models from: {MODELS_DIR}")
    m_start = joblib.load(start_model_path)
    m_end   = joblib.load(end_model_path)
    print("✓ Models loaded successfully")
    
except FileNotFoundError as e:
    print(f"\n{'='*60}")
    print(f"ERROR: Failed to load ML models")
    print(f"{'='*60}")
    print(f"{e}")
    print(f"{'='*60}\n")
    raise SystemExit(1)
except Exception as e:
    print(f"\n{'='*60}")
    print(f"ERROR: Unexpected error loading models")
    print(f"{'='*60}")
    print(f"Error type: {type(e).__name__}")
    print(f"Details: {e}")
    print(f"{'='*60}\n")
    raise SystemExit(1)

app = FastAPI(title="Hybrid Pump Scheduler API", version="1.0")

class PredictIn(BaseModel):
    date: str = Field(..., example="2025-10-10", description="Date in YYYY-MM-DD format")
    lat: float = Field(default=28.346, ge=-90, le=90, description="Latitude (-90 to 90)")
    lon: float = Field(default=33.079, ge=-180, le=180, description="Longitude (-180 to 180)")
    tz: str = Field(default="Africa/Cairo", description="Timezone (e.g., Africa/Cairo)")
    temperature: float = Field(default=28, ge=-50, le=60, description="Temperature in Celsius (-50 to 60)")
    clouds: float = Field(default=35, ge=0, le=100, description="Cloud coverage percentage (0-100)")
    fog: float = Field(default=0, ge=0, le=1, description="Fog presence (0=No, 1=Yes)")
    precipitation_sum: float = Field(default=0.0, ge=0, description="Precipitation in mm (non-negative)")
    bias_start: Optional[float] = Field(default=None, description="Optional bias for start time in minutes")
    bias_end: Optional[float] = Field(default=None, description="Optional bias for end time in minutes")
    safety_start: Optional[float] = Field(default=None, ge=0, description="Safety margin for start (non-negative)")
    safety_end: Optional[float] = Field(default=None, ge=0, description="Safety margin for end (non-negative)")

def _date_feats(d: pd.Timestamp):
    return {
        "doy": d.dayofyear,
        "dow": d.dayofweek,
        "sin_doy": np.sin(2*np.pi*d.dayofyear/365.25),
        "cos_doy": np.cos(2*np.pi*d.dayofyear/365.25),
    }

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/predict")
def predict(inp: PredictIn):
    d = pd.to_datetime(inp.date)
    feats = {
        "temperature": inp.temperature,
        "clouds": inp.clouds,
        "fog": inp.fog,
        "precipitation_sum": inp.precipitation_sum,
        **_date_feats(d),
    }
    X = pd.DataFrame([feats])[X_COLS]

    off_s = float(m_start.predict(X)[0])
    off_e = float(m_end.predict(X)[0])

    # Use request values if provided, otherwise use defaults
    b_s = BIAS_START_MIN if inp.bias_start is None else inp.bias_start
    b_e = BIAS_END_MIN   if inp.bias_end   is None else inp.bias_end
    s_s = SAFETY_START_MIN if inp.safety_start is None else inp.safety_start
    s_e = SAFETY_END_MIN   if inp.safety_end   is None else inp.safety_end

    off_s = off_s + b_s + s_s
    off_e = off_e + b_e - s_e

    # Calculate astronomical sunrise and sunset for the given date
    loc = LocationInfo("Site","",inp.tz, inp.lat, inp.lon)
    s = sun(loc.observer, date=d.date(), tzinfo=loc.timezone)
    sr, ss = pd.Timestamp(s["sunrise"]), pd.Timestamp(s["sunset"])

    start_time = sr + pd.Timedelta(minutes=off_s)
    end_time   = ss + pd.Timedelta(minutes=off_e)

    # Validation checks to ensure results are logically sound
    # Check 1: start time shouldn't be before sunrise
    if start_time < sr:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid result: start_time ({start_time.strftime('%H:%M')}) is before sunrise ({sr.strftime('%H:%M')})"
        )
    
    # Check 2: end time shouldn't be after sunset
    if end_time > ss:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid result: end_time ({end_time.strftime('%H:%M')}) is after sunset ({ss.strftime('%H:%M')})"
        )
    
    # Check 3: end time must be after start time
    if end_time <= start_time:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid result: end_time ({end_time.strftime('%H:%M')}) must be after start_time ({start_time.strftime('%H:%M')})"
        )
    
    # Check 4: minimum runtime should be at least 30 minutes
    runtime_minutes = (end_time - start_time).total_seconds() / 60
    MIN_RUNTIME_MINUTES = 30
    if runtime_minutes < MIN_RUNTIME_MINUTES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid result: runtime ({runtime_minutes:.1f} min) is less than minimum ({MIN_RUNTIME_MINUTES} min)"
        )

    return {
        "sunrise": str(sr), "sunset": str(ss),
        "start_offset_min": round(off_s,2), "end_offset_min": round(off_e,2),
        "start_time": str(start_time), "end_time": str(end_time)
    }

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
