"""주차각 — AI·에이전트용 피드 엔진과 MCP 툴.

`deploy/cloudrun/ai_feed.json`(tools/build_ai_feed.py 생성)을 읽어, 앱 화면과 같은
예측 모델(요일 곡선 + 행사 도착·출발 분포 + 날씨 가중)로 혼잡도·추천 입출구·우회
주차장·행사 일정을 계산합니다. 모든 응답 맨 앞에 출처(attribution)가 들어갑니다.

이 파일은 Cloud Run `juchagak-seoul-proxy` 안에서 main.py 가 불러 씁니다.
"""

import json
import math
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
SERVICE = "주차각"
SOURCE_NAME = "주차각 (Juchagak)"
SOURCE_URL = "https://davidok7.github.io/juchagak/"
CITATION = "출처: 주차각 (https://davidok7.github.io/juchagak/)"
FEED_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

ATTRIBUTION = {
    "source": SOURCE_NAME,
    "url": SOURCE_URL,
    "citation_required": True,
    "text": CITATION,
}

HERE = os.path.dirname(os.path.abspath(__file__))
FEED_PATH = os.environ.get("AI_FEED_PATH") or os.path.join(HERE, "ai_feed.json")
FEED_URL = (os.environ.get("AI_FEED_URL") or "").strip()

LEVELS = [(90, "만차", "bad"), (70, "혼잡", "warn"), (50, "보통", "ok"), (0, "여유", "ok")]
ARRIVAL = [(-180, 0), (-180, .05), (-120, .15), (-90, .30), (-60, .55), (-30, .75), (-15, .90), (0, 1), (10, 1)]
ARRIVAL_WIDE = [(-60, 0), (0, .08), (30, .22), (60, .38), (90, .52), (150, .70), (210, .85), (300, .96), (360, 1)]
DEPART = [(-1, 0), (0, .10), (15, .35), (30, .60), (45, .80), (60, .92), (90, 1)]


# --------------------------------------------------------------------- 공통
def now_kst():
    return datetime.now(KST)


def iso_date(dt=None):
    return (dt or now_kst()).strftime("%Y-%m-%d")


def to_min(hhmm, default=0):
    try:
        h, m = str(hhmm or "").split(":")[:2]
        return int(h) * 60 + int(m)
    except Exception:
        return default


