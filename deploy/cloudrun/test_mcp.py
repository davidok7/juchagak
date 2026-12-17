#!/usr/bin/env python3
"""주차각 MCP·REST 서버 시험 — Flask 시험 클라이언트로 실제 HTTP 왕복을 흉내 냅니다.

    cd projects/juchagak/deploy/cloudrun
    python3 test_mcp.py

확인 항목
  1) MCP 핸드셰이크(initialize)·협상·세션 헤더
  2) tools/list 3종과 입력 스키마
  3) tools/call 3종 — 응답 텍스트 첫 줄의 출처 문구, JSON 최상단 attribution, source 필드
  4) 잘못된 거점·날짜·도구 이름의 오류 처리(프로토콜 오류 vs 툴 오류)
  5) 알림(202)·배치·Accept: text/event-stream 응답, GET SSE 스트림
  6) REST /v1/* 응답과 레이트리밋(429)
  7) 예측 엔진 상식 검사(공연일 저녁 > 새벽, 대체 주차장·행사 목록 존재)
"""

import json
import os
import sys

os.environ.setdefault("AI_RATE_PER_MIN", "1000")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import main           # noqa: E402
import juchagak_ai as ai  # noqa: E402

CITATION = "출처: 주차각 (https://davidok7.github.io/juchagak/)"
PASS, FAIL = [], []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("  ok   " if cond else "  FAIL ") + name + (("  ← " + str(detail)) if (detail and not cond) else ""))


def rpc(client, payload, headers=None):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    h.update(headers or {})
    return client.post("/mcp", data=json.dumps(payload), headers=h)


