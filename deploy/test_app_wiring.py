"""app.py 프록시 배선 시험 — 8088 대신 목 프록시를 세워 검증합니다.

    cd projects/juchagak
    python3 deploy/test_app_wiring.py
"""

import importlib
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURE = os.path.join(ROOT, "deploy", "cloudrun", "fixtures_getparkinginfo_sample.json")
RAW_ROOT = json.loads(open(FIXTURE, "rb").read())["GetParkingInfo"]
STATE = {"mode": "raw"}


def compact():
    rows = []
    for r in RAW_ROOT["row"]:
        total = int(r["TPKCT"])
        occ = int(r["NOW_PRK_VHCL_CNT"])
        rows.append({"code": r["PKLT_CD"], "name": r["PKLT_NM"], "addr": r["ADDR"],
                     "type": r["PRK_TYPE_NM"], "total": total, "occupied": occ,
                     "free": max(0, total - occ), "pct": round(occ / total * 100),
                     "updated": r["NOW_PRK_VHCL_UPDT_TM"], "pay": r["PAY_YN_NM"],
                     "operDay": "24시간"})
    return {"status": "on", "code": "INFO-000", "list_total_count": 122,
            "rows": rows, "fetched_at": "2026-12-16T14:20:00"}


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):                                        # noqa: N802
        if STATE["mode"] == "raw":
            body = json.dumps({"GetParkingInfo": RAW_ROOT}, ensure_ascii=False).encode()
        elif STATE["mode"] == "compact":
            body = json.dumps(compact(), ensure_ascii=False).encode()
        else:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(b'{"status":"error","error":"upstream down"}')
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def main():
    srv = HTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]

    tmp = tempfile.mkdtemp(prefix="juchagak-test-")
    os.environ["DATA_DIR"] = tmp
    os.environ["SEOUL_PROXY_URL"] = f"http://127.0.0.1:{port}"
    os.environ.pop("SEOUL_API_KEY", None)          # 프록시가 키를 들고 있는 상황
    sys.path.insert(0, ROOT)

    fails = []

    def check(name, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail else ""))
        if not cond:
            fails.append(name)

    import app as A
    check("proxy picked up", A.SEOUL_PROXY == f"http://127.0.0.1:{port}", A.SEOUL_PROXY)

    A._cache.clear() if hasattr(A, "_cache") else None
    data = A._fetch_seoul()
    rows = data["rows"]
    check("raw passthrough rows=2", len(rows) == 2, str(len(rows)))
    check("name/total/occ", rows[0]["name"] == "세종로 공영주차장(시)" and rows[0]["total"] == 1260
          and rows[0]["occupied"] == 777, json.dumps(rows[0], ensure_ascii=False))
    check("pct/free", rows[0]["pct"] == 62 and rows[0]["free"] == 483)
    check("type fixed (PRK_TYPE_NM)", rows[0]["type"] == "노외 주차장", rows[0]["type"])
    check("operDay 24시간", rows[0]["operDay"] == "24시간", rows[0]["operDay"])

    STATE["mode"] = "compact"
    data2 = A._fetch_seoul()
    check("compact rows=2", len(data2["rows"]) == 2)
    check("compact name/total", data2["rows"][0]["total"] == 1260)

    # 소스 상태: 프록시가 있으면 서울 키가 없어도 'key'가 아니어야 한다
    seoul_rec = {"ok": True, "data": data, "ts": 1}
    srcs = A._payload_sources({"ok": True, "data": {}}, {"ok": True, "data": 1}, seoul_rec,
                              {"ok": False}, {"ok": False}, {"ok": False}, {"ok": False})
    entry = [s for s in srcs if s["id"] == "seoul-parking"][0]
    check("source status on (no seoul key)", entry["status"] == "on", json.dumps(entry, ensure_ascii=False))

    # 프록시 장애 → error(차단 아님)로 표시되고 화면은 계속 동작
    # (이 시험에서는 실네트워크 정적 JSON 폴백을 끈다 — 폴백은 따로 시험)
    saved_fallbacks = A.SEOUL_STATIC_FALLBACKS
    A.SEOUL_STATIC_FALLBACKS = ()
    STATE["mode"] = "fail"
    A._write_json("seoul.json", {})
    rec = A._cached("seoul.json", 0, A._fetch_seoul, retry_fail=0)
    check("proxy down → ok False", rec.get("ok") is False, str(rec.get("error"))[:80])
    srcs2 = A._payload_sources({"ok": True, "data": {}}, {"ok": True, "data": 1}, rec,
                               {"ok": False}, {"ok": False}, {"ok": False}, {"ok": False})
    check("source status error", [s for s in srcs2 if s["id"] == "seoul-parking"][0]["status"] == "error")
    A.SEOUL_STATIC_FALLBACKS = saved_fallbacks

    # 매칭(전국 표준데이터 × 실시간)이 이름으로 붙는지
    lots = [{"id": "x", "name": "세종로 공영주차장", "se": "공영", "cap": 1260,
             "lat": 37.5720, "lng": 126.9770, "fee": "무료", "hours": "24시간",
             "addr": "종로구", "op": "서울시", "tel": "", "ref": "", "type": "노외"}]
    A.VENUES["test"] = {"name": "테스트", "lat": 37.5720, "lng": 126.9770, "capacity": 1300,
                        "kopis_query": None, "kopis_names": [], "signgu": "11"}
    merged = A.build_alt_parking(lots, rows)
    check("realtime matching by name", bool(merged.get("test") and merged["test"][0].get("realtime")),
          json.dumps(merged.get("test"), ensure_ascii=False)[:200])

    print("\n" + ("ALL PASS" if not fails else f"FAILED: {fails}"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