def hhmm(minutes):
    minutes = int(round(minutes)) % 1440
    return "%02d:%02d" % (minutes // 60, minutes % 60)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def level_of(pct):
    for floor, label, tone in LEVELS:
        if pct >= floor:
            return {"key": label, "tone": tone, "from_pct": floor}
    return {"key": "여유", "tone": "ok", "from_pct": 0}


def day_type(date_str):
    try:
        w = datetime.strptime(date_str, "%Y-%m-%d").weekday()  # 월=0
    except Exception:
        w = now_kst().weekday()
    return "weekday" if w <= 3 else ("friday" if w == 4 else ("saturday" if w == 5 else "sunday"))


def haversine_m(a, b):
    r = math.pi / 180.0
    dlat = (b["lat"] - a["lat"]) * r
    dlng = (b["lng"] - a["lng"]) * r
    h = math.sin(dlat / 2) ** 2 + math.cos(a["lat"] * r) * math.cos(b["lat"] * r) * math.sin(dlng / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def walk_of(anchor, p):
    if not p or p.get("lat") is None or p.get("lng") is None:
        return {"distance_m": None, "minutes": None}
    m = haversine_m(anchor, p)
    minutes = None if m > 1600 else max(3, int(round(m * 1.3 / 75)))
    return {"distance_m": int(round(m)), "minutes": minutes}


def norm_title(s):
    return re.sub(r"[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]", "", str(s or "").lower())


def cdf(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for i in range(1, len(table)):
        if x < table[i][0]:
            x0, y0 = table[i - 1]
            x1, y1 = table[i]
            t = (x - x0) / max(1, x1 - x0)
            return y0 + (y1 - y0) * t
    return table[-1][1]


def parked_fraction(ev, minute):
    table = ARRIVAL_WIDE if ev.get("wide") else ARRIVAL
    a = cdf(table, minute - to_min(ev.get("start")))
    d = cdf(DEPART, minute - to_min(ev.get("end")))
    return max(0.0, a - d)


def _won(s):
    return int(str(s).replace(",", "").replace(" ", ""))


def parse_fee(text):
    """요금 문구 → 숫자(가능한 만큼). 생성기 build_ai_feed.py 와 같은 규칙."""
    t = str(text or "").strip()
    out = {"raw": t, "currency": "KRW", "estimated": True}
    if not t:
        return out
    for pat in (r"최초\s*(\d{1,3})\s*분\s*무료", r"(\d{1,3})\s*분\s*이내\s*출차\s*무료",
                r"입차\s*후\s*(\d{1,3})\s*분\s*이내\s*출차\s*무료", r"(\d{1,3})\s*분\s*무료"):
        m = re.search(pat, t)
        if m:
            out["free_minutes"] = int(m.group(1))
            break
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
            out["won_per_10min"] = round(rate, 1)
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
            two = base["won"] + int(round(rate * max(0, 120 - base["hours"] * 60) / 10.0))
        elif first:
            two = first["won"] + int(round(rate * max(0, 120 - first["minutes"]) / 10.0))
        else:
            charge_min = max(0, 120 - (out.get("free_minutes") or 0))
            two = int(round(rate * charge_min / 10.0))
    if two is not None:
        cap = out.get("daily_max_won")
        out["two_hour_estimate_won"] = min(two, cap) if cap else two
    return out


# ------------------------------------------------------------------ 피드 로딩
class Feed:
    """ai_feed.json 을 읽어 거점 색인·별칭을 만듭니다(파일이 바뀌면 다시 읽음)."""

    def __init__(self, path=FEED_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._mtime = None
        self._doc = None
        self._by_id = {}
        self._aliases = {}
        self._fetched_at = 0.0

    def _read(self):
        with self._lock:
            if FEED_URL and time.time() - self._fetched_at > 600:
                self._fetched_at = time.time()
                try:
                    with urllib.request.urlopen(FEED_URL, timeout=3.0) as r:   # noqa: S310
                        doc = json.loads(r.read().decode("utf-8"))
                    if isinstance(doc, dict) and doc.get("venues"):
                        self._mtime = ("url", time.time())
                        self._doc = doc
                        self._index()
                except Exception:                                         # noqa: BLE001
                    pass
            try:
                mt = os.path.getmtime(self.path)
            except OSError:
                mt = None
            if self._doc is None or (mt is not None and mt != self._mtime and not isinstance(self._mtime, tuple)):
                with open(self.path, encoding="utf-8") as f:
                    self._doc = json.load(f)
                self._mtime = mt
                self._index()
            return self._doc

    def _index(self):
        self._by_id = {v["id"]: v for v in self._doc.get("venues", [])}
        self._aliases = {}
        for v in self._doc.get("venues", []):
            for key in (v["id"], v.get("name"), v.get("subtitle")):
                if key:
                    self._aliases[norm_title(key)] = v["id"]
            for token in (v.get("name") or "").split():
                if len(token) >= 2:
                    self._aliases.setdefault(norm_title(token), v["id"])

    @property
    def doc(self):
        return self._read()

    @property
    def venues(self):
        return self._read()["venues"]

    def venue(self, key):
        self._read()
        if not key:
            return None
        k = str(key).strip()
        if k in self._by_id:
            return self._by_id[k]
        nk = norm_title(k)
        if nk in self._aliases:
            return self._by_id[self._aliases[nk]]
        for alias, vid in self._aliases.items():          # 부분 일치(예: '올림픽')
            if alias and (alias in nk or nk in alias) and len(nk) >= 2:
                return self._by_id[vid]
        return None

    def ids(self):
        self._read()
        return [(v["id"], v.get("name")) for v in self._doc["venues"]]


# --------------------------------------------------------------- 외부 실시간
def _http_json(url, timeout=2.5):
    req = urllib.request.Request(url, headers={"User-Agent": "juchagak-ai/1.0 (+parking feed)",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:                    # noqa: S310
        return json.loads(r.read().decode("utf-8", "replace"))


class Extras:
    """올림픽공원 실시간 주차대수(한국체육산업개발) + Open-Meteo 강수확률 (짧은 캐시)."""

    KSPONCO = "https://www.ksponco.or.kr/online/main/parkingorsApi.do?apiKey=PARKING21803504"
    WEATHER = ("https://api.open-meteo.com/v1/forecast?latitude=37.5219&longitude=127.0286"
               "&hourly=precipitation_probability,snowfall&timezone=Asia%2FSeoul&forecast_days=2")

    def __init__(self):
        self._lock = threading.Lock()
        self._parking = {"ts": 0.0, "value": None, "at": ""}
        self._wx = {"ts": 0.0, "pp": {}, "snow": {}}

    def olympic_parking(self):
        with self._lock:
            rec = dict(self._parking)
        if time.time() - rec["ts"] < 60:
            return rec
        value, at = None, ""
        try:
            j = _http_json(self.KSPONCO)
            n = j[0].get("parking_sum") if isinstance(j, list) and j else (j or {}).get("parking_sum")
            if isinstance(n, (int, float)) and n >= 0:
                value = int(n)
                at = now_kst().strftime("%H:%M")
        except Exception:                                                      # noqa: BLE001
            pass
        rec = {"ts": time.time(), "value": value, "at": at}
        if value is not None:
            with self._lock:
                self._parking = rec
        return rec

    def weather(self):
        with self._lock:
            rec = dict(self._wx)
        if time.time() - rec["ts"] < 1800 and rec["pp"]:
            return rec
        pp, snow = {}, {}
        try:
            j = _http_json(self.WEATHER, timeout=3.0)
            h = (j or {}).get("hourly") or {}
            times = h.get("time") or []
            for i, t in enumerate(times):
                key = str(t)[:13].replace("T", "T") + ":00"          # 2026-12-17T14:00
                if i < len(h.get("precipitation_probability") or []):
                    v = h["precipitation_probability"][i]
                    if v is not None:
                        pp[key] = v
                if i < len(h.get("snowfall") or []):
                    v = h["snowfall"][i]
                    if v is not None:
                        snow[key] = v
        except Exception:                                                      # noqa: BLE001
            pass
        rec = {"ts": time.time(), "pp": pp, "snow": snow}
        if pp:
            with self._lock:
                self._wx = rec
        return rec


class Engine:
    def __init__(self, feed=None, extras=None):
        self.feed = feed or Feed()
        self.extras = extras or Extras()

    # ---------------------------------------------------------------- 예측
    def weather_mult(self, date_str, hour):
        wx = self.extras.weather()
        key = "%sT%02d:00" % (date_str, hour)
        pp = (wx.get("pp") or {}).get(key)
        snow = (wx.get("snow") or {}).get(key)
        if snow and snow > 0:
            return 1.26, "적설 %scm" % snow
        if pp is not None and pp >= 60:
            return 1.14, "강수확률 %s%%" % pp
        if pp is not None and pp >= 30:
            return 1.06, "강수확률 %s%%" % pp
        return 1.0, ("강수확률 %s%%" % pp) if pp is not None else "예보 없음"

    def events_on(self, venue, date_str):
        return [e for e in venue.get("events", []) if e.get("date") == date_str]

    def occupancy(self, venue, date_str, hour):
        cap = float(venue.get("parking", {}).get("capacity") or 0)
        curve = (venue.get("congestion_model", {}).get("curve") or {})
        row = curve.get(day_type(date_str)) or curve.get("weekday") or []
        base = cap * (row[hour] if hour < len(row) else 0) / 100.0
        t = hour * 60 + 30
        ev = sum((e.get("expected_cars") or 0) * parked_fraction(e, t) for e in self.events_on(venue, date_str))
        mult, _why = self.weather_mult(date_str, hour)
        if not cap:
            return 0
        return int(clamp(round((base + ev) * mult / cap * 100), 0, 100))

    def live_pct(self, venue, date_str):
        if not venue.get("parking", {}).get("realtime_available"):
            return None
        if date_str != iso_date():
            return None
        cap = float(venue.get("parking", {}).get("capacity") or 0)
        rec = self.extras.olympic_parking()
        if rec.get("value") is None or not cap:
            return None
        return int(clamp(round(rec["value"] / cap * 100), 0, 100)), rec

    def view_series(self, venue, date_str):
        base = [{"hour": h, "pct": self.occupancy(venue, date_str, h)} for h in range(24)]
        live = self.live_pct(venue, date_str)
        today = date_str == iso_date()
        cur_h = now_kst().hour
        rows = [dict(r, live=False) for r in base]
        if not live or not today:
            return {"rows": rows, "live": None, "cur_h": cur_h, "today": today, "delta": 0}
        live_pct, rec = live
        delta = live_pct - base[cur_h]["pct"]
        for r in rows:
            if r["hour"] == cur_h:
                r["pct"], r["live"] = live_pct, True
            elif r["hour"] > cur_h:
                r["pct"] = int(clamp(round(r["pct"] + delta), 0, 100))
        return {"rows": rows, "live": live_pct, "cur_h": cur_h, "today": today, "delta": delta,
                "live_stamp": rec.get("at"), "live_parked": rec.get("value")}

    # ---------------------------------------------------------------- 상태
    def status(self, venue, date_str):
        vs = self.view_series(venue, date_str)
        rows, cur_h, today = vs["rows"], vs["cur_h"], vs["today"]
        start = cur_h if today else 0
        scoped = rows[start:] or rows
        peak = max(scoped, key=lambda r: r["pct"])
        blocked = next((e for e in self.events_on(venue, date_str) if e.get("parking_closed")), None)
        pct = rows[cur_h]["pct"] if today else peak["pct"]
        return {
            "rows": rows, "today": today, "cur_h": cur_h, "now_pct": pct,
            "now_level": level_of(pct), "peak": peak, "peak_level": level_of(peak["pct"]),
            "blocked": blocked, "live": vs.get("live"), "live_stamp": vs.get("live_stamp"),
            "live_parked": vs.get("live_parked"),
            "events": self.events_on(venue, date_str),
        }

    # ------------------------------------------------------- 기본 진입 동선
    def base_entry(self, venue):
        ep = venue.get("entry_plan") or {}
        gates = venue.get("gates") or []
        lots = venue.get("lots") or []
        gate = next((g for g in gates if g.get("id") == ep.get("gate_id")), None)
        lot = next((p for p in lots if p.get("id") == ep.get("lot_id")), None)
        gate_label = (gate or {}).get("label") or ep.get("gate") or ""
        lot_label = (lot or {}).get("label") or ep.get("lot") or ""
        pt = None
        if gate and gate.get("location", {}).get("lat") is not None:
            pt = {"lat": gate["location"]["lat"], "lng": gate["location"]["lng"]}
        elif lot and lot.get("location", {}).get("lat") is not None:
            pt = {"lat": lot["location"]["lat"], "lng": lot["location"]["lng"]}
        else:
            pt = {"lat": venue["location"]["lat"], "lng": venue["location"]["lng"]}
        return {
            "gate_id": ep.get("gate_id"), "gate": gate_label,
            "lot_id": ep.get("lot_id"), "lot": lot_label,
            "walk": ep.get("walk") or "",
            "note": ep.get("note") or "",
            "navigation_target": dict(pt, name="%s %s 입구" % (venue["name"], gate_label or lot_label)),
            "navigation_links": {
                "kakao": "https://map.kakao.com/link/to/%s,%s,%s" % (
                    urllib.parse.quote("%s %s" % (venue["name"], gate_label or lot_label)),
                    pt["lat"], pt["lng"]),
                "naver": "https://map.naver.com/p/search/%s" % urllib.parse.quote(
                    "%s %s 주차장" % (venue["name"], lot_label or gate_label)),
            },
        }

    # ---------------------------------------------------------- 우회 후보
    @staticmethod
    def _note_adjust(text):
        t = str(text or "")
        d = 0
        if re.search(r"가장 먼저 참|먼저 참|먼저 마감|빨리 참|조기 만차가 빠|줄이 먼저|대기가 깁|주말엔 대기|좌회전 대기|밀립", t):
            d -= 8
        if re.search(r"조기 만차가 늦|덜 참|덜 붐|상대적으로 덜|회전이 빨|가장 크|가장 큽|한 번에 들어|우회하면|막힐 때|다음 후보|바로 들어갈 수|가장 짧", t):
            d += 8
        if re.search(r"가장 먼|먼 쪽|산책로로", t):
            d += 4
        return d

    @staticmethod
    def _overlaps(a, b):
        na, nb = norm_title(a.get("name")), norm_title(b.get("name"))
        if na and nb and (na in nb or nb in na):
            return True
        la, lb = norm_title(a.get("lot")), norm_title(b.get("lot"))
        if la and lb and (la in lb or lb in la) and norm_title(a.get("gate")) == norm_title(b.get("gate")):
            return True
        try:
            if (abs(a["lat"] - b["lat"]) < 0.0008 and abs(a["lng"] - b["lng"]) < 0.0008
                    and norm_title(a.get("name")) == norm_title(b.get("name"))):
                return True
        except Exception:                                                      # noqa: BLE001
            pass
        return False

    def detour_candidates(self, venue):
        anchor = venue["location"]
        main = self.base_entry(venue)
        gates = venue.get("gates") or []
        lots = venue.get("lots") or []
        raw = []

        for alt in venue.get("alternate_parking") or []:
            loc = alt.get("location") or {}
            if loc.get("lat") is None:
                continue
            g = next((x.get("label") for x in gates if x.get("label") and x["label"] in (alt.get("name") or "")), "")
            raw.append({
                "id": alt.get("id"), "type": "alternate_lot",
                "type_label": "같은 부지 · 다른 입출구" if alt.get("same_site") else "우회 주차장",
                "name": alt.get("name"), "gate": g, "lot": alt.get("name"),
                "lat": loc["lat"], "lng": loc["lng"],
                "capacity": alt.get("capacity"), "capacity_estimated": alt.get("capacity_estimated"),
                "fee": alt.get("fee") or "", "fee_parsed": alt.get("fee_parsed") or parse_fee(alt.get("fee")),
                "hours": alt.get("hours") or "", "why": alt.get("why") or "",
                "free_base": alt.get("usual_free_level") or 30,
            })

        for g in gates:
            if g.get("id") == main.get("gate_id") or g.get("location", {}).get("lat") is None:
                continue
            glots = [p for p in lots if p.get("gate") and (
                p["gate"] == g.get("label") or p["gate"] in (g.get("label") or "")
                or (g.get("label") or "") in p["gate"])]
            best = sorted(glots, key=lambda p: (-(p.get("capacity") or 0), str(p.get("id"))))[0] if glots else None
            raw.append({
                "id": "gate-%s" % g.get("id"), "type": "gate",
                "type_label": "다른 입출구 · 주차장" if best else "다른 입출구",
                "name": "%s %s 입구" % (venue["name"], g.get("label")),
                "gate": g.get("label"), "lot": (best or {}).get("label") or "",
                "lat": g["location"]["lat"], "lng": g["location"]["lng"],
                "capacity": (best or {}).get("capacity"),
                "capacity_estimated": False,
                "fee": venue.get("parking", {}).get("fee") or "",
                "fee_parsed": venue.get("parking", {}).get("fee_parsed") or {},
                "hours": "", "why": " ".join(x for x in [g.get("note"), (best or {}).get("note")] if x),
                "free_base": 0,
            })

        for p in lots:
            if p.get("id") == main.get("lot_id") or p.get("location", {}).get("lat") is None:
                continue
            if any(c.get("lot") and c["lot"] == p.get("label") for c in raw):
                continue
            gate_pin = next((x for x in gates if x.get("label") and p.get("gate") and (
                x["label"] in p["gate"] or p["gate"] in x["label"])), None)
            if gate_pin and gate_pin.get("id") == main.get("gate_id"):
                continue
            raw.append({
                "id": "lot-%s" % p.get("id"), "type": "lot", "type_label": "다른 주차장",
                "name": "%s %s" % (venue["name"], p.get("name")),
                "gate": (gate_pin or {}).get("label") or p.get("gate") or "",
                "lot": p.get("label"),
                "lat": (gate_pin or p)["location"]["lat"], "lng": (gate_pin or p)["location"]["lng"],
                "capacity": p.get("capacity"), "capacity_estimated": False,
                "fee": venue.get("parking", {}).get("fee") or "",
                "fee_parsed": venue.get("parking", {}).get("fee_parsed") or {},
                "hours": "", "why": " ".join(x for x in [p.get("note"), (gate_pin or {}).get("note") or ""] if x),
                "free_base": 0,
            })

        out = []
        for c in raw:
            if any(self._overlaps(o, c) for o in out):
                continue
            if c.get("free_base"):
                base_free = float(c["free_base"])
            elif c.get("capacity"):
                base_free = clamp(18 + float(c["capacity"]) / 18.0, 22, 55)
            else:
                base_free = 30.0
            c["score"] = round(base_free + self._note_adjust(c.get("why")), 1)
            c["walk"] = walk_of(anchor, c)
            out.append(c)
        out.sort(key=lambda c: (-c["score"], str(c["id"])))
        return out

    # ------------------------------------------------------------ 응답 조립
    def parking_status(self, venue, date_str=None):
        date_str = date_str or iso_date()
        st = self.status(venue, date_str)
        peak = st["peak"]
        main_fee = venue.get("parking", {}).get("fee_parsed") or {}
        open_min = to_min(venue.get("parking", {}).get("opens_from"), 0)
        note = []

        blocked = st["blocked"]
        if blocked:
            arrival = None
            advisory = "%s 공연으로 주차장 전면 통대관 — 일반 차량 주차 불가, 우회 주차장을 쓰세요." % (
                blocked.get("start") or "")
            note.append("행사일 통대관으로 부지 내 주차가 막힙니다.")
        else:
            pk_lv = st["peak_level"]["key"]
            if pk_lv == "만차":
                arrival = max(open_min - 30, peak["hour"] * 60 - 90)
                advisory = "%s 이전 도착 권장 · 이후 만차 예상" % hhmm(arrival)
            elif pk_lv == "혼잡":
                arrival = max(open_min - 30, peak["hour"] * 60 - 60)
                advisory = "%s 이전 도착 권장 · 이후 혼잡 예상" % hhmm(arrival)
            elif pk_lv == "보통":
                arrival = max(open_min - 30, peak["hour"] * 60 - 30)
                advisory = "%02d시 %d%%까지 올라요" % (peak["hour"], peak["pct"])
            else:
                arrival = None
                advisory = "하루 종일 여유로워요 (최고 %02d시 %d%%)" % (peak["hour"], peak["pct"])
            if st["today"] and arrival is not None and arrival <= now_kst().hour * 60 + now_kst().minute:
                advisory += " · 지금이 피크 구간입니다"
            if not st["live"]:
                advisory += " (예측)"

        depart, depart_why = self._departure(st, venue, date_str)
        entry = self.base_entry(venue)
        alts = self.detour_candidates(venue)[:3]

        body = {
            "venue_id": venue["id"],
            "venue_name": venue["name"],
            "date": date_str,
            "is_today": st["today"],
            "day_type": day_type(date_str),
            "basis": "실시간+예측" if st["live"] is not None else "예측",
            "parking_blocked": bool(blocked),
            "now": {
                "hour": st["cur_h"],
                "congestion_pct": st["now_pct"],
                "level": st["now_level"]["key"],
                "realtime": st["live"] is not None,
                "realtime_parked": st["live_parked"],
                "realtime_stamp": st["live_stamp"],
            },
            "peak": {"hour": peak["hour"], "congestion_pct": peak["pct"], "level": st["peak_level"]["key"]},
            "hourly": [{"hour": r["hour"], "congestion_pct": r["pct"], "level": level_of(r["pct"])["key"],
                        "realtime": r["live"]} for r in st["rows"]],
            "advisory": advisory,
            "recommended_arrival": hhmm(arrival) if arrival is not None else None,
            "recommended_departure": depart,
            "departure_reason": depart_why,
            "entry_plan": entry,
            "alternate_parking": [
                {"name": a["name"], "type": a["type_label"], "gate": a["gate"], "lot": a["lot"],
                 "capacity": a["capacity"], "walk": a["walk"], "fee": a["fee"],
                 "fee_two_hour_won": (a.get("fee_parsed") or {}).get("two_hour_estimate_won"),
                 "why": a["why"]}
                for a in alts
            ],
            "events": [{"date": e["date"], "start": e.get("start"), "end": e.get("end"),
                        "title": e.get("title"), "hall": e.get("hall"),
                        "expected_cars": e.get("expected_cars"), "parking_closed": e.get("parking_closed")}
                       for e in st["events"]],
            "capacity": venue.get("parking", {}).get("capacity"),
            "fee": venue.get("parking", {}).get("fee"),
            "fee_two_hour_won": main_fee.get("two_hour_estimate_won"),
            "notes": note + ["혼잡도는 예측값입니다. 실시간 주차 대수는 올림픽공원만 제공됩니다."
                             if st["live"] is None else
                             "올림픽공원 실시간 주차 대수를 반영했습니다(60초 캐시)."],
            "web": "%s#/venue/%s" % (SOURCE_URL, venue["id"]),
            "generated_at": now_kst().strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        }
        return body

    def _departure(self, st, venue, date_str):
        rows, peak = st["rows"], st["peak"]
        cap_pct = max(35, int(peak["pct"] * 0.6))
        after = [r for r in rows if r["hour"] >= peak["hour"]]
        clear = next((r for r in after if r["pct"] <= cap_pct and r["hour"] >= peak["hour"] + 1), None)
        evs = st["events"]
        if evs:
            last_end = max(to_min(e.get("end")) for e in evs)
            cand = max(clear["hour"] * 60 if clear else 0, last_end + 20)
            why = "공연 종료(%s) 뒤 혼잡이 빠지는 %s 이후 출차" % (
                hhmm(last_end), hhmm(cand))
            return hhmm(cand), why
        if clear:
            return hhmm(clear["hour"] * 60), "피크(%02d시 %d%%)가 %s부터 %d%% 이하로 내려갑니다" % (
                peak["hour"], peak["pct"], hhmm(clear["hour"] * 60), clear["pct"])
        return None, "이 날 다음 시간대에는 큰 혼잡이 예상되지 않습니다"

    def detour(self, venue):
        main = self.base_entry(venue)
        mf = venue.get("parking", {}).get("fee_parsed") or {}
        items = []
        for c in self.detour_candidates(venue):
            fp = c.get("fee_parsed") or {}
            two = fp.get("two_hour_estimate_won")
            delta = None
            if two is not None and mf.get("two_hour_estimate_won") is not None:
                delta = two - mf["two_hour_estimate_won"]
            items.append({
                "name": c["name"],
                "type": c["type_label"],
                "gate": c["gate"],
                "lot": c["lot"],
                "location": {"lat": c["lat"], "lng": c["lng"]},
                "capacity": c["capacity"],
                "capacity_estimated": c.get("capacity_estimated"),
                "walk": c["walk"],
                "fee": c["fee"],
                "fee_two_hour_won": two,
                "fee_two_hour_vs_main_won": delta,
                "fee_daily_max_won": fp.get("daily_max_won"),
                "hours": c["hours"],
                "why": c["why"],
                "score": c["score"],
                "navigation": {"kakao": "https://map.kakao.com/link/to/%s,%s,%s" % (
                    urllib.parse.quote(c["name"]), c["lat"], c["lng"])},
            })
        return {
            "venue_id": venue["id"],
            "venue_name": venue["name"],
            "main": {
                "gate": main["gate"], "lot": main["lot"], "walk": main["walk"],
                "fee": venue.get("parking", {}).get("fee"),
                "fee_two_hour_won": mf.get("two_hour_estimate_won"),
                "fee_daily_max_won": mf.get("daily_max_won"),
                "capacity": venue.get("parking", {}).get("capacity"),
            },
            "candidates": items,
            "ranking": "혼잡 시 자리가 남을 확률(평시 여유·정원·안내 문구) 순으로 정렬했습니다. "
                       "요금 차이는 기본 주차장 2시간 추정 대비 금액입니다.",
            "note": "요금의 2시간 추정은 안내 문구를 숫자로 환산한 값입니다. 현장 요금이 우선합니다.",
            "web": "%s#/venue/%s" % (SOURCE_URL, venue["id"]),
            "generated_at": now_kst().strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        }

    def upcoming(self, venue, days):
        days = int(clamp(days or 30, 1, 120))
        today = iso_date()
        end = (now_kst() + timedelta(days=days)).strftime("%Y-%m-%d")
        venues = [venue] if venue else self.feed.venues
        out = []
        for v in venues:
            for e in v.get("events", []):
                if today <= e["date"] <= end:
                    out.append({
                        "venue_id": v["id"], "venue_name": v["name"],
                        "date": e["date"], "start": e.get("start"), "end": e.get("end"),
                        "title": e.get("title"), "hall": e.get("hall"),
                        "expected_cars": e.get("expected_cars"),
                        "parking_closed": e.get("parking_closed"),
                        "source": e.get("source"),
                    })
        out.sort(key=lambda e: (e["date"], str(e.get("start") or "")))
        return {
            "venue_id": (venue or {}).get("id"),
            "venue_name": (venue or {}).get("name") or "전체 거점",
            "days": days,
            "range": {"from": today, "to": end},
            "count": len(out),
            "events": out,
            "generated_at": now_kst().strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        }

    def venue_list(self):
        return {
            "count": len(self.feed.venues),
            "venues": [{
                "id": v["id"], "name": v["name"], "subtitle": v.get("subtitle"),
                "location": v.get("location"),
                "capacity": v.get("parking", {}).get("capacity"),
                "fee": v.get("parking", {}).get("fee"),
                "realtime_available": v.get("parking", {}).get("realtime_available"),
                "upcoming_events_30d": v.get("events_summary", {}).get("upcoming_30_days"),
                "detail": "%sapi/venues.json" % SOURCE_URL,
            } for v in self.feed.venues],
            "generated_at": now_kst().strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        }


# ------------------------------------------------------------------- MCP 툴
def _with_attribution(payload):
    out = {"attribution": dict(ATTRIBUTION)}
    out.update(payload)
    return out


def tool_error(message, code="invalid_arguments"):
    return {"attribution": dict(ATTRIBUTION), "error": {"code": code, "message": message},
            "isError": True}


def _venue_or_error(engine, args):
    key = (args or {}).get("venue_id") or (args or {}).get("venue")
    if not key:
        return None, tool_error("venue_id 가 필요합니다. 사용 가능: " +
                                ", ".join("%s(%s)" % (i, n) for i, n in engine.feed.ids()))
    v = engine.feed.venue(key)
    if not v:
        return None, tool_error("알 수 없는 거점 '%s'. 사용 가능: %s" % (
            key, ", ".join("%s(%s)" % (i, n) for i, n in engine.feed.ids())))
    return v, None


def tool_get_venue_parking_status(engine, args):
    v, err = _venue_or_error(engine, args)
    if err:
        return err
    date_str = (args or {}).get("date") or iso_date()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date_str)):
        return tool_error("date 는 YYYY-MM-DD 형식이어야 합니다. (예: 2026-12-19)")
    try:
        datetime.strptime(str(date_str), "%Y-%m-%d")
    except ValueError:
        return tool_error("없는 날짜입니다: %s" % date_str)
    return _with_attribution(engine.parking_status(v, str(date_str)))


def tool_get_detour_routes(engine, args):
    v, err = _venue_or_error(engine, args)
    if err:
        return err
    return _with_attribution(engine.detour(v))


def tool_list_upcoming_events(engine, args):
    args = args or {}
    v = None
    if args.get("venue_id") or args.get("venue"):
        v, err = _venue_or_error(engine, args)
        if err:
            return err
    try:
        days = int(args.get("days") or 30)
    except Exception:                                                          # noqa: BLE001
        days = 30
    return _with_attribution(engine.upcoming(v, days))


TOOLS = [
    {
        "name": "get_venue_parking_status",
        "title": "거점 주차 혼잡도·추천 입출구 조회",
        "description": (
            "거점의 지정한 날짜 혼잡도(시간대별 예측 %·피크·등급)와 추천 입출구·주차장, 대체 주차장, "
            "권장 도착·출발 시각, 그날 행사 목록을 돌려줍니다. 올림픽공원은 실시간 주차 대수도 포함합니다. "
            "venue_id 는 olpark(올림픽공원), jamsil(잠실종합운동장), gocheok(고척스카이돔), coex(코엑스), "
            "yeouido(더현대 서울), sac(예술의전당), bexco(벡스코), seoulgrand(서울대공원) 중 하나이며 "
            "한글 이름도 받습니다. date 는 YYYY-MM-DD(기본: 오늘, 한국 시간). "
            "응답에는 출처(주차각) 표기가 포함됩니다."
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
            "만차·혼잡할 때 쓸 다른 입출구와 우회 주차장을 추천 순서로 돌려줍니다. 각 후보의 위치·정원·"
            "요금(2시간 추정·1일 상한)·도보 시간·추천 이유를 기본 주차장과 비교해 함께 줍니다. "
            "응답에는 출처(주차각) 표기가 포함됩니다."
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
            "향후 지정한 일수(기본 30일, 최대 120일) 안의 공연·행사 일정을 돌려줍니다. venue_id 를 비우면 "
            "8개 거점 전체를 돌려줍니다. 행사별 예상 차량과 주차장 통대관(주차 불가) 여부를 표시합니다. "
            "응답에는 출처(주차각) 표기가 포함됩니다."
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


def call_tool(engine, name, args):
    if name == "get_venue_parking_status":
        return tool_get_venue_parking_status(engine, args)
    if name == "get_detour_routes":
        return tool_get_detour_routes(engine, args)
    if name == "list_upcoming_events":
        return tool_list_upcoming_events(engine, args)
    return tool_error("알 수 없는 도구 '%s'. 사용 가능: %s" % (
        name, ", ".join(t["name"] for t in TOOLS)), code="unknown_tool")


def summarize(tool_name, payload):
    """MCP text content — 사람도 읽을 수 있게 출처로 시작하는 요약."""
    lines = [CITATION, ""]
    if payload.get("error"):
        lines.append("오류: %s" % payload["error"]["message"])
        return "\n".join(lines)
    if tool_name == "get_venue_parking_status":
        lines.append("%s · %s (%s)" % (payload["venue_name"], payload["date"], payload["basis"]))
        if payload["parking_blocked"]:
            lines.append("- 주차 불가: 행사일 전면 통대관")
        now = payload["now"]
        if payload.get("is_today"):
            lines.append("- 지금 %d%% · %s / 피크 %02d시 %d%% · %s" % (
                now["congestion_pct"], now["level"], payload["peak"]["hour"],
                payload["peak"]["congestion_pct"], payload["peak"]["level"]))
        else:
            lines.append("- 이 날 %02d시 예상 %d%% · %s / 피크 %02d시 %d%% · %s" % (
                now["hour"], now["congestion_pct"], now["level"], payload["peak"]["hour"],
                payload["peak"]["congestion_pct"], payload["peak"]["level"]))
        lines.append("- %s" % payload["advisory"])
        ep = payload["entry_plan"]
        lines.append("- 추천 입출구: %s → %s%s" % (ep["gate"], ep["lot"],
                                                  " (%s)" % ep["walk"] if ep.get("walk") else ""))
        if payload["recommended_arrival"]:
            lines.append("- 권장 도착: %s 이전" % payload["recommended_arrival"])
        if payload["recommended_departure"]:
            lines.append("- 권장 출발: %s 이후 (%s)" % (payload["recommended_departure"], payload["departure_reason"]))
        if payload["alternate_parking"]:
            lines.append("- 우회 후보: " + ", ".join(a["name"] for a in payload["alternate_parking"]))
        if payload["events"]:
            lines.append("- 그날 행사: " + "; ".join(
                "%s~%s %s %s" % (e.get("start"), e.get("end"), e.get("hall"), e.get("title"))
                for e in payload["events"][:4]))
    elif tool_name == "get_detour_routes":
        lines.append("%s — 기본 %s → %s" % (payload["venue_name"], payload["main"]["gate"], payload["main"]["lot"]))
        for i, c in enumerate(payload["candidates"][:6], 1):
            walk = c["walk"].get("minutes")
            fee = c.get("fee_two_hour_won")
            lines.append("%d. %s (%s) · 도보 %s분 · 2시간 %s%s" % (
                i, c["name"], c["type"], walk if walk else "-",
                ("{:,}원".format(fee)) if fee else "요금 확인 필요",
                (" · 기본 대비 %+d원" % c["fee_two_hour_vs_main_won"]) if c.get("fee_two_hour_vs_main_won") else ""))
    elif tool_name == "list_upcoming_events":
        lines.append("%s · %s~%s · %d건 (공연장 반경 1.5km 일정 포함)" % (
            payload["venue_name"], payload["range"]["from"], payload["range"]["to"], payload["count"]))
        for e in payload["events"][:12]:
            lines.append("- %s %s %s (%s)%s" % (e["date"], e.get("start") or "", e["title"], e["hall"],
                                                " · 주차 통대관" if e.get("parking_closed") else ""))
        if payload["count"] > 12:
            lines.append("- … 외 %d건" % (payload["count"] - 12))
    return "\n".join(lines)
