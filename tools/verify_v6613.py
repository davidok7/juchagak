#!/usr/bin/env python3
"""주차각 v6.6.13 검증 — 상단 온도·날씨가 지금 고른 거점(공연장) 좌표 기준으로 바뀌는지

확인 항목
  · 버전·캐시 v6.6.13 일괄 반영 · 예전 토큰(?v=6.6.12·v=6612) 잔재 없음
  · data.js: Open-Meteo 주소가 {lat}·{lng} 템플릿 · 고정 신사동 좌표 제거 · weatherFallback 유지
  · data.js VENUES[].anchor 8곳 좌표 = api/venues.json location 과 일치
  · 정적 호스팅(깃허브 페이지처럼 백엔드 없는 길)에서:
      거점 첫 화면(올림픽공원) → Open-Meteo 를 latitude=37.5163&longitude=127.1264 로 호출
      8개 거점을 하나씩 누르면 각각 그 거점 좌표 URL 1회씩(총 8개) · 서로 다른 온도로 온도 칩·정보 시트가 바뀜
      정보 시트 '지금 연결 > 날씨' 줄에 '· 거점이름 기준' 표기, '혼잡 가중' 이 그 거점 날씨(비 확률 70% → +14%)를 탐
      캐시: 이미 본 거점을 다시 눌러도 Open-Meteo 재호출 0회 (10분 TTL)
      TTL 만료(11분) 뒤에는 다시 불러 새 온도로 갱신
      늦게 돌아온 이전 거점 응답이 현재 거점 온도를 덮어쓰지 않음(venId 가드) · 그 응답은 캐시에 남음
      시트가 열려 있는 동안 날씨가 도착하면 시트의 날씨 줄도 바로 갱신
      콘솔·페이지 오류 0
  · 백엔드(미니앱) 경로: api/weather?v=<venId> 가 거점별 날씨를 주면 direct Open-Meteo 없이 그 값으로 표시
  · 실제 Open-Meteo API 로 8개 거점 좌표를 직접 조회해 성공·온도 차이 샘플 기록
스크린샷·리포트: downloads/juchagak_v6613_verify/
"""
import http.server
import json
import math
import os
import re
import socketserver
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6613_verify")
PORT = 8168
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")

VENUES = [
    ("olpark", "올림픽공원", 37.5163, 127.1264),
    ("jamsil", "잠실종합운동장", 37.5124, 127.0742),
    ("gocheok", "고척스카이돔", 37.4981, 126.8671),
    ("coex", "코엑스", 37.5117, 127.0591),
    ("yeouido", "더현대 서울", 37.5259, 126.9284),
    ("sac", "예술의전당", 37.4783, 127.0116),
    ("bexco", "벡스코", 35.1689, 129.1360),
    ("seoulgrand", "서울대공원", 37.4270, 127.0162),
]
BY_ID = {v[0]: v for v in VENUES}
# 화면 온도(°)를 Math.round 한 값이 8곳 모두 다르도록 일부러 다른 값을 씁니다.
MOCK_TEMP = {"olpark": 11.1, "jamsil": 12.2, "gocheok": 13.3, "coex": 14.4,
             "yeouido": 15.5, "sac": 16.6, "bexco": 21.7, "seoulgrand": 17.8}
MOCK_TEMP_BACKEND = {"olpark": 4.4, "jamsil": 5.5, "gocheok": 6.6, "coex": 7.7,
                     "yeouido": 8.8, "sac": 2.2, "bexco": 9.9, "seoulgrand": 1.1}
OLD_FIXED = "latitude=37.5219&longitude=127.0286"


def js_round(x):
    return int(math.floor(float(x) + 0.5))


