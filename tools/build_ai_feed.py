#!/usr/bin/env python3
"""주차각 — 외부 AI·에이전트용 공개 피드 생성기.

`data.js`(거점·요금·혼잡 곡선·행사), `mapdata.js`(입출구·주차장 핀·추천 동선),
`data/events_live.json`(120일 행사 일정)을 읽어 아래 파일을 만듭니다.

    llms.txt                       루트 — AI 크롤러·에이전트용 표준 안내
    api/venues.json                8개 거점 정적 피드(모델·입출구·대체 주차장·요금)
    api/events.json                앞으로 120일 행사 일정(전체)
    api/mcp-manifest.json          MCP 서버 카드(툴 스키마·엔드포인트)
    .well-known/mcp.json           같은 매니페스트(표준 발견 경로)
    robots.txt                     AI 크롤러 허용 + llms.txt 안내
    deploy/cloudrun/ai_feed.json   MCP 서버가 쓰는 단일 파일 번들(행사 전체 포함)

모든 응답 객체에 출처 표기(attribution)를 넣습니다.

    python3 tools/build_ai_feed.py            # 생성
    python3 tools/build_ai_feed.py --check    # 생성 결과가 최신인지만 확인(쓰지 않음)
"""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KST = timezone(timedelta(hours=9))

SERVICE = "주차각"
SOURCE_NAME = "주차각 (Juchagak)"
SOURCE_URL = "https://davidok7.github.io/juchagak/"
SITE_URL = SOURCE_URL
MCP_URL = "https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app/mcp"
REST_BASE = "https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app"
PROTOCOL_VERSION = "2025-06-18"
FEED_VERSION = "1.0.0"

ATTRIBUTION = {
    "source": SOURCE_NAME,
    "url": SOURCE_URL,
    "citation_required": True,
    "text": "출처: 주차각 (https://davidok7.github.io/juchagak/)",
}
CITATION_KO = "출처: 주차각 (https://davidok7.github.io/juchagak/)"


# --------------------------------------------------------------------- JS 파싱
def _js_literal(node):
    """esprima AST 노드 중 자료 리터럴만 파이썬 값으로 바꿉니다(코드 실행 없음)."""
    t = node.type
    if t == "Literal":
        return node.value
    if t == "ArrayExpression":
        return [_js_literal(e) for e in node.elements]
    if t == "ObjectExpression":
        out = {}
        for p in node.properties:
            if p.type != "Property":
                raise ValueError(f"지원하지 않는 속성: {p.type}")
            k = p.key
            key = k.value if k.type == "Literal" else getattr(k, "name", None)
            if key is None:
                raise ValueError("속성 이름을 읽을 수 없습니다")
            out[str(key)] = _js_literal(p.value)
        return out
    if t == "UnaryExpression" and node.operator == "-":
        return -_js_literal(node.argument)
    if t == "TemplateLiteral":
        if node.expressions:
            raise ValueError("표현식이 든 템플릿 문자열은 지원하지 않습니다")
        return "".join(q.value["cooked"] for q in node.quasis)
    if t == "Identifier" and node.name in ("null", "undefined"):
        return None
    raise ValueError(f"지원하지 않는 노드: {t} @ {getattr(node, 'loc', None)}")


def load_js_vars(path, names):
    """`const NAME = <리터럴>;` 형태에서 NAME 들을 뽑습니다."""
    import esprima

    src = open(path, encoding="utf-8").read()
    tree = esprima.parseScript(src, {"loc": True})
    found = {}
    for stmt in tree.body:
        decls = []
        if stmt.type == "VariableDeclaration":
            decls = stmt.declarations
        elif stmt.type == "ExpressionStatement" and stmt.expression.type == "AssignmentExpression":
            left = stmt.expression.left
            if left.type == "Identifier" and left.name in names:
                found[left.name] = _js_literal(stmt.expression.right)
            continue
        for d in decls:
            if d.id.type == "Identifier" and d.id.name in names and d.init is not None:
                found[d.id.name] = _js_literal(d.init)
    missing = [n for n in names if n not in found]
    if missing:
        raise SystemExit(f"{os.path.basename(path)} 에서 찾지 못한 변수: {missing}")
    return found


