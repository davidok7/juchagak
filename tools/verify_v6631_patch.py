#!/usr/bin/env python3
"""주차각 v6.6.34 검증 — Gemini 검수 P0 5건 + UX 핵심 3건 패치 (2026-12-30)

확인 항목
  · 정적: 버전·캐시 6.6.34 일괄(index/sw/manifest/app/legal/analytics/privacy/terms + manifest.webmanifest?v=6.6.34)
          · pickle 0건 · 네이버지도 appname=com.juchagak.app
          · privacy/terms 가로 넘침 CSS(overflow-wrap:anywhere · word-break:break-word)
          · GA4 고지 시행일 = 수집 개시일 2026-12-30(즉시 시행) · legal.js announced/updated
          · 후기 보상 문구 → 앱 개선 피드백·설문(스토어 리뷰 무관 명시) · REVIEW_EVENT_ENABLED=false 유지
          · index.html aria-label '기존 기능은 계속 무료'(FB-001) · 첫 방문 시트 '알림 권한 1가지'
          · SPLASH_HOLD_MS=2200 · 지도 진입 시 mapCardOpen=true
  · 실브라우저(로컬, 외부 요청 스텁 격리):
      - privacy.html·terms.html: 360 · 390 · 412px scrollWidth <= clientWidth (가로 넘침 0)
      - 첫 방문 시트: '알림 권한 1가지만 여쭤볼게요' 노출 · '권한 2가지' 없음 · 캡처
      - 지도 탭 진입: 대표 핀 카드 기본 펼침(#pinCard.open · .pcSlim[aria-expanded=true] · 내비 버튼 보임) · 캡처
      - 핀 전환·핀 닫기·카드 접기/펼치기 무손상
      - 스플래시: 2.2초 대기 뒤 페이드아웃·제거(약 2.45초) · 탭 스킵 유지
  · [--live] 실배포 390px 캡처 3장 — privacy.html 무넘침 · 지도 핀 기본 펼침 · 첫 방문 권한 문구

실행
  python3 tools/verify_v6631_patch.py
  python3 tools/verify_v6631_patch.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))
DOWN = os.path.join(WS, "downloads", "juchagak_v6631_patch")
PORT = 8196
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"
GTAG_STUB = "window.__gtagStubLoaded = (window.__gtagStubLoaded || 0) + 1;"
LIVE_STUB = {
    "weather": {"current": {"temperature_2m": 1.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812}, "sources": [],
}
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


def make_ctx(browser, width=390, height=844, skip_intro=True, skip_splash=True, live=False):
    kw = dict(viewport={"width": width, "height": height}, device_scale_factor=2,
              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
              timezone_id="Asia/Seoul", color_scheme="light")
    ctx = browser.new_context(**kw)
    init = "try {"
    if skip_intro:
        init += " localStorage.setItem('juchagak.intro.v1', '2026-12-20');"
    if skip_splash:
        init += " sessionStorage.setItem('juchagak.splash.v1', '1');"
    init += " } catch (e) {}"
    ctx.add_init_script(init)
    logs = {"console": [], "pageerror": [], "bad": []}
    if not live:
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
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='[{"parking_sum":812}]'))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)[:200]))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:160])) if r.status >= 400 else None)


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest")
    legal, css = read("legal.js"), read("style.css")
    pr, tr, an = read("privacy.html"), read("terms.html"), read("analytics.js")
    ok("정적: 버전·캐시 6.6.38 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
       all(s in idx for s in ("style.css?v=6.6.38", "legal.js?v=6.6.38", "analytics.js?v=6.6.38", "app.js?v=6.6.38",
                              "sw.js?v=6.6.38", "manifest.webmanifest?v=6.6.38"))
       and "const VERSION = 'juchagak-6.6.38';" in sw and '"version": "6.6.38"' in man
       and "const VERSION = 'v6.6.38';" in appjs and "PRODID:-//juchagak//v6.6.38//KO" in appjs)
    ok("정적: privacy.html·terms.html legal.js?v=6.6.38 · 시행일 2026-12-30 · overflow-wrap:anywhere · word-break:break-word",
       "legal.js?v=6.6.38" in pr and "legal.js?v=6.6.38" in tr
       and "개정 공고 2026-12-30 · 시행일 2026-12-30" in pr and "개정 공고 2026-12-30 · 시행일 2026-12-30" in tr
       and "overflow-wrap:anywhere" in pr and "word-break:break-word" in pr
       and "overflow-wrap:anywhere" in tr and "word-break:break-word" in tr
       and "overflow-wrap:anywhere" in css and "word-break:break-word" in css)
    ok("정적: GA4 고지 시행일 = 수집 개시일 2026-12-30 · analytics.js(G-CG581YNZ52 · send_page_view 선행) 무손상",
       "var announced = '2026-12-30';" in legal and "var updated = '2026-12-30';" in legal
       and "var GA4_MEASUREMENT_ID = 'G-CG581YNZ52';" in an
       and "window.gtag('set', 'send_page_view', false);" in an
       and an.find("window.gtag('set', 'send_page_view', false);") < an.find("window.gtag('js', new Date())"))
    ok("정적: pickle 0건(배포 웹 파일) · 네이버지도 appname=com.juchagak.app",
       all("pickle" not in read(f).lower() for f in ("index.html", "app.js", "legal.js", "analytics.js", "sw.js",
                                                     "manifest.webmanifest", "privacy.html", "terms.html", "style.css"))
       and "appname=com.juchagak.app" in appjs)
    ok("정적: 후기 보상 문구 정비 — '앱 개선 피드백·설문' · '스토어 리뷰와는 무관' 명시 · '실사용 후기' 0건 · REVIEW_EVENT_ENABLED=false 유지",
       "앱 개선 피드백" in idx and "앱 개선 피드백" in appjs and "스토어 리뷰" in appjs
       and "실사용 후기" not in idx and "실사용 후기" not in appjs
       and "const REVIEW_EVENT_ENABLED = false;" in appjs)
    ok("정적: FB-001 — index.html aria-label 에 '기존 기능은 계속 무료' 포함 · 첫 방문 시트 '알림 권한 1가지'(권한 2가지 0건)",
       "기존 기능은 계속 무료" in idx and "권한 2가지" not in appjs and "알림 권한 1가지" in appjs)
    ok("정적: SPLASH_HOLD_MS = 2200 · 지도 진입 시 mapCardOpen = true (onRoute)",
       "const SPLASH_HOLD_MS = 2200;" in appjs and "state.mapCardOpen = true;   /* v6.6.31" in appjs)
    node = os.environ.get("NODE") or shutil_which("node")
    if node:
        for f in ("app.js", "legal.js", "sw.js", "analytics.js"):
            r = subprocess.run([node, "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
            if r.returncode != 0:
                ok("정적: node --check " + f, False, r.stderr.strip()[:200])
                return
        ok("정적: JS 문법(node --check) app.js·legal.js·sw.js·analytics.js", True)


def shutil_which(name):
    import shutil
    p = shutil.which(name)
    if p:
        return p
    try:
        import playwright
        cand = os.path.join(os.path.dirname(playwright.__file__), "driver", "node")
        if os.path.exists(cand):
            return cand
    except Exception:  # noqa: BLE001
        pass
    return ""


def check_legal_pages(browser, base, live):
    out = {}
    for page_name in ("privacy.html", "terms.html"):
        url = base + page_name
        for w in (360, 390, 412):
            ctx, logs = make_ctx(browser, width=w, live=live)
            page = ctx.new_page()
            wire(page, logs)
            page.goto(url, wait_until="load", timeout=60000)
            page.wait_for_function("() => (document.getElementById('legalBody') || {}).innerText && document.getElementById('legalBody').innerText.length > 500", timeout=15000)
            page.wait_for_timeout(300)
            m = page.evaluate("""() => { const d = document.documentElement, b = document.body;
              const over = [];
              document.querySelectorAll('#legalBody *').forEach((el) => { const r = el.getBoundingClientRect();
                if (r.right > d.clientWidth + 1) over.push({ t: el.tagName, w: Math.round(r.width), right: Math.round(r.right) }); });
              return { cw: d.clientWidth, sw: d.scrollWidth, bsw: b.scrollWidth, over: over.slice(0, 5) }; }""")
            ok("[%s] %dpx 가로 넘침 0 — scrollWidth %d <= clientWidth %d" % (page_name, w, m["sw"], m["cw"]),
               m["sw"] <= m["cw"] and m["bsw"] <= m["cw"] and not m["over"] and not logs["console"] and not logs["pageerror"],
               m)
            out["%s_%d" % (page_name, w)] = m
            if live and w == 390 and page_name == "privacy.html":
                page.screenshot(path=os.path.join(DOWN, "live_390_privacy.png"), full_page=False)
                page.evaluate("() => { const b = document.getElementById('legalBody'); const t = b.innerText.indexOf('utm_source'); const el = Array.from(b.querySelectorAll('li,p')).find((x) => x.innerText.includes('utm_source')); if (el) el.scrollIntoView({ block: 'center' }); }")
                page.wait_for_timeout(250)
                page.screenshot(path=os.path.join(DOWN, "live_390_privacy_utm.png"), full_page=False)
            ctx.close()
    return out


def check_intro(browser, base, live):
    ctx, logs = make_ctx(browser, skip_intro=False, live=live)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => !!document.querySelector('#modalWrap [data-mact=\"intro-yes\"]')", timeout=12000)
    page.wait_for_timeout(250)
    st = page.evaluate("""() => { const m = document.querySelector('#modalWrap'); return {
      text: m ? m.innerText : '', yes: !!document.querySelector('[data-mact="intro-yes"]'),
      two: (m ? m.innerText : '').includes('권한 2가지'), one: (m ? m.innerText : '').includes('알림 권한 1가지') }; }""")
    ok("첫 방문 시트 — '알림 권한 1가지만 여쭤볼게요' · '권한 2가지' 0건 · 위치는 별도 안내 · 오류 0",
       st["one"] and not st["two"] and "현 위치로 설정" in st["text"] and st["yes"]
       and not logs["console"] and not logs["pageerror"], {"head": st["text"][:180]})
    page.screenshot(path=os.path.join(DOWN, ("live_" if live else "local_") + "390_intro.png"))
    ctx.close()


def check_map(browser, base, live):
    ctx, logs = make_ctx(browser, live=live)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=12000)
    page.wait_for_timeout(400)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"map\"]').click()")
    page.wait_for_function("() => state.route === 'map'", timeout=8000)
    page.wait_for_timeout(900)
    st = page.evaluate("""() => { const c = document.getElementById('pinCard'); const s = document.querySelector('#pinCard .pcSlim');
      const navs = Array.from(document.querySelectorAll('#pinCard a.navBtn'));
      const vis = navs.filter((a) => { const r = a.getBoundingClientRect(); return r.width > 20 && r.height > 20 && r.top < innerHeight && r.bottom > 0; });
      return { open: !!(c && c.classList.contains('open')), expanded: s ? s.getAttribute('aria-expanded') : null,
        nav: navs.length, navVisible: vis.length, cardH: c ? Math.round(c.getBoundingClientRect().height) : 0,
        navApps: navs.map((a) => a.dataset.navApp) }; }""")
    ok("지도 탭 진입 — 대표 핀 카드 기본 펼침(#pinCard.open · aria-expanded=true) · 내비 버튼 바로 보임",
       st["open"] and st["expanded"] == "true" and st["nav"] >= 3 and st["navVisible"] >= 3
       and not logs["console"] and not logs["pageerror"], st)
    page.screenshot(path=os.path.join(DOWN, ("live_" if live else "local_") + "390_map_open.png"))
    # 핀 전환·핀 닫기·카드 접기/펼치기 무손상
    flow = page.evaluate("""() => { const out = {}; const pins = Array.from(document.querySelectorAll('.mp[data-pin]'));
      out.pinCount = pins.length; if (pins.length < 2) return out;
      const click = (el) => el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
      click(pins[0]); out.p1 = state.mapPin; out.open1 = document.getElementById('pinCard').classList.contains('open');
      const close1 = document.querySelector('#pinCard .pcClose'); if (close1) close1.click();
      out.pClosed = state.mapPin; out.openClosed = document.getElementById('pinCard').classList.contains('open');
      const slim = document.querySelector('#pinCard .pcSlim'); if (slim) slim.click();
      out.openReopen = document.getElementById('pinCard').classList.contains('open');
      /* selectPin 이 지도를 다시 그리므로 핀 목록을 새로 읽어 다른 핀을 누릅니다 */
      const pins2 = Array.from(document.querySelectorAll('.mp[data-pin]')).filter((el) => el.dataset.pin !== out.p1);
      if (pins2.length) click(pins2[0]); out.p2 = state.mapPin; out.open2 = document.getElementById('pinCard').classList.contains('open');
      return out; }""")
    ok("핀 전환·핀 닫기(×)·카드 접기/펼치기 무손상 — 다른 핀 선택 시 다시 펼침",
       bool(flow.get("p1")) and flow.get("open1") is True and flow.get("pClosed") is None and flow.get("openClosed") is False
       and flow.get("openReopen") is True and flow.get("p2") not in (None, flow.get("p1")) and flow.get("open2") is True,
       flow)
    # 거점 전환 뒤에도 지도 진입 시 기본 펼침 (지도 밖 → 지도 재진입)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"home\"]').click()")
    page.wait_for_function("() => state.route === 'home'", timeout=8000)
    page.wait_for_timeout(400)
    page.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"map\"]').click()")
    page.wait_for_function("() => state.route === 'map'", timeout=8000)
    page.wait_for_timeout(700)
    re_open = page.evaluate("() => document.getElementById('pinCard').classList.contains('open')")
    ok("지도 재진입 — 다시 기본 펼침", re_open is True, {"open": re_open})
    ctx.close()


def check_splash(browser, base, live):
    ctx, logs = make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    page = ctx.new_page()
    wire(page, logs)
    page.add_init_script("window.__t0 = performance.now();")
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#splash", timeout=5000)
    page.wait_for_function("() => !document.getElementById('splash')", timeout=4000)
    gone = page.evaluate("() => performance.now() - window.__t0")
    ok("스플래시 — 2.2초 대기 + 250ms 페이드 뒤 약 2.45초에 사라짐(1800→2200 확대)",
       2200 <= gone < 3300 and not logs["console"] and not logs["pageerror"], {"gone_ms": round(gone), "ms": round(gone)})
    ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default=LIVE_URL_DEFAULT)
    a = ap.parse_args()
    os.makedirs(DOWN, exist_ok=True)
    if not a.live:
        static_checks()
    httpd = None if a.live else serve(ROOT)
    base = a.url if a.live else f"http://127.0.0.1:{PORT}/"
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)
        out = {}
        out["legal"] = check_legal_pages(browser, base, a.live)
        check_intro(browser, base, a.live)
        check_map(browser, base, a.live)
        if not a.live:
            check_splash(browser, base, a.live)
        browser.close()
    if httpd:
        httpd.shutdown()
    json.dump({"results": results, "legal": out}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {'LIVE' if a.live else 'LOCAL'}: {len(results) - len(fail)}/{len(results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
