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
import uuid
from collections import deque
from datetime import datetime, timezone, timedelta

from flask import Flask, Response, jsonify, request, stream_with_context
from flask.json.provider import DefaultJSONProvider

import juchagak_ai as ai

app = Flask(__name__)


class _JuchagakJSON(DefaultJSONProvider):
    """키 순서를 그대로 두고(attribution 이 맨 앞) 한글을 이스케이프하지 않습니다."""
    sort_keys = False
    ensure_ascii = False


app.json = _JuchagakJSON(app)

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
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = (
        "Content-Type, Accept, Authorization, Mcp-Session-Id, MCP-Protocol-Version, Last-Event-ID")
    resp.headers["Access-Control-Expose-Headers"] = "Mcp-Session-Id, MCP-Protocol-Version"
    resp.headers["Access-Control-Max-Age"] = "86400"
    if "Cache-Control" not in resp.headers:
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


@app.get("/health")
@app.get("/healthz")
def healthz():
    """상태 확인. `*.run.app` 도메인은 Google Frontend 가 `/healthz` 를 가로채므로
    외부에서는 `/health` 를 쓰세요(같은 응답)."""
    now = time.time()
    with _lock:
        ages = [round(now - v["ts"]) for v in _cache.values()]
    try:
        feed = ai.Engine().feed
        feed_info = {"venues": len(feed.venues), "generated_at": feed.doc.get("generated_at")}
    except Exception as e:                                     # noqa: BLE001
        feed_info = {"error": f"{type(e).__name__}: {str(e)[:120]}"}
    r = jsonify(ok=bool(KEY), key=bool(KEY), cache_entries=len(ages),
                cache_age=max(ages) if ages else None, ttl=CACHE_TTL,
                upstream=UPSTREAM, now=_kst_now().strftime("%Y-%m-%dT%H:%M:%S"),
                ai_feed=feed_info, mcp={"endpoint": "/mcp", "protocol": ai.PROTOCOL_VERSION,
                                        "tools": len(ai.TOOLS), "version": ai.FEED_VERSION})
    return _cors(r)


@app.after_request
def _cors_all(resp):
    """모든 응답(자동 OPTIONS 포함)에 CORS 헤더를 붙입니다."""
    return _cors(resp)


@app.get("/")
def index():
    r = jsonify(service="juchagak-seoul-proxy", version="1.1",
                endpoints={"/seoul-parking": "GET ?start=1&end=1000[&compact=1]",
                           "/mcp": "POST (JSON-RPC 2.0 · MCP Streamable HTTP) · GET(SSE) · DELETE",
                           "/v1/parking-recommend": "GET ?venue=olpark&date=YYYY-MM-DD",
                           "/v1/detour": "GET ?venue=olpark",
                           "/v1/events": "GET ?venue=olpark&days=30",
                           "/v1/venues": "GET",
                           "/.well-known/mcp.json": "GET",
                           "/health": "GET (상태 확인 · /healthz 는 run.app 에서 가로채짐)"},
                attribution=ai.ATTRIBUTION,
                key_configured=bool(KEY), ttl=CACHE_TTL)
    return _cors(r)


# ============================================================================
# 주차각 AI 피드 — MCP 서버(JSON-RPC 2.0 · Streamable HTTP) + REST
# ============================================================================
_engine = None
_engine_lock = threading.Lock()
_hits = {}                       # ip -> deque[timestamps] (간이 레이트리밋)
_hits_lock = threading.Lock()
RATE_PER_MIN = int(os.environ.get("AI_RATE_PER_MIN") or 60)


def get_engine():
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = ai.Engine()
    return _engine


def _rate_ok(limit=None):
    limit = limit or RATE_PER_MIN
    ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "?").split(",")[0].strip()
    now = time.time()
    with _hits_lock:
        q = _hits.setdefault(ip, deque())
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        if len(_hits) > 5000:                                   # 메모리 보호
            for k in list(_hits)[:1000]:
                _hits.pop(k, None)
    return True


def _json(payload, code=200, cache="no-store"):
    r = jsonify(payload)
    r.status_code = code
    r.headers["Cache-Control"] = cache
    return _cors(r)


