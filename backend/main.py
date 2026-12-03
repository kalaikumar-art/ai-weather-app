import os
import httpx
import sqlite3
from limiter import allow_request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai

load_dotenv()
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])
class Advice(BaseModel):
    summary: str
    clothing: str
    umbrella_needed: bool

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@app.get("/")
def home():
    return {"message": "Weather app is running"}



async def fetch_weather(city: str):
    async with httpx.AsyncClient() as client:
        geo = await client.get(GEOCODE_URL, params={"name": city, "count": 1})
        geo_data = geo.json()

        if "results" not in geo_data:
            raise HTTPException(status_code=404, detail="City not found")

        place = geo_data["results"][0]

        weather = await client.get(
            FORECAST_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
            },
        )
        if weather.status_code != 200:
           print("Open-Meteo error:", weather.status_code, weather.text, flush=True)
           raise HTTPException(status_code=503, detail="Weather service unavailable. Try again later.")

        current = weather.json()["current"]

    return {
        "city": place["name"],
        "country": place.get("country"),
        "temperature_c": current["temperature_2m"],
        "humidity_percent": current["relative_humidity_2m"],
        "wind_speed_kmh": current["wind_speed_10m"],
        "precipitation_mm": current["precipitation"],
    }
@app.get("/weather")
async def get_weather(city: str):
    return await fetch_weather(city)

@app.get("/advice")
async def get_advice(city: str):

    if not allow_request():
        raise HTTPException(status_code=429, detail="Too many requests. Try again in a minute.")
    data = await fetch_weather(city)
    prompt = (
        "You are a weather assistant. Use ONLY the data below. "
        "summary: one short sentence about how it feels. "
        "clothing: name specific clothes and fabric. "
        "umbrella_needed: true only if precipitation_mm is above 0. "
        f"Data: {data}"
    )
    try:
      response = await gemini_client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": Advice,
        },
    )
    except Exception as e:
        print(e)
        raise HTTPException(status_code=503, detail="AI is unavailable, try again later")

    if response.parsed is None:
        raise HTTPException(status_code=502, detail="AI gave an invalid answer")

    save_history(data["city"], response.parsed)
    return {"weather": data, "advice": response.parsed}

DB_FILE = "history.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT,
            summary TEXT,
            clothing TEXT,
            umbrella_needed INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


init_db()
def save_history(city: str, advice: Advice):
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "INSERT INTO history (city, summary, clothing, umbrella_needed) VALUES (?, ?, ?, ?)",
        (city, advice.summary, advice.clothing, advice.umbrella_needed),
    )
    conn.commit()
    conn.close()

@app.get("/history")
def get_history():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM history ORDER BY id DESC LIMIT 10").fetchall()
    conn.close()
    return [dict(row) for row in rows]