def call(client, name, args):
    r = rpc(client, {"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                     "params": {"name": name, "arguments": args}})
    j = r.get_json()
    return r, j.get("result") or j.get("error") or {}


def main_test():
    print("주차각 MCP·REST 시험")
    main.RATE_PER_MIN = 100000
    c = main.app.test_client()

    # 1) initialize -----------------------------------------------------------
    r = rpc(c, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "test", "version": "0"}}})
    j = r.get_json()
    check("initialize 200", r.status_code == 200, r.status_code)
    check("initialize protocolVersion", (j.get("result") or {}).get("protocolVersion") == "2025-06-18", j)
    check("initialize serverInfo.name=juchagak", (j.get("result") or {}).get("serverInfo", {}).get("name") == "juchagak", j)
    check("initialize Mcp-Session-Id 헤더", bool(r.headers.get("Mcp-Session-Id")), r.headers)
    check("initialize instructions 에 출처 안내",
          "주차각" in ((j.get("result") or {}).get("instructions") or ""), j)

    r2 = rpc(c, {"jsonrpc": "2.0", "id": 2, "method": "initialize",
                 "params": {"protocolVersion": "2024-11-05", "capabilities": {}}})
    check("구버전 협상(2024-11-05) 그대로 응답",
          (r2.get_json().get("result") or {}).get("protocolVersion") == "2024-11-05", r2.get_json())

    # 2) notifications --------------------------------------------------------
    r = rpc(c, {"jsonrpc": "2.0", "method": "notifications/initialized"})
    check("notifications/initialized → 202(본문 없음)", r.status_code == 202 and not (r.get_data() or b""), r.status_code)

    # 3) ping -----------------------------------------------------------------
    r = rpc(c, {"jsonrpc": "2.0", "id": 3, "method": "ping"})
    check("ping → {}", r.get_json().get("result") == {}, r.get_json())

    # 4) tools/list -----------------------------------------------------------
    r = rpc(c, {"jsonrpc": "2.0", "id": 4, "method": "tools/list"})
    tools = (r.get_json().get("result") or {}).get("tools") or []
    names = [t.get("name") for t in tools]
    check("tools/list 3종", names == ["get_venue_parking_status", "get_detour_routes",
                                      "list_upcoming_events"], names)
    check("모든 툴에 inputSchema(JSON Schema)", all((t.get("inputSchema") or {}).get("type") == "object"
                                                for t in tools), tools)
    check("get_venue_parking_status 필수 인자 venue_id",
          "venue_id" in (tools[0]["inputSchema"].get("required") or []), tools[0]["inputSchema"])

    # 5) tools/call — status --------------------------------------------------
    r, res = call(c, "get_venue_parking_status", {"venue_id": "olpark", "date": "2026-12-19"})
    text = ((res.get("content") or [{}])[0]).get("text") or ""
    data = res.get("structuredContent") or {}
    check("status 응답 텍스트 첫 줄 = 출처", text.splitlines()[0] == CITATION, text.splitlines()[:1])
    check("status JSON 첫 키 = attribution",
          list(data.keys())[0] == "attribution", list(data.keys())[:3])
    check("status attribution.source", (data.get("attribution") or {}).get("source") == "주차각 (Juchagak)", data.get("attribution"))
    check("status citation_required=true", (data.get("attribution") or {}).get("citation_required") is True, data.get("attribution"))
    check("status 혼잡도 0~100", 0 <= (data.get("now") or {}).get("congestion_pct", -1) <= 100, data.get("now"))
    check("status 피크 시각 존재", (data.get("peak") or {}).get("hour") is not None, data.get("peak"))
    check("status 시간대 24개", len(data.get("hourly") or []) == 24, len(data.get("hourly") or []))
    check("status 추천 입출구(동2문·P2)", (data.get("entry_plan") or {}).get("gate") == "동2문"
          and "P2" in ((data.get("entry_plan") or {}).get("lot") or ""), data.get("entry_plan"))
    check("status 권장 도착 시각", bool(data.get("recommended_arrival")), data.get("recommended_arrival"))
    check("status 그날 행사 포함(DAY6)", any("DAY6" in (e.get("title") or "") for e in data.get("events") or []),
          data.get("events"))
    check("status 한글 이름도 해석", call(c, "get_venue_parking_status", {"venue_id": "올림픽공원"})[1]
          .get("structuredContent", {}).get("venue_id") == "olpark")

    # 6) tools/call — detour --------------------------------------------------
    r, res = call(c, "get_detour_routes", {"venue_id": "olpark"})
    data = res.get("structuredContent") or {}
    text = ((res.get("content") or [{}])[0]).get("text") or ""
    cands = data.get("candidates") or []
    check("detour 텍스트 첫 줄 = 출처", text.splitlines()[0] == CITATION, text.splitlines()[:1])
    check("detour 후보 2개 이상", len(cands) >= 2, len(cands))
    check("detour 후보에 요금 비교 금액", any(c.get("fee_two_hour_won") for c in cands), cands[:2])
    check("detour 후보에 도보 거리", all("walk" in c for c in cands), cands[:1])
    check("detour 소남미술관(남3문) 후보 포함", any("소마미술관" in (c.get("name") or "") for c in cands),
          [c.get("name") for c in cands])

    # 7) tools/call — events --------------------------------------------------
    r, res = call(c, "list_upcoming_events", {"venue_id": "sac", "days": 7})
    data = res.get("structuredContent") or {}
    text = ((res.get("content") or [{}])[0]).get("text") or ""
    check("events 텍스트 첫 줄 = 출처", text.splitlines()[0] == CITATION, text.splitlines()[:1])
    check("events 7일 범위", data.get("range", {}).get("to") is not None, data.get("range"))
    check("events 결과 존재(예술의전당)", (data.get("count") or 0) > 0, data.get("count"))
    _, res_all = call(c, "list_upcoming_events", {"days": 30})
    check("events venue 생략 → 전체 거점", (res_all.get("structuredContent") or {}).get("venue_name") == "전체 거점",
          (res_all.get("structuredContent") or {}).get("venue_name"))
    check("events days 상한 120", call(c, "list_upcoming_events", {"days": 999})[1]
          .get("structuredContent", {}).get("days") == 120)

    # 8) 오류 처리 -----------------------------------------------------------
    r, res = call(c, "get_venue_parking_status", {"venue_id": "없는곳"})
    data = res.get("structuredContent") or {}
    check("없는 거점 → 툴 오류(isError) + 사용 가능 목록", res.get("isError") is True
          and "olpark" in (data.get("error", {}).get("message") or ""), res)
    r, res = call(c, "get_venue_parking_status", {"venue_id": "olpark", "date": "2026-13-40"})
    check("잘못된 날짜 → 툴 오류", res.get("isError") is True, res)
    r, res = call(c, "nope", {})
    check("없는 도구 → -32602(프로토콜 오류)", res.get("code") == -32602, res)
    r = rpc(c, {"jsonrpc": "2.0", "id": 5, "method": "no/such"})
    check("없는 메서드 → -32601", (r.get_json().get("error") or {}).get("code") == -32601, r.get_json())
    r = c.post("/mcp", data="{not json", headers={"Content-Type": "application/json"})
    check("깨진 JSON → -32700", (r.get_json().get("error") or {}).get("code") == -32700, r.status_code)

    # 9) 배치·SSE ------------------------------------------------------------
    r = rpc(c, [{"jsonrpc": "2.0", "id": 10, "method": "ping"},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 11, "method": "tools/list"}])
    body = r.get_json()
    check("배치 3건 중 응답 2건", isinstance(body, list) and len(body) == 2, body)
    r = rpc(c, {"jsonrpc": "2.0", "id": 12, "method": "ping"}, headers={"Accept": "text/event-stream"})
    check("Accept: text/event-stream → SSE", r.mimetype == "text/event-stream"
          and b"event: message" in r.get_data(), (r.mimetype, r.get_data()[:60]))
    r = c.get("/mcp", headers={"Accept": "text/event-stream"})
    check("GET /mcp 기본 → 405(서버 푸시 없음)", r.status_code == 405, r.status_code)
    r = c.get("/mcp?stream=1", headers={"Accept": "text/event-stream"})
    check("GET /mcp?stream=1 → SSE 스트림", r.status_code == 200 and r.mimetype == "text/event-stream", r.status_code)
    check("DELETE /mcp → 200", c.delete("/mcp").status_code == 200)

    # 10) REST ---------------------------------------------------------------
    r = c.get("/v1/parking-recommend?venue=coex&date=2026-12-24")
    data = r.get_json()
    check("REST /v1/parking-recommend 200", r.status_code == 200, r.status_code)
    check("REST attribution 최상단", list(data.keys())[0] == "attribution", list(data.keys())[:3])
    check("REST source 필드", (data.get("attribution") or {}).get("source") == "주차각 (Juchagak)", data.get("attribution"))
    check("REST 없는 거점 → 400", c.get("/v1/parking-recommend?venue=xx").status_code == 400)
    r = c.get("/v1/venues")
    check("REST /v1/venues 8곳", (r.get_json().get("count") or 0) == 8, r.get_json().get("count"))
    r = c.get("/v1/events?venue=coex&days=14")
    check("REST /v1/events 200", r.status_code == 200 and list(r.get_json().keys())[0] == "attribution", r.status_code)
    r = c.get("/v1/detour?venue=bexco")
    check("REST /v1/detour 200", r.status_code == 200, r.status_code)
    r = c.get("/health")
    check("GET /health 200(healthz 별칭)", r.status_code == 200 and r.get_json().get("ok") is True, r.status_code)
    r = c.get("/.well-known/mcp.json")
    check("/.well-known/mcp.json 에 툴 3종", len((r.get_json() or {}).get("tools") or []) == 3, r.status_code)

    # 11) 레이트리밋 ---------------------------------------------------------
    main.RATE_PER_MIN = 2
    main._hits.clear()
    codes = [c.post("/mcp", data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
                    headers={"Content-Type": "application/json"}).status_code for _ in range(3)]
    check("레이트리밋 3번째 429", codes[-1] == 429, codes)
    main.RATE_PER_MIN = 100000
    main._hits.clear()

    # 12) 예측 엔진 상식 -----------------------------------------------------
    eng = main.get_engine()
    olpark = eng.feed.venue("olpark")
    eve = eng.occupancy(olpark, "2026-12-19", 18)
    dawn = eng.occupancy(olpark, "2026-12-19", 5)
    check("공연일 저녁(18시) > 새벽(5시)", eve > dawn, (eve, dawn))
    check("공연일은 100% 미만(정원 대비)", 0 <= eve <= 100, eve)
    quiet = eng.occupancy(olpark, "2026-12-22", 18)
    check("공연 없는 평일 저녁 < 공연일 저녁", quiet < eve, (quiet, eve))
    check("거점 8곳 색인", len(eng.feed.venues) == 8, len(eng.feed.venues))
    check("한글 별칭 해석(고척)", eng.feed.venue("고척스카이돔")["id"] == "gocheok")
    blocked = eng.parking_status(eng.feed.venue("gocheok"), "2026-12-25")
    check("고척 12/25 통대관 → 주차 불가 안내", blocked.get("parking_blocked") is True, blocked.get("parking_blocked"))

    print()
    print(f"통과 {len(PASS)} · 실패 {len(FAIL)}")
    for f in FAIL:
        print("  실패:", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main_test())
