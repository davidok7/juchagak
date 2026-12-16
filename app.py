"""주차각 v4 — 실시간 데이터 프록시 + 공공 API 어댑터 (미니앱 백엔드)

미니앱 안에서는 페이지가 바깥 네트워크에 직접 닿을 수 없습니다. 그래서 페이지는
`api/live` 만 부르고, 이 백엔드가 대신 조회해 원본 JSON을 넘깁니다.

지금 키 없이 연결되는 곳
  · 서울 실시간 날씨   — Open-Meteo
  · 올림픽공원 주차대수 — 한국체육산업개발 공개 API

키만 넣으면 바로 붙는 곳 (환경변수)
  · SEOUL_API_KEY     서울 열린데이터광장 「서울시 공영주차장 실시간 정보」
  · DATA_GO_KR_KEY    공공데이터포털 「전국주차장정보 표준데이터」
  · KOPIS_KEY         KOPIS 공연예술통합전산망 공연목록
  · KMA_KEY           기상청 단기예보 조회

어댑터는 모두 같은 규격(dict)으로 값을 돌려줍니다. 그래서 페이지 쪽 data.js 의
VENUES / alts 와 똑같은 모양으로 섹터에 병합할 수 있습니다.

  실시간 주차:  {"<거점id>": 잔여면수 or 점유대수, ...}
  주차장 목록:  [{"id","name","region","types","lat","lng","capacity","fee","hours","source"}]
  공연 일정:    [{"venueId","date","start","end","title","hall","source"}]
"""

import json
import os
import time
import urllib.parse
import urllib.request

from flask import Flask, jsonify

app = Flask(__name__)

DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
CACHE_PATH = os.path.join(DATA_DIR, "live.json")
TTL_SECONDS = 120
TIMEOUT = 4.0

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=37.5219&longitude=127.0286"
    "&current=temperature_2m,precipitation,rain,snowfall,weather_code,wind_speed_10m"
    "&hourly=precipitation_probability,precipitation,snowfall"
    "&timezone=Asia%2FSeoul&forecast_days=2"
)
KSPONCO_URL = "https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504"

KEYS = {
    "seoul": os.environ.get("SEOUL_API_KEY"),
    "data_go_kr": os.environ.get("DATA_GO_KR_KEY"),
    "kopis": os.environ.get("KOPIS_KEY"),
    "kma": os.environ.get("KMA_KEY"),
}

# 서울 열린데이터광장 실시간 공영주차장 (키가 있을 때만)
SEOUL_PARKING_URL = (
    "http://openapi.seoul.go.kr:8088/{key}/json/GetParkingInfo/1/1000/"
)
# 공공데이터포털 전국주차장정보 표준데이터
DATA_GO_KR_PARKING_URL = (
    "https://api.data.go.kr/openapi/tn_pubr_public_parking_info_api"
    "?serviceKey={key}&pageNo=1&numOfRows=1000&type=json"
)
# KOPIS 공연목록
KOPIS_URL = (
    "http://www.kopis.or.kr/openapi/restful/pblprfr"
    "?service={key}&stdate={start}&eddate={end}&cpage=1&rows=200"
)


def _get_json(url, tries=2):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "juchagak/4.0 (+parking prediction prototype)"})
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


# ------------------------------------------------------------------ 어댑터
def adapt_seoul_parking():
    """서울 열린데이터광장 → {"공영주차장 이름": 잔여면수}. 키 없으면 None."""
    if not KEYS["seoul"]:
        return None
    try:
        raw = _get_json(SEOUL_PARKING_URL.format(key=KEYS["seoul"]))
        rows = raw.get("GetParkingInfo", {}).get("row", [])
        out = {}
        for r in rows:
            name = (r.get("PKLT_NM") or "").strip()
            spare = r.get("TPKCT") or r.get("NOW_PRK_VHCL_CNT")
            try:
                spare = int(float(spare))
            except (TypeError, ValueError):
                continue
            if name:
                out[name] = spare
        return out
    except Exception:
        return None


def adapt_national_parking():
    """공공데이터포털 전국주차장정보 → 거점과 같은 규격의 주차장 목록."""
    if not KEYS["data_go_kr"]:
        return None
    try:
        raw = _get_json(DATA_GO_KR_PARKING_URL.format(key=KEYS["data_go_kr"]))
        rows = raw.get("response", {}).get("body", {}).get("items", []) or raw.get("items", [])
        out = []
        for i, r in enumerate(rows[:400]):
            name = r.get("prkPlceNm") or r.get("주차장명")
            if not name:
                continue
            try:
                lat = float(r.get("latitude") or r.get("위도") or 0) or None
                lng = float(r.get("longitude") or r.get("경도") or 0) or None
                cap = int(float(r.get("prkcmprt") or r.get("주차구획수") or 0)) or None
            except (TypeError, ValueError):
                lat = lng = cap = None
            out.append({
                "id": "pub-" + str(i),
                "name": name,
                "region": r.get("rdnmadr") or r.get("소재지도로명주소") or "",
                "types": ["park"],
                "lat": lat,
                "lng": lng,
                "capacity": cap,
                "fee": r.get("parkingChrgInfo") or r.get("주차요금정보") or "",
                "hours": r.get("operHh") or r.get("운영시간") or "",
                "source": "공공데이터포털 전국주차장정보",
            })
        return out
    except Exception:
        return None


def adapt_kopis(days=14):
    """KOPIS 공연목록 → 거점에 붙일 수 있는 공연 일정. 키 없으면 None."""
    if not KEYS["kopis"]:
        return None
    today = time.strftime("%Y%m%d")
    end = time.strftime("%Y%m%d", time.localtime(time.time() + days * 86400))
    try:
        req = urllib.request.Request(KOPIS_URL.format(key=KEYS["kopis"], start=today, end=end),
                                     headers={"User-Agent": "juchagak/4.0"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", "replace")
        out = []
        for block in body.split("<db>"):
            if "<prfnm>" not in block:
                continue
            def tag(t):
                i = block.find("<%s>" % t)
                j = block.find("</%s>" % t)
                return block[i + len(t) + 2:j].strip() if i >= 0 and j > i else ""
            out.append({
                "title": tag("prfnm"), "hall": tag("fcltynm"),
                "start": tag("prfpdfrom"), "end": tag("prfpdto"),
                "venue": tag("fcltynm"), "source": "KOPIS",
            })
        return out
    except Exception:
        return None


def source_status():
    return [
        {"id": "ksponco", "status": "on"},
        {"id": "openmeteo", "status": "on"},
        {"id": "seoul-parking", "status": "on" if KEYS["seoul"] else "key"},
        {"id": "data-go-kr", "status": "on" if KEYS["data_go_kr"] else "key"},
        {"id": "kopis", "status": "on" if KEYS["kopis"] else "key"},
        {"id": "kma", "status": "on" if KEYS["kma"] else "key"},
    ]


# ------------------------------------------------------------------ 라우트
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
        "sources": source_status(),
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }

    seoul = adapt_seoul_parking()
    if seoul:
        payload["public_parking"] = seoul
    national = adapt_national_parking()
    if national:
        payload["venues_extra"] = national

    _write_cache(payload, now)
    return jsonify(payload)


@app.get("/api/sources")
def sources():
    return jsonify(ok=True, sources=source_status(), keys=sorted([k for k, v in KEYS.items() if v]))


@app.get("/api/load")
def load():
    # 열 때마다 바뀌는 값은 넣지 않습니다(불필요한 새로고침 요구를 막기 위해).
    return jsonify(ok=True, app="juchagak", version="v4", venues=8, sources=source_status())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
