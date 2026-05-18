<<<<<<< HEAD
# Hybrid Pump Scheduler

An intelligent system for scheduling pump operations based on weather forecasts and astronomical data using machine learning.

## Quick Start

### The Easy Way - One Click

**Run everything at once:**
```
Double-click: start_all.bat
```

**Or run them separately:**
- **API only:** Double-click `start_api.bat`
- **UI only:** Double-click `start_ui.bat`

---

### Manual Method

#### 1. Install Dependencies
The project has a single `requirements.txt` file in the root directory that contains all dependencies needed for both training and running the application.

```bash
pip install -r requirements.txt
```

**Note:** The `app/requirements.txt` and `src/requirements.txt` files are provided for reference only. Using the root `requirements.txt` is sufficient and recommended.

#### 2. Run the API (Backend)
```bash
uvicorn app.main:app --reload
```
API: http://127.0.0.1:8000

#### 3. Run the UI (Frontend)
```bash
streamlit run app/ui.py
```
UI: http://localhost:8501

---

## Project Structure

```
grad_project_starter/
├── app/
│   ├── main.py          # FastAPI backend
│   ├── ui.py            # Streamlit frontend
│   └── requirements.txt # App dependencies
├── src/
│   ├── train_solar_window.py  # Model training
│   ├── infer_today.py         # Direct inference
│   └── requirements.txt       # Training dependencies
├── models/              # Trained models (.joblib)
├── data/                # Data files
├── start_all.bat        # Run everything
├── start_api.bat        # Run API only
├── start_ui.bat         # Run UI only
└── requirements.txt     # Complete project dependencies
```

---

## Using the Direct Script

```bash
python src/infer_today.py --lat 28.346 --lon 33.079 --tz Africa/Cairo --date 2025-12-15 --temperature 28 --clouds 35 --fog 0 --precipitation_sum 0
```

---

## Supported Features

The model uses the following features:
- **temperature** - Temperature in Celsius (°C)
- **clouds** - Cloud coverage percentage (%)
- **fog** - Fog presence (0 or 1)
- **precipitation_sum** - Precipitation amount (mm)

---

## Environment Variables

You can create a `.env` file based on `.env.example`:

```env
API_URL=http://127.0.0.1:8000
DEFAULT_LAT=28.346
DEFAULT_LON=33.079
DEFAULT_TZ=Africa/Cairo
DEFAULT_LOCATION=Ras Gharib,EG

BIAS_START_MIN=0.0
BIAS_END_MIN=-0.5
SAFETY_START_MIN=5.0
SAFETY_END_MIN=4.0

MODELS_DIR=models
DATA_DIR=data
```

---

## Model Performance

| Dataset | Start Offset MAE | End Offset MAE |
|---------|------------------|----------------|
| Validation 2024 | 3.69 min | 3.95 min |
| Test 2025 | 4.00 min | 4.31 min |

---

## Notes

- Make sure to install `requirements.txt` before running
- Trained models are located in the `models/` directory
- The API provides automatic documentation at: http://127.0.0.1:8000/docs

---

## Tech Stack

- **Backend:** FastAPI, scikit-learn, pandas, numpy
- **Frontend:** Streamlit, plotly
- **ML:** HistGradientBoostingRegressor
- **Astronomy:** Astral (for sunrise/sunset calculations)

---

Made with care for Hybrid Pump Scheduling