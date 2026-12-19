"""주차각 v4.1 — 실시간 데이터 프록시 + 공공 API 어댑터 (미니앱 백엔드)

미니앱 안에서는 페이지가 바깥 네트워크에 직접 닿을 수 없습니다. 그래서 페이지는
`api/live` 만 부르고, 이 백엔드가 대신 조회해 정리한 JSON을 넘깁니다.

연결된 곳
  · Open-Meteo           서울 실시간 날씨 (키 없음)
  · 한국체육산업개발      올림픽공원 주차대수 (키 없음)
  · KOPIS                공연목록(pblprfr) XML 파싱 + 시설(prfplc/{mt10id}) 좌표·주차장 유무  ← KOPIS_API_KEY
  · 공공데이터포털 ①      전국주차장정보 표준데이터 (tn_pubr_prkplce_info_api) → 거점 주변 공영주차장  ← DATA_GO_KR_API_KEY
  · 공공데이터포털 ③      기상청 단기예보 (VilageFcstInfoService_2.0/getVilageFcst)  ← DATA_GO_KR_API_KEY
  · 공공데이터포털 ②      한국관광공사 KorService2 (searchFestival2) → 거점 주변 축제·행사  ← DATA_GO_KR_API_KEY
  · 서울 열린데이터광장    GetParkingInfo (http://openapi.seoul.go.kr:8088/...)  ← SEOUL_API_KEY
      ※ 이 백엔드 실행 환경은 8088 포트 아웃바운드가 막혀(Connection refused) 상류를
        직접 부를 수 없습니다. 그래서 8088이 열리는 Cloud Run 프록시
        (deploy/cloudrun/)를 두고 SEOUL_PROXY_URL로 그 주소를 받습니다.
        SEOUL_PROXY_URL이 있으면 키 없이도 실시간 대수가 켜집니다.

키는 환경변수(SEOUL_API_KEY, DATA_GO_KR_API_KEY, KOPIS_API_KEY) 또는 미니앱
데이터 디렉터리의 keys.json(0600, git 밖)에서 읽습니다. 키 값은 어떤 응답에도
싣지 않습니다.
"""

import json
import math
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(BASE_DIR, ".cache")
os.makedirs(DATA_DIR, exist_ok=True)

KST = ZoneInfo("Asia/Seoul")
TIMEOUT = 4.0
UA = "juchagak/4.1 (+public parking congestion prototype)"

WEATHER_PARAMS = (
    "&current=temperature_2m,precipitation,rain,snowfall,weather_code,wind_speed_10m"
    "&hourly=precipitation_probability,precipitation,snowfall"
    "&timezone=Asia%2FSeoul&forecast_days=2"
)
# 기본값은 서울 신사동 좌표 — v6.6.13부터 화면은 지금 고른 거점 좌표로 /api/weather?v=venId 를 부릅니다.
WEATHER_URL = "https://api.open-meteo.com/v1/forecast?latitude=37.5219&longitude=127.0286" + WEATHER_PARAMS


def _weather_url(lat, lng):
    return ("https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f" % (float(lat), float(lng))
            + WEATHER_PARAMS)
KSPONCO_URL = "https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504"

SEOUL_BASE = "http://openapi.seoul.go.kr:8088/{key}/json/GetParkingInfo/1/1000/"
# 8088 아웃바운드가 막힌 환경에서는 Cloud Run 프록시(또는 공개된 JSON)를 거칩니다.
#   SEOUL_PROXY_URL = "https://juchagak-seoul-proxy-xxx-du.a.run.app"  → {URL}/seoul-parking?start=1&end=1000
#   SEOUL_PROXY_URL = "https://.../seoul-parking.json"               → 그 파일을 그대로
SEOUL_PROXY = (os.environ.get("SEOUL_PROXY_URL") or os.environ.get("SEOUL_PROXY") or "").rstrip("/")
# 프록시가 잠깐 느리거나(캐시 MISS 때 상류 서울 API가 ~5초) 실패하면
# 노트북 PC 러너(JuchagakSeoulSync)가 5분마다 갱신하는 정적 JSON으로 폴백합니다.
SEOUL_PROXY_TIMEOUT = 5.8
SEOUL_STATIC_FALLBACKS = (
    "https://raw.githubusercontent.com/davidok7/juchagak/main/data/seoul_parking_live.json",
    "https://davidok7.github.io/juchagak/data/seoul_parking_live.json",
)
NATIONAL_API = "https://api.data.go.kr/openapi/tn_pubr_prkplce_info_api"
KOPIS_BASE = "https://www.kopis.or.kr/openApi/restful"
KMA_API = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
KOR_BASE = "https://apis.data.go.kr/B551011/KorService2"

NAT_TTL = 12 * 3600
NAT_MAX_PAGES = 25
KOPIS_EVENTS_TTL = 3600
KOPIS_FACILITY_TTL = 7 * 86400
KOPIS_DETAIL_TTL = 7 * 86400
# v6.5 — 행사 일정은 앞으로 120일치를 모아 2027-01 이후 공백을 없앱니다(App·Pages 같은 범위)
KOPIS_HORIZON_DAYS = 120
KOPIS_MAX_EVENTS = 400

# 거점 기준 좌표 (data.js의 anchor와 같은 값)
VENUES = {
    "olpark": {"name": "올림픽공원", "lat": 37.5163, "lng": 127.1264, "capacity": 2200,
               "kopis_query": "올림픽공원", "kopis_names": ["올림픽공원"], "signgu": "11"},
    "jamsil": {"name": "잠실종합운동장", "lat": 37.5124, "lng": 127.0742, "capacity": 876,
               "kopis_query": "잠실종합운동장", "kopis_names": ["잠실종합운동장"], "signgu": "11"},
    "gocheok": {"name": "고척스카이돔", "lat": 37.4981, "lng": 126.8671, "capacity": 484,
                "kopis_query": "고척스카이돔", "kopis_names": ["고척스카이돔"], "signgu": "11"},
    "coex": {"name": "코엑스", "lat": 37.5117, "lng": 127.0591, "capacity": 2648,
             "kopis_query": "코엑스", "kopis_names": ["코엑스", "코엑스아티움(Coex Artium)"], "signgu": "11"},
    "yeouido": {"name": "여의도(더현대 서울)", "lat": 37.5259, "lng": 126.9284, "capacity": 1000,
                "kopis_query": None, "kopis_names": [], "signgu": "11"},
    "sac": {"name": "예술의전당", "lat": 37.4783, "lng": 127.0116, "capacity": 1000,
            "kopis_query": "예술의전당", "kopis_names": ["예술의전당 [서울]"], "signgu": "11"},
    "bexco": {"name": "벡스코", "lat": 35.1689, "lng": 129.1360, "capacity": 1000,
              "kopis_query": "벡스코", "kopis_names": ["벡스코 (BEXCO)"], "signgu": "26"},
    "seoulgrand": {"name": "서울대공원", "lat": 37.4270, "lng": 127.0162, "capacity": 6616,
                   "kopis_query": "서울대공원", "kopis_names": ["과천 서울대공원"], "signgu": "41"},
}

# KOPIS dtguidance의 'HOL'(공휴일) 판정용 — 기간 내 영향 있는 고정 공휴일
FIXED_HOLIDAYS = {(1, 1), (3, 1), (5, 5), (6, 6), (8, 15), (10, 3), (10, 9), (12, 25)}


