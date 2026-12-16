#!/usr/bin/env python3
"""주차각 — 8개 거점 행사·공연·전시·축제 자동 수집기

하루에 한 번 돌려 `data/events_live.json` 을 갱신합니다. 이 파일은 GitHub Pages와
미니앱이 읽어, data.js 에 손으로 적어 둔 일정(data.js 는 2026-12-31 까지) 너머의
2027-01 이후 공백을 자동으로 메웁니다.

수집원
  · KOPIS(공연예술통합전산망)  pblprfr + prfplc — 공연·콘서트·뮤지컬·클래식        [KOPIS_API_KEY]
  · AKEI(한국전시산업진흥회)     국내전시일정 게시판 — 코엑스·벡스코 등 전시·박람회  [키 없음]
  · 한국관광공사 KorService2     searchFestival2 — 거점 3km 안 축제·행사           [DATA_GO_KR_API_KEY]

키는 환경변수(KOPIS_API_KEY, DATA_GO_KR_API_KEY) → --keys-file → 미니앱
`.mini-apps/<id>/keys.json` → `.cache/keys.json` 순서로 찾습니다. 키 값은 어떤
출력·파일에도 남기지 않습니다.

쓰는 법
  python3 tools/fetch_events.py                 # 120일치 수집 → data/events_live.json
  python3 tools/fetch_events.py --days 180       # 범위 조정
  python3 tools/fetch_events.py --dry            # 파일 쓰지 않고 요약만
  python3 tools/fetch_events.py --no-cache       # 캐시 무시하고 새로 조회
"""

import argparse
import gzip
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = ZoneInfo("Asia/Seoul")
UA = "juchagak-events/1.0 (+public event schedule collector)"
TIMEOUT = 12.0

KOPIS_BASE = "https://www.kopis.or.kr/openApi/restful"
KOR_BASE = "https://apis.data.go.kr/B551011/KorService2"
AKEI_LIST = "https://www.akei.or.kr/bbs/board.php?bo_table=schedule"

KOPIS_FACILITY_TTL = 7 * 86400
KOPIS_DETAIL_TTL = 7 * 86400
AKEI_TTL = 6 * 3600
FESTIVAL_TTL = 3 * 3600

# 공휴일 dtguidance(HOL) 판정용 — 기간에 영향 있는 고정 공휴일
FIXED_HOLIDAYS = {(1, 1), (3, 1), (5, 5), (6, 6), (8, 15), (10, 3), (10, 9), (12, 25)}

WEEKDAYS = {"월": 0, "화": 1, "수": 2, "목": 3, "금": 4, "토": 5, "일": 6}

# 거점 정의 — data.js·app.py 와 같은 좌표·별칭을 씁니다.
VENUES = {
    "olpark": {
        "name": "올림픽공원", "lat": 37.5163, "lng": 127.1264, "cap": 2200, "open": "09:00",
        "kopis_query": "올림픽공원", "kopis_names": ["올림픽공원"], "signgu": "11",
        "akei": ["올림픽공원", "KSPO"], "festival_ldong": ["11"],
    },
    "jamsil": {
        "name": "잠실종합운동장", "lat": 37.5124, "lng": 127.0742, "cap": 876, "open": "06:00",
        "kopis_query": "잠실종합운동장", "kopis_names": ["잠실종합운동장"], "signgu": "11",
        "akei": ["잠실"], "festival_ldong": ["11"],
    },
    "gocheok": {
        "name": "고척스카이돔", "lat": 37.4981, "lng": 126.8671, "cap": 484, "open": "10:00",
        "kopis_query": "고척스카이돔", "kopis_names": ["고척스카이돔"], "signgu": "11",
        "akei": ["고척"], "festival_ldong": ["11"],
    },
    "coex": {
        "name": "코엑스", "lat": 37.5117, "lng": 127.0591, "cap": 2648, "open": "10:00",
        "kopis_query": "코엑스", "kopis_names": ["코엑스", "코엑스아티움(Coex Artium)"], "signgu": "11",
        "akei": ["코엑스", "COEX"], "festival_ldong": ["11"],
    },
    "yeouido": {
        "name": "더현대 서울", "lat": 37.5259, "lng": 126.9284, "cap": 1000, "open": "10:30",
        "kopis_query": None, "kopis_names": [], "signgu": "11",
        "akei": ["더현대", "여의도"], "festival_ldong": ["11"],
    },
    "sac": {
        "name": "예술의전당", "lat": 37.4783, "lng": 127.0116, "cap": 1000, "open": "10:00",
        "kopis_query": "예술의전당", "kopis_names": ["예술의전당 [서울]", "예술의전당"], "signgu": "11",
        "akei": ["예술의전당", "한가람"], "festival_ldong": ["11"],
    },
    "bexco": {
        "name": "벡스코", "lat": 35.1689, "lng": 129.1360, "cap": 1500, "open": "09:00",
        "kopis_query": "벡스코", "kopis_names": ["벡스코 (BEXCO)", "벡스코"], "signgu": "26",
        "akei": ["벡스코", "BEXCO"], "festival_ldong": ["26"],
    },
    "seoulgrand": {
        "name": "서울대공원", "lat": 37.4270, "lng": 127.0162, "cap": 6616, "open": "09:00",
        "kopis_query": "서울대공원", "kopis_names": ["과천 서울대공원", "서울대공원"], "signgu": "41",
        "akei": ["서울대공원", "과천"], "festival_ldong": ["41"],
    },
}

