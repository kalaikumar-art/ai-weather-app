from fastapi.testclient import TestClient
from main import app
import main

client = TestClient(app)


def test_home():
    res = client.get("/")
    assert res.status_code == 200


def test_bad_city():
    res = client.get("/weather?city=asdfgh")
    assert res.status_code == 404


def test_ai_failure(monkeypatch):
    async def fake_weather(city):
        return {"city": "Erode"}

    async def broken_ai(**kwargs):
        raise Exception("fake failure")

    monkeypatch.setattr(main, "fetch_weather", fake_weather)
    monkeypatch.setattr(main.gemini_client.aio.models, "generate_content", broken_ai)

    res = client.get("/advice?city=Erode")
    assert res.status_code == 503

import limiter

def test_rate_limit_blocks_sixth_request():
    limiter.request_times.clear()
    results = [limiter.allow_request() for i in range(6)]
    assert results == [True, True, True, True, True, False]
    limiter.request_times.clear()