# ------------------------------------------------------------------ 키·캐시 유틸
def _load_keys():
    env = os.environ
    keys = {
        "seoul": env.get("SEOUL_API_KEY") or env.get("SEOUL_KEY") or "",
        "data_go_kr": env.get("DATA_GO_KR_API_KEY") or env.get("DATA_GO_KR_KEY") or "",
        "kopis": env.get("KOPIS_API_KEY") or env.get("KOPIS_KEY") or "",
        "kma": env.get("KMA_KEY") or env.get("DATA_GO_KR_API_KEY") or env.get("DATA_GO_KR_KEY") or "",
        "seoul_proxy": env.get("SEOUL_PROXY_URL") or env.get("SEOUL_PROXY") or "",
    }
    # 미니앱 백엔드 프로세스에는 vault 환경변수가 전달되지 않아서, 데이터 디렉터리
    # (git 밖, 0600)에 둔 keys.json에서 받는다. 값은 응답에 절대 싣지 않는다.
    try:
        with open(os.path.join(DATA_DIR, "keys.json"), "r", encoding="utf-8") as f:
            fk = json.load(f)
        for k, names in {
            "seoul": ["SEOUL_API_KEY", "SEOUL_KEY"],
            "data_go_kr": ["DATA_GO_KR_API_KEY", "DATA_GO_KR_KEY"],
            "kopis": ["KOPIS_API_KEY", "KOPIS_KEY"],
            "kma": ["KMA_KEY", "DATA_GO_KR_API_KEY", "DATA_GO_KR_KEY"],
            "seoul_proxy": ["SEOUL_PROXY_URL", "SEOUL_PROXY"],
        }.items():
            if not keys[k]:
                for n in names:
                    if fk.get(n):
                        keys[k] = fk[n]
                        break
    except Exception:
        pass
    return keys


KEYS = _load_keys()
if not SEOUL_PROXY and KEYS.get("seoul_proxy"):
    SEOUL_PROXY = str(KEYS["seoul_proxy"]).rstrip("/")


def _path(name):
    return os.path.join(DATA_DIR, name)