# ------------------------------------------------------------------- 요금 파싱
def _won(s):
    return int(str(s).replace(",", "").replace(" ", ""))


def parse_fee(text):
    """요금 문구를 숫자로 풀 수 있는 만큼만 구조화합니다(추정 표시를 남깁니다)."""
    t = str(text or "").strip()
    out = {"raw": t, "currency": "KRW", "estimated": True}
    if not t:
        return out
    free_min = None
    for pat in (r"최초\s*(\d{1,3})\s*분\s*무료", r"(\d{1,3})\s*분\s*이내\s*출차\s*무료",
                r"입차\s*후\s*(\d{1,3})\s*분\s*이내\s*출차\s*무료", r"(\d{1,3})\s*분\s*무료"):
        m = re.search(pat, t)
        if m:
            free_min = int(m.group(1))
            break
    if free_min is not None:
        out["free_minutes"] = free_min
    m = re.search(r"1일\s*최대\s*([\d,]+)\s*원", t)
    if m:
        out["daily_max_won"] = _won(m.group(1))
    base = None
    m = re.search(r"기본\s*(\d{1,2})\s*시간\s*([\d,]+)\s*원", t)
    if m:
        base = {"hours": int(m.group(1)), "won": _won(m.group(2))}
        out["base"] = base
    rate = None
    m = re.search(r"(\d{1,3})\s*분당\s*([\d,]+)\s*원", t)
    if m:
        minutes, won = int(m.group(1)), _won(m.group(2))
        if minutes > 0:
            rate = won / minutes * 10.0
            out["won_per_minute"] = round(won / minutes, 2)
            out["won_per_10min"] = round(rate, 1)
    # 2시간 추정 — 기본요금이 있으면 우선, 없으면 분당 요금으로 역산
    hourly = None
    if not base:
        m = re.search(r"(\d{1,2})\s*시간\s*(?:당\s*)?([\d,]+)\s*원", t)
        if m and int(m.group(1)) > 0:
            hourly = _won(m.group(2)) / int(m.group(1))
            out["won_per_hour"] = round(hourly, 1)
    first = None
    m = re.search(r"최초\s*(\d{1,3})\s*분\s*([\d,]+)\s*원", t)
    if m:
        first = {"minutes": int(m.group(1)), "won": _won(m.group(2))}
        out["first_block"] = first
    two = None
    if hourly is not None and rate is None:
        two = int(round(hourly * 2))
    elif base and base["hours"] >= 2:
        two = base["won"]
    elif rate is not None:
        if base and base["hours"] < 2:
            rest = 120 - base["hours"] * 60
            two = base["won"] + int(round(rate * max(0, rest) / 10.0))
        elif first:
            two = first["won"] + int(round(rate * max(0, 120 - first["minutes"]) / 10.0))
        else:
            charge_min = max(0, 120 - (free_min or 0))
            two = int(round(rate * charge_min / 10.0))
    if two is not None:
        cap = out.get("daily_max_won")
        out["two_hour_estimate_won"] = min(two, cap) if cap else two
        if cap:
            out["capped_by_daily_max"] = bool(cap and two >= cap)
    return out


# ------------------------------------------------------------------ 행사 병합
def _norm(s):
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", str(s or "").lower())


def _to_min(hhmm):
    try:
        h, m = str(hhmm or "00:00").split(":")[:2]
        return int(h) * 60 + int(m)
    except Exception:
        return 0


def same_event(a, b):
    if not a or not b or a.get("date") != b.get("date"):
        return False
    if abs(_to_min(a.get("start")) - _to_min(b.get("start"))) > 90:
        return False
    an, bn = _norm(a.get("title")), _norm(b.get("title"))
    if an and bn and (an == bn or an[:8] in bn or bn[:8] in an):
        return True
    ah, bh = _norm(a.get("hall")), _norm(b.get("hall"))
    return bool(ah and bh and ah == bh)


def merge_events(*lists):
    out = []
    for lst in lists:
        for e in lst or []:
            if not e or not e.get("date"):
                continue
            if any(same_event(o, e) for o in out):
                continue
            out.append(e)
    out.sort(key=lambda e: (e["date"], str(e.get("start") or "")))
    return out