# AKEI 전시 규모 → 유입 차량 추정 (주최 측 공개값이 아니라 거점 규모 기반 추정)
AKEI_CARS = {"coex": 900, "bexco": 700, "olpark": 400, "sac": 300, "yeouido": 300,
             "jamsil": 300, "gocheok": 300, "seoulgrand": 200}


# ------------------------------------------------------------------ 공통 유틸
def _err(e):
    return f"{type(e).__name__}: {str(e)[:160]}"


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


def _hav(lat1, lng1, lat2, lng2):
    import math
    r = math.pi / 180
    dlat = (lat2 - lat1) * r
    dlng = (lng2 - lng1) * r
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin(dlng / 2) ** 2
    return 2 * 6371000 * math.asin(min(1.0, math.sqrt(h)))


def _get(url, timeout=TIMEOUT, tries=2):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.8 * (i + 1))
    raise last


def _get_json(url, timeout=TIMEOUT):
    return json.loads(_get(url, timeout))


class Cache:
    def __init__(self, root, enabled=True):
        self.root = root
        self.enabled = enabled
        if enabled:
            os.makedirs(root, exist_ok=True)

    def _path(self, name):
        safe = re.sub(r"[^0-9A-Za-z._-]", "_", name)
        return os.path.join(self.root, safe)

    def get(self, name, ttl):
        if not self.enabled:
            return None
        try:
            with open(self._path(name), "r", encoding="utf-8") as f:
                rec = json.load(f)
            if time.time() - rec.get("ts", 0) < ttl:
                return rec.get("data")
        except Exception:  # noqa: BLE001
            return None
        return None

    def put(self, name, data):
        if not self.enabled:
            return
        try:
            tmp = self._path(name) + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"ts": time.time(), "data": data}, f, ensure_ascii=False)
            os.replace(tmp, self._path(name))
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------------ 키 로딩
def load_keys(keys_file=None):
    keys = {
        "kopis": os.environ.get("KOPIS_API_KEY") or os.environ.get("KOPIS_KEY") or "",
        "data_go_kr": os.environ.get("DATA_GO_KR_API_KEY") or os.environ.get("DATA_GO_KR_KEY") or "",
    }
    candidates = []
    if keys_file:
        candidates.append(keys_file)
    candidates += [
        os.path.join(BASE_DIR, ".cache", "keys.json"),
        os.path.join(BASE_DIR, "keys.json"),
    ]
    # 미니앱 데이터 디렉터리(플랫폼이 만든 것)도 있으면 읽습니다.
    mini_root = os.path.join(os.path.dirname(BASE_DIR), ".mini-apps")
    if os.path.isdir(mini_root):
        for d in sorted(os.listdir(mini_root)):
            candidates.append(os.path.join(mini_root, d, "keys.json"))
    for path in candidates:
        if not path or not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                j = json.load(f)
        except Exception:  # noqa: BLE001
            continue
        for k, names in {"kopis": ["KOPIS_API_KEY", "KOPIS_KEY"],
                         "data_go_kr": ["DATA_GO_KR_API_KEY", "DATA_GO_KR_KEY"]}.items():
            if keys[k]:
                continue
            for n in names:
                if j.get(n):
                    keys[k] = str(j[n]).strip()
                    break
    return {k: (v or "") for k, v in keys.items()}