def weather_payload(temp, pp=10, code=1, wind=5.0):
    now = datetime.now(KST)
    t0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    times = [(t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(48)]
    n = len(times)
    return {
        "latitude": 0, "longitude": 0, "timezone": "Asia/Seoul",
        "current": {"temperature_2m": temp, "precipitation": 0, "rain": 0, "snowfall": 0,
                    "weather_code": code, "wind_speed_10m": wind},
        "hourly": {"time": times, "precipitation_probability": [pp] * n,
                   "precipitation": [0] * n, "snowfall": [0] * n},
    }


def venue_from_meteo_url(url):
    """Open-Meteo 요청 URL 의 latitude/longitude 로 어느 거점인지 판별."""
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        lat = float(q.get("latitude", ["nan"])[0])
        lng = float(q.get("longitude", ["nan"])[0])
    except Exception:
        return None
    for vid, _name, vlat, vlng in VENUES:
        if abs(lat - vlat) < 1e-4 and abs(lng - vlng) < 1e-4:
            return vid
    return None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = lambda *a, **k: Quiet(*a, directory=ROOT, **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def live_meteo_samples():
    """실제 Open-Meteo API 로 8개 거점 좌표를 직접 조회한 샘플."""
    out = []
    for vid, name, lat, lng in VENUES:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f" % (lat, lng)
               + "&current=temperature_2m,precipitation,rain,snowfall,weather_code,wind_speed_10m"
               + "&hourly=precipitation_probability,precipitation,snowfall"
               + "&timezone=Asia%2FSeoul&forecast_days=2")
        row = {"id": vid, "name": name, "lat": lat, "lng": lng, "url": url}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "juchagak-verify/6.6.13"})
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.load(r)
                row["http"] = r.status
            c = j.get("current", {})
            row.update({"ok": True, "temp": c.get("temperature_2m"), "code": c.get("weather_code"),
                        "wind": c.get("wind_speed_10m"), "hourly_n": len((j.get("hourly") or {}).get("time") or [])})
        except Exception as e:  # noqa: BLE001
            row.update({"ok": False, "error": str(e)[:200]})
        out.append(row)
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--skip-live", action="store_true")
    ap.add_argument("--live", action="store_true", help="실배포 URL에서 목 없이 실제 Open-Meteo로 거점 전환 확인")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    results, console_errors, page_errors = [], [], []

    def ok(name, cond, extra=""):
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:900]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, datajs, idx, sw, py = read("app.js"), read("data.js"), read("index.html"), read("sw.js"), read("app.py")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    terms, privacy = read("terms.html"), read("privacy.html")

    # ------------------------------------------------------------------ 정적 검사
    ok("버전·캐시 v6.6.13 일괄 반영",
       "const VERSION = 'v6.6.13'" in appjs and "juchagak-6.6.13" in sw and man.get("version") == "6.6.13"
       and "app.js?v=6.6.13" in idx and "style.css?v=6.6.13" in idx and "sw.js?v=6.6.13" in idx
       and "?v=6613" in idx and "legal.js?v=6.6.13" in terms and "legal.js?v=6.6.13" in privacy,
       {"app": "v6.6.13" in appjs, "sw": "juchagak-6.6.13" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest") if "6.6.12" in read(f)]
    stale_tok = [t for t in ("?v=6.6.12", "v=6612") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(?v=6.6.12·v=6612)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})
    ok("data.js: 거점 좌표 템플릿({lat}·{lng}) · 고정 신사동 좌표 제거 · weatherFallback 유지",
       "latitude={lat}&longitude={lng}" in datajs and OLD_FIXED not in datajs
       and "weatherFallback" in datajs and "37.5219" in datajs.split("weatherFallback")[1][:120],
       {"template": "latitude={lat}&longitude={lng}" in datajs, "old_fixed": OLD_FIXED in datajs})
    ok("app.js: 거점별 캐시(10분)·중복 방지·venId 가드·시트 기준 표기 구현",
       all(s in appjs for s in ("wxByVen", "WX_TTL = 10 * 60 * 1000", "wxPending", "state.venId === venId",
                                "weatherUrlFor", "syncVenueWeather()", 'id="sheetWx"', "${escH(v.name)} 기준",
                                "syncSheetWeather", "LIVE_ENDPOINTS.weatherFallback")),
       {s: (s in appjs) for s in ("wxByVen", "WX_TTL = 10 * 60 * 1000", "wxPending", "state.venId === venId",
                                  "weatherUrlFor", "syncVenueWeather()", 'id="sheetWx"', "${escH(v.name)} 기준",
                                  "syncSheetWeather", "LIVE_ENDPOINTS.weatherFallback")})
    ok("app.py: 거점별 Open-Meteo 라우트 /api/weather?v= + 좌표별 캐시",
       '@app.get("/api/weather")' in py and "def src_weather_venue" in py
       and "openmeteo_%s.json" in py and "def _weather_url" in py and "latitude=%.4f&longitude=%.4f" in py)

    # data.js anchor 8곳 ↔ api/venues.json location 일치
    venues_json = json.load(open(os.path.join(ROOT, "api", "venues.json"), encoding="utf-8"))
    vloc = {v["id"]: v.get("location") or {} for v in venues_json.get("venues", [])}
    anchors = {}
    for m in re.finditer(r"id:\s*'(\w+)'[\s\S]{0,160}?anchor:\s*\{\s*lat:\s*([0-9.]+),\s*lng:\s*([0-9.]+)", datajs):
        anchors[m.group(1)] = (float(m.group(2)), float(m.group(3)))
    mism = []
    for vid, _name, lat, lng in VENUES:
        a = anchors.get(vid)
        loc = vloc.get(vid, {})
        if not a or abs(a[0] - lat) > 1e-6 or abs(a[1] - lng) > 1e-6:
            mism.append((vid, a, "expected", lat, lng))
        if abs(float(loc.get("lat", 0)) - lat) > 1e-6 or abs(float(loc.get("lng", 0)) - lng) > 1e-6:
            mism.append((vid, "api/venues.json", loc.get("lat"), loc.get("lng"), "expected", lat, lng))
    ok("8개 거점 anchor 좌표 = api/venues.json location = 검증 기준 좌표",
       not mism and len([v for v in VENUES if v[0] in anchors]) == 8, {"anchors": len(anchors), "mismatch": mism[:4]})

    LIVE_JSON = {"parking": {"olpark": 812}, "sources": [], "kma": None}

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        if args.live:
            # ======================================================== 실배포 확인 (목 없이 실제 Open-Meteo)
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                                      timezone_id="Asia/Seoul")
            ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-19'); } catch (e) {}")
            page = ctx.new_page()
            reqs, ce, badres = [], [], []
            page.on("request", lambda r: reqs.append(r.url) if "api.open-meteo.com" in r.url else None)
            page.on("response", lambda r: badres.append((r.status, r.url)) if r.status >= 400 else None)
            page.on("console", lambda m: ce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(base, wait_until="load")
            page.wait_for_timeout(2500)
            page.evaluate("() => { const mw = document.querySelector('#modalWrap'); if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }")
            page.wait_for_timeout(2500)
            st = page.evaluate("() => ({ wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent, ver: VERSION })")
            ok("[LIVE] 배포 페이지 버전 v6.6.13 · 첫 화면 올림픽공원 날씨",
               st["ver"] == "v6.6.13" and st["wxVen"] == "olpark" and st["temp"] is not None
               and st["chip"] == f"{js_round(st['temp'])}°"
               and len(reqs) >= 1 and "latitude=37.5163&longitude=127.1264" in reqs[0] and OLD_FIXED not in reqs[0],
               {"st": st, "first": reqs[0] if reqs else None})
            page.click("#infoBtn")
            page.wait_for_timeout(500)
            sh = page.evaluate("() => ({ wx: (document.querySelector('#sheetWx') || {}).textContent || '', open: !document.querySelector('#sheetWrap').hidden })")
            ok("[LIVE] 정보 시트 날씨 '올림픽공원 기준'", sh["open"] and f"{js_round(st['temp'])}°" in sh["wx"] and "올림픽공원 기준" in sh["wx"], sh)
            page.click(".sheetHead [data-close]")
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(OUT, f"{tag}live_home_olpark.png"))
            live_rows = []
            for vid, name, lat, lng in [v for v in VENUES if v[0] != "olpark"]:
                page.click(f".venue[data-id=\"{vid}\"]")
                page.wait_for_timeout(1500)
                s = page.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
                page.click("#infoBtn")
                page.wait_for_timeout(450)
                sh = page.evaluate("() => ({ wx: (document.querySelector('#sheetWx') || {}).textContent || '', open: !document.querySelector('#sheetWrap').hidden })")
                page.click(".sheetHead [data-close]")
                page.wait_for_timeout(350)
                exp = f"{js_round(s['temp'])}°" if s["temp"] is not None else "–"
                good = (s["wxVen"] == vid and s["chip"] == exp and sh["open"]
                        and exp in sh["wx"] and f"{name} 기준" in sh["wx"]
                        and any(("latitude=%.4f&longitude=%.4f" % (lat, lng)) in u for u in reqs))
                live_rows.append({"id": vid, "name": name, "temp": s["temp"], "chip": s["chip"], "sheet": sh["wx"]})
                ok(f"[LIVE] {name}({vid}) 실제 Open-Meteo → {exp} · 시트 '{name} 기준'", good, {"st": s, "sheet": sh["wx"]})
                if vid == "bexco":
                    page.screenshot(path=os.path.join(OUT, f"{tag}live_home_bexco.png"))
            coords_used = [venue_from_meteo_url(u) for u in reqs]
            # v6.6부터 있던 익명 'move-<거점>' 카운터(abacus.jasoncameron.dev/get/...)는 아직 없는 키에 404를 돌려주어
            # 브라우저가 그 404를 콘솔에 찍습니다 — 이번 날씨 변경과 무관한 기존 동작이라 따로 셉니다.
            abacus_bad = [b for b in badres if "abacus.jasoncameron.dev" in b[1]]
            other_bad = [b for b in badres if "abacus.jasoncameron.dev" not in b[1]]
            abacus_ce = [e for e in ce if "404" in e]
            other_ce = [e for e in ce if e not in abacus_ce]
            ok("[LIVE] 실배포에서 8개 거점 좌표 URL 각 1회(총 8) · 고정 신사동 좌표 0회 · 그 밖 콘솔 오류 0",
               len(reqs) == 8 and sorted(x for x in coords_used if x) == sorted(v[0] for v in VENUES)
               and all(OLD_FIXED not in u for u in reqs) and not other_ce and not other_bad,
               {"n": len(reqs), "coords": coords_used, "console": ce[:3], "other_bad": other_bad[:5],
                "abacus_404_기존": len(abacus_bad), "rows": live_rows})
            ok("[LIVE] 페이지 예외 0", not page_errors, page_errors[:3])
            console_errors.extend(ce)
            ctx.close()
            browser.close()
            fail = [r for r in results if not r["ok"]]
            summary = {"version": "v6.6.13-live", "base": base, "total": len(results),
                       "pass": len(results) - len(fail), "fail": len(fail), "results": results,
                       "console_errors": console_errors[:10], "page_errors": page_errors[:10]}
            with open(os.path.join(OUT, f"{tag}live_report.json"), "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=1)
            print(f"\n== LIVE {summary['pass']}/{summary['total']} 통과 · 실패 {summary['fail']}")
            sys.exit(1 if fail else 0)

        # ============================================================ A. 정적 호스팅 길 (direct Open-Meteo)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-19'); } catch (e) {}")
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_JSON)))
        # 정적 호스팅처럼 백엔드 날씨가 없다고 응답 → app 은 direct Open-Meteo 로 내려갑니다.
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value": 1}'))

        MOCK = dict(MOCK_TEMP)
        HELD = []

        def on_meteo(route):
            url = route.request.url
            vid = venue_from_meteo_url(url)
            if vid is None:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(-99.0)))
                return
            route.fulfill(status=200, content_type="application/json",
                          body=json.dumps(weather_payload(MOCK[vid], pp=(70 if vid == "bexco" else 10))))

        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"), on_meteo)

        page = ctx.new_page()
        meteo_reqs, weather_api_reqs, ce = [], [], []
        page.on("request", lambda r: (meteo_reqs.append(r.url) if "api.open-meteo.com" in r.url else None,
                                      weather_api_reqs.append(r.url) if ("/api/weather" in r.url) else None))
        page.on("console", lambda m: ce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1800)
        page.evaluate("() => { const mw = document.querySelector('#modalWrap'); if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }")
        page.wait_for_timeout(800)

        st0 = page.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
        print("--- A boot:", json.dumps(st0, ensure_ascii=False), "| meteo_reqs:", len(meteo_reqs), flush=True)
        ok("[A] 첫 화면(올림픽공원): Open-Meteo 를 37.5163,127.1264 로 호출",
           len(meteo_reqs) >= 1 and "latitude=37.5163&longitude=127.1264" in meteo_reqs[0]
           and venue_from_meteo_url(meteo_reqs[0]) == "olpark" and OLD_FIXED not in meteo_reqs[0],
           {"first": meteo_reqs[0] if meteo_reqs else None})
        ok("[A] 첫 화면 온도 칩 11° · state.wx 거점=olpark",
           st0["chip"] == "11°" and st0["wxVen"] == "olpark" and abs((st0["temp"] or 0) - 11.1) < 1e-6, st0)

        def sheet_texts(pg):
            return pg.evaluate("() => ({ wx: (document.querySelector('#sheetWx') || {}).textContent || '', fac: (document.querySelector('#sheetWxFactor') || {}).textContent || '', open: !document.querySelector('#sheetWrap').hidden })")

        # 정보 시트: 올림픽공원 기준 표기
        page.click("#infoBtn")
        page.wait_for_timeout(500)
        sh = sheet_texts(page)
        ok("[A] 정보 시트 '지금 연결 > 날씨' 에 '올림픽공원 기준' · 11° · 혼잡 가중 없음",
           sh["open"] and "11°" in sh["wx"] and "올림픽공원 기준" in sh["wx"] and "없음" in sh["fac"], sh)
        page.screenshot(path=os.path.join(OUT, f"{tag}A_sheet_olpark.png"))
        page.click(".sheetHead [data-close]")
        page.wait_for_timeout(400)

        order = [v for v in VENUES if v[0] != "olpark"]
        for vid, name, lat, lng in order:
            page.click(f".venue[data-id=\"{vid}\"]")
            page.wait_for_timeout(700)
            st = page.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent, hour: state.hour, date: state.date })")
            exp = js_round(MOCK[vid])
            good = st["ven"] == vid and st["wxVen"] == vid and st["temp"] is not None and abs(st["temp"] - MOCK[vid]) < 1e-6 and st["chip"] == f"{exp}°"
            page.click("#infoBtn")
            page.wait_for_timeout(500)
            sh = sheet_texts(page)
            ok(f"[A] {name}({vid}) 전환 → 온도 칩 {exp}° · state.wx={MOCK[vid]}",
               good, st)
            ok(f"[A] {name} 정보 시트 날씨 '{exp}° · {name} 기준'",
               sh["open"] and f"{exp}°" in sh["wx"] and f"{name} 기준" in sh["wx"], sh)
            if vid == "bexco":
                wf = page.evaluate("() => weatherFactor(state.hour, state.date)")
                ok("[A] 벡스코(강수확률 70%) → weatherFactor +14% · 정보 시트 '혼잡 가중' +14%",
                   abs(wf["mult"] - 1.14) < 1e-9 and "14%" in sh["fac"] and "강수확률 70%" in sh["fac"], {"wf": wf, "fac": sh["fac"]})
                page.screenshot(path=os.path.join(OUT, f"{tag}A_sheet_bexco.png"))
            if vid == "gocheok":
                page.screenshot(path=os.path.join(OUT, f"{tag}A_sheet_gocheok.png"))
            page.click(".sheetHead [data-close]")
            page.wait_for_timeout(350)
            if vid == "bexco":
                page.screenshot(path=os.path.join(OUT, f"{tag}A_home_bexco.png"))

        # 8개 거점 좌표가 각각 정확히 1회씩 요청됐는지
        coords_used = [venue_from_meteo_url(u) for u in meteo_reqs]
        ok("[A] 8개 거점 좌표 URL 이 각 1회씩 호출(총 8회) · 고정 신사동 좌표 0회",
           len(meteo_reqs) == 8 and sorted(x for x in coords_used if x) == sorted(v[0] for v in VENUES)
           and all(u.count(OLD_FIXED) == 0 for u in meteo_reqs),
           {"n": len(meteo_reqs), "coords": coords_used})
        ok("[A] 거점별 Open-Meteo URL 좌표가 data.js anchor 와 일치(8쌍)",
           all(any(("latitude=%.4f&longitude=%.4f" % (v[2], v[3])) in u for u in meteo_reqs) for v in VENUES),
           [u.split("?")[1].split("&current")[0] for u in meteo_reqs])

        # 캐시: 이미 본 거점 재방문 → 추가 호출 0
        n_before = len(meteo_reqs)
        for vid in ("olpark", "bexco", "olpark", "gocheok"):
            page.click(f".venue[data-id=\"{vid}\"]")
            page.wait_for_timeout(650)
        st = page.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, chip: document.querySelector('#wxChip').textContent, temp: state.wx && state.wx.temp })")
        ok("[A] 캐시: 거점 재방문(올림픽공원·벡스코·고척 등) 시 Open-Meteo 추가 호출 0회",
           len(meteo_reqs) == n_before and st["wxVen"] == "gocheok" and st["chip"] == "13°",
           {"before": n_before, "after": len(meteo_reqs), "st": st})

        # TTL(10분) 만료 → 다시 호출하고 새 온도로 갱신
        MOCK["bexco"] = 25.0
        page.evaluate("() => { state.wxByVen['bexco'].at = Date.now() - 11 * 60 * 1000; }")
        page.click(".venue[data-id=\"bexco\"]")
        page.wait_for_timeout(900)
        st = page.evaluate("() => ({ wxVen: state.wxVenId, chip: document.querySelector('#wxChip').textContent, temp: state.wx && state.wx.temp })")
        ok("[A] TTL(10분) 만료 뒤 다시 불러 새 온도 25° 로 갱신 · 호출 +1",
           len(meteo_reqs) == n_before + 1 and st["chip"] == "25°" and abs(st["temp"] - 25.0) < 1e-6, {"st": st, "n": len(meteo_reqs)})
        MOCK["bexco"] = 21.7

        # 늦게 온 응답 가드 + 시트 실시간 갱신은 B(새 컨텍스트)에서
        ok("[A] 콘솔 오류 0 · 페이지 예외 0", not ce, {"console": ce[:4]})
        console_errors.extend([f"A {e}" for e in ce])
        ctx.close()

        # ============================================================ B. 늦은 응답 가드 + 열린 시트 갱신
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-19'); } catch (e) {}")
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_JSON)))
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value": 1}'))

        HOLD = {}
        HELD_B = []
        MOCK_B = dict(MOCK_TEMP)

        def on_meteo_b(route):
            vid = venue_from_meteo_url(route.request.url)
            if vid is None:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(-99.0)))
                return
            if HOLD.get(vid):
                HELD_B.append((vid, route))
                return  # 일부러 늦게 응답
            route.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(MOCK_B[vid])))

        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"), on_meteo_b)
        pg2 = ctx.new_page()
        reqs_b, ce_b = [], []
        pg2.on("request", lambda r: reqs_b.append(r.url) if "api.open-meteo.com" in r.url else None)
        pg2.on("console", lambda m: ce_b.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        pg2.on("pageerror", lambda e: page_errors.append(str(e)))
        pg2.goto(base, wait_until="load")
        pg2.wait_for_timeout(1800)
        pg2.evaluate("() => { const mw = document.querySelector('#modalWrap'); if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }")
        pg2.wait_for_timeout(600)

        HOLD["gocheok"] = True
        pg2.click('.venue[data-id="gocheok"]')
        pg2.wait_for_timeout(600)
        st_g = pg2.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, wx: state.wx, chip: document.querySelector('#wxChip').textContent })")
        ok("[B] 고척 응답 보류 중: 이전 거점(올림픽공원 11°) 온도를 남기지 않고 '–' · 캐시 없음",
           st_g["ven"] == "gocheok" and st_g["wxVen"] == "gocheok" and st_g["wx"] is None and st_g["chip"] == "–"
           and len(HELD_B) == 1 and HELD_B[0][0] == "gocheok", {"st": st_g, "held": [x[0] for x in HELD_B]})

        pg2.click('.venue[data-id="bexco"]')
        pg2.wait_for_timeout(700)
        st_b = pg2.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
        ok("[B] 벡스코로 바꾸면 22° 표시", st_b["wxVen"] == "bexco" and st_b["chip"] == "22°" and abs(st_b["temp"] - 21.7) < 1e-6, st_b)

        # 이제서야 고척 응답 도착 → 현재 거점(벡스코)을 덮으면 안 됨
        g_route = HELD_B[0][1]
        g_route.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(MOCK_B["gocheok"])))
        pg2.wait_for_timeout(700)
        st_after = pg2.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent, cached: !!(state.wxByVen.gocheok && state.wxByVen.gocheok.raw), cacheTemp: state.wxByVen.gocheok && state.wxByVen.gocheok.wx && state.wxByVen.gocheok.wx.temp })")
        ok("[B] 늦게 온 고척 응답이 현재 거점(벡스코 22°)을 덮어쓰지 않음 · 응답은 고척 캐시에 저장",
           st_after["wxVen"] == "bexco" and st_after["chip"] == "22°" and abs(st_after["temp"] - 21.7) < 1e-6
           and st_after["cached"] and abs((st_after["cacheTemp"] or 0) - 13.3) < 1e-6, st_after)
        n_g_before = len([u for u in reqs_b if venue_from_meteo_url(u) == "gocheok"])
        pg2.click('.venue[data-id="gocheok"]')
        pg2.wait_for_timeout(350)
        st_g2 = pg2.evaluate("() => ({ wxVen: state.wxVenId, chip: document.querySelector('#wxChip').textContent, temp: state.wx && state.wx.temp })")
        n_g_after = len([u for u in reqs_b if venue_from_meteo_url(u) == "gocheok"])
        ok("[B] 고척으로 돌아오면 캐시 즉시 반영 13° · 추가 호출 0",
           st_g2["wxVen"] == "gocheok" and st_g2["chip"] == "13°" and abs(st_g2["temp"] - 13.3) < 1e-6 and n_g_after == n_g_before,
           {"st": st_g2, "before": n_g_before, "after": n_g_after})

        # 시트가 열린 동안 응답이 도착하면 시트 날씨 줄도 바로 갱신
        HOLD["seoulgrand"] = True
        pg2.click('.venue[data-id="seoulgrand"]')
        pg2.wait_for_timeout(500)
        pg2.click("#infoBtn")
        pg2.wait_for_timeout(400)
        sh_open = sheet_texts(pg2)
        held_sg = [r for v, r in HELD_B if v == "seoulgrand"]
        if held_sg:
            held_sg[0].fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(MOCK_B["seoulgrand"])))
        pg2.wait_for_timeout(700)
        sh_after = sheet_texts(pg2)
        chip_sg = pg2.evaluate("() => document.querySelector('#wxChip').textContent")
        ok("[B] 시트가 열린 동안 서울대공원 응답 도착 → 시트 날씨 줄·온도 칩 즉시 갱신(18° · 서울대공원 기준)",
           sh_open["open"] and "날씨 정보 불러오는 중" in sh_open["wx"]
           and "18°" in sh_after["wx"] and "서울대공원 기준" in sh_after["wx"] and chip_sg == "18°",
           {"open": sh_open["wx"], "after": sh_after["wx"], "chip": chip_sg})
        pg2.click(".sheetHead [data-close]")
        pg2.wait_for_timeout(300)
        pg2.screenshot(path=os.path.join(OUT, f"{tag}B_seoulgrand_home.png"))
        ok("[B] 콘솔 오류 0", not ce_b, {"console": ce_b[:4]})
        console_errors.extend([f"B {e}" for e in ce_b])
        ctx.close()

        # ============================================================ C. 백엔드(미니앱) 경로: api/weather?v=
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-19'); } catch (e) {}")
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_JSON)))
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(
                      {"ok": True, "venue": urllib.parse.parse_qs(urllib.parse.urlparse(r.request.url).query).get("v", [""])[0],
                       "weather": weather_payload(MOCK_TEMP_BACKEND.get(
                           urllib.parse.parse_qs(urllib.parse.urlparse(r.request.url).query).get("v", [""])[0], -88.0), pp=10)})))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value": 1}'))
        pg3 = ctx.new_page()
        reqs_c, ce_c = [], []
        pg3.on("request", lambda r: reqs_c.append(r.url))
        pg3.on("console", lambda m: ce_c.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        pg3.on("pageerror", lambda e: page_errors.append(str(e)))
        pg3.goto(base, wait_until="load")
        pg3.wait_for_timeout(1800)
        pg3.evaluate("() => { const mw = document.querySelector('#modalWrap'); if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }")
        pg3.wait_for_timeout(700)
        st_c = pg3.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
        pg3.click('.venue[data-id="bexco"]')
        pg3.wait_for_timeout(700)
        st_c2 = pg3.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
        pg3.click('.venue[data-id="sac"]')
        pg3.wait_for_timeout(700)
        st_c3 = pg3.evaluate("() => ({ ven: state.venId, wxVen: state.wxVenId, temp: state.wx && state.wx.temp, chip: document.querySelector('#wxChip').textContent })")
        wapi = [u for u in reqs_c if "/api/weather" in u]
        direct = [u for u in reqs_c if "api.open-meteo.com" in u]
        ok("[C] 백엔드 경로: api/weather?v=olpark → 4° · v=bexco → 10° · v=sac → 2° (direct Open-Meteo 0회)",
           st_c["chip"] == "4°" and st_c2["chip"] == "10°" and st_c3["chip"] == "2°"
           and any("v=olpark" in u for u in wapi) and any("v=bexco" in u for u in wapi) and any("v=sac" in u for u in wapi)
           and not direct,
           {"olpark": st_c, "bexco": st_c2, "sac": st_c3, "api_weather": [u.split("/api/weather")[1] for u in wapi], "direct": len(direct)})
        ok("[C] 콘솔 오류 0", not ce_c, {"console": ce_c[:4]})
        console_errors.extend([f"C {e}" for e in ce_c])
        ctx.close()
        browser.close()

    leftover = [e for e in console_errors if "/api/" not in e]
    ok("전체 콘솔 오류 0", not leftover, leftover[:5])
    ok("페이지 예외 0", not page_errors, page_errors[:5])

    # ------------------------------------------------------------------ 실제 Open-Meteo 샘플
    samples = []
    if not args.skip_live:
        samples = live_meteo_samples()
        for s in samples:
            print("LIVE", s["id"], s.get("http"), s.get("temp"), s.get("code"), s.get("error", ""), flush=True)
        live_ok = [s for s in samples if s.get("ok")]
        temps = [s["temp"] for s in live_ok if s.get("temp") is not None]
        ok("실제 Open-Meteo API: 8개 거점 좌표 모두 HTTP 200 · 서로 다른 온도 확인",
           len(live_ok) == 8 and len(set(temps)) >= 2,
           [f"{s['id']}={s.get('temp')}°" for s in live_ok] + [s.get("error", "") for s in samples if not s.get("ok")])

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.13", "base": base, "total": len(results), "pass": len(results) - len(fail),
               "fail": len(fail), "results": results, "live_samples": samples,
               "console_errors": console_errors[:10], "page_errors": page_errors[:10]}
    rpt = "live_report.json" if args.url else "report.json"
    with open(os.path.join(OUT, f"{tag}{rpt}"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n== {summary['pass']}/{summary['total']} 통과 · 실패 {summary['fail']} · 스크린샷 {OUT}")
    if srv:
        srv.shutdown()
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