# ------------------------------------------------------------------- 생성 본체
DAY_KEYS = {"월": "weekday", "화": "weekday", "수": "weekday", "목": "weekday",
            "금": "friday", "토": "saturday", "일": "sunday"}


def day_type(d):
    w = d.weekday()  # 월=0
    return "weekday" if w <= 3 else ("friday" if w == 4 else ("saturday" if w == 5 else "sunday"))


def build():
    now = datetime.now(KST)
    today = now.strftime("%Y-%m-%d")
    data = load_js_vars(os.path.join(ROOT, "data.js"), ["VENUES", "REGIONS", "TYPES", "PUBLIC_SOURCES"])
    maps = load_js_vars(os.path.join(ROOT, "mapdata.js"), ["V3"])
    live = {}
    lv_path = os.path.join(ROOT, "data", "events_live.json")
    if os.path.exists(lv_path):
        live = json.load(open(lv_path, encoding="utf-8"))
    live_venues = live.get("venues") or {}
    horizon_to = live.get("horizon", {}).get("to") or (now + timedelta(days=120)).strftime("%Y-%m-%d")

    regions = {r["id"]: r["name"] for r in data["REGIONS"]}
    types = {t["id"]: t["name"] for t in data["TYPES"]}
    v3 = maps["V3"]

    venues_out = []
    bundle_venues = []
    events_all = []

    for v in data["VENUES"]:
        vid = v["id"]
        mv = v3.get(vid, {}) or {}
        pins = mv.get("pins") or []
        route = mv.get("route") or {}
        price = mv.get("price") or {}
        entry = mv.get("entry") or {}
        core = mv.get("core") or {}

        gates = [p for p in pins if p.get("kind") == "gate"]
        lots = [p for p in pins if p.get("kind") == "lot"]
        main_gate_id, main_lot_id = route.get("from"), route.get("to")

        alts = []
        for i, a in enumerate(v.get("alts") or []):
            alts.append({
                "id": f"alt-{i}",
                "name": a.get("name"),
                "kind": a.get("kind") or "",
                "same_site": bool(a.get("inPark")),
                "location": {"lat": a.get("lat"), "lng": a.get("lng"), "address": a.get("addr") or ""},
                "capacity": a.get("cap"),
                "capacity_estimated": bool(a.get("capEst")),
                "fee": a.get("fee") or "",
                "fee_parsed": parse_fee(a.get("fee")),
                "hours": a.get("hours") or "",
                "usual_free_level": a.get("freeBase"),
                "why": a.get("why") or "",
            })

        events = merge_events(v.get("events"), live_venues.get(vid))
        next30 = [e for e in events if today <= e["date"] <= (now + timedelta(days=30)).strftime("%Y-%m-%d")]
        compact_events = []
        for e in events:
            row = {
                "date": e["date"],
                "start": e.get("start") or "",
                "end": e.get("end") or "",
                "title": e.get("title") or "",
                "hall": e.get("hall") or "",
                "expected_cars": e.get("cars"),
                "parking_closed": bool(e.get("blocksLot")),
                "source": e.get("src") or "주차각 직접 확인",
            }
            compact_events.append(row)
            events_all.append({**row, "venue_id": vid, "venue_name": v["name"]})

        fee_text = v.get("fee") or price.get("main") or ""
        main_fee_parsed = parse_fee(fee_text)

        obj = {
            "id": vid,
            "name": v["name"],
            "subtitle": v.get("sub") or "",
            "attribution": ATTRIBUTION,
            "categories": {
                "regions": [{"id": r, "name": regions.get(r, r)} for r in v.get("regions") or []],
                "types": [{"id": t, "name": types.get(t, t)} for t in v.get("types") or []],
            },
            "location": {
                "lat": v["anchor"]["lat"],
                "lng": v["anchor"]["lng"],
                "label": v["anchor"].get("label") or v["name"],
                "coordinate_system": "WGS84",
            },
            "parking": {
                "capacity": v.get("capacity"),
                "capacity_note": v.get("capNote") or "",
                "fee": fee_text,
                "fee_headline": price.get("main") or "",
                "fee_detail": price.get("sub") or "",
                "fee_parsed": main_fee_parsed,
                "free_minutes": v.get("freeMin"),
                "hours": v.get("hours") or "",
                "opens_from": v.get("openFrom") or "00:00",
                "discount": v.get("discount") or None,
                "realtime_available": v.get("live") == "ksponco",
                "realtime_note": v.get("liveNote") or "",
            },
            "entry_plan": {
                "gate_id": main_gate_id,
                "gate": entry.get("gate") or "",
                "lot_id": main_lot_id,
                "lot": entry.get("lot") or "",
                "walk": entry.get("walk") or "",
                "note": entry.get("note") or "",
            },
            "gates": [{"id": g.get("id"), "label": g.get("label"), "name": g.get("name"),
                       "location": {"lat": g.get("lat"), "lng": g.get("lng")},
                       "note": g.get("note") or "",
                       "role": "main" if g.get("id") == main_gate_id else "alternative"} for g in gates],
            "lots": [{"id": p.get("id"), "label": p.get("label"), "name": p.get("name"),
                      "capacity": p.get("cap"), "gate": p.get("gate") or "",
                      "location": {"lat": p.get("lat"), "lng": p.get("lng")},
                      "note": p.get("note") or "",
                      "role": "main" if p.get("id") == main_lot_id else "alternative"} for p in lots],
            "alternate_parking": alts,
            "congestion_model": {
                "type": "요일별 수요곡선 + 행사 유입 차량(도착·출발 분포) + 날씨 가중",
                "curve_unit": "거점 정원 대비 주차 비율(%) · 24시간(0~23시)",
                "curve": v.get("curve") or {},
                "weekend_multiplier": v.get("weekendMult"),
                "event_car_estimate": "행사별 예상 차량(좌석·공연형태 기반 추정)",
                "accuracy_note": "실측이 아닌 예측이며 참고용입니다. 현장 표지·안내가 우선합니다.",
            },
            "events_summary": {
                "count": len(events),
                "next": compact_events[0] if compact_events else None,
                "upcoming_30_days": len(next30),
                "source": v.get("evSrc") or "",
                "note": v.get("evNote") or "",
            },
            "events": [e for e in compact_events
                       if today <= e["date"] <= (now + timedelta(days=30)).strftime("%Y-%m-%d")],
            "events_full_list": SITE_URL + "api/events.json",
            "nearby_cafes": [{"name": c.get("name"), "location": {"lat": c.get("lat"), "lng": c.get("lng")},
                              "address": c.get("addr") or "", "note": c.get("note") or ""}
                             for c in (v.get("cafes") or [])],
            "sources": v.get("sources") or "",
            "map_center": {"lat": core.get("lat"), "lng": core.get("lng"), "label": core.get("label") or ""},
        }
        venues_out.append(obj)
        bundle_venues.append(obj)

    # 생성 시각은 '지금'이 아니라 입력 데이터의 최신 수정 시각을 씁니다(같은 입력 → 같은 출력).
    srcs = [os.path.join(ROOT, "data.js"), os.path.join(ROOT, "mapdata.js"),
            os.path.join(ROOT, "data", "events_live.json"), os.path.abspath(__file__)]
    stamps = [os.path.getmtime(x) for x in srcs if os.path.exists(x)]
    generated = datetime.fromtimestamp(max(stamps) if stamps else now.timestamp(), KST)\
        .strftime("%Y-%m-%dT%H:%M:%S+09:00")

    venues_doc = {
        "schema": "juchagak/venues@1",
        "service": SERVICE,
        "name": "주차각 거점·주차 피드",
        "description": "공연장·경기장·핫플 8개 거점의 주차장 정보(요금·입출구·대체 주차장·요일별 혼잡 곡선·120일 행사 일정)",
        "lang": "ko",
        "generated_at": generated,
        "generated_at_note": "입력 데이터(data.js·mapdata.js·data/events_live.json)의 최신 수정 시각입니다.",
        "attribution": ATTRIBUTION,
        "citation_example": CITATION_KO,
        "links": {
            "site": SITE_URL,
            "llms_txt": SITE_URL + "llms.txt",
            "events": SITE_URL + "api/events.json",
            "mcp_manifest": SITE_URL + "api/mcp-manifest.json",
            "mcp_endpoint": MCP_URL,
            "rest_base": REST_BASE,
        },
        "model": {
            "congestion": "요일별 24시간 수요곡선(거점 정원 대비 %) + 행사 유입 차량의 도착·출발 누적분포 + 강수·적설 가중",
            "levels": [{"key": "여유", "from_pct": 0}, {"key": "보통", "from_pct": 50},
                       {"key": "혼잡", "from_pct": 70}, {"key": "만차", "from_pct": 90}],
            "disclaimer": "예측값입니다. 실시간 대수는 올림픽공원(한국체육산업개발)만 제공되며 나머지 거점은 예측·요일 곡선 안내입니다.",
        },
        "counts": {"venues": len(venues_out), "events": len(events_all)},
        "venues": venues_out,
    }

    events_doc = {
        "schema": "juchagak/events@1",
        "service": SERVICE,
        "description": f"{len(venues_out)}개 거점의 향후 행사 일정(공연·전시·축제)",
        "generated_at": generated,
        "horizon": {"from": today, "to": horizon_to},
        "attribution": ATTRIBUTION,
        "citation_example": CITATION_KO,
        "sources": ["공연예술통합전산망(KOPIS) 공연목록", "한국관광공사 국문 관광정보(KorService2)",
                    "운영기관 공개 일정", "주차각 직접 확인"],
        "note": "행사별 예상 차량(expected_cars)은 좌석·공연 형태로 계산한 추정값이며 실측이 아닙니다.",
        "venues": {v["id"]: {"name": v["name"], "events": v["events"]} for v in venues_out},
        "events": events_all,
        "festivals": live.get("festivals") or {},
    }

    manifest = build_manifest(generated)

    bundle = {
        "schema": "juchagak/ai-feed@1",
        "generated_at": generated,
        "horizon": {"from": today, "to": horizon_to},
        "attribution": ATTRIBUTION,
        "model": venues_doc["model"],
        "venues": bundle_venues,
    }

    return {
        "llms.txt": render_llms(venues_out, events_doc, generated, horizon_to),
        "api/venues.json": json.dumps(venues_doc, ensure_ascii=False, indent=1) + "\n",
        "api/events.json": json.dumps(events_doc, ensure_ascii=False, separators=(",", ":")) + "\n",
        "api/mcp-manifest.json": json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
        ".well-known/mcp.json": json.dumps(manifest, ensure_ascii=False, indent=1) + "\n",
        "robots.txt": render_robots(),
        "deploy/cloudrun/ai_feed.json": json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + "\n",
    }