# ------------------------------------------------------------------ KOPIS
def _kopis_url(path, params, key):
    p = dict(params)
    p["service"] = key
    return f"{KOPIS_BASE}/{path}?" + urllib.parse.urlencode(p)


def _xml_text(el, tag):
    x = el.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""


def _parse_kopis_date(s):
    try:
        y, m, d = [int(x) for x in str(s).replace("-", ".").split(".")[:3]]
        return date(y, m, d)
    except Exception:  # noqa: BLE001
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
        for ch in re.findall(r"([월화수목금토일])\s*요일", label):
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


def resolve_facilities(key, cache, log):
    """거점별 KOPIS 시설(mt10id) 찾기 — 캐시 7일."""
    got = cache.get("kopis_facilities.json", KOPIS_FACILITY_TTL)
    if got is not None:
        return got
    out = {}
    for vid, v in VENUES.items():
        qname = v.get("kopis_query")
        if not qname:
            continue
        q = {"shprfnmfct": qname, "cpage": 1, "rows": 30}
        if v.get("signgu"):
            q["signgucode"] = v["signgu"]
        try:
            root = ET.fromstring(_get(_kopis_url("prfplc", q, key), timeout=TIMEOUT))
        except Exception as e:  # noqa: BLE001
            log(f"  ! KOPIS 시설 조회 실패 {vid}: {_err(e)}")
            continue
        names = set(v.get("kopis_names") or [])
        for db in root.findall("db"):
            nm = _xml_text(db, "fcltynm")
            mid = _xml_text(db, "mt10id")
            if not mid:
                continue
            if nm in names or nm == qname or _norm_title(nm) == _norm_title(qname):
                try:
                    det = ET.fromstring(_get(_kopis_url(f"prfplc/{mid}", {}, key), timeout=TIMEOUT))
                except Exception:  # noqa: BLE001
                    continue
                d = det.find("db")
                if d is None:
                    continue
                halls = [{"id": _xml_text(m, "mt13id"), "name": _xml_text(m, "prfplcnm"),
                          "seats": _to_int(re.sub(r"[^\d]", "", _xml_text(m, "seatscale") or "")) or None}
                         for m in d.findall("./mt13s/mt13")]
                out.setdefault(vid, []).append({
                    "mt10id": mid, "name": nm, "lat": _to_float(_xml_text(d, "la")),
                    "lng": _to_float(_xml_text(d, "lo")), "parking": _xml_text(d, "parkinglot"),
                    "seats": _to_int(re.sub(r"[^\d]", "", _xml_text(d, "seatscale") or "")) or None,
                    "halls": halls,
                })
                break
    cache.put("kopis_facilities.json", out)
    return out


def _norm_title(s):
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", str(s or "").lower())


def kopis_detail(key, cache, mid, log):
    got = cache.get(f"kd_{mid}.json", KOPIS_DETAIL_TTL)
    if got is not None:
        return got
    try:
        root = ET.fromstring(_get(_kopis_url(f"pblprfr/{mid}", {}, key), timeout=TIMEOUT))
    except Exception as e:  # noqa: BLE001
        log(f"  ! KOPIS 상세 실패 {mid}: {_err(e)}")
        return None
    db = root.find("db")
    if db is None:
        return None
    det = {t: _xml_text(db, t) for t in (
        "mt20id", "mt13id", "mt10id", "prfnm", "fcltynm", "prfpdfrom", "prfpdto",
        "dtguidance", "prfstate", "area", "genrenm")}
    cache.put(f"kd_{mid}.json", det)
    return det


