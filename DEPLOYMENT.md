# Deployment Guide

## Prerequisites
- Python 3.8 or newer
- pip (Python package manager)

## Quick Start

### 1. Set Up a Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
# Install training dependencies
pip install -r src/requirements.txt

# Install application dependencies
pip install -r app/requirements.txt
```

### 3. Run the API Server
```bash
# From the project root
cd app
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at: `http://127.0.0.1:8000`
- Interactive docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### 4. Run the UI (in a separate terminal)
```bash
# From the project root
cd app
streamlit run ui.py
```

Your browser should automatically open to: `http://localhost:8501`

---

## Using Training and Inference Scripts

### Train the Model from Scratch
```bash
python src/train_solar_window.py \
  --data data/ras_gharib_2021_2025_train_ready_v2.csv \
  --loc "Ras Gharib,EG" \
  --lat 28.346 \
  --lon 33.079 \
  --tz Africa/Cairo \
  --models_dir models
```

### Make Predictions for a Single Day
```bash
python src/infer_today.py \
  --lat 28.346 \
  --lon 33.079 \
  --tz Africa/Cairo \
  --date 2025-10-15 \
  --temperature 28 \
  --clouds 35 \
  --fog 0 \
  --precipitation_sum 0 \
  --models_dir models
```

---

## Testing the API Manually

### Using cURL:
```bash
curl -X POST "http://127.0.0.1:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "date": "2025-10-10",
    "lat": 28.346,
    "lon": 33.079,
    "tz": "Africa/Cairo",
    "temperature": 28,
    "clouds": 35,
    "fog": 0,
    "precipitation_sum": 0.0
  }'
```

### Using Python:
```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/predict",
    json={
        "date": "2025-10-10",
        "lat": 28.346,
        "lon": 33.079,
        "tz": "Africa/Cairo",
        "temperature": 28,
        "clouds": 35,
        "fog": 0,
        "precipitation_sum": 0.0
    }
)

print(response.json())
```

---

## Using Docker (Optional)

### Build the Image:
```bash
docker build -t hybrid-pump-scheduler .
```

### Run the Container:
```bash
docker run -p 8000:8000 -p 8501:8501 hybrid-pump-scheduler
```

---

## Troubleshooting Common Issues

### Issue: ModuleNotFoundError
**Solution**: Make sure all dependencies are installed:
```bash
pip install -r app/requirements.txt
pip install -r src/requirements.txt
```

### Issue: FileNotFoundError for models
**Solution**: Check that the trained models exist in the `models/` directory:
- `models/solar_start_offset.joblib`
- `models/solar_end_offset.joblib`

If they're missing, train the model first using `train_solar_window.py`.

### Issue: API not connecting when using Streamlit
**Solution**: Make sure the API server is running before you start the Streamlit UI.

---

## Production Deployment

### Using Gunicorn for the API:
```bash
pip install gunicorn
gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Environment Variables:
Copy `.env.example` to `.env` and modify the values as needed:
```bash
cp .env.example .env
# Then edit the file with your settings
```

---

## Support
For issues or questions, reach out to the development team.
