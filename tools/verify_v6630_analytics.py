#!/usr/bin/env python3
"""주차각 v6.6.39 검증(구 v6.6.30 검증서 갱신) — 웹 분석·방문·내비 클릭·채널 유입(UTM) 측정 (analytics.js · GA4)

확인 항목
  · 정적: analytics.js(GA4 실측정 ID G-CG581YNZ52 · gtag 로더 · send_page_view:false · 광고 시그널 끔 ·
          UTM sessionStorage juchagak.utm.v1 · JGA API · 좌표/출발지/PII 미전송) · index.html 로드 순서(legal→analytics→app) ·
          sw.js CORE+버전 · manifest · app.js 버전/계측 배선 · legal.js GA4 고지 + 날짜 · privacy/terms 동기화
  · 브라우저(로컬, Google 요청은 테스트 전용 스텁으로 격리 — 실제 GA 오염 0):
      - ?utm_source=instagram&utm_medium=social&utm_campaign=launch&utm_term=shorts&utm_content=type9 진입
        → page_view·dataLayer config/event·sessionStorage UTM·스크립트 주입
      - venue_select(홈 거점 칩) · screen_view(탭 이동) · lot_select(지도 핀·우회 목록)
      - navi_click 3종: 티맵(안내 시트 경유 via=guide) · 네이버(오늘 그만 보기 → via=direct) · 카카오(via=guide)
        + transport_type=beacon · __navLaunched 기록
      - share_click: 동행자 공유(.meetShare companion) · 우회 전환 공유(detour) · 주차 계획 공유(doShare default)
      - UTM 세션 유지(같은 탭에서 UTM 없는 주소로 이동해도 유지) · 새 UTM 링크로 들어오면 갱신
      - UTM 없는 첫 방문 → utm_* 없음(null)
      - splash_skip: 탭으로 건너뛸 때만 기록 · 자동 종료는 기록 안 함
      - web_to_app_cta: Play 공개 게이트(리다이렉트 목 시뮬레이션) + 스토어 링크 클릭 자동 계측
      - 차단 시나리오(googletagmanager 차단): 앱 정상·예외 0·이벤트 로컬 기록 유지
      - 파라미터 키 화이트리스트(허용 키 외 0) · 위경도/이메일/전화/출발지 값 0
      - 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0
  · [--live] 실배포 https://davidok7.github.io/juchagak/?utm_source=instagram&utm_campaign=launch 실브라우저(실제 GA 전송)
      — v6.6.39 · JGA LIVE · page_view·venue_select·lot_select·navi_click 발생 · 오류 0 · 스크린샷

실행
  python3 tools/verify_v6629_analytics.py
  python3 tools/verify_v6629_analytics.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import http.server
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))
DOWN = os.path.join(WS, "downloads", "juchagak_v6630_analytics")
PORT = 8195
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
GA_ID = "G-CG581YNZ52"
PLAY_STORE = "https://play.google.com/store/apps/details?id=com.juchagak.app"
LIVE_STUB = {
    "weather": {"current": {"temperature_2m": 1.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": [],
}
# 테스트 전용: 실제 gtag.js 대신 빈 스텁(로컬 방문이 실 GA 속성에 섞이지 않게 격리)
GTAG_STUB = "window.__gtagStubLoaded = (window.__gtagStubLoaded || 0) + 1;"
ALLOWED_PARAM_KEYS = {
    "page_path", "page_location", "page_title", "venue_id", "deep_link", "screen_name",
    "source", "lot_id", "lot_kind", "navi_app", "entry_id", "via", "transport_type",
    "share_type", "method", "target", "elapsed_ms",
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
}
FORBIDDEN_KEY_PAT = re.compile(r"(lat|lng|latitude|longitude|coord|gps|email|phone|tel|home|addr|user|uid|ip$)", re.I)
COORD_VAL_PAT = re.compile(r"(3[4-9]\.\d{3,}|12[4-9]\.\d{3,})")
results = []


def ok(name, cond, extra=""):
    results.append({"ok": bool(cond), "name": name})
    print(("PASS " if cond else "FAIL ") + name + (("  — " + json.dumps(extra, ensure_ascii=False)) if extra else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(directory):
    handler = lambda *a, **k: Quiet(*a, directory=directory, **k)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def weather_payload():
    now = datetime.now(KST)
    t0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    times = [(t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(48)]
    n = len(times)
    return {"latitude": 37.5, "longitude": 127.1, "timezone": "Asia/Seoul",
            "current": {"temperature_2m": 1.0, "precipitation": 0, "rain": 0, "snowfall": 0,
                        "weather_code": 1, "wind_speed_10m": 5.0},
            "hourly": {"time": times, "precipitation_probability": [10] * n,
                       "precipitation": [0] * n, "snowfall": [0] * n}}


def build_ctx(browser, live, skip_splash=True, ua=UA, block_ga=False):
    kw = dict(viewport={"width": 390, "height": 844}, device_scale_factor=3,
              is_mobile=True, has_touch=True, user_agent=ua, locale="ko-KR",
              timezone_id="Asia/Seoul", color_scheme="light", accept_downloads=True)
    ctx = browser.new_context(**kw)
    if skip_splash:
        ctx.add_init_script(
            "try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); "
            "localStorage.setItem('juchagak.theme.v1', '\"light\"'); "
            "sessionStorage.setItem('juchagak.splash.v1', '1'); } catch (e) {}")
    logs = {"console": [], "pageerror": [], "bad": [], "ga_reqs": []}
    if not live:
        if block_ga:
            ctx.route(re.compile(r"https://www\.googletagmanager\.com/.*"), lambda r: r.abort())
            ctx.route(re.compile(r"https://[a-z0-9.]*google-analytics\.com/.*"), lambda r: r.abort())
        else:
            ctx.route(re.compile(r"https://www\.googletagmanager\.com/gtag/js.*"),
                      lambda r: r.fulfill(status=200, content_type="application/javascript", body=GTAG_STUB))
            ctx.route(re.compile(r"https://[a-z0-9.]*google-analytics\.com/.*"),
                      lambda r: r.fulfill(status=204, content_type="text/plain", body=""))
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_STUB)))
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"value": 1})))
        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"value": 1})))
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:200])) if r.status >= 400 else None)
    page.on("request", lambda r: logs["ga_reqs"].append(r.url[:160]) if ("googletagmanager.com" in r.url or "google-analytics.com" in r.url) else None)


def events(page):
    return page.evaluate("() => (window.JGA ? JGA.events() : [])")


def named(evs, name):
    return [e for e in evs if e.get("name") == name]


def datalayer(page):
    return page.evaluate("() => (window.dataLayer || []).map((a) => { try { return Array.from(a); } catch (e) { return [String(a)]; } })")


def dl_events(dl):
    return [x for x in dl if isinstance(x, list) and len(x) >= 2 and x[0] == "event"]


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw = read("index.html"), read("app.js"), read("sw.js")
    an, legal = read("analytics.js"), read("legal.js")
    pr, tr = read("privacy.html"), read("terms.html")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    ok("정적: analytics.js — GA4 실측정 ID(G-CG581YNZ52 형식) 한 줄 · 가짜 ID 배정 0",
       re.findall(r"GA4_MEASUREMENT_ID\s*=\s*'([^']*)'", an) == [GA_ID]
       and bool(re.search(r"var GA4_MEASUREMENT_ID = 'G-[A-Z0-9]{4,20}';", an)),
       {"ids": re.findall(r"GA4_MEASUREMENT_ID\s*=\s*'([^']*)'", an)})
    ok("정적: analytics.js — gtag.js 로더 · gtag('set','send_page_view', false)를 gtag('js')보다 먼저(실측 중복 page_view 수정) · config send_page_view:false · 광고 시그널·개인화 끔 · data-jga-ga 1회 주입",
       "https://www.googletagmanager.com/gtag/js?id=" in an and "send_page_view: false" in an
       and "window.gtag('set', 'send_page_view', false);" in an
       and an.find("window.gtag('set', 'send_page_view', false);") < an.find("window.gtag('js', new Date());") < an.find("window.gtag('config', GA4_MEASUREMENT_ID")
       and "allow_google_signals: false" in an and "allow_ad_personalization_signals: false" in an
       and "script[data-jga-ga]" in an and "data-jga-ga" in an, {})
    ok("정적: analytics.js — UTM 5종 키 · sessionStorage juchagak.utm.v1 · 모든 이벤트에 utm_* 첨부 · beacon(transport_type) 지원",
       all(k in an for k in ("utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"))
       and "var UTM_KEY = 'juchagak.utm.v1';" in an and "transport_type" in an and "sendBeacon" in an, {})
    ok("정적: analytics.js — PII/좌표 미전송: geolocation·getCurrentPosition·juchagak.home(localStorage 출발지)·lat/lng/email 전송 코드 0",
       all(s not in an for s in ("geolocation", "getCurrentPosition", "juchagak.home", "coords"))
       and not re.search(r"\b(lat|lng|latitude|longitude|email|phone)\s*:", an), {})
    ok("정적: analytics.js — 절대 throw 안 함(모든 공개 경로 try/catch) · JGA API(track·pageView·screenView·utm·isLive·events) · localhost/?jga_debug=1 콘솔 디버그",
       "window.JGA = {" in an and "function track(name, params)" in an and "function pageView(extra)" in an
       and "function screenView(route, extra)" in an and "catch (e)" in an and "jga_debug" in an
       and "function utm()" in an and "isLive: function" in an and "events: events" in an, {})
    ok("정적: index.html — legal.js → analytics.js → app.js 순서(UTM 먼저) · 캐시 쿼리 모두 6.6.39 · 외부 gtag 를 정적 <script src> 로 직접 넣지 않음(차단 시 앱 무영향)",
       idx.find("legal.js?v=6.6.39") < idx.find("analytics.js?v=6.6.39") < idx.find("app.js?v=6.6.39")
       and "style.css?v=6.6.39" in idx and "sw.js?v=6.6.39" in idx and "manifest.webmanifest?v=6.6.39" in idx
       and "googletagmanager.com/gtag/js?id=" not in idx, {})
    ok("정적: sw.js — VERSION juchagak-6.6.39 · CORE 에 analytics.js · 외부 요청(origin 다름)은 캐시 통과 → gtag.js 를 SW 가 가로채지 않음",
       "const VERSION = 'juchagak-6.6.39';" in sw and "'analytics.js'," in sw and "if (url.origin !== location.origin) return;" in sw, {})
    ok("정적: 버전 v6.6.39 일괄 — app.js VERSION·PRODID · manifest 6.6.39",
       "const VERSION = 'v6.6.39';" in appjs and "PRODID:-//juchagak//v6.6.39//KO" in appjs and man.get("version") == "6.6.39",
       {"app": "const VERSION = 'v6.6.39';" in appjs, "manifest": man.get("version")})
    wires = {
        "venue_select": "JGA.track('venue_select'", "lot_select": "lot_select", "navi_click": "JGA.track('navi_click'",
        "share_click": "JGA.track('share_click'", "web_to_app_cta": "'web_to_app_cta'", "splash_skip": "JGA.track('splash_skip'",
        "deep_link_open": "JGA.track('deep_link_open'", "page_view": "JGA.pageView(", "screen_view": "JGA.screenView(",
        "trackLotSelect": "function trackLotSelect(", "state.booted": "state.booted = true;",
    }
    missing = [k for k, v in wires.items() if v not in appjs]
    ok("정적: app.js 계측 배선 — page_view·screen_view·venue_select·lot_select·navi_click·share_click·web_to_app_cta·splash_skip·deep_link_open (window.JGA 가드)",
       not missing and appjs.count("window.JGA") >= 10, {"missing": missing, "guards": appjs.count("window.JGA")})
    ok("정적: legal.js GA4 고지 — 2⑦ 웹 이용 통계(Google Analytics 4, 웹앱만) · PII/좌표 미전송 · IP 미기록 · 쿠키(_ga) · 거부 가능 · 공고 2026-12-30/시행 2026-12-30(즉시 시행)",
       all(s in legal for s in ("⑦ 웹 이용 통계(Google Analytics 4, 웹앱만)", "현재 위치 좌표(GPS)·등록한 출발지는 분석으로 전송하지 않습니다",
                                "IP 주소를 기록·저장하지 않으며", "_ga, _ga_XXXXXX", "Google 애널리틱스 차단 브라우저 부가기능",
                                "juchagak.utm.v1", "var announced = '2026-12-30';", "var updated = '2026-12-30';")))
    ok("정적: privacy.html·terms.html — 공고 2026-12-30 · 시행일 2026-12-30 표기 · legal.js?v=6.6.39",
       "개정 공고 2026-12-30 · 시행일 2026-12-30" in pr and "개정 공고 2026-12-30 · 시행일 2026-12-30" in tr
       and "legal.js?v=6.6.39" in pr and "legal.js?v=6.6.39" in tr, {})
    ok("정적: 기존 스위치·데이터 무변경 — REVIEW_EVENT_ENABLED=false · PLAY_PUBLIC_RELEASE=false · events_live.json 변경 0",
       "const REVIEW_EVENT_ENABLED = false;" in appjs and "const PLAY_PUBLIC_RELEASE = false;" in appjs
       and subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "data/events_live.json"], cwd=ROOT).returncode == 0, {})
    node = shutil.which("node") or next((p for p in ("/workspace/.tools/node/bin/node", "/workspace/.tools/node-v26.15.1-linux-x64/bin/node") if os.path.exists(p)), "")
    if node:
        for f in ("analytics.js", "app.js", "legal.js", "sw.js"):
            r = subprocess.run([node, "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
            if r.returncode != 0:
                ok("정적: node --check " + f, False, r.stderr.strip()[:200])
                return
        ok("정적: JS 문법(node --check) analytics.js·app.js·legal.js·sw.js", True, {})
    else:
        ok("정적: node 실행 파일 발견", False, "node 없음")


def collect_pv_count(urls):
    """google-analytics.com/g/collect 요청들에서 en=page_view(=page_view 이벤트) 건수를 셉니다(배치 events 필드 포함)."""
    from urllib.parse import urlparse, parse_qs
    n = 0
    for u in urls:
        q = parse_qs(urlparse(u).query)
        n += sum(1 for x in q.get("en", []) if x == "page_view")
        for ev in q.get("events", []):
            try:
                for item in json.loads(ev):
                    if isinstance(item, list) and item and item[0] == "page_view":
                        n += 1
                    elif isinstance(item, dict) and item.get("name") == "page_view":
                        n += 1
            except Exception:  # noqa: BLE001
                pass
    return n


def run_live(browser, url):
    """실배포 — 실제 gtag.js 로드·실제 GA 전송. ?utm_source=instagram&utm_campaign=launch → 내비 클릭."""
    logs_all = []
    collect = []
    ctx, logs = build_ctx(browser, True)
    page = ctx.new_page()
    wire(page, logs)
    page.on("request", lambda r: collect.append(r.url) if "google-analytics.com/g/collect" in r.url else None)
    target = url + ("&" if "?" in url else "?") + "utm_source=instagram&utm_campaign=launch"
    page.goto(target, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=30000)
    # 스플래시 자동 소멸 대기
    try:
        page.wait_for_function("() => !document.getElementById('splash')", timeout=8000)
    except Exception:  # noqa: BLE001
        pass
    st = page.evaluate("""() => ({ ver: (typeof VERSION !== 'undefined') ? VERSION : '', live: JGA.isLive(), id: JGA.measurementId(),
      utm: JGA.utm(), route: state.route, ven: state.venId,
      ev0: (window.__jgaEvents[0] || null), events: JGA.events().map((e) => e.name),
      gtagScript: !!document.querySelector('script[data-jga-ga]'), gtagSrc: (document.querySelector('script[data-jga-ga]') || {}).src || '',
      dl: (window.dataLayer || []).length })""")
    ok("[LIVE] v6.6.39 · JGA LIVE(G-CG581YNZ52) · gtag.js 실제 로드 · UTM instagram/launch 캡처 · 첫 이벤트 page_view",
       st["ver"] == "v6.6.39" and st["live"] is True and st["id"] == GA_ID and st["gtagScript"] is True
       and ("id=" + GA_ID) in st["gtagSrc"] and st["utm"] and st["utm"].get("source") == "instagram"
       and st["utm"].get("campaign") == "launch" and st["ev0"] and st["ev0"]["name"] == "page_view"
       and st["ev0"]["params"].get("utm_source") == "instagram" and st["ev0"]["params"].get("utm_campaign") == "launch",
       {"ver": st["ver"], "live": st["live"], "id": st["id"], "utm": st["utm"], "ev0": st["ev0"], "events": st["events"], "dl": st["dl"]})
    page.screenshot(path=os.path.join(DOWN, "live_home_utm.png"))

    page.evaluate("() => { window.__navTestNoJump = true; window.__navLaunched = []; }")
    # 거점 전환(칩) → 지도 탭 → 핀 선택 → 핀 카드 내비 클릭(티맵) → 안내 시트 확인
    page.evaluate("() => document.querySelector('#view button.venue[data-id=\"jamsil\"]').click()")
    page.wait_for_timeout(500)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"map\"]').click()")
    page.wait_for_function("() => state.route === 'map'", timeout=8000)
    page.wait_for_timeout(1200)
    pin = page.evaluate("""() => { const pins = Array.from(document.querySelectorAll('.mp[data-pin]'));
      const lot = pins.find((p) => /^p\\d/i.test(p.dataset.pin)) || pins[0]; return lot ? lot.dataset.pin : null; }""")
    ok("[LIVE] 지도 화면 핀 존재", bool(pin), {"pin": pin})
    if pin:
        page.evaluate("""(p) => { const el = document.querySelector('.mp[data-pin="' + p + '"]');
          if (el) el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window })); }""", pin)
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(DOWN, "live_map_pin.png"))
        page.evaluate("() => { const a = document.querySelector('#pinCard a.navBtn'); if (a) a.click(); }")
        page.wait_for_timeout(600)
        page.evaluate("() => { const b = document.querySelector('[data-mact=\"nav-go\"]'); if (b) b.click(); }")
        page.wait_for_timeout(2500)
    st2 = page.evaluate("""() => ({ events: JGA.events(), launched: window.__navLaunched || [], route: state.route })""")
    evs = st2["events"]
    names = [e["name"] for e in evs]
    navs = named(evs, "navi_click")
    ok("[LIVE] 실브라우저 행동 → 이벤트 발생: venue_select · screen_view · lot_select · navi_click(티맵) + UTM 동봉",
       bool(named(evs, "venue_select")) and bool(named(evs, "screen_view")) and bool(named(evs, "lot_select")) and bool(navs)
       and navs[-1]["params"].get("navi_app") == "tmap" and navs[-1]["params"].get("via") == "guide"
       and navs[-1]["params"].get("transport_type") == "beacon" and navs[-1]["params"].get("utm_source") == "instagram"
       and bool(st2["launched"]) and st2["launched"][-1]["href"].startswith("tmap://"),
       {"names": names, "navi": navs[-1] if navs else None, "launched": st2["launched"][-1:] if st2["launched"] else []})
    page.wait_for_timeout(1500)
    dl = datalayer(page)
    dlev = dl_events(dl)
    ok("[LIVE] dataLayer 실제 전송 대기열 — config(G-CG581YNZ52) + event(page_view·venue_select·screen_view·lot_select·navi_click)",
       any(isinstance(x, list) and x[0] == "config" and x[1] == GA_ID for x in dl)
       and all(any(e[1] == n for e in dlev) for n in ("page_view", "venue_select", "screen_view", "lot_select", "navi_click")),
       {"events": [e[1] for e in dlev], "ga_reqs": logs["ga_reqs"][:12]})
    ok("[LIVE] 실배포 오류 0 — 페이지 예외 0 · 앱 예외(window.__errs) 0 · 콘솔 error 0",
       not logs["pageerror"] and not page.evaluate("() => (window.__errs || [])") and not logs["console"],
       {"pageerror": logs["pageerror"][:3], "console": logs["console"][:5], "errs": page.evaluate("() => (window.__errs || [])")[:5], "bad": logs["bad"][:5]})
    pv_hits = collect_pv_count(collect)
    ok("[LIVE] GA collect 실수신 — g/collect 요청 %d건 · 그 중 page_view 이벤트 정확히 1건(자동 page_view 중복 0, v6.6.30 set 수정 유지)" % len(collect),
       len(collect) >= 2 and pv_hits == 1,
       {"collect_n": len(collect), "page_view_in_collect": pv_hits})
    logs_all.append({"live_ga_reqs": logs["ga_reqs"][:20], "bad": logs["bad"][:10], "collect_n": len(collect), "page_view_hits": pv_hits})
    ctx.close()
    return {"logs": logs_all, "events": names, "navi": navs[-1] if navs else None}


def run_local(browser, base):
    out = {}

    # =========================================================== A) UTM 진입 + 핵심 흐름
    ctx, logs = build_ctx(browser, False)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base + "?utm_source=instagram&utm_medium=social&utm_campaign=launch&utm_term=shorts&utm_content=type9",
              wait_until="domcontentloaded", timeout=45000)
    page.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    page.wait_for_timeout(300)
    st = page.evaluate("""() => ({
      live: JGA.isLive(), id: JGA.measurementId(), utm: JGA.utm(),
      ss: (() => { try { return sessionStorage.getItem('juchagak.utm.v1'); } catch (e) { return null; } })(),
      first: window.__jgaEvents[0],
      gtagScript: (document.querySelector('script[data-jga-ga]') || {}).src || '',
      stubLoaded: window.__gtagStubLoaded || 0,
      ver: VERSION, route: state.route, ven: state.venId })""")
    ok("[A] 진입: analytics.js 가 먼저 UTM 을 sessionStorage(juchagak.utm.v1)에 보존 · JGA LIVE · gtag 스크립트 주입(id=G-CG581YNZ52)",
       st["live"] is True and st["id"] == GA_ID and st["ss"] is not None
       and json.loads(st["ss"]).get("source") == "instagram" and json.loads(st["ss"]).get("medium") == "social"
       and json.loads(st["ss"]).get("campaign") == "launch" and json.loads(st["ss"]).get("term") == "shorts"
       and json.loads(st["ss"]).get("content") == "type9"
       and ("id=" + GA_ID) in st["gtagScript"] and st["stubLoaded"] >= 1 and st["ver"] == "v6.6.39",
       {"live": st["live"], "utm": st["utm"], "ss": st["ss"], "src": st["gtagScript"], "stub": st["stubLoaded"]})
    p0 = st["first"]["params"]
    ok("[A] 첫 이벤트 page_view — UTM 5종·venue_id·deep_link=false·page_path·page_title 동봉 · sent=true",
       st["first"]["name"] == "page_view" and st["first"]["sent"] is True
       and p0.get("utm_source") == "instagram" and p0.get("utm_medium") == "social" and p0.get("utm_campaign") == "launch"
       and p0.get("utm_term") == "shorts" and p0.get("utm_content") == "type9"
       and p0.get("venue_id") == "olpark" and p0.get("deep_link") is False
       and "주차각" in (p0.get("page_title") or "") and (p0.get("page_path") or "").endswith("#/home")
       and "utm_source=instagram" in (p0.get("page_location") or ""),
       {"first": st["first"]})
    dl = datalayer(page)
    cfg = [x for x in dl if isinstance(x, list) and x[0] == "config"]
    dlev = dl_events(dl)
    dl_names = [x[0] for x in dl if isinstance(x, list)]
    set_idx = next((i for i, x in enumerate(dl) if isinstance(x, list) and x[0] == "set" and x[1] == "send_page_view" and x[2] is False), -1)
    js_idx = next((i for i, x in enumerate(dl) if isinstance(x, list) and x[0] == "js"), -1)
    cfg_idx = next((i for i, x in enumerate(dl) if isinstance(x, list) and x[0] == "config"), -1)
    ok("[A] dataLayer: gtag('set','send_page_view',false) → gtag('js', Date) → gtag('config', G-CG581YNZ52, {send_page_view:false, allow_google_signals:false, allow_ad_personalization_signals:false}) → event page_view (순서 보장)",
       set_idx >= 0 and js_idx > set_idx and cfg_idx > js_idx
       and len(cfg) == 1 and cfg[0][1] == GA_ID
       and cfg[0][2].get("send_page_view") is False and cfg[0][2].get("allow_google_signals") is False
       and cfg[0][2].get("allow_ad_personalization_signals") is False
       and any(e[1] == "page_view" and e[2].get("utm_source") == "instagram" for e in dlev),
       {"order": dl_names[:6], "set_idx": set_idx, "js_idx": js_idx, "cfg_idx": cfg_idx, "cfg": cfg[:1], "dl_events": [e[1] for e in dlev]})

    all_ev = events(page)
    # --- venue_select (홈 거점 칩)
    page.evaluate("() => document.querySelector('#view button.venue[data-id=\"jamsil\"]').click()")
    page.wait_for_timeout(400)
    ev_now = events(page)
    vs = named(ev_now, "venue_select")
    ok("[A] venue_select — 홈 거점 칩에서 잠실로 전환: {venue_id:'jamsil', source:'chip', utm_source:'instagram'}",
       len(vs) == 1 and vs[0]["params"].get("venue_id") == "jamsil" and vs[0]["params"].get("source") == "chip"
       and vs[0]["params"].get("utm_source") == "instagram"
       and page.evaluate("() => state.venId") == "jamsil", {"vs": vs})
    # 같은 거점 재클릭은 기록하지 않음
    page.evaluate("() => document.querySelector('#view button.venue[data-id=\"jamsil\"]').click()")
    page.wait_for_timeout(200)
    ok("[A] venue_select — 이미 고른 거점을 다시 눌러도 중복 기록 0", len(named(events(page), "venue_select")) == 1, {})

    # --- screen_view (탭 이동)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"map\"]').click()")
    page.wait_for_function("() => state.route === 'map'", timeout=8000)
    page.wait_for_timeout(900)
    sv = named(events(page), "screen_view")
    ok("[A] screen_view — 지도 탭 이동: {screen_name:'map', venue_id:'jamsil', utm_source:'instagram'}",
       len(sv) >= 1 and sv[-1]["params"].get("screen_name") == "map" and sv[-1]["params"].get("venue_id") == "jamsil"
       and sv[-1]["params"].get("utm_source") == "instagram", {"sv": sv[-1:]})

    # --- lot_select (지도 핀)
    pins = page.evaluate("() => Array.from(document.querySelectorAll('.mp[data-pin]')).map((e) => e.dataset.pin)")
    page.evaluate("""() => { const els = Array.from(document.querySelectorAll('.mp[data-pin]'));
      const el = els.find((e) => /^p\\d/i.test(e.dataset.pin)) || els[0];
      if (el) el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window })); }""")
    page.wait_for_timeout(500)
    ls = named(events(page), "lot_select")
    pin_now = page.evaluate("() => state.mapPin")
    ok("[A] lot_select — 지도 핀 선택: {venue_id:'jamsil', lot_id:<핀 id>, lot_kind:'lot'|'gate', source:'map_pin', utm_source:'instagram'}",
       bool(pins) and len(ls) >= 1 and ls[-1]["params"].get("lot_id") == pin_now
       and ls[-1]["params"].get("source") == "map_pin" and ls[-1]["params"].get("lot_kind") in ("lot", "gate")
       and ls[-1]["params"].get("venue_id") == "jamsil" and ls[-1]["params"].get("utm_source") == "instagram",
       {"pins": pins[:6], "pin_now": pin_now, "ls": ls[-1:]})
    # 핀 닫기(pin='')는 기록 안 함
    before = len(named(events(page), "lot_select"))
    page.evaluate("() => { const b = document.querySelector('#pinCard .pcClose'); if (b) b.click(); }")
    page.wait_for_timeout(250)
    after = len(named(events(page), "lot_select"))
    ok("[A] lot_select — 핀 닫기(×, pin='')는 선택이 아니므로 기록 0", after == before, {"before": before, "after": after})

    # --- 우회 목록에서 상세(선택)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"alts\"]').click()")
    page.wait_for_function("() => state.route === 'alts'", timeout=8000)
    page.wait_for_timeout(700)
    has_alt = page.evaluate("() => !!document.querySelector('#view [data-act=\"alt\"]')")
    if has_alt:
        page.evaluate("() => document.querySelector('#view [data-act=\"alt\"]').click()")
        page.wait_for_function("() => state.route === 'alt'", timeout=8000)
        page.wait_for_timeout(300)
        ls2 = named(events(page), "lot_select")
        ok("[A] lot_select — 우회 주차장 상세(선택): {lot_kind:'alt', source:'alts'}",
           ls2[-1]["params"].get("lot_kind") == "alt" and ls2[-1]["params"].get("source") == "alts"
           and str(ls2[-1]["params"].get("lot_id")) .startswith("alt"), {"ls": ls2[-1:]})
    else:
        ok("[A] lot_select — 우회 주차장 상세(선택) 버튼 존재", False, {"has_alt": has_alt})

    # --- navi_click 3종 (홈 quickNav)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"home\"]').click()")
    page.wait_for_function("() => state.route === 'home'", timeout=8000)
    page.wait_for_timeout(600)
    page.evaluate("() => { window.__navTestNoJump = true; window.__navLaunched = []; }")
    navbtns = page.evaluate("() => Array.from(document.querySelectorAll('.quickNav .navBtn')).map((a) => a.dataset.navApp)")
    ok("[A] 홈 quickNav 내비 3종 버튼 존재(tmap·naver·kakao)", navbtns == ["tmap", "naver", "kakao"], {"navbtns": navbtns})
    # 1) 티맵 — 안내 시트 경유(오늘 그만 보기 체크 → via=guide)
    page.click(".quickNav .navBtn >> nth=0")
    page.wait_for_timeout(600)
    modal_open = page.evaluate("() => { const m = document.querySelector('#modalWrap'); return !!(m && !m.hidden && m.innerText.includes('도착 전, 이것만 기억해 주세요')); }")
    page.evaluate("() => { const c = document.querySelector('#ngSkipToday'); if (c && !c.checked) c.click(); }")
    page.click("[data-mact='nav-go']")
    page.wait_for_timeout(500)
    # 2) 네이버 — 오늘 그만 보기 덕분에 안내 시트 없이 바로(via=direct)
    page.click(".quickNav .navBtn >> nth=1")
    page.wait_for_timeout(500)
    # 3) 카카오 — 오늘 그만 보기 해제 후 안내 시트 경유(via=guide)
    page.evaluate("() => localStorage.removeItem('juchagak.navguide.skip.v1')")
    page.click(".quickNav .navBtn >> nth=2")
    page.wait_for_timeout(500)
    page.click("[data-mact='nav-go']")
    page.wait_for_timeout(500)
    nv = named(events(page), "navi_click")
    launched = page.evaluate("() => window.__navLaunched || []")
    ok("[A] navi_click — 티맵(시트 경유 via=guide) · 네이버(오늘 그만 보기 → via=direct) · 카카오(시트 경유 via=guide) 3건",
       modal_open and len(nv) == 3
       and [(x["params"].get("navi_app"), x["params"].get("via")) for x in nv] == [("tmap", "guide"), ("naver", "direct"), ("kakao", "guide")]
       and all(x["params"].get("venue_id") == "jamsil" and x["params"].get("transport_type") == "beacon"
               and x["params"].get("utm_source") == "instagram" and bool(x["params"].get("entry_id"))
               for x in nv)
       and [x["app"] for x in launched] == ["tmap", "naver", "kakao"],
       {"modal_open": modal_open, "nv": nv, "launched": [{k: l[k] for k in ("app", "href")} for l in launched]})
    dln = [e for e in dl_events(datalayer(page)) if e[1] == "navi_click"]
    ok("[A] dataLayer navi_click 3건 — transport_type:'beacon' 로 실려 GA 에 전달 준비 · navi_app·utm_source 포함",
       len(dln) == 3 and all(e[2].get("transport_type") == "beacon" and "navi_app" in e[2] and e[2].get("utm_source") == "instagram" for e in dln),
       {"dln": dln})

    # --- share_click: 동행자 공유(.meetShare) 
    page.evaluate("() => document.querySelector('.meetShare').scrollIntoView({block:'center'})")
    page.evaluate("() => document.querySelector('.meetShare').click()")
    page.wait_for_timeout(500)
    sc = named(events(page), "share_click")
    ok("[A] share_click — 동행자 공유('만날 시간 공유'): {venue_id:'jamsil', share_type:'companion'}",
       len(sc) >= 1 and sc[-1]["params"].get("share_type") == "companion" and sc[-1]["params"].get("venue_id") == "jamsil",
       {"sc": sc[-1:]})
    # 주차 계획 공유(doShare default) — 모달의 동작을 함수 호출로 확인(버튼 노출 상태에 따라)
    page.evaluate("() => { doShare('default'); }")
    page.wait_for_timeout(300)
    sc2 = named(events(page), "share_click")
    ok("[A] share_click — 주차 계획 공유(doShare 'default'): share_type='plan'",
       len(sc2) >= 2 and sc2[-1]["params"].get("share_type") == "plan", {"sc": sc2[-1:]})
    page.evaluate("() => { const b = document.querySelector('#modalWrap [data-mclose]'); if (b) b.click(); }")
    page.wait_for_timeout(250)

    # --- share_click: 우회 전환 공유(막힘 제보 → 우회 전환 모달 → 우회 전환 공유하기)
    page.evaluate("() => document.querySelector('#view').scrollTop = 0")
    page.evaluate("() => { const b = document.querySelector('.jamBig'); if (b) b.click(); }")
    page.wait_for_timeout(900)
    dt_open = page.evaluate("() => { const m = document.querySelector('#modalWrap'); return !!(m && !m.hidden && m.querySelector('[data-mact=\"detour-share\"]')); }")
    if dt_open:
        page.evaluate("() => document.querySelector('[data-mact=\"detour-share\"]').click()")
        page.wait_for_timeout(400)
        sc3 = named(events(page), "share_click")
        ok("[A] share_click — 우회 전환 공유(우회 전환 모달 → 공유하기): share_type='detour'",
           sc3[-1]["params"].get("share_type") == "detour", {"sc": sc3[-1:]})
        page.evaluate("() => { const b = document.querySelector('#modalWrap [data-mclose]'); if (b) b.click(); }")
        page.wait_for_timeout(200)
    else:
        ok("[A] 우회 전환 모달 열림(공유 버튼 확인)", False, {"dt_open": dt_open})

    # --- UTM 세션 유지: 같은 탭에서 UTM 없는 주소로 다시 열기
    page.goto(base, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    page.wait_for_timeout(300)
    keep = page.evaluate("() => ({ utm: JGA.utm(), pv: window.__jgaEvents.find((e) => e.name === 'page_view') })")
    ok("[A] UTM 세션 유지 — UTM 없는 주소로 다시 열어도 같은 탭(sessionStorage)이라 instagram/launch 가 새 page_view 에 실림",
       keep["utm"] and keep["utm"].get("source") == "instagram" and keep["utm"].get("campaign") == "launch"
       and keep["pv"]["params"].get("utm_source") == "instagram" and keep["pv"]["params"].get("utm_campaign") == "launch",
       {"utm": keep["utm"]})
    # --- 새 UTM 링크로 들어오면 갱신
    page.goto(base + "?utm_source=threads&utm_campaign=winter", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    page.wait_for_timeout(300)
    upd = page.evaluate("() => ({ utm: JGA.utm(), pv: window.__jgaEvents.find((e) => e.name === 'page_view') })")
    ok("[A] 새 UTM 링크로 진입 — 이 세션 UTM 이 threads/winter 로 갱신 · 새 page_view 에 실림(medium 없음 → 키 없음)",
       upd["utm"] and upd["utm"].get("source") == "threads" and upd["utm"].get("campaign") == "winter"
       and upd["utm"].get("medium") == "" and upd["pv"]["params"].get("utm_source") == "threads"
       and upd["pv"]["params"].get("utm_campaign") == "winter" and "utm_medium" not in upd["pv"]["params"],
       {"utm": upd["utm"], "pv": upd["pv"]["params"]})

    # --- 스토어 링크 자동 계측(웹→앱 CTA 링크)
    page.evaluate("""() => { const a = document.createElement('a'); a.id = 'jgaTestStore'; a.href = 'https://play.google.com/store/apps/details?id=com.juchagak.app';
      a.textContent = 'play'; a.addEventListener('click', (e) => e.preventDefault()); a.style.position = 'fixed'; a.style.left = '4px'; a.style.top = '4px'; a.style.zIndex = '100000';
      document.body.appendChild(a); }""")
    page.click("#jgaTestStore")
    page.wait_for_timeout(200)
    w2a = named(events(page), "web_to_app_cta")
    ok("[A] web_to_app_cta — Play 스토어 링크 클릭 자동 계측: {method:'link', target:'play_store', transport_type:'beacon'} · 페이지 이동 없음",
       len(w2a) == 1 and w2a[0]["params"].get("method") == "link" and w2a[0]["params"].get("target") == "play_store"
       and w2a[0]["params"].get("transport_type") == "beacon" and page.url.startswith(base),
       {"w2a": w2a, "url": page.url})
    # --- 공개 게이트(PLAY_PUBLIC_RELEASE=true) 리다이렉트 직전 web_to_app_cta 기록
    errs = page.evaluate("() => (window.__errs || []).slice(0, 5)")
    ok("[A] 로컬 메인 흐름 — 콘솔 error 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 예외(window.__errs) 0",
       not logs["console"] and not logs["pageerror"] and not logs["bad"] and not errs,
       {"console": logs["console"][:4], "pageerror": logs["pageerror"][:3], "bad": logs["bad"][:4], "errs": errs})
    out["flow_events"] = sorted(set(e["name"] for e in events(page)))
    ctx.close()

    # =========================================================== B) UTM 없는 첫 방문 → utm_* 없음
    ctxB, logsB = build_ctx(browser, False)
    pageB = ctxB.new_page()
    wire(pageB, logsB)
    pageB.goto(base, wait_until="domcontentloaded", timeout=45000)
    pageB.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    pageB.wait_for_timeout(200)
    nb = pageB.evaluate("() => ({ utm: JGA.utm(), ss: (() => { try { return sessionStorage.getItem('juchagak.utm.v1'); } catch (e) { return 'x'; } })(), pv: window.__jgaEvents[0] })")
    ok("[B] UTM 없는 첫 방문 — JGA.utm() null · utm_source 등 utm_* 파라미터 0 · page_view 는 정상",
       nb["utm"] is None and nb["ss"] is None and nb["pv"]["name"] == "page_view"
       and not any(k.startswith("utm_") for k in nb["pv"]["params"]) and not logsB["console"] and not logsB["pageerror"],
       {"utm": nb["utm"], "pv_keys": list(nb["pv"]["params"])})

    # =========================================================== C) splash_skip — 탭 스킵만 기록
    ctxC, logsC = build_ctx(browser, False, skip_splash=False)
    pageC = ctxC.new_page()
    wire(pageC, logsC)
    # page.clock 로 JS 타이머를 멈춰 두어(자동 종료 타이머 정지) 탭 스킵 순간을 결정적으로 만듭니다
    tK = datetime(2026, 12, 30, 7, 0, 0, tzinfo=timezone.utc)
    pageC.clock.install(time=tK)
    pageC.clock.pause_at(tK)   # v6.6.31 — 스플래시 대기 450ms 로 짧아져 자동 종료 전에 탭하도록 시계를 멈춤
    pageC.goto(base, wait_until="domcontentloaded", timeout=45000)
    pageC.wait_for_selector("#splash", timeout=4000)
    preC = pageC.evaluate("() => !!(window.JGA && typeof state !== 'undefined' && state.booted && (function(){ const s = document.getElementById('splash'); return !!s && !s.classList.contains('is-out'); })())")
    ev_before = events(pageC)
    pageC.touchscreen.tap(195, 422)
    pageC.wait_for_timeout(80)
    ev_after = events(pageC)
    ss_ev = named(ev_after, "splash_skip")
    pageC.clock.run_for(400)
    gone = pageC.evaluate("() => !document.getElementById('splash')")
    ok("[C] splash_skip — 스플래시를 탭으로 건너뛰면 {elapsed_ms: 숫자} 1건 기록 · 탭 전에는 0 · 탭 즉시 스킵(타이머 0.4초 뒤 제거)",
       preC is True and len(ss_ev) == 1 and isinstance(ss_ev[0]["params"].get("elapsed_ms"), int) and 0 <= ss_ev[0]["params"]["elapsed_ms"] < 950
       and len(named(ev_before, "splash_skip")) == 0 and gone is True,
       {"ss": ss_ev, "gone": gone})
    ok("[C] splash_skip 컨텍스트 — 콘솔 error 0 · 페이지 예외 0", not logsC["console"] and not logsC["pageerror"],
       {"console": logsC["console"][:3], "pageerror": logsC["pageerror"][:2]})
    ctxC.close()

    # 자동 종료(탭하지 않음) → splash_skip 기록 0
    ctxC2, logsC2 = build_ctx(browser, False, skip_splash=False)
    pageC2 = ctxC2.new_page()
    wire(pageC2, logsC2)
    pageC2.goto(base, wait_until="domcontentloaded", timeout=45000)
    pageC2.wait_for_selector("#splash", timeout=4000)
    pageC2.wait_for_function("() => !document.getElementById('splash')", timeout=5000)
    pageC2.wait_for_timeout(200)
    ok("[C] splash_skip — 자동 종료(0.45초 후 페이드아웃)는 기록하지 않음",
       len(named(events(pageC2), "splash_skip")) == 0 and not logsC2["console"] and not logsC2["pageerror"],
       {"events": [e["name"] for e in events(pageC2)]})
    ctxC2.close()

    # =========================================================== D) web_to_app_cta — 공개 게이트 리다이렉트
    ctxD, logsD = build_ctx(browser, False)
    def appjs_mock(route):
        try:
            resp = route.fetch()
            body = resp.text()
            assert "const PLAY_PUBLIC_RELEASE = false;" in body
            body = body.replace("const PLAY_PUBLIC_RELEASE = false;", "const PLAY_PUBLIC_RELEASE = true;", 1)
            body = body.replace("try { location.replace(PLAY_STORE_URL); } catch (e) { location.href = PLAY_STORE_URL; }",
                                "window.__gateRedirect = PLAY_STORE_URL;", 1)
            route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=body)
        except Exception:  # noqa: BLE001
            route.continue_()
    ctxD.route(re.compile(r".*/app\.js(\?.*)?$"), appjs_mock)
    pageD = ctxD.new_page()
    wire(pageD, logsD)
    pageD.goto(base, wait_until="domcontentloaded", timeout=45000)
    pageD.wait_for_function("() => window.__gateRedirect", timeout=8000)
    pageD.wait_for_timeout(300)
    evD = events(pageD)
    wD = named(evD, "web_to_app_cta")
    dlD = dl_events(datalayer(pageD))
    ok("[D] web_to_app_cta — Android 일반 브라우저 + PLAY_PUBLIC_RELEASE=true → 게이트 리다이렉트 직전 {method:'gate_redirect', target:'play_store', transport_type:'beacon'}",
       pageD.evaluate("() => window.__gateRedirect") == PLAY_STORE
       and len(wD) == 1 and wD[0]["params"].get("method") == "gate_redirect" and wD[0]["params"].get("target") == "play_store"
       and wD[0]["params"].get("transport_type") == "beacon" and wD[0]["sent"] is True
       and any(e[1] == "web_to_app_cta" for e in dlD) and not logsD["pageerror"] and not logsD["console"],
       {"wD": wD, "dl": [e[1] for e in dlD], "console": logsD["console"][:3]})
    ctxD.close()

    # =========================================================== E) GA 차단 시나리오 — 앱 에러 0
    ctxE, logsE = build_ctx(browser, False, block_ga=True)
    pageE = ctxE.new_page()
    wire(pageE, logsE)
    pageE.goto(base + "?utm_source=instagram&utm_campaign=launch", wait_until="domcontentloaded", timeout=45000)
    pageE.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    pageE.wait_for_timeout(1200)
    eE = pageE.evaluate("""() => ({ live: JGA.isLive(), route: state.route, viewLen: (document.querySelector('#view') || { innerText: '' }).innerText.trim().length,
      names: JGA.events().map((e) => e.name), errs: (window.__errs || []).slice(0, 5), utm: JGA.utm() })""")
    ok("[E] GA 스크립트 차단(googletagmanager 차단) — 앱 정상 렌더(route home · 본문) · 페이지 예외 0 · window.__errs 0 · 이벤트 로컬 기록·UTM 유지",
       eE["live"] is True and eE["route"] == "home" and eE["viewLen"] > 50 and "page_view" in eE["names"]
       and eE["utm"] and eE["utm"].get("source") == "instagram" and not eE["errs"] and not logsE["pageerror"],
       {"live": eE["live"], "route": eE["route"], "viewLen": eE["viewLen"], "names": eE["names"], "errs": eE["errs"],
        "pageerror": logsE["pageerror"][:2], "console_n": len(logsE["console"]), "console": logsE["console"][:3]})
    ctxE.close()

    # =========================================================== F) 파라미터 화이트리스트 · PII/좌표 0 (모든 로컬 이벤트 재수집)
    ctxF, logsF = build_ctx(browser, False)
    pageF = ctxF.new_page()
    wire(pageF, logsF)
    pageF.goto(base + "?utm_source=instagram&utm_medium=social&utm_campaign=launch", wait_until="domcontentloaded", timeout=45000)
    pageF.wait_for_function("() => window.JGA && window.__jgaEvents && window.__jgaEvents.length > 0", timeout=15000)
    pageF.wait_for_timeout(200)
    pageF.evaluate("() => { window.__navTestNoJump = true; }")
    pageF.click(".quickNav .navBtn >> nth=0")
    pageF.wait_for_timeout(500)
    pageF.click("[data-mact='nav-go']")
    pageF.wait_for_timeout(400)
    pageF.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"map\"]').click()")
    pageF.wait_for_function("() => state.route === 'map'", timeout=8000)
    pageF.wait_for_timeout(800)
    pageF.evaluate("() => { const el = document.querySelector('.mp[data-pin]'); if (el) el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window })); }")
    pageF.wait_for_timeout(400)
    evF = events(pageF)
    bad_keys, bad_vals = [], []
    for e in evF:
        for k, v in (e.get("params") or {}).items():
            if k not in ALLOWED_PARAM_KEYS:
                bad_keys.append((e["name"], k))
            if FORBIDDEN_KEY_PAT.search(k) or k == "name":
                bad_keys.append((e["name"], k))
            sv = str(v)
            if COORD_VAL_PAT.search(sv) or "@" in sv or re.search(r"01[016789][- ]?\d{3,4}[- ]?\d{4}", sv):
                bad_vals.append((e["name"], k, sv[:40]))
    ok("[F] 이벤트 파라미터 키 화이트리스트 — 허용 키 외 0 · 위경도/이메일/전화/출발지 값 0 (전체 %d 이벤트)" % len(evF),
       len(evF) >= 4 and not bad_keys and not bad_vals,
       {"events": [e["name"] for e in evF], "bad_keys": bad_keys[:6], "bad_vals": bad_vals[:6]})
    out["param_keys"] = sorted(set(k for e in evF for k in (e.get("params") or {})))
    out["sample_events"] = evF[:3] + named(evF, "navi_click")
    ctxF.close()

    out["checks_count"] = len(results)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="https://davidok7.github.io/juchagak/")
    a = ap.parse_args()
    os.makedirs(DOWN, exist_ok=True)
    if not a.live:
        static_checks()
        h = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout
        ok("정적: 작업 트리 — aab 포함 어떤 바이너리도 수정·추가하지 않음", ".aab" not in h, {"aab_in_status": ".aab" in h})
    httpd = None if a.live else serve(ROOT)
    base = a.url if a.live else f"http://127.0.0.1:{PORT}/"
    with_server = None
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)
        if a.live:
            out = run_live(browser, base)
        else:
            out = run_local(browser, base)
        browser.close()
    if httpd:
        httpd.shutdown()
    json.dump(out, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(results, open(os.path.join(DOWN, "checks_live.json" if a.live else "checks_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {'LIVE' if a.live else 'LOCAL'}: {len(results) - len(fail)}/{len(results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
