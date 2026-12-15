"""주차각 — 실시간 데이터 프록시 (미니앱 백엔드)

미니앱 안에서는 페이지가 바깥 네트워크에 직접 닿을 수 없습니다. 그래서 페이지는
`api/live` 만 부르고, 이 백엔드가 대신 두 곳을 조회해 원본 JSON을 그대로 넘깁니다.

  · 서울 실시간 날씨   — Open-Meteo (키 필요 없음)
  · 올림픽공원 주차대수 — 한국체육산업개발 공개 API (키 필요 없음, CORS 허용)

실패하면 마지막 성공값을 그대로 돌려주고, 그것도 없으면 null 을 돌려줍니다.
페이지는 null 이면 "예측"으로 표시합니다.
"""

import json
import os
import time
import urllib.request

from flask import Flask, jsonify

app = Flask(__name__)

DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
CACHE_PATH = os.path.join(DATA_DIR, "live.json")
TTL_SECONDS = 120
TIMEOUT = 3.5

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=37.5219&longitude=127.0286"
    "&current=temperature_2m,precipitation,rain,snowfall,weather_code,wind_speed_10m"
    "&hourly=precipitation_probability,precipitation,snowfall"
    "&timezone=Asia%2FSeoul&forecast_days=2"
)
KSPONCO_URL = "https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504"


def _get_json(url, tries=2):
    """일시 실패를 대비해 한 번 더 시도합니다."""
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "juchagak/2.0 (+parking prediction prototype)"})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.4)
    raise last


def _read_cache():
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _write_cache(payload, ts):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = CACHE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(payload, _ts=ts), f, ensure_ascii=False)
        os.replace(tmp, CACHE_PATH)
    except Exception:
        pass


def _parking_sum(raw):
    if isinstance(raw, list) and raw:
        return raw[0].get("parking_sum")
    if isinstance(raw, dict):
        return raw.get("parking_sum")
    return None


@app.get("/api/live")
def live():
    now = time.time()
    cached = _read_cache()
    if cached and now - cached.get("_ts", 0) < TTL_SECONDS:
        return jsonify({k: v for k, v in cached.items() if k != "_ts"})

    weather = None
    try:
        weather = _get_json(WEATHER_URL)
    except Exception:
        weather = cached.get("weather")

    parking = None
    try:
        parking = _parking_sum(_get_json(KSPONCO_URL))
    except Exception:
        parking = (cached.get("parking") or {}).get("olpark")

    payload = {
        "weather": weather,
        "parking": {"olpark": parking},
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    _write_cache(payload, now)
    return jsonify(payload)


@app.get("/api/load")
def load():
    # 열 때마다 바뀌는 값은 넣지 않습니다(불필요한 새로고침 요구를 막기 위해).
    return jsonify(ok=True, app="juchagak", version="v2")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
