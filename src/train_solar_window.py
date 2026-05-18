#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Train two regressors (start & end offsets) for solar-mode window vs astronomical baseline.
Usage:
  python src/train_solar_window.py --data data/solar_window_2021_2025.csv --loc "Ras Gharib,EG" --lat 28.346 --lon 33.079 --tz Africa/Cairo
"""
import argparse, os, pandas as pd, numpy as np
from datetime import datetime, timedelta
# NOTE: Astral import happens only at runtime when you run the script locally.
# If Astral isn't installed: pip install astral==3.*
try:
    from astral.sun import sun
    from astral import LocationInfo
except Exception:
    sun = None
    LocationInfo = None

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error
from sklearn.ensemble import HistGradientBoostingRegressor
import joblib

def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="CSV file with 2021–2025 data")
    ap.add_argument("--loc", default="Ras Gharib,EG")
    ap.add_argument("--lat", type=float, default=28.346)
    ap.add_argument("--lon", type=float, default=33.079)
    ap.add_argument("--tz",  default="Africa/Cairo")
    ap.add_argument("--models_dir", default="models")
    return ap.parse_args()

def astro_times(row, loc_name, lat, lon, tz):
    """Get astronomical sunrise and sunset times for the given location and date"""
    if LocationInfo is None or sun is None:
        # Fallback if astral isn't installed - just use 6 AM to 6 PM
        date = pd.to_datetime(row["date"]).date()
        sr = datetime.combine(date, datetime.min.time()).replace(hour=6, minute=0)
        ss = datetime.combine(date, datetime.min.time()).replace(hour=18, minute=0)
        return sr, ss
    location = LocationInfo(loc_name, "", tz, lat, lon)
    date = pd.to_datetime(row["date"]).date()
    s = sun(location.observer, date=date, tzinfo=location.timezone)
    return s["sunrise"], s["sunset"]

def ensure_labels(df, loc_name, lat, lon, tz):
    """Make sure we have offset labels in minutes - calculate them from time labels if missing"""
    need_offsets = df[["y_start_offset_min","y_end_offset_min"]].isna().all(axis=None)
    if need_offsets:
        # Look for time labels in the expected columns
        time_cols_priority = [
            ("y_start_time_local","y_end_time_local"),
            ("y_start_time_utc","y_end_time_utc")
        ]
        found = None
        for pair in time_cols_priority:
            if pair[0] in df.columns and pair[1] in df.columns and df[pair[0]].notna().any():
                found = pair; break
        if not found:
            raise ValueError("No offset labels provided and no time labels found to derive them.")
        start_col, end_col = found

        # Calculate offsets relative to sunrise/sunset
        offs_start, offs_end = [], []
        for _, r in df.iterrows():
            sr, ss = astro_times(r, loc_name, lat, lon, tz)
            # Parse the actual time values
            def parse_time(x):
                if pd.isna(x): return None
                try:
                    return pd.to_datetime(x)
                except Exception:
                    return None
            y_start = parse_time(r[start_col])
            y_end   = parse_time(r[end_col])
            if y_start is None or y_end is None:
                offs_start.append(np.nan); offs_end.append(np.nan); continue
            off_s = (y_start - sr).total_seconds()/60.0
            off_e = (y_end   - ss).total_seconds()/60.0
            offs_start.append(off_s); offs_end.append(off_e)
        df["y_start_offset_min"] = offs_start
        df["y_end_offset_min"]   = offs_end
    # Remove rows where we don't have labels
    df = df.dropna(subset=["y_start_offset_min","y_end_offset_min"])
    return df

def add_features(df):
    # Extract date features
    d = pd.to_datetime(df["date"])
    df["doy"] = d.dt.dayofyear
    df["dow"] = d.dt.dayofweek
    # Use sin/cos to encode seasonality cyclically
    df["sin_doy"] = np.sin(2*np.pi*df["doy"]/365.25)
    df["cos_doy"] = np.cos(2*np.pi*df["doy"]/365.25)
    # Make sure weather features exist (fill with NaN if missing)
    for c in ["temp_c","humidity","pressure_hpa","wind_mps","cloud_okta","cloud_pct","visibility_km","dust_index","rain_mm","uvi"]:
        if c not in df.columns: df[c] = np.nan
    return df

def time_split(df):
    # Split data chronologically: 2021-2023 for training, 2024 for validation, 2025 for testing
    d = pd.to_datetime(df["date"])
    train = df[d.dt.year.isin([2021,2022,2023])]
    val   = df[d.dt.year.eq(2024)]
    test  = df[d.dt.year.eq(2025)]
    return train, val, test

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import HistGradientBoostingRegressor

def build_pipeline(num_features):
    pre = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_features),
        ],
        remainder="drop",
    )
    reg = HistGradientBoostingRegressor(random_state=42)
    pipe = Pipeline(steps=[("pre", pre), ("reg", reg)])
    return pipe


def main():
    args = parse_args()
    df = pd.read_csv(args.data)
    df = ensure_labels(df, args.loc, args.lat, args.lon, args.tz)
    df = add_features(df)
    train, val, test = time_split(df)

    X_cols = [
    "temperature",       
    "clouds",            
    "fog",               
    "precipitation_sum", 
    "doy", "dow", "sin_doy", "cos_doy" 
]


    # Build and train separate models for start and end offsets
    pipe_s = build_pipeline(X_cols)
    pipe_e = build_pipeline(X_cols)


    pipe_s.fit(train[X_cols], train["y_start_offset_min"])
    pipe_e.fit(train[X_cols], train["y_end_offset_min"])

    # Evaluate
    def eval_split(name, X, y, pipe):
        if len(X)==0: return np.nan
        pred = pipe.predict(X)
        return mean_absolute_error(y, pred)

    val_mae_s = eval_split("val_s", val[X_cols], val["y_start_offset_min"], pipe_s)
    val_mae_e = eval_split("val_e", val[X_cols], val["y_end_offset_min"], pipe_e)
    test_mae_s = eval_split("test_s", test[X_cols], test["y_start_offset_min"], pipe_s)
    test_mae_e = eval_split("test_e", test[X_cols], test["y_end_offset_min"], pipe_e)


    os.makedirs(args.models_dir, exist_ok=True)
    joblib.dump(pipe_s, os.path.join(args.models_dir, "solar_start_offset.joblib"))
    joblib.dump(pipe_e, os.path.join(args.models_dir, "solar_end_offset.joblib"))

    print("=== Evaluation (MAE in minutes) ===")
    print(f"Validation  — start: {val_mae_s:.2f} min | end: {val_mae_e:.2f} min")
    print(f"Test (2025) — start: {test_mae_s:.2f} min | end: {test_mae_e:.2f} min")
    print("\nModels saved in:", args.models_dir)

if __name__ == "__main__":
    main()