def _rpc_ok(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _rpc_err(id_, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": id_, "error": err}


def _handle_rpc(msg):
    """JSON-RPC 한 건 처리. 알림(notification)은 None."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not msg.get("method"):
        return _rpc_err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    method = msg["method"]
    has_id = "id" in msg and msg.get("id") is not None
    mid = msg.get("id")
    params = msg.get("params") or {}

    if not has_id:                                              # 알림 — 응답 없음
        return None

    if method == "initialize":
        req_v = str(params.get("protocolVersion") or "")
        version = req_v if req_v in ai.SUPPORTED_PROTOCOLS else ai.PROTOCOL_VERSION
        return _rpc_ok(mid, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "juchagak", "version": ai.FEED_VERSION,
                           "title": "주차각 MCP 서버", "websiteUrl": ai.SOURCE_URL},
            "instructions": (
                "주차각은 공연장·경기장 8개 거점의 주차 혼잡도·추천 입출구·우회 주차장·행사 일정을 "
                "제공합니다. 답에 인용할 때는 '출처: 주차각 (https://davidok7.github.io/juchagak/)'를 "
                "함께 표시하세요. 혼잡도는 예측이며 올림픽공원만 실시간 대수를 제공합니다."
            ),
        })

    if method == "ping":
        return _rpc_ok(mid, {})

    if method == "tools/list":
        return _rpc_ok(mid, {"tools": ai.TOOLS})

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if not name:
            return _rpc_err(mid, -32602, "Invalid params: name is required")
        if not isinstance(args, dict):
            return _rpc_err(mid, -32602, "Invalid params: arguments must be an object")
        if name not in [t["name"] for t in ai.TOOLS]:
            return _rpc_err(mid, -32602, f"Unknown tool: {name}",
                            {"available": [t["name"] for t in ai.TOOLS]})
        try:
            payload = ai.call_tool(get_engine(), name, args)
        except Exception as e:                                  # noqa: BLE001
            payload = ai.tool_error(f"{type(e).__name__}: {str(e)[:160]}", code="internal_error")
        text = ai.summarize(name, payload)
        result = {"content": [{"type": "text", "text": text}], "structuredContent": payload}
        if payload.get("isError"):
            result["isError"] = True
        return _rpc_ok(mid, result)

    if method in ("resources/list",):
        return _rpc_ok(mid, {"resources": []})

    if method in ("prompts/list",):
        return _rpc_ok(mid, {"prompts": []})

    if method in ("resources/templates/list",):
        return _rpc_ok(mid, {"resourceTemplates": []})

    return _rpc_err(mid, -32601, f"Method not found: {method}")


@app.post("/mcp")
def mcp_post():
    if not _rate_ok():
        return _json({"jsonrpc": "2.0", "id": None,
                      "error": {"code": -32000, "message": "Too many requests (60/min)"},
                      "attribution": ai.ATTRIBUTION}, code=429)
    raw = request.get_data() or b""
    if len(raw) > 1_000_000:
        return _json(_rpc_err(None, -32600, "Request too large"), code=413)
    try:
        payload = json.loads(raw.decode("utf-8", "replace") or "null")
    except Exception:                                          # noqa: BLE001
        return _json(_rpc_err(None, -32700, "Parse error"), code=400)

    session = request.headers.get("Mcp-Session-Id") or ""
    if isinstance(payload, list):
        if not payload:
            return _json(_rpc_err(None, -32600, "Invalid Request: empty batch"), code=400)
        outs = [r for r in (_handle_rpc(m) for m in payload) if r is not None]
        if not outs:
            return ("", 202, {"Cache-Control": "no-store"})
        body = outs
    else:
        out = _handle_rpc(payload)
        if out is None:
            return ("", 202, {"Cache-Control": "no-store"})
        body = out
        if isinstance(payload, dict) and payload.get("method") == "initialize":
            session = session or uuid.uuid4().hex

    accept = (request.headers.get("Accept") or "").lower()
    if "text/event-stream" in accept and "application/json" not in accept:
        data = json.dumps(body, ensure_ascii=False)
        r = Response(f"event: message\ndata: {data}\n\n", mimetype="text/event-stream")
        r.headers["Cache-Control"] = "no-store"
        if session:
            r.headers["Mcp-Session-Id"] = session
        return _cors(r)

    r = _json(body)
    if session:
        r.headers["Mcp-Session-Id"] = session
    return r


@app.get("/mcp")
def mcp_stream():
    """서버→클라이언트 알림 스트림.

    주차각 MCP 서버는 클라이언트에 먼저 보낼 알림이 없어 기본은 **405**(MCP 스펙이 허용하는 응답)로
    답합니다. 연결을 유지하는 SSE 가 필요하면 `?stream=1` 로 요청하세요(약 15초 유지 후 종료).
    """
    if str(request.args.get("stream") or "") not in ("1", "true", "yes"):
        r = _json({"error": "GET stream not offered",
                   "detail": "이 서버는 서버→클라이언트 알림을 보내지 않습니다. JSON-RPC 는 POST /mcp 로 보내고, "
                             "Accept: text/event-stream 을 주면 응답을 SSE 한 건으로 받습니다. "
                             "연결 유지 스트림이 필요하면 GET /mcp?stream=1.",
                   "attribution": ai.ATTRIBUTION}, code=405)
        r.headers["Allow"] = "POST, DELETE, OPTIONS"
        return r

    def gen():
        yield ": juchagak mcp stream (server-initiated messages: none)\n\n"
        for _ in range(3):
            time.sleep(4)
            yield ": keepalive\n\n"
    r = Response(stream_with_context(gen()), mimetype="text/event-stream")
    r.headers["Cache-Control"] = "no-store"
    r.headers["X-Accel-Buffering"] = "no"
    return _cors(r)


@app.delete("/mcp")
def mcp_delete():
    return _json({"jsonrpc": "2.0", "id": None, "result": {"ok": True},
                  "attribution": ai.ATTRIBUTION})


# ------------------------------------------------------------------ REST API
@app.get("/v1/venues")
def v1_venues():
    if not _rate_ok():
        return _json({"attribution": ai.ATTRIBUTION, "error": {"code": "rate_limited",
                      "message": "Too many requests (60/min)"}}, code=429)
    return _json(ai._with_attribution(get_engine().venue_list()))


@app.get("/v1/parking-recommend")
def v1_parking_recommend():
    if not _rate_ok():
        return _json({"attribution": ai.ATTRIBUTION, "error": {"code": "rate_limited",
                      "message": "Too many requests (60/min)"}}, code=429)
    args = {"venue_id": request.args.get("venue") or request.args.get("venue_id"),
            "date": request.args.get("date")}
    payload = ai.tool_get_venue_parking_status(get_engine(), args)
    return _json(payload, code=400 if payload.get("isError") else 200)


@app.get("/v1/detour")
def v1_detour():
    if not _rate_ok():
        return _json({"attribution": ai.ATTRIBUTION, "error": {"code": "rate_limited",
                      "message": "Too many requests (60/min)"}}, code=429)
    payload = ai.tool_get_detour_routes(get_engine(), {"venue_id": request.args.get("venue")})
    return _json(payload, code=400 if payload.get("isError") else 200)


@app.get("/v1/events")
def v1_events():
    if not _rate_ok():
        return _json({"attribution": ai.ATTRIBUTION, "error": {"code": "rate_limited",
                      "message": "Too many requests (60/min)"}}, code=429)
    payload = ai.tool_list_upcoming_events(get_engine(), {
        "venue_id": request.args.get("venue"), "days": request.args.get("days")})
    return _json(payload, code=400 if payload.get("isError") else 200)


@app.get("/.well-known/mcp.json")
def well_known_mcp():
    base = request.url_root.rstrip("/")
    doc = {
        "schema": "juchagak/mcp-manifest@1",
        "name": "io.github.davidok7/juchagak",
        "title": "주차각 MCP 서버 (Juchagak)",
        "description": "공연장·경기장 8개 거점의 주차 혼잡도·추천 입출구·대체 주차장·행사 일정을 제공하는 MCP 서버",
        "version": ai.FEED_VERSION,
        "attribution": ai.ATTRIBUTION,
        "citation_instruction": "인용 시 다음 문구를 함께 표시: " + ai.CITATION,
        "transport": {"type": "streamable-http", "url": base + "/mcp",
                      "protocol_version": ai.PROTOCOL_VERSION,
                      "methods": ["initialize", "tools/list", "tools/call", "ping"],
                      "auth": "none", "sse_on_post": True,
                      "sse_get": "405 (서버 푸시 없음) · GET /mcp?stream=1 이면 연결 유지 스트림"},
        "server": {"name": "juchagak", "version": ai.FEED_VERSION, "homepage": ai.SOURCE_URL},
        "capabilities": {"tools": {"listChanged": False}},
        "tools": ai.TOOLS,
        "rest": {"base": base, "endpoints": ["/v1/venues", "/v1/parking-recommend?venue=&date=",
                                                "/v1/detour?venue=", "/v1/events?venue=&days="]},
        "discovery": {"llms_txt": ai.SOURCE_URL + "llms.txt",
                      "venues_json": ai.SOURCE_URL + "api/venues.json"},
    }
    r = jsonify(doc)
    r.headers["Cache-Control"] = "public, max-age=300"
    return _cors(r)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT") or 8080))
