# AI Weather App
(Free hosting : The first request after idle time can take about a minute.)

**Live demo:** https://ai-weather-app-frontend.vercel.app
(First request may be slow.)

## Architecture
```mermaid
flowchart LR
  U[User] --> F[Frontend: Vercel]
  F --> B[FastAPI: Render]
  B --> W[WeatherAPI.com]
  B --> G[Gemini]
  B --> D[(SQLite)]
```

## Stack
FastAPI, WeatherAPI.com, Gemini, SQLite, HTML/CSS/JS, pytest

## Run backend (Windows)
    cd backend
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn main:app --reload

Create `.env` in `backend` with GEMINI_API_KEY,
GEMINI_MODEL and WEATHER_API_KEY. Never commit it.

## Test
    python -m pytest

## Limitations
- History resets on Render restarts
- Global in-memory rate limit, no daily cap
- Umbrella advice uses current rain only
- AI output may be wrong
- CORS allows only the Vercel site
