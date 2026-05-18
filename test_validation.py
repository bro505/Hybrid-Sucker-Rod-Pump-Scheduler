import requests

# Test with invalid clouds value
payload = {
    "date": "2025-12-16",
    "lat": 28.346,
    "lon": 33.079,
    "tz": "Africa/Cairo",
    "temperature": 28,
    "clouds": 150,  # Invalid! Should be 0-100
    "fog": 0,
    "precipitation_sum": 0.0
}

response = requests.post("http://127.0.0.1:8000/predict", json=payload)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.json()}")