def kopis_events(key, cache, horizon_from, horizon_to, log):
    """거점별 KOPIS 공연 일정 → 날짜·회차 단위 이벤트"""
    facilities = resolve_facilities(key, cache, log)
    events = {vid: [] for vid in VENUES}
    perf_total = 0
    for vid, facs in facilities.items():
        v = VENUES[vid]
        for f in facs:
            fname = f.get("name") or ""
            q = {"stdate": horizon_from.strftime("%Y%m%d"), "eddate": horizon_to.strftime("%Y%m%d"),
                 "cpage": 1, "rows": 100, "shprfnmfct": fname}
            if v.get("signgu"):
                q["signgucode"] = v["signgu"]
            try:
                root = ET.fromstring(_get(_kopis_url("pblprfr", q, key), timeout=TIMEOUT))
            except Exception as e:  # noqa: BLE001
                log(f"  ! KOPIS 공연목록 실패 {vid}/{fname}: {_err(e)}")
                continue
            for db in root.findall("db"):
                mid = _xml_text(db, "mt20id")
                fcl = _xml_text(db, "fcltynm")
                if not mid:
                    continue
                if not (fcl == fname or _norm_title(fcl) == _norm_title(fname)):
                    continue
                det = kopis_detail(key, cache, mid, log)
                if not det:
                    continue
                dfrom = _parse_kopis_date(det.get("prfpdfrom") or _xml_text(db, "prfpdfrom"))
                dto = _parse_kopis_date(det.get("prfpdto") or _xml_text(db, "prfpdto"))
                if not dfrom or not dto:
                    continue
                perf_total += 1
                rules = _parse_dtguidance(det.get("dtguidance"))
                hall = _clean_hall(det.get("fcltynm") or fcl)
                seats = None
                for h in f.get("halls") or []:
                    if h.get("id") == det.get("mt13id") and h.get("seats"):
                        seats = h["seats"]
                seats = seats or f.get("seats") or 300
                cars = int(max(12, min(v["cap"] * 0.85, round(seats * 0.0786))))
                has_rules = bool(rules["days"] or rules["hol"] or rules["any"])
                cur = max(dfrom, horizon_from)
                last = min(dto, horizon_to)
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
                        rec = {
                            "date": cur.isoformat(), "start": f"{hh:02d}:{mm:02d}",
                            "end": f"{end_min // 60:02d}:{end_min % 60:02d}",
                            "title": det.get("prfnm") or _xml_text(db, "prfnm"),
                            "hall": hall, "cars": cars, "src": "KOPIS",
                            "mt20id": mid, "genre": det.get("genrenm") or "",
                        }
                        if not has_rules:
                            rec["timeEstimated"] = True
                        events[vid].append(rec)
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
        events[vid] = out
    return events, facilities, perf_total


# ------------------------------------------------------------------ AKEI 전시
def _akei_page(page, timeout=TIMEOUT):
    return _get(f"{AKEI_LIST}&page={page}", timeout=timeout)


def _parse_akei(page_html):
    out = []
    for chunk in page_html.split('<li class="content_sc_li"')[1:]:
        m = re.search(r"<strong><p>(.*?)</p>", chunk, re.S)
        per = re.search(r"기\s*간\s*:\s*(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})", chunk)
        loc = re.search(r"장\s*소\s*:\s*([^<]+)", chunk)
        if not (m and per and loc):
            continue
        title = htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
        title = re.sub(r"\s+", " ", title).replace("\xa0", " ").strip()
        if not title:
            continue
        out.append({"title": title, "from": per.group(1), "to": per.group(2),
                    "place": htmllib.unescape(loc.group(1)).replace("\xa0", " ").strip()})
    return out


