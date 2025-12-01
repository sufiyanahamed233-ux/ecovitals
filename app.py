import streamlit as st
import requests
import os
from dotenv import load_dotenv
import base64
import html
import re

# -----------------------------
# SANITIZE INPUT (XSS SAFE)
# -----------------------------
def sanitize_text(value: str):
    if not value:
        return ""
    return html.escape(value)

def validate_city(city: str):
    """Allow only safe characters."""
    return bool(re.match(r"^[A-Za-z0-9\s,.\-]+$", city))


# -----------------------------
# BACKGROUND + CSS
# -----------------------------
def add_bg(image_file):
    with open(image_file, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    st.markdown(
        f"""
        <style>

        /* Background */
        [data-testid="stAppViewContainer"] {{
            background: linear-gradient(rgba(0,0,0,0.25), rgba(0,0,0,0.25)),
                        url(data:image/jpg;base64,{encoded});
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
        }}

        /* TITLE → BLACK */
        h1 {{
            color: #000000 !important;
            font-weight: 800 !important;
            text-shadow: none !important;
        }}

        /* SUBTITLE + LABELS → WHITE */
        .stMarkdown p,
        .stMarkdown h2,
        .stMarkdown h3,
        label {{
            color: #ffffff !important;
            font-weight: 500 !important;
        }}
        /* Darker section titles */
        h2, h3 {{
            color: #000000 !important;
            font-weight: 800 !important;
        }}


        /* Inputs */
        [data-testid="stTextInput"] input {{
            background: white !important;
            color: black !important;
            font-weight: 500 !important;
            border-radius: 8px !important;
        }}

        /* Button */
        [data-testid="stButton"] button {{
            background: #4da6ff !important;
            color: white !important;
            font-weight: bold !important;
            border-radius: 8px !important;
        }}
        [data-testid="stButton"] button:hover {{
            background: #6bb7ff !important;
        }}

        /* Result Boxes */
        .st-result {{
            padding: 12px;
            border-radius: 10px;
            margin-top: 12px;
            font-weight: 600;
        }}

        .st-info {{
            background: #cfe7ff;
            border-left: 6px solid #66aaff;
        }}
        .st-good {{
            background: #e8fbe8;
            border-left: 6px solid #4cd964;
        }}
        .st-warn {{
            background: #fff2cc;
            border-left: 6px solid #ffcc00;
        }}
        .st-poor {{
            background: #ffe0b3;
            border-left: 6px solid #ff9900;
        }}
        .st-verypoor {{
            background: #ffcccc;
            border-left: 6px solid #ff3333;
        }}

        /* AQI Bar */
        .aqi-bar {{
            width: 100%;
            height: 18px;
            border-radius: 10px;
            margin-top: 10px;
            display: flex;
        }}
        .b1 {{ background: #009966; flex: 1; }}
        .b2 {{ background: #ffde33; flex: 1; }}
        .b3 {{ background: #ff9933; flex: 1; }}
        .b4 {{ background: #cc0033; flex: 1; }}
        .b5 {{ background: #660099; flex: 1; }}

        </style>
        """,
        unsafe_allow_html=True
    )


# -----------------------------
# AUTO-DETECT CITY
# -----------------------------
def auto_detect_city():
    try:
        r = requests.get("https://ipapi.co/json", timeout=5).json()
        return r.get("city", "")
    except:
        return ""


# -----------------------------
# API KEY
# -----------------------------
load_dotenv()
API_KEY = os.getenv("OWM_API_KEY")


# -----------------------------
# LOAD BACKGROUND CSS
# -----------------------------
add_bg("background.jpg")

st.title("🍃 EcoVitals – Air Quality & Health Risk Checker")
st.write("Check how your local air quality may affect your health.")


# -----------------------------
# AUTOFILL CITY FIELD
# -----------------------------
autocity = auto_detect_city()
city_raw = st.text_input("Enter your city name:", value=autocity)

city = sanitize_text(city_raw)


# -----------------------------
# VALIDATION
# -----------------------------
if city_raw and not validate_city(city_raw):
    st.error("Invalid characters in city name.")
    st.stop()


# -----------------------------
# HEALTH ADVICE
# -----------------------------
def advice_for_aqi(aqi):
    if aqi == 1:
        return "Air quality is good. You can enjoy outdoor activities."
    elif aqi == 2:
        return "Air quality is fair. Sensitive individuals should be cautious."
    elif aqi == 3:
        return "Moderate pollution. Limit long outdoor exposure."
    elif aqi == 4:
        return "Poor air quality. Wear a mask and avoid outdoor activities."
    else:
        return "Very poor air quality. Stay indoors and use air purification."


# -----------------------------
# API FUNCTIONS
# -----------------------------
def get_coords(city):
    url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={API_KEY}"
    try:
        d = requests.get(url, timeout=5).json()
        if d:
            return d[0]["lat"], d[0]["lon"]
        return None, None
    except:
        return None, None


def get_air(lat, lon):
    url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
    return requests.get(url).json()


def get_weather(lat, lon):
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
    return requests.get(url).json()


# -----------------------------
# BUTTON ACTION
# -----------------------------
if st.button("Check Health Impact"):

    if not city:
        st.error("Enter a city name.")
        st.stop()

    lat, lon = get_coords(city)
    if not lat:
        st.error("City not found.")
        st.stop()

    air = get_air(lat, lon)
    weather = get_weather(lat, lon)

    aqi = air["list"][0]["main"]["aqi"]
    components = air["list"][0]["components"]

    # Weather
    temp = weather["main"]["temp"]
    humidity = weather["main"]["humidity"]
    condition = weather["weather"][0]["description"].title()

    # AQI Box Class
    box_class = {
        1: "st-good",
        2: "st-info",
        3: "st-warn",
        4: "st-poor",
        5: "st-verypoor"
    }[aqi]

    # Display City
    st.markdown(f"<div class='st-result st-info'>City: <b>{city}</b></div>", unsafe_allow_html=True)

    # AQI BAR
    st.markdown("### AQI Level")
    st.markdown(
        f"""
        <div class='aqi-bar'>
            <div class='b1'></div>
            <div class='b2'></div>
            <div class='b3'></div>
            <div class='b4'></div>
            <div class='b5'></div>
        </div>
        <p><b>AQI: {aqi}</b></p>
        """,
        unsafe_allow_html=True
    )

    # AQI Advice Box
    st.markdown(
        f"<div class='st-result {box_class}'><b>{advice_for_aqi(aqi)}</b></div>",
        unsafe_allow_html=True
    )

    # Weather Box
    st.subheader("🌥 Weather Information")
    st.markdown(
        f"""
        <div class='st-result st-info'>
            Temperature: <b>{temp}°C</b><br>
            Humidity: <b>{humidity}%</b><br>
            Condition: <b>{condition}</b>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Pollutant Breakdown
    st.subheader("🔬 Pollutant Breakdown (µg/m³)")
    st.markdown(
        f"""
        <div class='st-result st-info'>
            PM2.5: <b>{components['pm2_5']}</b><br>
            PM10 : <b>{components['pm10']}</b><br>
            NO₂  : <b>{components['no2']}</b><br>
            SO₂  : <b>{components['so2']}</b><br>
            O₃   : <b>{components['o3']}</b>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption("Powered by OpenWeather API 🌍")