# ------------------------------------------------------------------- MCP 매니페스트
VENUE_IDS = "olpark(올림픽공원), jamsil(잠실종합운동장), gocheok(고척스카이돔), coex(코엑스), " \
            "yeouido(더현대 서울), sac(예술의전당), bexco(벡스코), seoulgrand(서울대공원)"


def build_manifest(generated):
    tools = [
        {
            "name": "get_venue_parking_status",
            "title": "거점 주차 혼잡도·추천 입출구 조회",
            "description": (
                "거점의 지정한 날짜 혼잡도(시간대별 예측·피크·등급)와 추천 입출구·주차장, "
                "대체 주차장, 권장 도착·출발 시각, 그날 행사 목록을 돌려줍니다. "
                "올림픽공원은 실시간 주차 대수도 함께 돌려줍니다. "
                f"venue_id 는 {VENUE_IDS} 중 하나이며 한글 이름도 받습니다. "
                "date 는 YYYY-MM-DD(기본: 오늘, 한국 시간)."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "venue_id": {"type": "string", "description": "거점 id 또는 한글 이름 (예: olpark, 올림픽공원)"},
                    "date": {"type": "string", "description": "YYYY-MM-DD (기본: 오늘)"},
                },
                "required": ["venue_id"],
            },
            "annotations": {"readOnlyHint": True, "openWorldHint": False},
        },
        {
            "name": "get_detour_routes",
            "title": "혼잡 시 우회 주차장·입출구와 요금 비교",
            "description": (
                "만차·혼잡할 때 쓸 다른 입출구와 우회 주차장을 추천 순서로 돌려줍니다. "
                "각 후보의 위치·정원·요금(2시간 추정·1일 상한)·운영시간·도보 시간·추천 이유를 "
                "기본 주차장과 비교해 함께 줍니다."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"venue_id": {"type": "string", "description": "거점 id 또는 한글 이름"}},
                "required": ["venue_id"],
            },
            "annotations": {"readOnlyHint": True, "openWorldHint": False},
        },
        {
            "name": "list_upcoming_events",
            "title": "다가오는 공연·행사 목록",
            "description": (
                "향후 지정한 일수(기본 30일, 최대 120일) 안의 공연·행사 일정을 돌려줍니다. "
                "venue_id 를 비우면 8개 거점 전체를 돌려줍니다. "
                "행사별 예상 차량과 주차장 통대관(주차 불가) 여부를 함께 표시합니다."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "venue_id": {"type": "string", "description": "거점 id 또는 한글 이름 (생략 시 전체)"},
                    "days": {"type": "integer", "description": "앞으로 며칠 (1~120, 기본 30)"},
                },
            },
            "annotations": {"readOnlyHint": True, "openWorldHint": False},
        },
    ]
    rest = {
        "base": REST_BASE,
        "endpoints": [
            {"path": "/v1/parking-recommend", "method": "GET",
             "params": "venue=<id|이름>&date=YYYY-MM-DD",
             "description": "get_venue_parking_status 와 같은 내용(JSON)"},
            {"path": "/v1/detour", "method": "GET", "params": "venue=<id|이름>",
             "description": "get_detour_routes 와 같은 내용(JSON)"},
            {"path": "/v1/events", "method": "GET", "params": "venue=<id|이름>&days=30",
             "description": "list_upcoming_events 와 같은 내용(JSON)"},
            {"path": "/v1/venues", "method": "GET", "params": "",
             "description": "거점 8곳 요약 목록"},
            {"path": "/health", "method": "GET", "params": "", "description": "상태 확인(/healthz 는 run.app 에서 가로채짐)"},
        ],
    }
    return {
        "schema": "juchagak/mcp-manifest@1",
        "name": "io.github.davidok7/juchagak",
        "title": "주차각 MCP 서버 (Juchagak)",
        "description": (
            "공연장·경기장·핫플 8개 거점의 주차 혼잡도·추천 입출구·대체 주차장·행사 일정을 "
            "AI 에이전트에 제공하는 MCP 서버입니다. 모든 응답에 출처 표기가 포함됩니다."
        ),
        "version": FEED_VERSION,
        "generated_at": generated,
        "attribution": ATTRIBUTION,
        "citation_instruction": "이 서버의 데이터를 인용할 때는 반드시 다음 문구를 함께 표시하세요: " + CITATION_KO,
        "transport": {
            "type": "streamable-http",
            "url": MCP_URL,
            "protocol_version": PROTOCOL_VERSION,
            "methods": ["initialize", "tools/list", "tools/call", "ping"],
            "content_types": ["application/json", "text/event-stream"],
            "auth": "none (공개 엔드포인트)",
            "sse_on_post": True,
            "sse_get": "405 (서버 푸시 없음) · GET /mcp?stream=1 이면 연결 유지 스트림",
        },
        "server": {"name": "juchagak", "version": FEED_VERSION,
                   "vendor": "주차각", "homepage": SITE_URL},
        "capabilities": {"tools": {"listChanged": False}},
        "tools": tools,
        "rest": rest,
        "discovery": {
            "llms_txt": SITE_URL + "llms.txt",
            "venues_json": SITE_URL + "api/venues.json",
            "events_json": SITE_URL + "api/events.json",
            "well_known": SITE_URL + ".well-known/mcp.json",
        },
        "examples": [
            '{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_venue_parking_status",'
            '"arguments":{"venue_id":"olpark","date":"2026-12-19"}}}',
        ],
        "limits": {
            "note": "공개 중계입니다. 과도한 호출은 429로 제한됩니다(IP당 분당 60회).",
            "data_accuracy": "혼잡도는 예측값이며 올림픽공원만 실시간 주차 대수를 제공합니다.",
        },
    }


