"""주차각 — 서울 열린데이터광장 8088 아웃바운드 프록시 (Google Cloud Run)

왜 필요한가
  서울 열린데이터광장 `GetParkingInfo`(공영주차장 실시간 주차대수)는 **포트 8088(HTTP)** 로만
  열려 있습니다. 미니앱 백엔드(app.py)와 작업 셸은 8088 아웃바운드가 막혀 있어
  (`Connection refused`) 실시간 대수를 받지 못합니다.
  이 서비스는 **443(HTTPS)** 으로 요청을 받아 8088로 대신 조회하고, 결과를
  CORS 허용 헤더와 함께 돌려줍니다. Cloud Run은 8088 아웃바운드가 열려 있습니다.

엔드포인트
  GET /seoul-parking?start=1&end=1000
      → `http://openapi.seoul.go.kr:8088/{KEY}/json/GetParkingInfo/{start}/{end}/` 원본 JSON 그대로
  GET /seoul-parking?start=1&end=1000&compact=1
      → 앱이 바로 쓰는 축약 JSON {status, rows[], list_total_count, fetched_at, cache}
  GET /healthz
      → {ok, key, cache_age, upstream}   (키 값은 절대 싣지 않습니다)
  OPTIONS *
      → 204 + CORS

환경변수
  SEOUL_API_KEY   (필수)  서울 열린데이터광장 인증키 — 응답·로그·오류문에 싣지 않습니다.
  CACHE_TTL       (선택)  인메모리 캐시 초. 기본 180
  SEOUL_UPSTREAM  (선택)  기본 http://openapi.seoul.go.kr:8088 (시험용으로만 바꿉니다)
  ALLOW_ORIGIN    (선택)  CORS 허용 오리진. 기본 *

캐시는 인스턴스 메모리에만 둡니다(3분). 상류가 실패하면 마지막 정상 응답을
`X-Cache: STALE` 로 계속 내려서 화면이 비지 않게 합니다.
"""

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

from flask import Flask, Response, jsonify, request

app = Flask(__name__)

KEY = (os.environ.get("SEOUL_API_KEY") or os.environ.get("SEOUL_KEY") or "").strip()
UPSTREAM = (os.environ.get("SEOUL_UPSTREAM") or "http://openapi.seoul.go.kr:8088").rstrip("/")
CACHE_TTL = int(os.environ.get("CACHE_TTL") or 180)
ALLOW_ORIGIN = os.environ.get("ALLOW_ORIGIN") or "*"
UA = "juchagak-cloudrun-proxy/1.0 (+seoul open data relay)"
KST = timezone(timedelta(hours=9))
MAX_ROWS = 1000

_cache = {}          # "start:end" -> {"ts": float, "body": bytes}
_lock = threading.Lock()


def _kst_now():
    return datetime.now(KST)


def _cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = ALLOW_ORIGIN
    resp.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Max-Age"] = "86400"
    resp.headers["Cache-Control"] = "public, max-age=60"
    return resp


def _err(msg, code=502, status="error"):
    r = jsonify({"status": status, "error": msg, "fetched_at": _kst_now().strftime("%Y-%m-%dT%H:%M:%S")})
    r.status_code = code
    return _cors(r)


def _int(v, default, lo, hi):
    try:
        n = int(str(v).strip())
    except Exception:
        return default
    return max(lo, min(hi, n))


def _upstream_get(start, end, timeout=4.5):
    """상류(8088) 원본 JSON 본문(bytes). 키는 URL 안에만 있고 바깥으로 나가지 않습니다."""
    url = f"{UPSTREAM}/{urllib.parse.quote(KEY, safe='')}/json/GetParkingInfo/{start}/{end}/"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _fetch(start, end):
    """캐시 조회 → 필요하면 상류 호출. (body, cache_state) 반환. 실패 시 예외."""
    key = f"{start}:{end}"
    now = time.time()
    with _lock:
        rec = _cache.get(key)
    if rec and now - rec["ts"] < CACHE_TTL:
        return rec["body"], "HIT"
    last_exc = None
    for attempt in (1, 2):
        try:
            body = _upstream_get(start, end)
            json.loads(body.decode("utf-8", "replace"))       # 형태 확인(깨진 응답 방지)
            with _lock:
                _cache[key] = {"ts": time.time(), "body": body}
            return body, "MISS"
        except Exception as e:                                # noqa: BLE001
            last_exc = e
            if attempt == 1:
                time.sleep(0.4)
    with _lock:
        rec = _cache.get(key)
    if rec:
        return rec["body"], "STALE"
    raise last_exc if last_exc else RuntimeError("upstream failed")


