"""프록시 자체 시험 — 상류(8088) 대신 목 서버를 세워 검증합니다.

작업 셸은 8088에 닿지 않으므로, 실제 상류 응답(샘플키로 받은 원본)을 목으로 재생해
프록시의 파싱·캐시·CORS·오류 처리를 확인합니다.

    cd projects/juchagak/deploy/cloudrun
    python3 test_proxy.py
"""

import importlib
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures_getparkinginfo_sample.json")
BODY = open(FIXTURE, "rb").read()
STATE = {"mode": "ok", "hits": 0}


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):                                     # noqa: N802
        STATE["hits"] += 1
        if STATE["mode"] == "down":
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b"down")
            return
        # 경로가 실제 상류 형태(/KEY/json/GetParkingInfo/1/2/)인지 확인
        assert "/json/GetParkingInfo/1/2/" in self.path, self.path
        assert self.path.startswith("/TESTKEY/"), self.path
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(BODY)

    def log_message(self, *a):
        pass


def start_mock():
    srv = HTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    srv = start_mock()
    port = srv.server_address[1]
    os.environ["SEOUL_API_KEY"] = "TESTKEY"
    os.environ["SEOUL_UPSTREAM"] = f"http://127.0.0.1:{port}"
    os.environ["CACHE_TTL"] = "180"
    sys.path.insert(0, HERE)
    mod = importlib.import_module("main")
    c = mod.app.test_client()
    fails = []

    def check(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail else ""))
        if not cond:
            fails.append(name)

    r = c.get("/healthz")
    j = r.get_json()
    check("healthz 200", r.status_code == 200, str(j))
    check("healthz key=true", j.get("key") is True)

    r = c.get("/seoul-parking?start=1&end=2")            # 원본 passthrough
    check("passthrough 200", r.status_code == 200)
    check("passthrough INFO-000", b'INFO-000' in r.data)
    check("MISS on first", r.headers.get("X-Cache") == "MISS", r.headers.get("X-Cache"))
    check("CORS *", r.headers.get("Access-Control-Allow-Origin") == "*")

    r = c.get("/seoul-parking?start=1&end=2")
    check("HIT on second", r.headers.get("X-Cache") == "HIT", r.headers.get("X-Cache"))
    check("upstream called once", STATE["hits"] == 1, f'hits={STATE["hits"]}')

    r = c.get("/seoul-parking?start=1&end=2&compact=1")
    j = r.get_json()
    check("compact status on", j.get("status") == "on", str(j.get("code")))
    check("compact rows=2", len(j.get("rows") or []) == 2)
    row = (j.get("rows") or [{}])[0]
    check("compact fields", row.get("name") == "세종로 공영주차장(시)" and row.get("total") == 1260
          and row.get("occupied") == 777 and row.get("free") == 483 and row.get("pct") == 62,
          json.dumps(row, ensure_ascii=False))
    check("compact type/hours", row.get("type") == "노외 주차장" and row.get("operDay") == "24시간")

    r = c.options("/seoul-parking")
    check("preflight 2xx", r.status_code in (200, 204), str(r.status_code))
    check("preflight CORS", r.headers.get("Access-Control-Allow-Origin") == "*")

    # 상류 장애 → 캐시가 있으면 STALE 로 계속 제공
    STATE["mode"] = "down"
    os.environ["CACHE_TTL"] = "0"
    importlib.reload(mod)
    c = mod.app.test_client()
    r = c.get("/seoul-parking?start=1&end=2")
    check("cold cache + down → 502", r.status_code == 502, str(r.get_json()))

    # 키 없음 → 503 status=key
    del os.environ["SEOUL_API_KEY"]
    importlib.reload(mod)
    c = mod.app.test_client()
    r = c.get("/seoul-parking?start=1&end=2")
    check("no key → 503 key", r.status_code == 503 and r.get_json().get("status") == "key",
          str(r.get_json()))

    print("\n" + ("ALL PASS" if not fails else f"FAILED: {fails}"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
