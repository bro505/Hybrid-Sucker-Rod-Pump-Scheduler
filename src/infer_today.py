#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Predict today's solar window given a single-day weather forecast row.
"""
import argparse, pandas as pd, joblib, numpy as np
from datetime import datetime
try:
    from astral.sun import sun
    from astral import LocationInfo
except Exception:
    sun = None
    LocationInfo = None

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--tz", required=True)
    ap.add_argument("--loc", default="Site")
    ap.add_argument("--date", required=True)  # Format: YYYY-MM-DD
    # Weather features that match the trained model
    ap.add_argument("--temperature", type=float, default=25.0)  # Temperature in Celsius
    ap.add_argument("--clouds", type=float, default=0.0)  # Cloud coverage percentage (0-100)
    ap.add_argument("--fog", type=float, default=0.0)  # Fog presence (0 or 1)
    ap.add_argument("--precipitation_sum", type=float, default=0.0)  # Precipitation in mm
    ap.add_argument("--models_dir", default="models")
    return ap.parse_args()

def astro_sr_ss(date, loc, lat, lon, tz):
    if LocationInfo is None or sun is None:
        # Fallback to 6 AM - 6 PM if astral library isn't available
        d = pd.to_datetime(date).date()
        sr = pd.Timestamp(d).replace(hour=6, minute=0, second=0, tz=tz)
        ss = pd.Timestamp(d).replace(hour=18, minute=0, second=0, tz=tz)
        return sr, ss
    location = LocationInfo(loc, "", tz, lat, lon)
    s = sun(location.observer, date=pd.to_datetime(date).date(), tzinfo=location.timezone)
    return pd.Timestamp(s["sunrise"]), pd.Timestamp(s["sunset"])

def main():
    args = parse_args()
    # Load the trained models
    m_s = joblib.load(f"{args.models_dir}/solar_start_offset.joblib")
    m_e = joblib.load(f"{args.models_dir}/solar_end_offset.joblib")

    # Build feature dictionary - must match training exactly
    d = pd.to_datetime(args.date)
    feat = {
        "temperature": args.temperature,
        "clouds": args.clouds,
        "fog": args.fog,
        "precipitation_sum": args.precipitation_sum,
        "doy": d.dayofyear,
        "dow": d.dayofweek,
        "sin_doy": np.sin(2*np.pi*d.dayofyear/365.25),
        "cos_doy": np.cos(2*np.pi*d.dayofyear/365.25)
    }
    # Ensure column order matches training
    X_cols = ["temperature", "clouds", "fog", "precipitation_sum", "doy", "dow", "sin_doy", "cos_doy"]
    X = pd.DataFrame([feat])[X_cols]

    off_start_min = float(m_s.predict(X)[0])
    off_end_min   = float(m_e.predict(X)[0])

    sr, ss = astro_sr_ss(args.date, args.loc, args.lat, args.lon, args.tz)
    on_time  = sr + pd.Timedelta(minutes=off_start_min)
    off_time = ss + pd.Timedelta(minutes=off_end_min)

    print("Astronomical:", sr, "->", ss)
    print("Predicted offsets (min): start", round(off_start_min,2), " end", round(off_end_min,2))
    print("Recommended SOLAR window:", on_time, "->", off_time)

if __name__ == "__main__":
    main()