def _read_json(name, default=None):
    try:
        with open(_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(name, obj):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = _path(name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, _path(name))
    except Exception:
        pass


def _err(e):
    return f"{type(e).__name__}: {str(e)[:140]}"


def _to_int(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return None


def _to_float(v):
    try:
        return float(str(v).strip())
    except Exception:
        return None


def _today_kst():
    return datetime.now(KST).date()


def _hav(lat1, lng1, lat2, lng2):
    r = math.pi / 180
    dlat = (lat2 - lat1) * r
    dlng = (lng2 - lng1) * r
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin(dlng / 2) ** 2
    return 2 * 6371000 * math.asin(min(1.0, math.sqrt(h)))


def _http_get(url, timeout=TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _get_json(url, timeout=TIMEOUT):
    return json.loads(_http_get(url, timeout).decode("utf-8", "replace"))


def _run_parallel(fns, timeout, workers=None):
    """데몬 스레드로 병렬 실행하고 timeout 안에 끝난 것만 회수한다.
    (프로세스 종료를 늦추지 않도록 ThreadPoolExecutor 대신 데몬 스레드를 쓴다)"""
    out = {}
    items = list(fns.items())
    if not items:
        return out
    q = queue.Queue()
    todo = queue.Queue()
    for it in items:
        todo.put(it)
    n_threads = min(len(items), workers or len(items))

    def worker():
        while True:
            try:
                name, fn = todo.get_nowait()
            except queue.Empty:
                return
            try:
                q.put((name, fn(), None))
            except Exception as e:  # noqa: BLE001
                q.put((name, None, _err(e)))

    for _ in range(n_threads):
        threading.Thread(target=worker, daemon=True).start()
    end = time.time() + timeout
    while len(out) < len(items):
        left = end - time.time()
        if left <= 0:
            break
        try:
            name, val, err = q.get(timeout=left)
        except queue.Empty:
            break
        if err is None:
            out[name] = val
    return out


def _cached(name, ttl, fetch, retry_fail=45):
    rec = _read_json(name)
    now = time.time()
    if rec and rec.get("ok") and now - rec.get("ts", 0) < ttl:
        return rec
    if rec and (not rec.get("ok")) and now - rec.get("ts", 0) < retry_fail:
        return rec
    try:
        data = fetch()
        rec = {"ts": now, "ok": True, "data": data}
    except Exception as e:  # noqa: BLE001
        rec = {"ts": now, "ok": False, "error": _err(e), "data": (rec or {}).get("data")}
    _write_json(name, rec)
    return rec


# ------------------------------------------------------------------ Open-Meteo / KSPONCO
def _fetch_weather():
    return _get_json(WEATHER_URL, timeout=TIMEOUT)


def src_weather():
    return _cached("openmeteo.json", 600, _fetch_weather)


def src_weather_venue(vid):
    """v6.6.13 — 거점 좌표별 Open-Meteo 날씨(10분 캐시). /api/weather?v=venId 가 씁니다."""
    vid = vid if vid in VENUES else "olpark"
    v = VENUES[vid]
    return _cached("openmeteo_%s.json" % vid, 600,
                   lambda: _get_json(_weather_url(v["lat"], v["lng"]), timeout=TIMEOUT))


def _fetch_ksponco():
    raw = _get_json(KSPONCO_URL, timeout=TIMEOUT)
    if isinstance(raw, list) and raw:
        val = raw[0].get("parking_sum")
    elif isinstance(raw, dict):
        val = raw.get("parking_sum")
    else:
        val = None
    if val is None:
        raise ValueError("parking_sum 없음")
    return val


def src_ksponco():
    return _cached("ksponco.json", 60, _fetch_ksponco)


# ------------------------------------------------------------------ 서울 열린데이터광장
def _seoul_oper_hours(r):
    """WD_OPER_BGNG_TM/WD_OPER_END_TM → '24시간' 또는 '09:00~22:00'"""
    o = str(r.get("WD_OPER_BGNG_TM") or "").strip()
    c = str(r.get("WD_OPER_END_TM") or "").strip()
    if not o or not c:
        return ""
    if o in ("0000", "0001") and c in ("2400", "2359"):
        return "24시간"
    return f"{o[:2]}:{o[2:]}~{c[:2]}:{c[2:]}"


def _seoul_row(name, total, occ, updated, addr="", code="", typ="", pay="", hours=""):
    pct = round(occ / total * 100) if total and occ is not None else None
    return {"code": code, "name": name, "addr": addr, "type": typ, "total": total,
            "occupied": occ, "free": max(0, total - occ) if total is not None and occ is not None else None,
            "pct": pct, "updated": updated, "pay": pay, "operDay": hours}


def _seoul_from_raw(root):
    """GetParkingInfo 원본(dict) → 앱 공통 형태"""
    res = root.get("RESULT") or {}
    code = res.get("CODE") or ""
    if code and code != "INFO-000":
        raise RuntimeError(f"Seoul {code} {res.get('MESSAGE', '')}")
    out = []
    for r in root.get("row") or []:
        name = str(r.get("PKLT_NM") or "").strip()
        if not name:
            continue
        out.append(_seoul_row(
            name, _to_int(r.get("TPKCT")), _to_int(r.get("NOW_PRK_VHCL_CNT")),
            r.get("NOW_PRK_VHCL_UPDT_TM") or "", addr=r.get("ADDR") or "",
            code=r.get("PKLT_CD") or "", typ=r.get("PRK_TYPE_NM") or r.get("TYPE_NM") or "",
            pay=r.get("PAY_YN_NM") or r.get("PAY_YN") or "", hours=_seoul_oper_hours(r)))
    return {"list_total_count": root.get("list_total_count"), "rows": out}


def _seoul_from_compact(raw):
    """프록시의 ?compact=1 응답 → 앱 공통 형태"""
    rows = []
    for r in raw.get("rows") or []:
        name = str(r.get("name") or "").strip()
        if not name:
            continue
        rows.append(_seoul_row(
            name, _to_int(r.get("total")), _to_int(r.get("occupied")), r.get("updated") or "",
            addr=r.get("addr") or "", code=r.get("code") or "", typ=r.get("type") or "",
            pay=r.get("pay") or "", hours=r.get("operDay") or ""))
    return {"list_total_count": raw.get("list_total_count"), "rows": rows}


def _seoul_from_proxy_raw(raw):
    """프록시(또는 정적 JSON) 응답 → 앱 공통 형태"""
    if isinstance(raw, dict) and "GetParkingInfo" in raw:
        return _seoul_from_raw(raw.get("GetParkingInfo") or {})
    if isinstance(raw, dict) and isinstance(raw.get("rows"), list):
        if raw.get("status") not in (None, "on"):
            raise RuntimeError(f"proxy {raw.get('status')}: {raw.get('error') or raw.get('code') or ''}"[:160])
        return _seoul_from_compact(raw)
    raise RuntimeError("proxy 응답 형태를 해석할 수 없음")


def _fetch_seoul():
    """프록시가 설정돼 있으면 프록시로, 없으면 8088 직접(차단 환경에서는 실패).
    프록시가 느리거나 잠깐 실패하면 노트북이 5분마다 갱신하는 정적 JSON으로 폴백한다."""
    if SEOUL_PROXY:
        if SEOUL_PROXY.endswith(".json"):
            url = SEOUL_PROXY
        elif SEOUL_PROXY.endswith("/seoul-parking"):
            url = f"{SEOUL_PROXY}?start=1&end=1000"
        else:
            url = f"{SEOUL_PROXY}/seoul-parking?start=1&end=1000"
        try:
            return _seoul_from_proxy_raw(_get_json(url, timeout=SEOUL_PROXY_TIMEOUT))
        except Exception as e:  # noqa: BLE001 — 타임아웃·일시 오류 → 정적 JSON 폴백
            last = e
            for alt in SEOUL_STATIC_FALLBACKS:
                try:
                    raw = _get_json(alt, timeout=1.2)
                    if isinstance(raw, dict) and raw.get("status") == "on" and raw.get("rows"):
                        return _seoul_from_compact(raw)
                except Exception:  # noqa: BLE001
                    continue
            raise last
    if not KEYS["seoul"]:
        raise RuntimeError("SEOUL_API_KEY missing")
    url = SEOUL_BASE.format(key=urllib.parse.quote(KEYS["seoul"], safe=""))
    return _seoul_from_raw(_get_json(url, timeout=3.0).get("GetParkingInfo") or {})


def src_seoul():
    return _cached("seoul.json", 180, _fetch_seoul, retry_fail=120)


# ------------------------------------------------------------------ 전국주차장정보 표준데이터
def _is_near_any(lat, lng):
    for v in VENUES.values():
        if _hav(lat, lng, v["lat"], v["lng"]) <= 1500:
            return True
    return False


def _fmt_fee(r):
    info = (r.get("parkingchrgeInfo") or "").strip()
    if info == "무료":
        return "무료"
    bt = _to_int(r.get("basicTime"))
    bc = _to_int(r.get("basicCharge"))
    at = _to_int(r.get("addUnitTime"))
    ac = _to_int(r.get("addUnitCharge"))
    day = _to_int(r.get("dayCmmtkt"))
    parts = []
    if bt and bc:
        parts.append(f"{bt}분당 {bc:,}원")
    if bt and bc and at and ac and (at != bt or ac != bc):
        parts.append(f"추가 {at}분당 {ac:,}원")
    if day and day > 0:
        parts.append(f"1일 최대 {day:,}원")
    if not parts:
        return info or "유료"
    return " · ".join(parts)


def _fmt_hours(r):
    o = (r.get("weekdayOperOpenHhmm") or "").strip()
    c = (r.get("weekdayOperColseHhmm") or "").strip()
    if not o or not c:
        return "정보 없음"
    if o in ("00:00", "00:01") and c in ("23:59", "24:00"):
        return "24시간"
    return f"{o}~{c}"


def _compact_lot(r):
    lat = _to_float(r.get("latitude"))
    lng = _to_float(r.get("longitude"))
    if not lat or not lng:
        return None
    if not _is_near_any(lat, lng):
        return None
    return {
        "id": r.get("prkplceNo") or "", "name": str(r.get("prkplceNm") or "").strip(),
        "se": r.get("prkplceSe") or "", "type": r.get("prkplceType") or "",
        "addr": (r.get("rdnmadr") or r.get("lnmadr") or "").strip(),
        "cap": _to_int(r.get("prkcmprt")), "fee": _fmt_fee(r), "hours": _fmt_hours(r),
        "op": (r.get("institutionNm") or "").strip(), "tel": (r.get("phoneNumber") or "").strip(),
        "lat": round(lat, 6), "lng": round(lng, 6), "ref": r.get("referenceDate") or "",
    }


def _nat_fetch_page(page, timeout=8.0):
    q = urllib.parse.urlencode({"serviceKey": KEYS["data_go_kr"], "pageNo": page, "numOfRows": 1000, "type": "json"})
    raw = _get_json(NATIONAL_API + "?" + q, timeout=timeout)
    header = raw.get("header") or {}
    code = header.get("resultCode")
    if code not in ("00", "0"):
        raise RuntimeError(f"data.go.kr {code} {header.get('resultMsg')}")
    body = raw.get("body") or {}
    items = body.get("items") or []
    if isinstance(items, dict):
        items = items.get("item") or []
    lots = []
    for r in items:
        c = _compact_lot(r)
        if c:
            lots.append(c)
    return {"total": _to_int(body.get("totalCount")) or 0, "lots": lots, "num": len(items)}


def _nat_collect(page_list, deadline):
    q = queue.Queue()

    def work(p):
        try:
            r = _nat_fetch_page(p, timeout=7.0)
            _write_json(f"nat_p{p}.json", {"ts": time.time(), "lots": r["lots"], "total": r["total"]})
            q.put((p, None))
        except Exception as e:  # noqa: BLE001
            q.put((p, _err(e)))

    for p in page_list:
        threading.Thread(target=work, args=(p,), daemon=True).start()
    done = {}
    while len(done) < len(page_list):
        left = deadline - time.time()
        if left <= 0:
            break
        try:
            p, err = q.get(timeout=left)
        except queue.Empty:
            break
        done[p] = err
    return done


def _merge_nat_lots(recs):
    seen = set()
    out = []
    for rec in recs:
        for lot in rec.get("lots") or []:
            k = (lot.get("id") or "", lot.get("name") or "", lot.get("lat"), lot.get("lng"))
            if k in seen:
                continue
            seen.add(k)
            out.append(lot)
    return out


def src_national(budget=2.5):
    if not KEYS["data_go_kr"]:
        return {"ok": False, "error": "DATA_GO_KR_API_KEY missing", "lots": []}
    now = time.time()
    deadline = now + max(0.5, budget)
    meta = _read_json("nat_meta.json") or {}
    pages_total = meta.get("pages") or 0
    if not pages_total:
        try:
            r = _nat_fetch_page(1, timeout=min(6.0, max(2.0, budget)))
            total = r["total"] or r["num"]
            pages_total = max(1, min(NAT_MAX_PAGES, (total + 999) // 1000))
            _write_json("nat_p1.json", {"ts": time.time(), "lots": r["lots"], "total": total})
            _write_json("nat_meta.json", {"pages": pages_total, "total": total, "boot": time.time()})
        except Exception as e:  # noqa: BLE001
            recs = [x for x in (_read_json(f"nat_p{p}.json") for p in range(1, NAT_MAX_PAGES + 1)) if x]
            return {"ok": bool(recs), "error": _err(e), "lots": _merge_nat_lots(recs), "pages": 0}
    missing = []
    for p in range(1, pages_total + 1):
        rec = _read_json(f"nat_p{p}.json")
        if not rec or now - rec.get("ts", 0) > NAT_TTL:
            missing.append(p)
    if missing and deadline - time.time() > 0.3:
        _nat_collect(missing, deadline)
    recs = [x for x in (_read_json(f"nat_p{p}.json") for p in range(1, pages_total + 1)) if x]
    lots = _merge_nat_lots(recs)
    still_missing = [p for p in range(1, pages_total + 1) if not _read_json(f"nat_p{p}.json")]
    complete = len(recs) >= pages_total and not still_missing
    return {"ok": bool(recs), "complete": complete, "pages": pages_total, "have": len(recs), "lots": lots}


def _norm_name(s):
    s = re.sub(r"\([^)]*\)", "", str(s or ""))
    s = re.sub(r"\s+", "", s)
    for suf in ("공영주차장", "주차장"):
        if s.endswith(suf) and len(s) > len(suf):
            s = s[: -len(suf)]
            break
    return s


def build_alt_parking(lots, seoul_rows):
    smap = {}
    for r in seoul_rows or []:
        k = _norm_name(r.get("name"))
        if k:
            smap.setdefault(k, r)
    out = {}
    for vid, v in VENUES.items():
        cands = []
        for lot in lots:
            d = _hav(v["lat"], v["lng"], lot["lat"], lot["lng"])
            if d > 1500:
                continue
            if (lot.get("se") or "") != "공영":
                continue
            if (lot.get("cap") or 0) < 10:
                continue
            cands.append((d, lot))
        cands.sort(key=lambda x: x[0])
        picked = []
        seen = set()
        for d, lot in cands:
            key = (_norm_name(lot["name"]), round(lot["lat"], 4), round(lot["lng"], 4))
            if key in seen:
                continue
            seen.add(key)
            item = dict(lot)
            item["dist"] = int(round(d))
            rt = smap.get(_norm_name(lot["name"]))
            if rt and rt.get("total"):
                item["realtime"] = {
                    "total": rt.get("total"), "occupied": rt.get("occupied"),
                    "free": rt.get("free"), "pct": rt.get("pct"),
                    "updated": rt.get("updated"), "name": rt.get("name"),
                }
            picked.append(item)
            if len(picked) >= 6:
                break
        if picked:
            out[vid] = picked
    return out


# ------------------------------------------------------------------ KOPIS (XML)
WEEKDAYS = {"월": 0, "화": 1, "수": 2, "목": 3, "금": 4, "토": 5, "일": 6}


def _kopis_url(path, params):
    p = dict(params)
    p["service"] = KEYS["kopis"]
    return f"{KOPIS_BASE}/{path}?" + urllib.parse.urlencode(p)


def _xml_text(el, tag):
    x = el.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def _parse_kopis_date(s):
    try:
        y, m, d = [int(x) for x in str(s).replace("-", ".").split(".")[:3]]
        return date(y, m, d)
    except Exception:
        return None


def _last_paren(s):
    s = str(s or "").strip()
    if not s.endswith(")"):
        return ""
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        if s[i] == ")":
            depth += 1
        elif s[i] == "(":
            depth -= 1
            if depth == 0:
                return s[i + 1: -1].strip()
    return ""


def _clean_hall(fcltynm):
    g = _last_paren(fcltynm)
    g = re.sub(r"\([^)]*\)", "", g).strip()
    return g or str(fcltynm or "").strip()


def _parse_dtguidance(text):
    rules = {"days": {}, "hol": [], "any": []}
    if not text:
        return rules
    for part in re.split(r",(?![^()]*\))", str(text)):
        part = part.strip()
        if not part:
            continue
        m = re.search(r"([^()]+?)\(([^()]*)\)", part)
        if not m:
            continue
        label = m.group(1).strip()
        times = re.findall(r"(\d{1,2}:\d{2})", m.group(2))
        times = [f"{int(t.split(':')[0]):02d}:{t.split(':')[1]}" for t in times]
        if not times:
            continue
        up = label.upper()
        if "HOL" in up or "공휴일" in label:
            rules["hol"].extend(times)
            continue
        if "평일" in label:
            for w in range(0, 5):
                rules["days"].setdefault(w, []).extend(times)
            continue
        if "주말" in label:
            for w in (5, 6):
                rules["days"].setdefault(w, []).extend(times)
            continue
        if "매일" in label or "전일" in label:
            for w in range(7):
                rules["days"].setdefault(w, []).extend(times)
            continue
        matched = False
        wd_hits = re.findall(r"([월화수목금토일])\s*요일", label)
        for ch in wd_hits:
            rules["days"].setdefault(WEEKDAYS[ch], []).extend(times)
            matched = True
        if not matched:
            for ch, w in WEEKDAYS.items():
                if ch in label and "요일" not in label:
                    rules["days"].setdefault(w, []).extend(times)
                    matched = True
        if not matched:
            rules["any"].extend(times)
    return rules


def _fetch_kopis_facilities():
    list_fns = {}
    for vid, v in VENUES.items():
        qname = v.get("kopis_query")
        if not qname:
            continue
        q = {"shprfnmfct": qname, "cpage": 1, "rows": 30}
        if v.get("signgu"):
            q["signgucode"] = v["signgu"]
        list_fns[vid] = (lambda q=q: ET.fromstring(_http_get(_kopis_url("prfplc", q), timeout=5)))
    roots = _run_parallel(list_fns, 5.0)
    plan = {}
    for vid, root in roots.items():
        v = VENUES[vid]
        names = set(v.get("kopis_names") or [])
        qname = v.get("kopis_query")
        for db in root.findall("db"):
            nm = _xml_text(db, "fcltynm")
            mid = _xml_text(db, "mt10id")
            if mid and (nm in names or nm == qname):
                plan.setdefault(mid, vid)
    det_fns = {mid: (lambda mid=mid: ET.fromstring(_http_get(_kopis_url(f"prfplc/{mid}", {}), timeout=5)))
               for mid in list(plan.keys())[:12]}
    dets = _run_parallel(det_fns, 5.0, workers=8)
    out = {}
    for mid, root in dets.items():
        vid = plan.get(mid)
        db = root.find("db")
        if db is None or not vid:
            continue
        halls = []
        for m in db.findall("./mt13s/mt13"):
            halls.append({
                "id": _xml_text(m, "mt13id"),
                "name": _xml_text(m, "prfplcnm"),
                "seats": _to_int(re.sub(r"[^\d]", "", _xml_text(m, "seatscale") or "")) or None,
            })
        out.setdefault(vid, []).append({
            "mt10id": mid, "name": _xml_text(db, "fcltynm"), "adres": _xml_text(db, "adres"),
            "lat": _to_float(_xml_text(db, "la")), "lng": _to_float(_xml_text(db, "lo")),
            "parking": _xml_text(db, "parkinglot"), "tel": _xml_text(db, "telno"),
            "seats": _to_int(re.sub(r"[^\d]", "", _xml_text(db, "seatscale") or "")) or None,
            "halls": halls,
        })
    return out


def _kopis_detail(mid):
    rec = _read_json(f"kd_{mid}.json")
    if rec and rec.get("detail") and time.time() - rec.get("ts", 0) < KOPIS_DETAIL_TTL:
        return rec["detail"]
    root = ET.fromstring(_http_get(_kopis_url(f"pblprfr/{mid}", {}), timeout=6))
    db = root.find("db")
    if db is None:
        raise ValueError("KOPIS detail db 없음")
    detail = {t: _xml_text(db, t) for t in (
        "mt20id", "mt13id", "mt10id", "prfnm", "fcltynm", "prfpdfrom", "prfpdto",
        "dtguidance", "prfstate", "area", "genrenm", "poster")}
    _write_json(f"kd_{mid}.json", {"ts": time.time(), "detail": detail})
    return detail


def _norm_title(s):
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", str(s or "").lower())


def _build_kopis_events(facilities, details):
    today = _today_kst()
    horizon = today + timedelta(days=KOPIS_HORIZON_DAYS)
    events = {vid: [] for vid in VENUES}
    for d in details:
        vid = d.get("_venue")
        if vid not in VENUES:
            continue
        v = VENUES[vid]
        facs = facilities.get(vid) or []
        dfrom = _parse_kopis_date(d.get("prfpdfrom"))
        dto = _parse_kopis_date(d.get("prfpdto"))
        if not dfrom or not dto:
            continue
        rules = _parse_dtguidance(d.get("dtguidance"))
        hall = _clean_hall(d.get("fcltynm"))
        seats = None
        for f in facs:
            for h in f.get("halls") or []:
                if h.get("id") == d.get("mt13id") and h.get("seats"):
                    seats = h["seats"]
            if seats is None and f.get("mt10id") == d.get("mt10id"):
                seats = f.get("seats")
        seats = seats or 300
        cars = int(max(12, min(v["capacity"] * 0.85, round(seats * 0.0786))))
        cur = max(dfrom, today)
        last = min(dto, horizon)
        has_rules = bool(rules["days"] or rules["hol"] or rules["any"])
        while cur <= last:
            times = list(rules["days"].get(cur.weekday(), []))
            if (cur.month, cur.day) in FIXED_HOLIDAYS:
                times += rules["hol"]
            times += rules["any"]
            if not has_rules:
                times = ["19:30"]
            for t in sorted(set(times)):
                hh, mm = [int(x) for x in t.split(":")]
                end_min = min(hh * 60 + mm + 120, 23 * 60 + 59)
                events[vid].append({
                    "date": cur.isoformat(), "start": f"{hh:02d}:{mm:02d}",
                    "end": f"{end_min // 60:02d}:{end_min % 60:02d}",
                    "title": d.get("prfnm") or "", "hall": hall, "cars": cars,
                    "src": "KOPIS", "mt20id": d.get("mt20id") or "",
                    "genre": d.get("genrenm") or "", "poster": d.get("poster") or "",
                })
            cur += timedelta(days=1)
    for vid, arr in events.items():
        seen = set()
        out = []
        for e in sorted(arr, key=lambda x: (x["date"], x["start"], x["title"])):
            k = (e["date"], e["start"], _norm_title(e["title"]))
            if k in seen:
                continue
            seen.add(k)
            out.append(e)
        events[vid] = out[:KOPIS_MAX_EVENTS]
    return events


def src_kopis(budget=6.0):
    if not KEYS["kopis"]:
        return {"ts": time.time(), "ok": False, "error": "KOPIS_API_KEY missing",
                "complete": False, "data": {"events": {}, "facilities": {}}}
    now = time.time()
    rec = _read_json("kopis_events.json")
    if rec and rec.get("ok") and rec.get("complete") and now - rec.get("ts", 0) < KOPIS_EVENTS_TTL:
        return rec
    deadline = now + max(0.5, budget)

    frec = _read_json("kopis_facilities.json")
    if not (frec and frec.get("ok") and now - frec.get("ts", 0) < KOPIS_FACILITY_TTL):
        try:
            frec = {"ts": now, "ok": True, "data": _fetch_kopis_facilities()}
        except Exception as e:  # noqa: BLE001
            frec = {"ts": now, "ok": False, "error": _err(e), "data": (frec or {}).get("data") or {}}
        _write_json("kopis_facilities.json", frec)
    facilities = frec.get("data") or {}
    if not facilities:
        return {"ts": now, "ok": False, "error": frec.get("error") or "KOPIS 시설 조회 실패",
                "complete": False, "data": {"events": {}, "facilities": {}}}

    today = _today_kst()
    list_fns = {}
    for vid, facs in facilities.items():
        v = VENUES[vid]
        for f in facs:
            fname = f.get("name") or ""
            q = {"stdate": today.strftime("%Y%m%d"), "eddate": (today + timedelta(days=KOPIS_HORIZON_DAYS)).strftime("%Y%m%d"),
                 "cpage": 1, "rows": 100, "shprfnmfct": fname}
            if v.get("signgu"):
                q["signgucode"] = v["signgu"]

            def fetch_list(q=q):
                root = ET.fromstring(_http_get(_kopis_url("pblprfr", q), timeout=6))
                return [{"mt20id": _xml_text(db, "mt20id"), "fcltynm": _xml_text(db, "fcltynm")}
                        for db in root.findall("db")]

            list_fns[f"{vid}|{fname}"] = fetch_list

    res = _run_parallel(list_fns, max(0.5, min(3.5, deadline - time.time())), workers=8)
    perf = []
    seen = set()
    for key, items in res.items():
        vid, fname = key.split("|", 1)
        for it in items:
            mid = it.get("mt20id")
            if not mid or (vid, mid) in seen:
                continue
            if it.get("fcltynm") == fname or _norm_title(it.get("fcltynm")) == _norm_title(fname):
                seen.add((vid, mid))
                perf.append((vid, mid))

    details = []
    missing = []
    for vid, mid in perf:
        drec = _read_json(f"kd_{mid}.json")
        if drec and drec.get("detail") and now - drec.get("ts", 0) < KOPIS_DETAIL_TTL:
            det = dict(drec["detail"])
            det["_venue"] = vid
            details.append(det)
        else:
            missing.append((vid, mid))

    fetched = {}
    if missing and deadline - time.time() > 0.3:
        fetched = _run_parallel({mid: (lambda m=mid: _kopis_detail(m)) for _, mid in missing},
                                max(0.3, deadline - time.time()), workers=12)
        for vid, mid in missing:
            det = fetched.get(mid)
            if det:
                det = dict(det)
                det["_venue"] = vid
                details.append(det)

    complete = all(mid in fetched for _, mid in missing)
    events = _build_kopis_events(facilities, details)
    rec = {"ts": now, "ok": True, "complete": complete,
           "data": {"events": events, "facilities": facilities, "performances": len(perf)},
           "details_have": len(details)}
    if complete:
        _write_json("kopis_events.json", rec)
    else:
        # 부분 결과는 캐시에 확정 저장하지 않고, 다음 호출이 이어서 채우게 둔다.
        rec["partial"] = True
    return rec


# ------------------------------------------------------------------ 기상청 단기예보
def _kma_base(now):
    times = ["0200", "0500", "0800", "1100", "1400", "1700", "2000", "2300"]
    cands = []
    for delta in (0, 1):
        d = (now - timedelta(days=delta)).date()
        for t in times:
            dt = datetime.strptime(d.strftime("%Y%m%d") + t, "%Y%m%d%H%M").replace(tzinfo=KST)
            if dt + timedelta(minutes=15) <= now:
                cands.append(dt)
    return max(cands)


def _kma_fields(v):
    out = {}
    if v.get("TMP") is not None:
        out["tmp"] = _to_float(v.get("TMP"))
    if v.get("POP") not in (None, ""):
        out["pop"] = _to_int(v.get("POP"))
    if v.get("PTY") not in (None, ""):
        out["pty"] = _to_int(v.get("PTY")) or 0
    if v.get("SKY") not in (None, ""):
        out["sky"] = _to_int(v.get("SKY"))
    if v.get("WSD") not in (None, ""):
        out["wsd"] = _to_float(v.get("WSD"))
    if v.get("PCP"):
        out["pcp"] = str(v.get("PCP")).strip()
    if v.get("SNO"):
        out["sno"] = str(v.get("SNO")).strip()
    return out


def _fetch_kma():
    if not KEYS["kma"]:
        raise RuntimeError("KMA key missing")
    now = datetime.now(KST)
    base = _kma_base(now)
    q = urllib.parse.urlencode({
        "serviceKey": KEYS["kma"], "pageNo": 1, "numOfRows": 1000, "dataType": "JSON",
        "base_date": base.strftime("%Y%m%d"), "base_time": base.strftime("%H%M"), "nx": 60, "ny": 127})
    raw = _get_json(KMA_API + "?" + q, timeout=5)
    hdr = raw.get("response", {}).get("header", {})
    if hdr.get("resultCode") != "00":
        raise RuntimeError(f"KMA {hdr.get('resultCode')} {hdr.get('resultMsg')}")
    items = raw.get("response", {}).get("body", {}).get("items", {}).get("item", []) or []
    raw_hours = {}
    for it in items:
        fd, ft, cat = it.get("fcstDate"), it.get("fcstTime"), it.get("category")
        if not fd or not ft or not cat:
            continue
        key = f"{fd[0:4]}-{fd[4:6]}-{fd[6:8]}T{ft[0:2]}:{ft[2:4]}"
        raw_hours.setdefault(key, {})[cat] = it.get("fcstValue")
    t0 = now.strftime("%Y-%m-%dT%H:00")
    t1 = (now + timedelta(days=2)).strftime("%Y-%m-%dT23:00")
    hours = {k: _kma_fields(v) for k, v in sorted(raw_hours.items()) if t0 <= k <= t1}
    if not hours:
        raise RuntimeError("KMA 빈 응답")
    keys = sorted(hours.keys())
    curkey = next((k for k in keys if k >= t0), keys[0])
    return {"base": base.strftime("%Y-%m-%d %H:%M"), "grid": [60, 127], "now_key": curkey,
            "now": hours[curkey], "hours": hours}


def src_kma():
    return _cached("kma.json", 600, _fetch_kma)


# ------------------------------------------------------------------ 한국관광공사 KorService2
def _fmt_k_date(s):
    s = str(s or "")
    return f"{s[0:4]}-{s[4:6]}-{s[6:8]}" if len(s) >= 8 else s


def _fetch_festivals():
    if not KEYS["data_go_kr"]:
        raise RuntimeError("DATA_GO_KR_API_KEY missing")
    today = _today_kst()
    end = today + timedelta(days=21)
    items = []
    for ld in ("11", "26", "41"):
        page = 1
        while page <= 5:
            q = urllib.parse.urlencode({
                "serviceKey": KEYS["data_go_kr"], "numOfRows": 100, "pageNo": page,
                "MobileOS": "ETC", "MobileApp": "Juchagak", "_type": "json", "arrange": "A",
                "lDongRegnCd": ld, "eventStartDate": today.strftime("%Y%m%d"),
                "eventEndDate": end.strftime("%Y%m%d")})
            raw = _get_json(KOR_BASE + "/searchFestival2?" + q, timeout=6)
            body = raw.get("response", {}).get("body", {}) or {}
            it = body.get("items") or {}
            it = it.get("item", []) if isinstance(it, dict) else (it or [])
            items.extend(it)
            total = _to_int(body.get("totalCount")) or 0
            if page * 100 >= total or not it:
                break
            page += 1
    out = {}
    for x in items:
        lat, lng = _to_float(x.get("mapy")), _to_float(x.get("mapx"))
        if not lat or not lng:
            continue
        best = None
        for vid, v in VENUES.items():
            d = _hav(v["lat"], v["lng"], lat, lng)
            if d <= 3000 and (best is None or d < best[0]):
                best = (d, vid)
        if not best:
            continue
        d, vid = best
        out.setdefault(vid, []).append({
            "title": x.get("title") or "", "start": _fmt_k_date(x.get("eventstartdate")),
            "end": _fmt_k_date(x.get("eventenddate")), "addr": x.get("addr1") or "",
            "tel": x.get("tel") or "", "dist": int(round(d)), "contentid": x.get("contentid") or "",
        })
    for vid in list(out.keys()):
        out[vid].sort(key=lambda e: e["dist"])
        out[vid] = out[vid][:6]
    return out


def src_festivals():
    return _cached("festivals.json", 3 * 3600, _fetch_festivals)


# --------------------------------------------------- AKEI 국내전시일정 (v6.5)
# 공공 API 가 없는 전시·박람회 일정을 한국전시산업진흥회 게시판에서 모음니다.
# 미니앱 화면이 Pages JSON 을 직접 받을 수 없어서, 백엔드가 직접 한 번 모아 캐시합니다.
# (게시판은 앞으로의 일정을 싣고, 새 전시가 등록될 때마다 다음 새로고침에 들어옵니다)
AKEI_LIST = "https://www.akei.or.kr/bbs/board.php?bo_table=schedule"
AKEI_TTL = 6 * 3600
AKEI_VENUE_KW = {
    "olpark": ["올림픽공원", "KSPO"], "jamsil": ["잠실"], "gocheok": ["고척"],
    "coex": ["코엑스", "COEX"], "yeouido": ["더현대", "여의도"],
    "sac": ["예술의전당", "한가람"], "bexco": ["벡스코", "BEXCO"],
    "seoulgrand": ["서울대공원", "과천"],
}
AKEI_CARS = {"coex": 900, "bexco": 700, "olpark": 400, "sac": 300, "yeouido": 300,
             "jamsil": 300, "gocheok": 300, "seoulgrand": 200}
_AKEI_LOCK = {"on": False}


def _parse_akei_page(html_text):
    out = []
    for chunk in html_text.split('<li class="content_sc_li"')[1:]:
        m = re.search(r"<strong><p>(.*?)</p>", chunk, re.S)
        per = re.search(r"기\s*간\s*:\s*(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})", chunk)
        loc = re.search(r"장\s*소\s*:\s*([^<]+)", chunk)
        if not (m and per and loc):
            continue
        title = re.sub(r"<[^>]+>", "", m.group(1))
        title = re.sub(r"\s+", " ", title).replace("\xa0", " ").strip()
        if not title:
            continue
        out.append({"title": title, "from": per.group(1), "to": per.group(2),
                    "place": loc.group(1).replace("\xa0", " ").strip()})
    return out


def _akei_refresh():
    items = []
    try:
        for p in range(1, 13):
            try:
                rows = _parse_akei_page(_http_get(f"{AKEI_LIST}&page={p}", timeout=6).decode("utf-8", "replace"))
            except Exception as e:  # noqa: BLE001
                if not items:
                    _write_json("akei_items.json", {"ts": time.time(), "ok": False, "error": _err(e), "items": []})
                break
            if not rows:
                break
            items.extend(rows)
        if items:
            _write_json("akei_items.json", {"ts": time.time(), "ok": True, "items": items})
    finally:
        _AKEI_LOCK["on"] = False


def akei_events():
    """AKEI 게시판 → 거점별 날짜 단위 전시 일정. 캐시가 오래되면 백그라운드로 새로 받습니다."""
    rec = _read_json("akei_items.json")
    now = time.time()
    if (not rec or now - rec.get("ts", 0) > AKEI_TTL) and not _AKEI_LOCK["on"]:
        _AKEI_LOCK["on"] = True
        threading.Thread(target=_akei_refresh, daemon=True).start()
    items = (rec or {}).get("items") or []
    if not items:
        return {}, 0
    today = _today_kst()
    horizon = today + timedelta(days=60)
    out = {}
    for it in items:
        dfrom = _parse_kopis_date(it.get("from"))
        dto = _parse_kopis_date(it.get("to"))
        if not dfrom or not dto or dto < today or dfrom > horizon:
            continue
        place = it.get("place") or ""
        vid = None
        for k, kws in AKEI_VENUE_KW.items():
            if any(kw.lower() in place.lower() for kw in kws):
                vid = k
                break
        if not vid:
            continue
        cur = max(dfrom, today)
        last = min(dto, horizon)
        while cur <= last:
            wd = cur.weekday()
            out.setdefault(vid, []).append({
                "date": cur.isoformat(), "start": "10:00", "end": "19:00" if wd >= 5 else "18:00",
                "title": it.get("title") or "", "hall": place,
                "cars": AKEI_CARS.get(vid, 300), "src": "AKEI",
                "rangeFrom": dfrom.isoformat(), "rangeTo": dto.isoformat(), "timeEstimated": True,
            })
            cur += timedelta(days=1)
    for vid in list(out.keys()):
        seen = set()
        rows = []
        for e in sorted(out[vid], key=lambda x: (x["date"], x["title"])):
            k = (e["date"], _norm_title(e["title"]))
            if k in seen:
                continue
            seen.add(k)
            rows.append(e)
        out[vid] = rows[:KOPIS_MAX_EVENTS]
    return out, len(items)


# ------------------------------------------------------ 발행된 행사 일정 파일(v6.5)
# tools/fetch_events.py 가 매일 만들어 커밋하는 data/events_live.json. 미니앱 폴더에
# 이 파일이 함께 실려 오면 전시(AKEI)·장기 일정을 그대로 합칩니다. 공연(KOPIS)은
# 이 백엔드가 직접 더 새것을 받아 오므로 파일 쪽 KOPIS 행은 건너뜁니다.
_EV_LIVE = {"ts": 0.0, "data": {}}


def _events_live_extra():
    now = time.time()
    if _EV_LIVE["data"] and now - _EV_LIVE["ts"] < 300:
        return _EV_LIVE["data"]
    path = os.path.join(BASE_DIR, "data", "events_live.json")
    data = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            j = json.load(f)
        if isinstance(j, dict):
            data = j
    except Exception:
        data = {}
    _EV_LIVE["ts"] = now
    _EV_LIVE["data"] = data
    return data


def _merge_events(base, extra):
    out = {vid: list(rows) for vid, rows in (base or {}).items()}
    for vid, rows in (extra.get("venues") or {}).items():
        if not isinstance(rows, list):
            continue
        bucket = out.setdefault(vid, [])
        seen = {(r.get("date"), _norm_title(r.get("title")), (r.get("start") or "")[:2]) for r in bucket}
        for r in rows:
            if not isinstance(r, dict):
                continue
            if str(r.get("src") or "KOPIS").upper() == "KOPIS":
                continue
            k = (r.get("date"), _norm_title(r.get("title")), (r.get("start") or "")[:2])
            if k in seen:
                continue
            seen.add(k)
            bucket.append(r)
    return out


# ------------------------------------------------------------------ 상태·라우트
def _fail_status(rec):
    err = str((rec or {}).get("error") or "")
    if "Connection refused" in err or "ConnectionRefused" in err or "Errno 111" in err:
        return "blocked"
    return "error"


def _src_entry(sid, rec, key_name, count=None, force_key=None):
    has_key = force_key if force_key is not None else bool(KEYS.get(key_name))
    if not has_key:
        st = "key"
    elif rec and rec.get("ok"):
        st = "on"
    elif rec:
        st = _fail_status(rec)
    else:
        st = "loading"
    e = {"id": sid, "status": st}
    if rec and rec.get("error"):
        e["error"] = str(rec["error"])[:120]
    if count is not None:
        e["count"] = count
    return e


def _payload_sources(weather_rec, ksponco_rec, seoul_rec, nat_res, kma_rec, kopis_rec, fest_rec):
    nat_count = None
    if isinstance(nat_res, dict) and nat_res.get("ok"):
        # alt_parking 계산용 전체 lots 수 대신 거점별로 추린 결과 수를 따로 싣는다 (live()에서 count 채움)
        nat_count = nat_res.get("count")
    return [
        {"id": "ksponco", "status": "on" if (ksponco_rec or {}).get("ok") else ("error" if ksponco_rec else "loading")},
        {"id": "openmeteo", "status": "on" if (weather_rec or {}).get("ok") else ("error" if weather_rec else "loading")},
        _src_entry("kopis", kopis_rec, "kopis", sum(len(v) for v in ((kopis_rec or {}).get("data") or {}).get("events", {}).values()) if (kopis_rec or {}).get("ok") else None),
        _src_entry("data-go-kr", {"ok": bool(isinstance(nat_res, dict) and nat_res.get("ok")), "error": (nat_res or {}).get("error") if isinstance(nat_res, dict) else None}, "data_go_kr", nat_res.get("count") if isinstance(nat_res, dict) else None),
        _src_entry("kma", kma_rec, "kma"),
        _src_entry("kor-service2", fest_rec, "data_go_kr", sum(len(v) for v in ((fest_rec or {}).get("data") or {}).values()) if (fest_rec or {}).get("ok") else None),
        _src_entry("seoul-parking", seoul_rec, "seoul", ((seoul_rec or {}).get("data") or {}).get("list_total_count") if (seoul_rec or {}).get("ok") else None, force_key=bool(SEOUL_PROXY or KEYS.get("seoul"))),
    ]


@app.get("/api/weather")
def weather_venue():
    """거점 좌표 기준 Open-Meteo 날씨 — 미니앱·로컬 백엔드용(v6.6.13).
    q: v=<거점 id> (olpark·jamsil·gocheok·coex·yeouido·sac·bexco·seoulgrand) → Open-Meteo 응답 그대로."""
    vid = (request.args.get("v") or "olpark").strip()
    if vid not in VENUES:
        vid = "olpark"
    v = VENUES[vid]
    rec = src_weather_venue(vid)
    data = rec.get("data") if rec and (rec.get("ok") or rec.get("data")) else None
    return jsonify({"ok": bool(rec and rec.get("ok")), "venue": vid, "name": v["name"],
                    "lat": v["lat"], "lng": v["lng"], "weather": data,
                    "error": (rec or {}).get("error") if not (rec or {}).get("ok") else None})


@app.get("/api/live")
def live():
    t0 = time.time()
    tasks = {
        "weather": src_weather,
        "ksponco": src_ksponco,
        "seoul": src_seoul,
        "national": lambda: src_national(budget=2.5),
        "kma": src_kma,
        "kopis": lambda: src_kopis(budget=5.0),
        "festivals": src_festivals,
    }
    res = _run_parallel(tasks, 8.4)

    wrec = res.get("weather") or _read_json("openmeteo.json") or {}
    krec = res.get("ksponco") or _read_json("ksponco.json") or {}
    srec = res.get("seoul") or _read_json("seoul.json") or {}
    marec = res.get("kma") or _read_json("kma.json") or {}
    korec = res.get("kopis") or _read_json("kopis_events.json") or {}
    frec = res.get("festivals") or _read_json("festivals.json") or {}
    nres = res.get("national")
    if not isinstance(nres, dict):
        recs = [x for x in (_read_json(f"nat_p{p}.json") for p in range(1, NAT_MAX_PAGES + 1)) if x]
        nres = {"ok": bool(recs), "lots": _merge_nat_lots(recs)}

    seoul_rows = ((srec.get("data") or {}).get("rows") or []) if srec.get("ok") else []
    lots = nres.get("lots") or []
    alt_parking = build_alt_parking(lots, seoul_rows)
    events = ((korec.get("data") or {}).get("events") or {}) if korec.get("ok") else {}
    live_extra = _events_live_extra()
    akei, akei_items = akei_events()
    events = _merge_events(events, {"venues": akei})
    events = _merge_events(events, live_extra)
    facilities = ((korec.get("data") or {}).get("facilities") or {}) if korec.get("ok") else {}
    festivals = (frec.get("data") or {}) if frec.get("ok") else {}
    kma = marec.get("data") if marec.get("ok") else None

    counts = {
        "national_lots": sum(len(v) for v in alt_parking.values()),
        "kopis_events": sum(len(v) for v in events.values()),
        "kopis_performances": ((korec.get("data") or {}).get("performances") or 0) if korec.get("ok") else 0,
        "festivals": sum(len(v) for v in festivals.values()),
        "seoul_live": len(seoul_rows),
        "events_horizon_days": KOPIS_HORIZON_DAYS,
        "events_live_file": sum(len(v) for v in ((live_extra.get("venues") or {})).values()),
        "akei_items": akei_items,
        "akei_events": sum(len(v) for v in akei.values()),
    }
    nres_for_src = dict(nres)
    nres_for_src["count"] = counts["national_lots"]

    facs_small = {}
    for vid, facs in facilities.items():
        facs_small[vid] = [{
            "mt10id": f.get("mt10id"), "name": f.get("name"), "adres": f.get("adres"),
            "lat": f.get("lat"), "lng": f.get("lng"), "parking": f.get("parking"),
            "seats": f.get("seats"),
        } for f in facs]

    payload = {
        "weather": wrec.get("data") if wrec and (wrec.get("ok") or wrec.get("data")) else None,
        "parking": {"olpark": krec.get("data") if krec and (krec.get("ok") or krec.get("data")) else None},
        "kma": kma,
        "seoul_parking": {
            "status": "on" if srec.get("ok") else _fail_status(srec) if srec else "loading",
            "error": srec.get("error") if not srec.get("ok") else None,
            "via": "proxy" if SEOUL_PROXY else "direct",
            "rows": seoul_rows[:200],
        },
        "events_kopis": events,
        "kopis_facilities": facs_small,
        "alt_parking": alt_parking,
        "festivals": festivals,
        "counts": counts,
        "sources": _payload_sources(wrec, krec, srec, nres_for_src, marec, korec, frec),
        "fetched_at": datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    # 오래 걸린 호출이 있으면 알려 둔다 (디버그·검증용, 값은 고정적이지 않음 → load에는 안 넣음)
    payload["_ms"] = int((time.time() - t0) * 1000)
    return jsonify(payload)


@app.get("/api/warm")
def warm():
    job = request.args.get("job", "all")
    out = {"job": job}
    if job in ("national", "all"):
        r = src_national(budget=8.0)
        out["national"] = {"ok": r.get("ok"), "complete": r.get("complete"), "pages": r.get("pages"),
                           "have": r.get("have"), "lots": len(r.get("lots") or []), "error": r.get("error")}
    if job in ("kopis", "all"):
        r = src_kopis(budget=8.0)
        ev = ((r.get("data") or {}).get("events") or {})
        out["kopis"] = {"ok": r.get("ok"), "complete": r.get("complete"), "error": r.get("error"),
                        "performances": ((r.get("data") or {}).get("performances") if r.get("data") else 0),
                        "events": sum(len(v) for v in ev.values()), "details_have": r.get("details_have")}
    if job in ("quick", "all"):
        r = _run_parallel({"weather": src_weather, "ksponco": src_ksponco, "seoul": src_seoul,
                           "kma": src_kma, "festivals": src_festivals}, 8.0)
        out["quick"] = {k: bool((v or {}).get("ok")) for k, v in r.items()}
        out["quick_err"] = {k: (v or {}).get("error") for k, v in r.items() if not (v or {}).get("ok")}
    return jsonify(out)


@app.get("/api/sources")
def sources():
    def st(name):
        rec = _read_json(name)
        return {"ok": bool(rec and rec.get("ok")), "ts": (rec or {}).get("ts"),
                "error": (rec or {}).get("error") if rec and not rec.get("ok") else None}
    return jsonify(ok=True, keys=sorted([k for k, v in KEYS.items() if v]),
                   seoul_proxy=SEOUL_PROXY or None,
                   caches={"weather": st("openmeteo.json"), "ksponco": st("ksponco.json"),
                           "seoul": st("seoul.json"), "kma": st("kma.json"),
                           "kopis": st("kopis_events.json"), "festivals": st("festivals.json"),
                           "national_meta": _read_json("nat_meta.json")})


PROMO_LOCAL = os.path.join(BASE_DIR, "data", "promo_config.json")
PROMO_REMOTE = "https://davidok7.github.io/juchagak/data/promo_config.json"
_PROMO_CACHE = {"ts": 0.0, "cfg": None}


def _promo_config():
    """data/promo_config.json — 미니앱 폴더에는 data/*.json 이 실리지 않아
    로컬 파일이 없거나 꺼져 있으면 저장소(Pages)의 같은 파일을 읽어 옵니다. 5분 캐시."""
    now = time.time()
    if _PROMO_CACHE["cfg"] is not None and now - _PROMO_CACHE["ts"] < 300:
        return _PROMO_CACHE["cfg"]
    cfg = {}
    try:
        with open(PROMO_LOCAL, "r", encoding="utf-8") as f:
            j = json.load(f)
        if isinstance(j, dict):
            cfg = j
    except Exception:
        cfg = {}
    if not cfg.get("enabled"):
        try:
            j = _get_json(PROMO_REMOTE, timeout=3.0)
            if isinstance(j, dict) and j.get("enabled") is not None:
                cfg = j
        except Exception:
            pass
    _PROMO_CACHE.update(ts=now, cfg=cfg)
    return cfg


@app.get("/api/promo")
def promo():
    """팝업·프로모션 설정 (data/promo_config.json). 기본은 enabled:false 라 아무것도 뜨지 않습니다."""
    cfg = _promo_config()
    safe = {k: v for k, v in cfg.items() if "key" not in k.lower() and "secret" not in k.lower()}
    safe.setdefault("enabled", False)
    return jsonify(safe)


@app.get("/api/events")
def events_feed():
    """지금 이 기기가 보는 행사 일정”(공연 + 전시) — 자동 갱신 동작 확인용"""
    r = src_kopis(budget=6.0)
    events = ((r.get("data") or {}).get("events") or {}) if r.get("ok") else {}
    extra = _events_live_extra()
    akei, akei_items = akei_events()
    merged = _merge_events(_merge_events(events, {"venues": akei}), extra)
    return jsonify(ok=True, horizon_days=KOPIS_HORIZON_DAYS,
                   generated_at=datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S"),
                   kopis_ok=bool(r.get("ok")), kopis_error=r.get("error"),
                   akei_items=akei_items, live_file_generated_at=extra.get("generated_at"),
                   counts={vid: len(v) for vid, v in merged.items()}, events=merged)


# ------------------------------------------------ v6.6 익명 클릭 카운터(개인 식별 정보 없음)
# 미니앱 화면은 바깥 네트워크에 닿지 못하므로, 미니앱에서는 이 백엔드가
# 거점·입출구 클릭 횟수(숫자)만 받아 데이터 디렉터리에 모읍니다.
# IP·기기·위치·연락처는 받지도 저장하지도 않습니다.
_ANON_LOCK = threading.Lock()
_ANON_RE = re.compile(r"^[a-z0-9_-]{1,96}$")


def _anon_key(raw):
    k = str(raw or "").strip().lower()
    return k if _ANON_RE.match(k) else None


def _anon_load():
    d = _read_json("anon_counts.json", {})
    return d if isinstance(d, dict) else {}


@app.get("/api/anon")
def anon_get():
    key = _anon_key(request.args.get("key"))
    if not key:
        return jsonify(ok=False, error="bad key", value=0), 400
    with _ANON_LOCK:
        data = _anon_load()
        val = int(data.get(key) or 0)
    return jsonify(ok=True, key=key, value=max(0, val))


@app.post("/api/anon")
def anon_hit():
    body = request.get_json(silent=True) or {}
    key = _anon_key(body.get("key") or request.form.get("key") or request.args.get("key"))
    if not key:
        return jsonify(ok=False, error="bad key", value=0), 400
    with _ANON_LOCK:
        data = _anon_load()
        if key not in data and len(data) >= 5000:
            return jsonify(ok=False, error="counter limit", value=int(data.get(key) or 0)), 429
        val = min(9999999, int(data.get(key) or 0) + 1)
        data[key] = val
        _write_json("anon_counts.json", data)
    return jsonify(ok=True, key=key, value=val)


@app.get("/api/load")
def load():
    # 열 때마다 바뀌는 값은 넣지 않습니다(불필요한 새로고침 요구를 막기 위해).
    return jsonify(ok=True, app="juchagak", version="v6.6.0", venues=8,
                   apis=["ksponco", "openmeteo", "kopis", "data-go-kr", "kma", "kor-service2", "seoul-parking", "akei"])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)