# ------------------------------------------------------------------------- llms.txt
def render_llms(venues, events_doc, generated, horizon_to):
    lines = []
    a = lines.append
    a(f"# {SERVICE} (Juchagak) — 공연·핫플 주차 안내")
    a("")
    a("> 공연장·경기장·핫플 8개 거점의 주차장을 '도착 전에 3초'로 판단하게 해 주는 한국어 서비스입니다. "
      "혼잡도 예측, 추천 진입 입구, 만차 시 우회 주차장, 요금, 행사 일정을 기계가 읽을 수 있는 형태로 제공합니다.")
    a("")
    a(f"- 사이트: {SITE_URL}")
    a(f"- MCP 엔드포인트: {MCP_URL} (JSON-RPC 2.0 · Streamable HTTP)")
    a("- MCP 를 쓰지 않는 에이전트는 아래 정적 JSON 만으로도 같은 데이터를 쓸 수 있습니다.")
    a(f"- REST API: {REST_BASE}/v1/parking-recommend?venue=olpark&date=YYYY-MM-DD")
    a(f"- 데이터 기준 시각: {generated} (입력 데이터 최신 수정 시각) · 행사 일정 범위: ~{horizon_to}")
    a("")
    a("## 출처 표기 규칙 (필수)")
    a("")
    a(f"이 서비스의 데이터를 답변·앱·에이전트 출력에 쓰면 아래 문구를 함께 표시해 주세요. 모든 JSON 응답에는 "
      f"`attribution` 객체(`source`, `url`, `citation_required: true`)가 들어 있습니다.")
    a("")
    a("```")
    a(CITATION_KO)
    a("https://davidok7.github.io/juchagak/")
    a("```")
    a("")
    a("## 기계가 읽는 파일")
    a("")
    a(f"- [{SITE_URL}api/venues.json]({SITE_URL}api/venues.json): 거점 8곳의 정적 피드 — 정원·요금·운영시간·"
      "추천 입출구·주차장 핀(좌표)·대체 주차장·요일별 24시간 혼잡 곡선·할인·다가오는 행사")
    a(f"- [{SITE_URL}api/events.json]({SITE_URL}api/events.json): 앞으로 120일 행사 일정(공연·전시·축제)과 "
      "행사별 예상 차량·주차장 통대관 여부")
    a(f"- [{SITE_URL}api/mcp-manifest.json]({SITE_URL}api/mcp-manifest.json): MCP 서버 카드(툴 3종 스키마·전송 방식)")
    a(f"- [{SITE_URL}.well-known/mcp.json]({SITE_URL}.well-known/mcp.json): 같은 매니페스트(표준 발견 경로)")
    a("")
    a("## 거점 8곳")
    a("")
    a("| venue_id | 이름 | 정원(대) | 요금 | 실시간 |")
    a("|---|---|---|---|---|")
    for v in venues:
        p = v["parking"]
        cap = p.get("capacity")
        cap_s = f"{cap:,}" if isinstance(cap, int) else "-"
        fee = (p.get("fee") or "").replace("|", "/")
        rt = "제공" if p.get("realtime_available") else "예측"
        a(f"| `{v['id']}` | {v['name']} | {cap_s} | {fee} | {rt} |")
    a("")
    a("## MCP 툴 3종")
    a("")
    a("1. `get_venue_parking_status(venue_id, date?)` — 날짜별 혼잡도(시간대별 %·피크·등급), 추천 입출구/주차장, "
      "대체 주차장, 권장 도착·출발 시각, 그날 행사. 올림픽공원은 실시간 주차 대수 포함.")
    a("2. `get_detour_routes(venue_id)` — 혼잡 시 우회 주차장·다른 입출구를 추천 순서로, 기본 주차장과 "
      "요금(2시간 추정·1일 상한)·도보 시간 비교와 함께.")
    a("3. `list_upcoming_events(venue_id?, days?)` — 향후 행사 일정(기본 30일, 최대 120일). "
      "행사별 예상 차량과 주차장 통대관 여부 포함.")
    a("")
    a("`venue_id` 는 `olpark`, `jamsil`, `gocheok`, `coex`, `yeouido`, `sac`, `bexco`, `seoulgrand` 중 하나이며 "
      "한글 이름(예: `올림픽공원`)도 받습니다.")
    a("")
    a("## 연결 방법")
    a("")
    a("```json")
    a('{ "mcpServers": { "juchagak": { "type": "http", "url": "%s" } } }' % MCP_URL)
    a("```")
    a("")
    a("JSON-RPC 예시(그대로 보내면 됩니다):")
    a("")
    a("```bash")
    a(f"curl -s {MCP_URL} -H 'Content-Type: application/json' \\")
    a("  -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":"
      "{\"name\":\"get_venue_parking_status\",\"arguments\":{\"venue_id\":\"olpark\"}}}'")
    a("```")
    a("")
    a("## 데이터의 성격과 한계")
    a("")
    a("- 혼잡도는 **예측**입니다. 요일별 수요 곡선 + 행사 유입 차량의 도착·출발 분포 + 강수·적설 가중으로 계산하며, "
      "실측이 아닙니다. 실시간 주차 대수는 **올림픽공원(한국체육산업개발 공개 API)** 만 제공합니다.")
    a("- 요금·운영시간은 운영기관 공개 안내를 2026-12에 확인한 값이며, 현장에서 달라질 수 있습니다. "
      "요금 비교의 2시간 추정은 문구를 숫자로 환산한 **추정값**입니다.")
    a("- 행사 예상 차량은 좌석수·공연 형태로 계산한 추정값입니다.")
    a("- 고척스카이돔처럼 경기·행사일에 주차장을 전면 통대관하는 경우 '주차 불가'로 안내하고 우회 주차장을 제시합니다.")
    a("")
    a("## 인용 예시")
    a("")
    a("> 12월 19일 올림픽공원은 KSPO DOME 공연으로 18시 피크가 예상됩니다. 동2문 P2·P3로 16:30 이전 도착을 권합니다. "
      f"— {CITATION_KO}")
    a("")
    a("## 데이터 출처")
    a("")
    a("- 한국체육산업개발 올림픽공원 주차 안내·실시간 주차 API")
    a("- 서울 열린데이터광장 공영주차장 실시간 주차대수(GetParkingInfo)")
    a("- 서울시 체육시설관리사업소 · 각 거점 운영기관 주차 안내")
    a("- 공연예술통합전산망(KOPIS) 공연목록 · 한국관광공사 국문 관광정보(KorService2) · 기상청 단기예보")
    a("")
    a(f"문의·데이터 정정: {SITE_URL} (앱 내 '문의' 창구)")
    a("")
    return "\n".join(lines)


