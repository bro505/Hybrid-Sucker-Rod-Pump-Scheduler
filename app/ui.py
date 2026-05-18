import streamlit as st
import requests
import pandas as pd
import os
import numpy as np
from datetime import datetime
import plotly.graph_objects as go

# ============================
# Page Settings
# ============================
st.set_page_config(
    page_title="Hybrid Pump Scheduler",
    page_icon="☀️",
    layout="wide"
)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# ============================
# Sidebar Inputs
# ============================
with st.sidebar:
    st.header("⚙️ Operational Settings")

    st.subheader("📍 Location")
    date_input = st.date_input("Select Date", datetime.now())
    lat = st.number_input("Latitude", value=28.346, format="%.3f")
    lon = st.number_input("Longitude", value=33.079, format="%.3f")
    tz = st.selectbox("Timezone", ["Africa/Cairo", "Asia/Riyadh", "Europe/London"])

    st.subheader("🌦️ Weather Conditions")
    temperature = st.slider("Temperature (°C)", -10, 50, 28, 1)
    clouds = st.slider("Cloud Coverage (%)", 0, 100, 35, 5)
    fog = st.selectbox("Fog (0=No, 1=Yes)", [0, 1])
    precip = st.number_input("Precipitation (mm)", 0.0, 200.0, 0.0, step=0.1)

    with st.expander("🔍 Advanced Settings"):
        bias_start = st.number_input("Bias Start (min)", value=0.0, step=0.5)
        bias_end = st.number_input("Bias End (min)", value=-0.5, step=0.5)
        safety_start = st.number_input("Safety Start (min)", value=5.0, step=0.5)
        safety_end = st.number_input("Safety End (min)", value=4.0, step=0.5)

# ============================
# Main UI
# ============================
st.title("☀️ HYBRID PUMP SCHEDULER")
st.markdown("### Intelligent solar/diesel-based scheduling using ML & weather data.")

st.markdown("---")

# ML Badge
st.markdown("""
<div style="background-color:#eef6ff;padding:10px;border-radius:5px;
border-left:4px solid #2a6cea;">
<b>ML Model Active:</b> Predictions are generated using trained Gradient Boosting regressors.
</div>
""", unsafe_allow_html=True)

st.write("")

if st.button("🚀 Generate Optimal Schedule", use_container_width=True):

    payload = {
        "date": date_input.strftime("%Y-%m-%d"),
        "lat": lat,
        "lon": lon,
        "tz": tz,
        "temperature": float(temperature),
        "clouds": float(clouds),
        "fog": float(fog),
        "precipitation_sum": precip,
        "bias_start": bias_start,
        "bias_end": bias_end,
        "safety_start": safety_start,
        "safety_end": safety_end
    }

    with st.spinner("Analyzing inputs and predicting optimal schedule..."):
        try:
            response = requests.post(f"{API_URL}/predict", json=payload, timeout=30)
            if response.status_code != 200:
                st.error("API error.")
                st.json(response.json())
                st.stop()

            results = response.json()
            st.success("Schedule generated successfully!")

            # Convert times
            sunrise = pd.to_datetime(results["sunrise"])
            sunset = pd.to_datetime(results["sunset"])
            start_time = pd.to_datetime(results["start_time"])
            end_time = pd.to_datetime(results["end_time"])

            # ============================
            # Metrics Section
            # ============================
            col1, col2 = st.columns(2)
            col1.metric("☀️ Sunrise", sunrise.strftime("%H:%M"))
            col2.metric("🌙 Sunset", sunset.strftime("%H:%M"))

            st.markdown("### Recommended Pump Operation Window")

            col3, col4 = st.columns(2)
            col3.metric(
                "✅ Suggested Start",
                start_time.strftime("%H:%M"),
                help=f"Offset = {results['start_offset_min']} minutes."
            )
            col4.metric(
                "🛑 Suggested Stop",
                end_time.strftime("%H:%M"),
                help=f"Offset = {results['end_offset_min']} minutes."
            )

            st.markdown("---")

            # ============================
            # Heuristic Explanation
            # ============================
            st.markdown("### 💡 Simplified Interpretation")
            explanation = ""

            if clouds > 70:
                explanation = "High cloud coverage reduced sunlight → buffer increased."
            elif fog == 1:
                explanation = "Fog detected → visibility lowered → delayed start."
            elif precip > 0:
                explanation = "Rain reduces effective solar irradiation → extended safety margin."
            elif temperature < 10:
                explanation = "Low temperature reduces panel efficiency slightly."
            else:
                explanation = "Normal conditions → standard safety-based offsets applied."

            st.info(f"**Reasoning:** {explanation}")
            st.caption("Note: This is a simple rule-based interpretation, not ML feature importance.")

            # ============================
            # Schedule Analysis
            # ============================
            st.subheader("📊 Schedule Analysis")
            start_buffer = (start_time - sunrise).total_seconds() / 60
            end_buffer = (sunset - end_time).total_seconds() / 60
            runtime = (end_time - start_time)

            cA, cB, cC = st.columns(3)
            cA.metric("Start Buffer", f"{int(start_buffer)} min")
            cB.metric("End Buffer", f"{int(end_buffer)} min")
            cC.metric("Total Runtime", f"{int(runtime.total_seconds()//3600)}h {int((runtime.total_seconds()%3600)//60)}m")

            st.markdown("---")

            # ============================
            # Timeline Visualization
            # ============================
            st.subheader("🕒 Timeline Visualization")

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=[sunrise, sunset], y=[1, 1],
                                     mode="lines+markers",
                                     name="Daylight Window"))
            fig.add_trace(go.Scatter(x=[start_time, end_time], y=[0.8, 0.8],
                                     mode="lines+markers",
                                     name="Pump Operation"))

            fig.update_layout(
                height=300,
                showlegend=True,
                yaxis=dict(showticklabels=False),
                title="Sunlight vs Pump Operation Window"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

            # ============================
            # Model Input Features Viewer
            # ============================
            st.subheader("🧪 Model Input Features")
            st.json({
                "temperature": temperature,
                "clouds": clouds,
                "fog": fog,
                "precipitation": precip,
                "date_features": {
                    "day_of_year": date_input.timetuple().tm_yday,
                    "weekday": date_input.weekday()
                }
            })

            # Raw API Response
            with st.expander("🔧 Raw API Response"):
                st.json(results)

        except Exception as e:
            st.error("Connection to API failed.")
            st.error(str(e))

# ============================
# ML Model Performance (Hybrid Professional Style)
# ============================

st.markdown("---")
st.subheader("📈 ML Model Performance (MAE)")

# ----------- KPI CARDS -----------
kpi1, kpi2 = st.columns(2)
kpi3, kpi4 = st.columns(2)

kpi1.metric("Validation 2024 — Start Offset MAE", "3.6907 min")
kpi2.metric("Validation 2024 — End Offset MAE", "3.9536 min")

kpi3.metric("Test 2025 — Start Offset MAE", "4.0012 min")
kpi4.metric("Test 2025 — End Offset MAE", "4.3171 min")

# ----------- DATA TABLE -----------
st.markdown("### Detailed Performance Table")

perf_data = {
    "Dataset": ["Validation 2024", "Test 2025"],
    "Start Offset MAE (min)": ["3.690694218612533", "4.001247292256856"],
    "End Offset MAE (min)": ["3.953613148640841", "4.317162682989314"]
}

perf_df = pd.DataFrame(perf_data)

st.dataframe(
    perf_df,
    use_container_width=True,
    hide_index=True
)

st.caption("MAE values are calculated directly from validation/test reports and represent the real accuracy of the ML models.")

