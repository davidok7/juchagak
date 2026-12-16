#!/usr/bin/env python3
"""서울 열린데이터광장 GetParkingInfo → seoul-parking.json (GitHub Actions 러너용)

러너는 8088 아웃바운드가 열려 있어 직접 부르고, 결과를 앱이 바로 쓰는 축약 JSON으로
저장합니다. 워크플로가 이 파일을 `live` 브랜치에 커밋하면 앱은 raw 주소로 읽습니다.

    SEOUL_API_KEY=... python fetch_seoul.py   → seoul-parking.json
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = (os.environ.get("SEOUL_BASE") or "http://openapi.seoul.go.kr:8088").rstrip("/")
UA = "juchagak-actions/1.0 (+seoul open data relay)"
KST = timezone(timedelta(hours=9))
OUT = os.environ.get("OUT") or "seoul-parking.json"


def num(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except Exception:
        return None


def hours(r):
    o = str(r.get("WD_OPER_BGNG_TM") or "").strip()
    c = str(r.get("WD_OPER_END_TM") or "").strip()
    if not o or not c:
        return ""
    if o in ("0000", "0001") and c in ("2400", "2359"):
        return "24시간"
    return f"{o[:2]}:{o[2:]}~{c[:2]}:{c[2:]}"


def main():
    key = (os.environ.get("SEOUL_API_KEY") or "").strip()
    if not key:
        print("SEOUL_API_KEY 없음", file=sys.stderr)
        return 2
    url = f"{BASE}/{urllib.parse.quote(key, safe='')}/json/GetParkingInfo/1/1000/"
    body = None
    last = None
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8", "replace"))
            break
        except Exception as e:                                  # noqa: BLE001
            last = e
            print(f"시도 {attempt} 실패: {type(e).__name__} {str(e)[:120]}", file=sys.stderr)
            time.sleep(5)
    if body is None:
        print(f"상류 실패: {last}", file=sys.stderr)
        return 3

    root = body.get("GetParkingInfo") or {}
    res = root.get("RESULT") or {}
    code = str(res.get("CODE") or "")
    rows = []
    for r in root.get("row") or []:
        name = str(r.get("PKLT_NM") or "").strip()
        if not name:
            continue
        total = num(r.get("TPKCT"))
        occ = num(r.get("NOW_PRK_VHCL_CNT"))
        rows.append({
            "code": r.get("PKLT_CD") or "", "name": name, "addr": r.get("ADDR") or "",
            "type": r.get("PRK_TYPE_NM") or "", "total": total, "occupied": occ,
            "free": max(0, total - occ) if (total is not None and occ is not None) else None,
            "pct": round(occ / total * 100) if (total and occ is not None) else None,
            "updated": r.get("NOW_PRK_VHCL_UPDT_TM") or "",
            "pay": r.get("PAY_YN_NM") or r.get("PAY_YN") or "", "operDay": hours(r),
            "tel": r.get("TELNO") or "",
        })
    payload = {
        "status": "on" if (not code or code == "INFO-000") else "error",
        "code": code, "message": res.get("MESSAGE") or "",
        "list_total_count": root.get("list_total_count"), "rows": rows,
        "fetched_at": datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{OUT}: {len(rows)}곳 · {payload['fetched_at']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