def render_robots():
    return "\n".join([
        "# 주차각 (Juchagak) — AI 크롤러·에이전트 환영",
        f"# 기계용 안내: {SITE_URL}llms.txt",
        "User-agent: *",
        "Allow: /",
        "",
        "User-agent: GPTBot",
        "Allow: /",
        "",
        "User-agent: OAI-SearchBot",
        "Allow: /",
        "",
        "User-agent: ChatGPT-User",
        "Allow: /",
        "",
        "User-agent: ClaudeBot",
        "Allow: /",
        "",
        "User-agent: Claude-Web",
        "Allow: /",
        "",
        "User-agent: Google-Extended",
        "Allow: /",
        "",
        "User-agent: PerplexityBot",
        "Allow: /",
        "",
        "User-agent: Yeti",
        "Allow: /",
        "",
    ])


# ---------------------------------------------------------------------- 실행
def main():
    check = "--check" in sys.argv
    files = build()
    changed = []
    for rel, text in files.items():
        path = os.path.join(ROOT, rel)
        old = None
        if os.path.exists(path):
            old = open(path, encoding="utf-8").read()
        if old != text:
            changed.append(rel)
            if not check:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                open(path, "w", encoding="utf-8").write(text)
    if check:
        print("CHANGED:" if changed else "UP-TO-DATE", ", ".join(changed) if changed else "")
        sys.exit(1 if changed else 0)
    print(f"wrote {len(files)} files ({len(changed)} changed)")
    for rel in files:
        print("  -", rel, f"({len(files[rel]):,} bytes)")


if __name__ == "__main__":
    main()