def _short_err(e):
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTPError {e.code}"
    if isinstance(e, urllib.error.URLError):
        return f"URLError {str(e.reason)[:80]}"
    return f"{type(e).__name__}: {str(e)[:100]}"


def _num(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return None


def _hours(row):
    o = str(row.get("WD_OPER_BGNG_TM") or "").strip()
    c = str(row.get("WD_OPER_END_TM") or "").strip()
    if not o or not c:
        return ""
    if o in ("0000", "0001") and c in ("2400", "2359"):
        return "24시간"
    return f"{o[:2]}:{o[2:]}~{c[:2]}:{c[2:]}"


def _compact(body):
    """앱(app.py·app.js)이 쓰는 축약 형태로 정리합니다."""
    raw = json.loads(body.decode("utf-8", "replace"))
    root = raw.get("GetParkingInfo") or {}
    res = root.get("RESULT") or {}
    code = str(res.get("CODE") or "")
    rows = []
    for r in root.get("row") or []:
        name = str(r.get("PKLT_NM") or "").strip()
        if not name:
            continue
        total = _num(r.get("TPKCT"))
        occ = _num(r.get("NOW_PRK_VHCL_CNT"))
        rows.append({
            "code": r.get("PKLT_CD") or "",
            "name": name,
            "addr": r.get("ADDR") or "",
            "type": r.get("PRK_TYPE_NM") or r.get("TYPE_NM") or "",
            "total": total,
            "occupied": occ,
            "free": max(0, total - occ) if (total is not None and occ is not None) else None,
            "pct": round(occ / total * 100) if (total and occ is not None) else None,
            "updated": r.get("NOW_PRK_VHCL_UPDT_TM") or "",
            "pay": r.get("PAY_YN_NM") or r.get("PAY_YN") or "",
            "operDay": _hours(r),
            "tel": r.get("TELNO") or "",
        })
    return {
        "status": "on" if (not code or code == "INFO-000") else "error",
        "code": code,
        "message": res.get("MESSAGE") or "",
        "list_total_count": root.get("list_total_count"),
        "rows": rows,
        "fetched_at": _kst_now().strftime("%Y-%m-%dT%H:%M:%S"),
    }


@app.get("/seoul-parking")
def seoul_parking():
    if not KEY:
        return _err("SEOUL_API_KEY not configured on the proxy", code=503, status="key")
    start = _int(request.args.get("start"), 1, 1, 100000)
    end = _int(request.args.get("end"), 1000, 1, 100000)
    if end < start:
        start, end = end, start
    if end - start + 1 > MAX_ROWS:
        end = start + MAX_ROWS - 1
    compact = str(request.args.get("compact") or "") in ("1", "true", "yes")
    t0 = time.time()
    try:
        body, state = _fetch(start, end)
    except Exception as e:                                     # noqa: BLE001
        return _err(f"upstream {_short_err(e)}", code=502, status="error")
    if compact:
        try:
            payload = _compact(body)
        except Exception as e:                                 # noqa: BLE001
            return _err(f"parse {_short_err(e)}", code=502, status="error")
        payload["cache"] = state
        payload["ms"] = int((time.time() - t0) * 1000)
        if state == "STALE":
            payload["stale"] = True
        r = jsonify(payload)
        r.status_code = 200 if payload["status"] == "on" else 502
        r.headers["X-Cache"] = state
        r.headers["X-Upstream-Ms"] = str(payload["ms"])
        return _cors(r)
    resp = Response(body, mimetype="application/json; charset=utf-8")
    resp.headers["X-Cache"] = state
    resp.headers["X-Upstream-Ms"] = str(int((time.time() - t0) * 1000))
    return _cors(resp)


@app.get("/healthz")
def healthz():
    now = time.time()
    with _lock:
        ages = [round(now - v["ts"]) for v in _cache.values()]
    r = jsonify(ok=bool(KEY), key=bool(KEY), cache_entries=len(ages),
                cache_age=max(ages) if ages else None, ttl=CACHE_TTL,
                upstream=UPSTREAM, now=_kst_now().strftime("%Y-%m-%dT%H:%M:%S"))
    return _cors(r)


@app.after_request
def _cors_all(resp):
    """모든 응답(자동 OPTIONS 포함)에 CORS 헤더를 붙입니다."""
    return _cors(resp)


@app.get("/")
def index():
    r = jsonify(service="juchagak-seoul-proxy", version="1.0",
                endpoints={"/seoul-parking": "GET ?start=1&end=1000[&compact=1]",
                           "/healthz": "GET"},
                key_configured=bool(KEY), ttl=CACHE_TTL)
    return _cors(r)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT") or 8080))
