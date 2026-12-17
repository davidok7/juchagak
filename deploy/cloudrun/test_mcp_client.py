"""실제 MCP 파이썬 SDK 클라이언트로 주차각 /mcp 서버를 왕복 검증합니다.

    pip install "mcp>=1.2"          (시험용. Cloud Run requirements 에는 넣지 않습니다)
    cd projects/juchagak/deploy/cloudrun
    python3 -c "import main; main.app.run(port=8099, threaded=True)" &
    python3 test_mcp_client.py http://127.0.0.1:8099/mcp

배포 뒤에는 인자로 Cloud Run URL(.../mcp)을 주면 그대로 검사합니다.
2026-12-17 로컬에서 mcp 2.3.0 클라이언트로 PASS 확인.
"""

import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8099/mcp"


async def main():
    print("URL:", URL)
    async with streamable_http_client(URL) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            print("initialize:", getattr(init, "protocol_version", getattr(init, "protocolVersion", "?")), "|",
          getattr(getattr(init, "server_info", None), "name", "?"))
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])

            res = await session.call_tool("get_venue_parking_status",
                                          {"venue_id": "olpark", "date": "2026-12-19"})
            text = res.content[0].text
            print("--- text 첫 3줄 ---")
            print("\n".join(text.splitlines()[:3]))
            sc = getattr(res, "structured_content", None) or getattr(res, "structuredContent", None) or {}
            print("structuredContent 최상단 키:", list(sc.keys())[:3])
            print("attribution:", sc.get("attribution"))
            print("피크:", sc.get("peak"), "권장 도착:", sc.get("recommended_arrival"),
                  "권장 출발:", sc.get("recommended_departure"))

            res2 = await session.call_tool("get_detour_routes", {"venue_id": "coex"})
            sc2 = getattr(res2, "structured_content", None) or getattr(res2, "structuredContent", None) or {}
            print("detour 후보:", [(c["name"], c.get("fee_two_hour_won")) for c in sc2.get("candidates", [])[:4]])

            res3 = await session.call_tool("list_upcoming_events", {"days": 3})
            sc3 = getattr(res3, "structured_content", None) or getattr(res3, "structuredContent", None) or {}
            print("events:", sc3.get("count"), "건", sc3.get("range"))

            # 오류 경로 — 없는 거점
            bad = await session.call_tool("get_venue_parking_status", {"venue_id": "없는곳"})
            print("bad venue isError:", getattr(bad, "is_error", getattr(bad, "isError", None)), "|",
                  (bad.content[0].text.splitlines() or [""])[-1][:60])

            ok = (sc.get("attribution", {}).get("source") == "주차각 (Juchagak)"
                  and text.splitlines()[0].startswith("출처: 주차각")
                  and len(tools.tools) == 3)
            print("RESULT:", "PASS" if ok else "FAIL")
            return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