def akei_events(cache, horizon_from, horizon_to, log, max_pages=12):
    """AKEI 국내전시일정 → 거점별 전시 일정 (날짜 단위). 게시판은 앞으로의 일정만 싣습니다."""
    items = cache.get("akei_items.json", AKEI_TTL)
    if items is None:
        items = []
        for p in range(1, max_pages + 1):
            try:
                rows = _parse_akei(_akei_page(p))
            except Exception as e:  # noqa: BLE001
                log(f"  ! AKEI {p}페이지 실패: {_err(e)}")
                continue
            if not rows:
                break
            items.extend(rows)
        cache.put("akei_items.json", items)
    events = {vid: [] for vid in VENUES}
    matched = 0
    for it in items:
        dfrom = _parse_kopis_date(it["from"])
        dto = _parse_kopis_date(it["to"])
        if not dfrom or not dto or dto < horizon_from or dfrom > horizon_to:
            continue
        place = it.get("place") or ""
        vid = None
        for vid_, v in VENUES.items():
            for kw in v.get("akei") or []:
                if kw and kw.lower() in place.lower():
                    vid = vid_
                    break
            if vid:
                break
        if not vid:
            continue
        matched += 1
        v = VENUES[vid]
        cur = max(dfrom, horizon_from)
        last = min(dto, horizon_to)
        while cur <= last:
            wd = cur.weekday()
            start = "10:00"
            end = "19:00" if wd >= 5 else "18:00"
            events[vid].append({
                "date": cur.isoformat(), "start": start, "end": end,
                "title": it["title"], "hall": place, "cars": AKEI_CARS.get(vid, 300),
                "src": "AKEI", "rangeFrom": dfrom.isoformat(), "rangeTo": dto.isoformat(),
                "timeEstimated": True,
            })
            cur += timedelta(days=1)
    for vid, arr in events.items():
        seen = set()
        uniq = []
        for e in sorted(arr, key=lambda x: (x["date"], x["title"])):
            k = (e["date"], _norm_title(e["title"]))
            if k in seen:
                continue
            seen.add(k)
            uniq.append(e)
        events[vid] = uniq
    return events, matched, len(items)


# ------------------------------------------------------------------ 축제(관광공사)
def _fmt_k_date(s):
    s = str(s or "")
    return f"{s[0:4]}-{s[4:6]}-{s[6:8]}" if len(s) >= 8 else s


def festivals(key, cache, horizon_from, horizon_to, log):
    if not key:
        return {}, "키 없음"
    got = cache.get("festivals.json", FESTIVAL_TTL)
    if got is not None:
        return got, "캐시"
    items = []
    for ld in ("11", "26", "41"):
        page = 1
        while page <= 5:
            q = urllib.parse.urlencode({
                "serviceKey": key, "numOfRows": 100, "pageNo": page,
                "MobileOS": "ETC", "MobileApp": "Juchagak", "_type": "json", "arrange": "A",
                "lDongRegnCd": ld,
                "eventStartDate": horizon_from.strftime("%Y%m%d"),
                "eventEndDate": horizon_to.strftime("%Y%m%d")})
            try:
                raw = _get_json(f"{KOR_BASE}/searchFestival2?{q}")
            except Exception as e:  # noqa: BLE001
                log(f"  ! KorService2 실패({ld}/{page}): {_err(e)}")
                break
            body = (raw.get("response") or {}).get("body") or {}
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
        seen = set()
        rows = []
        for e in sorted(out[vid], key=lambda e: e["dist"]):
            k = (e["title"], e["start"])
            if k in seen:
                continue
            seen.add(k)
            rows.append(e)
        out[vid] = rows[:8]
    cache.put("festivals.json", out)
    return out, f"{len(items)}건 조회"


# ------------------------------------------------------------------ 조립
def build(days=120, cache_dir=None, keys_file=None, use_cache=True, log=print):
    today = datetime.now(KST).date()
    horizon_to = today + timedelta(days=days)
    cache = Cache(cache_dir or os.path.join(BASE_DIR, ".cache", "events"), enabled=use_cache)
    keys = load_keys(keys_file)

    sources = []
    events = {vid: [] for vid in VENUES}
    perf_total = 0
    facilities = {}

    if keys["kopis"]:
        try:
            ev, facilities, perf_total = kopis_events(keys["kopis"], cache, today, horizon_to, log)
            for vid, rows in ev.items():
                events[vid].extend(rows)
            sources.append({"id": "kopis", "status": "on", "performances": perf_total,
                            "events": sum(len(r) for r in ev.values())})
        except Exception as e:  # noqa: BLE001
            sources.append({"id": "kopis", "status": "error", "error": _err(e)})
            log(f"  ! KOPIS 수집 실패: {_err(e)}")
    else:
        sources.append({"id": "kopis", "status": "key", "error": "KOPIS_API_KEY 없음"})

    try:
        ev, matched, seen_items = akei_events(cache, today, horizon_to, log)
        for vid, rows in ev.items():
            events[vid].extend(rows)
        sources.append({"id": "akei", "status": "on", "board_items": seen_items,
                        "matched": matched, "events": sum(len(r) for r in ev.values())})
    except Exception as e:  # noqa: BLE001
        sources.append({"id": "akei", "status": "error", "error": _err(e)})
        log(f"  ! AKEI 수집 실패: {_err(e)}")

    fest, fest_note = ({}, "건너뜀")
    try:
        fest, fest_note = festivals(keys["data_go_kr"], cache, today, horizon_to, log)
        sources.append({"id": "kor-service2", "status": "on" if fest_note != "키 없음" else "key",
                        "note": fest_note, "festivals": sum(len(v) for v in fest.values())})
    except Exception as e:  # noqa: BLE001
        sources.append({"id": "kor-service2", "status": "error", "error": _err(e)})
        log(f"  ! 관광공사 축제 실패: {_err(e)}")

    # 거점별 정리·중복 제거 (KOPIS 우선, 그다음 AKEI)
    order = {"KOPIS": 0, "AKEI": 1}
    out_venues = {}
    by_src = {}
    for vid, rows in events.items():
        seen = set()
        clean = []
        for e in sorted(rows, key=lambda x: (x["date"], order.get(x.get("src"), 9), x["start"])):
            k = (e["date"], _norm_title(e["title"]), e["start"][:2])
            if k in seen:
                continue
            seen.add(k)
            clean.append(e)
            by_src[e.get("src") or "?"] = by_src.get(e.get("src") or "?", 0) + 1
        out_venues[vid] = clean

    counts = {
        "events": sum(len(v) for v in out_venues.values()),
        "by_src": by_src,
        "by_venue": {vid: len(v) for vid, v in out_venues.items()},
        "performances": perf_total,
        "festivals": sum(len(v) for v in fest.values()),
    }

    payload = {
        "status": "on",
        "schema": "juchagak-events/1",
        "generated_at": datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S%z"),
        "horizon": {"from": today.isoformat(), "to": horizon_to.isoformat(), "days": days},
        "venues": out_venues,
        "festivals": fest,
        "facilities": {vid: [{"mt10id": f.get("mt10id"), "name": f.get("name"),
                              "parking": f.get("parking"), "seats": f.get("seats")}
                             for f in facs] for vid, facs in facilities.items()},
        "counts": counts,
        "sources": sources,
        "notes": [
            "공연 일정은 공연예술통합전산망(KOPIS) 제공 API 활용, 전시·박람회는 한국전시산업진흥회(AKEI) 국내전시일정, 축제는 한국관광공사 국문 관광정보 서비스(KorService2) 기준입니다.",
            "전시 운영시간(10:00~18:00/19:00)과 유입 차량은 주최 측 공개값이 아닌 거점 규모 기반 추정입니다(timeEstimated).",
            "프로스포츠(야구 등) 경기 일정은 공개 API가 없어 자동 수집에서 빠져 있습니다.",
        ],
    }
    return payload


def main(argv=None):
    ap = argparse.ArgumentParser(description="주차각 행사 자동 수집 → data/events_live.json")
    ap.add_argument("--days", type=int, default=120, help="오늘부터 며칠 뒤까지 (기본 120)")
    ap.add_argument("--out", default=os.path.join(BASE_DIR, "data", "events_live.json"))
    ap.add_argument("--cache-dir", default=None)
    ap.add_argument("--keys-file", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    def log(msg):
        if not a.quiet:
            print(msg, flush=True)

    payload = build(days=a.days, cache_dir=a.cache_dir, keys_file=a.keys_file,
                    use_cache=not a.no_cache, log=log)
    c = payload["counts"]
    log(f"[events] {payload['horizon']['from']}~{payload['horizon']['to']} · "
        f"이벤트 {c['events']}건 (KOPIS {c['by_src'].get('KOPIS', 0)} · AKEI {c['by_src'].get('AKEI', 0)}) · "
        f"축제 {c['festivals']}건")
    log("[events] 거점별: " + ", ".join(f"{vid} {n}" for vid, n in c["by_venue"].items()))
    for s in payload["sources"]:
        log(f"[events] source {s['id']}: {s.get('status')}" + (f" ({s.get('error')})" if s.get("error") else ""))
    if a.dry:
        return 0
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    log(f"[events] 저장 {a.out} ({os.path.getsize(a.out):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
