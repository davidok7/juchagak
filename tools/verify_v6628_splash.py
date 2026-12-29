#!/usr/bin/env python3
"""주차각 v6.6.28 검증 — 브랜드 스플래시(인트로)

확인 항목
  · 정적: index.html #splash 마크업(본문 맨 앞 · aria-hidden · [각] 심볼=헤더 마크와 같은 path 4개 · 주차각 · 슬로건)
          · 첫 페인트 전 sessionStorage(juchagak.splash.v1) 검사 → html.splashSeen 숨김 · noscript 폴백 · __splashT0
          · style.css: #0B0F14 배경 · 민트 #2FD9C8 · is-out 0.25s 페이드 · is-skip 0.12s · reduced-motion 전역 규칙
          · app.js: SPLASH_KEY/HOLD 950/OUT 250/SKIP 120 · initSplash() · boot() 호출 · REVIEW_EVENT_ENABLED=false 유지
          · 버전 v6.6.28 일괄 반영(app.js VERSION·PRODID·sw.js·manifest·index 캐시 쿼리) · data/events_live.json 무변경
  · 브라우저(390×844 @3x): 스플래시 등장(정중앙 · 마크 위 → 워드마크 → 슬로건 · 색) · 뒤에서 홈 병렬 렌더 · 0.95s 뒤 페이드아웃·제거
          · 탭 즉시 스킵 · 키(Esc) 즉시 스킵 · 같은 세션 새로고침 시 안 뜸(깜빡임 0) · prefers-reduced-motion 대응 · 콘솔 오류 0
  · 스크린샷: downloads/juchagak_splash_open.png(등장 프레임 — page.clock 으로 JS 타이머만 멈춰 만개 상태를 정지 촬영) ·
              downloads/juchagak_splash_after.png(소멸 후 홈)
  · [--live] 실배포 https://davidok7.github.io/juchagak/ 같은 검사

실행
  python3 tools/verify_v6628_splash.py
  python3 tools/verify_v6628_splash.py --live --url https://davidok7.github.io/juchagak/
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
DOWN = os.path.join(WS, "downloads", "juchagak_v6628_splash")
SHOT_OPEN = os.path.join(WS, "downloads", "juchagak_splash_open.png")
SHOT_AFTER = os.path.join(WS, "downloads", "juchagak_splash_after.png")
PORT = 8193
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
SLOGAN = "도착할 때 막히면, 짜증 나니까."
LIVE_STUB = {
    "weather": {"current": {"temperature_2m": 1.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": [],
}
results = []


def ok(name, cond, extra=""):
    results.append({"ok": bool(cond), "name": name})
    print(("PASS " if cond else "FAIL ") + name + (("  — " + json.dumps(extra, ensure_ascii=False)) if extra else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        # 로컬 검증 중 브라우저 캐시 끼어들기 방지(배포 서버 동작과 무관)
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


# 첫 페인트 시점부터 스플래시 표시·소멸 시각을 performance.now() 로 기록(검증 전용)
SPLASH_CLOCK = """
(function () {
  window.__splashShownAt = null; window.__splashOutAt = null; window.__splashGoneAt = null;
  function loop() {
    var el = document.getElementById('splash');
    if (window.__splashShownAt == null && el && getComputedStyle(el).display !== 'none') window.__splashShownAt = performance.now();
    if (el && el.classList.contains('is-out') && window.__splashOutAt == null) window.__splashOutAt = performance.now();
    if (window.__splashShownAt != null && !el && window.__splashGoneAt == null) window.__splashGoneAt = performance.now();
    if (window.__splashGoneAt == null) requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
})();
"""

# 등장 완료(스타일 적용 후 슬로건 opacity ≥ 기준) — 스플래시가 완전히 나타난 순간
READY_JS = """() => { const s = document.getElementById('splash'); if (!s) return { exists: false };
  const cs = getComputedStyle(s); const e = document.querySelector('.splashSlogan'); const m = document.querySelector('.splashMark');
  return { exists: true, fixed: cs.position === 'fixed', out: s.classList.contains('is-out'),
           ready: !!(e && m && parseFloat(getComputedStyle(e).opacity) >= %s && parseFloat(getComputedStyle(m).opacity) >= 0.95) }; }"""

GEOM_JS = """() => {
  const q = (s) => document.querySelector(s);
  const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height, cx: r.x + r.width / 2, cy: r.y + r.height / 2, top: r.top, bottom: r.bottom }; };
  const cs = (s) => { const e = q(s); return e ? getComputedStyle(e) : null; };
  const s = q('#splash'); if (!s) return null;
  const scr = s.getBoundingClientRect(); const scs = getComputedStyle(s);
  const paths = Array.from(document.querySelectorAll('.splashMark path')).map((x) => getComputedStyle(x).fill);
  const rectFill = q('.splashMark rect') ? getComputedStyle(q('.splashMark rect')).fill : '';
  const v = q('#view');
  return { mark: box('.splashMark'), name: box('.splashName'), slogan: box('.splashSlogan'),
           nameText: q('.splashName') ? q('.splashName').innerText : '',
           sloganText: q('.splashSlogan') ? q('.splashSlogan').innerText : '',
           nameWeight: cs('.splashName').fontWeight, nameSize: parseFloat(cs('.splashName').fontSize),
           sloganSize: parseFloat(cs('.splashSlogan').fontSize), sloganColor: cs('.splashSlogan').color,
           nameColor: cs('.splashName').color, nameFont: cs('.splashName').fontFamily,
           paths, rectFill, vw: innerWidth, vh: innerHeight,
           sloganOpacity: parseFloat(cs('.splashSlogan').opacity),
           display: scs.display, pos: scs.position, z: scs.zIndex, bg: scs.backgroundColor, bgImg: scs.backgroundImage,
           rect: { x: scr.x, y: scr.y, w: scr.width, h: scr.height }, ariaHidden: s.getAttribute('aria-hidden'),
           appBehind: !!(v && v.innerText.trim().length > 20),
           brand: (document.querySelector('.brandName') || {}).innerText || '',
           svgCount: s.querySelectorAll('svg').length,
           anim: cs('.splashMark').animationName, trans: scs.transitionDuration };
}"""


def build_ctx(browser, live, scheme="light", theme="light", reduced=None):
    kw = dict(viewport={"width": 390, "height": 844}, device_scale_factor=3,
              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
              timezone_id="Asia/Seoul", color_scheme=scheme, accept_downloads=True)
    if reduced:
        kw["reduced_motion"] = reduced
    ctx = browser.new_context(**kw)
    ctx.add_init_script(SPLASH_CLOCK)
    ctx.add_init_script(
        "try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); "
        "localStorage.setItem('juchagak.theme.v1', " + json.dumps(json.dumps(theme)) + "); } catch (e) {}")
    logs = {"console": [], "pageerror": [], "bad": []}
    if not live:
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_STUB)))
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json",
                                      body=json.dumps({"value": 1})))
        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"value": 5})))
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:200])) if r.status >= 400 else None)


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, css, appjs, sw = read("index.html"), read("style.css"), read("app.js"), read("sw.js")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    head, _, rest = idx.partition("<body>")
    body_top = rest[:rest.find('<div class="app"')]
    head_mark = idx[idx.find('<div class="brand"'):]
    head_mark = head_mark[:head_mark.find("</svg>")]
    d_head = re.findall(r'(?<![\w-])d="([^"]+)"', head_mark)
    d_splash = re.findall(r'(?<![\w-])d="([^"]+)"', body_top)

    ok("정적: index.html — #splash가 <body> 맨 앞(.app 보다 먼저) · aria-hidden · 클래스 splash",
       '<body>' in idx and 'id="splash"' in body_top and 'class="splash"' in body_top
       and 'aria-hidden="true"' in body_top and body_top.find('id="splash"') < body_top.find('class="splashIn"'),
       {"body_top_len": len(body_top)})
    ok("정적: 스플래시 마크 — 헤더 [각] 마크와 같은 path 4개(기존 로고 자산 그대로) · svg 1개(스피너 없음)",
       len(d_splash) == 4 and d_splash == d_head and body_top.count("<svg") == 1,
       {"d": len(d_splash), "same": d_splash == d_head})
    ok("정적: 워드마크 '주차각' · 슬로건 '" + SLOGAN + "' · 금지어/스피너 0",
       '<div class="splashName">주차각</div>' in body_top and ('<p class="splashSlogan">' + SLOGAN + "</p>") in body_top
       and not any(w in body_top.lower() for w in ("로그인 없음", "무료", "가입", "spinner", "spin", "로딩")),
       {"slogan": SLOGAN in body_top})
    ok("정적: head 인라인 스크립트 — 첫 페인트 전 sessionStorage(juchagak.splash.v1)==='1' 이면 html.splashSeen",
       "sessionStorage.getItem('juchagak.splash.v1') === '1'" in head and "classList.add('splashSeen')" in head,
       {})
    ok("정적: __splashT0(첫 페인트 기준 시각) · noscript 폴백(#splash 숨김)",
       "window.__splashT0 = (window.performance && performance.now)" in idx
       and "<noscript><style>#splash{display:none!important}</style></noscript>" in idx,
       {})
    ok("정적 CSS: .splash 고정 오버레이(inset:0 · z-index:9999) · 배경 #0B0F14 + 민트 #2FD9C8 글로우",
       ".splash{\n  position:fixed; inset:0; z-index:9999;" in css
       and "#0B0F14;" in css and "rgba(47,217,200,.09)" in css and "rgba(47,217,200,.9)" in css,
       {})
    ok("정적 CSS: 소멸 0.25s 페이드(.is-out) · 즉시 스킵 0.12s(.is-skip) · html.splashSeen 첫 페인트 숨김",
       ".splash.is-out{opacity:0; visibility:hidden; pointer-events:none}" in css
       and ".splash.is-skip{transition-duration:.12s}" in css
       and "html.splashSeen .splash{display:none!important}" in css
       and "transition:opacity .25s ease, visibility .25s ease;" in css,
       {})
    ok("정적 CSS: prefers-reduced-motion 전역 규칙(animation·transition none !important) 유지 — 스플래시 애니메이션도 꺼짐",
       "@media (prefers-reduced-motion:reduce)" in css and "animation:none !important; transition:none !important" in css
       and "animation:splashMarkIn" in css and "animation:splashUp" in css,
       {})
    ok("정적 app.js: SPLASH_KEY · HOLD 950 · OUT 250 · SKIP 120 · initSplash() · boot() 호출 · __splashDone",
       "const SPLASH_KEY = 'juchagak.splash.v1';" in appjs
       and "const SPLASH_HOLD_MS = 950;" in appjs and "const SPLASH_OUT_MS = 250;" in appjs
       and "const SPLASH_SKIP_MS = 120;" in appjs and "function initSplash()" in appjs
       and "const splashMs = initSplash();" in appjs and "window.__splashDone = true;" in appjs
       and "matchMedia('(prefers-reduced-motion: reduce)')" in appjs,
       {})
    ok("정적 app.js: 같은 세션 1회(sessionStorage) · 탭/클릭(pointerdown·click)·키(Esc/Enter/Space) 스킵 · 첫 실행 안내는 스플래시 뒤",
       "sessionStorage.getItem(SPLASH_KEY) === '1'" in appjs and "sessionStorage.setItem(SPLASH_KEY, '1')" in appjs
       and "el.addEventListener('pointerdown', onTap)" in appjs and "el.addEventListener('click', onTap)" in appjs
       and "onKey" in appjs and "Math.max(700, splashMs + 300)" in appjs,
       {})
    ok("정적: 버전 v6.6.28 일괄 반영 — app.js VERSION·PRODID · sw.js · manifest · index 캐시 쿼리",
       "const VERSION = 'v6.6.28';" in appjs and "PRODID:-//juchagak//v6.6.28//KO" in appjs
       and "const VERSION = 'juchagak-6.6.28';" in sw and man.get("version") == "6.6.28"
       and "style.css?v=6.6.28" in idx and "app.js?v=6.6.28" in idx and "sw.js?v=6.6.28" in idx,
       {"app": "const VERSION = 'v6.6.28';" in appjs, "sw": "juchagak-6.6.28" in sw, "manifest": man.get("version")})
    ok("정적: 기존 스위치·데이터 무변경 — REVIEW_EVENT_ENABLED=false · data/events_live.json(HEAD 대비 변경 0)",
       "const REVIEW_EVENT_ENABLED = false;" in appjs
       and subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "data/events_live.json"], cwd=ROOT).returncode == 0,
       {})
    ok("정적: 스플래시가 기존 모달·토스트(z-index 130 이하)보다 위 — 9999 · 고정 오버레이",
       "z-index:9999" in css and "position:fixed; inset:0; z-index:9999" in css, {})


def wait_ready(page, thresh):
    """스타일 적용(fixed) + 등장 애니메이션 완료(마크·슬로건 opacity) 까지 폴링. 'ready' | 'out' | 'gone' | 'timeout'."""
    js = READY_JS % thresh
    for _ in range(400):
        try:
            st = page.evaluate(js)
        except Exception:  # noqa: BLE001 — 내비게이션 직후 컨텍스트 교체 순간
            st = None
        if st and st.get("exists"):
            if st.get("out"):
                return "out", st
            if st.get("fixed") and st.get("ready"):
                return "ready", st
        time.sleep(0.012)
    return "timeout", None


def run(live, url):
    from playwright.sync_api import sync_playwright
    os.makedirs(DOWN, exist_ok=True)
    httpd = None if live else serve(ROOT)
    base = url if live else f"http://127.0.0.1:{PORT}/"
    out = {"base": base}
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)

        # ------------------------------------------------------------ 1) 첫 오픈(라이트) — 등장 → 자동 소멸 → 홈 [실제 시계]
        ctx, logs = build_ctx(browser, live)
        page = ctx.new_page()
        wire(page, logs)
        t_nav = time.monotonic()
        page.goto(base, wait_until="commit", timeout=45000)
        state, _ = wait_ready(page, 0.9)
        g = page.evaluate(GEOM_JS) if state == "ready" else None
        ok("브라우저 첫 오픈: #splash 화면 전체 고정 오버레이(position:fixed · 390×844 · z 9999) · 배경 #0B0F14(rgb(11,15,20)) + 민트 글로우 · aria-hidden",
           state == "ready" and bool(g) and g["display"] == "flex" and g["pos"] == "fixed" and g["z"] == "9999"
           and g["bg"] == "rgb(11, 15, 20)" and "rgba(47, 217, 200" in g["bgImg"]
           and g["rect"]["w"] == 390 and g["rect"]["h"] == 844 and g["ariaHidden"] == "true" and g["svgCount"] == 1,
           {"state": state, **({k: g[k] for k in ("display", "pos", "z", "bg", "bgImg", "rect", "ariaHidden", "svgCount")} if g else {})})
        if g:
            m, n, s = g["mark"], g["name"], g["slogan"]
            ok("브라우저: 정중앙 수직 스택 — [각] 마크 → 주차각 → 슬로건 · 가로 가운데 정렬(cx 195±1.5) · 그룹 중심 ≈ 화면 중앙(±24px)",
               bool(m and n and s) and abs(m["cx"] - 195) <= 1.5 and abs(n["cx"] - 195) <= 1.5 and abs(s["cx"] - 195) <= 1.5
               and m["bottom"] <= n["top"] + 0.5 and n["bottom"] <= s["top"] + 0.5
               and abs(((m["top"] + s["bottom"]) / 2) - (844 / 2 - 844 * 0.02)) <= 24,
               {"mark": m, "name": n, "slogan": s, "groupMid": round((m["top"] + s["bottom"]) / 2, 1)})
            ok("브라우저: 마크 크기 76~88px(390 기준 ≈82px) · [각] path 4개(흰 3 · 민트 #0FB5A6 1) · 타일 #0F172A",
               75 <= m["w"] <= 90 and abs(m["w"] - m["h"]) <= 0.5
               and len(g["paths"]) == 4 and g["paths"].count("rgb(255, 255, 255)") == 3 and "rgb(15, 181, 166)" in g["paths"]
               and g["rectFill"] == "rgb(15, 23, 42)",
               {"w": round(m["w"], 1), "paths": g["paths"], "rect": g["rectFill"]})
            ok("브라우저: 워드마크 '주차각'(Pretendard · 800 · 흰색) · 슬로건 " + SLOGAN + "(13px · 민트 rgba(47,217,200,.9))",
               g["nameText"] == "주차각" and g["sloganText"] == SLOGAN and g["nameWeight"] == "800"
               and "Pretendard" in g["nameFont"] and g["nameColor"] == "rgb(244, 248, 251)"
               and abs(g["sloganSize"] - 13) <= 0.2 and g["sloganColor"].startswith("rgba(47, 217, 200")
               and g["sloganOpacity"] >= 0.9,
               {"nameText": g["nameText"], "sloganText": g["sloganText"], "weight": g["nameWeight"], "font": g["nameFont"][:40],
                "nameColor": g["nameColor"], "sloganColor": g["sloganColor"], "sloganSize": g["sloganSize"]})
            ok("브라우저: 스플래시가 떠 있는 동안 뒤에서 앱 홈이 이미 병렬 렌더됨(로딩 미차단) — #view 본문 · 헤더 '주차각'",
               g["appBehind"] and g["brand"] == "주차각", {"appBehind": g["appBehind"], "brand": g["brand"]})

        # 자동 소멸(약 0.95초 + 페이드 0.25초) — DOM에서 제거될 때까지
        page.wait_for_function("() => !document.getElementById('splash')", timeout=6000)
        t_gone = time.monotonic()
        timing = page.evaluate("() => ({ t0: window.__splashT0, shownAt: window.__splashShownAt, outAt: window.__splashOutAt, goneAt: window.__splashGoneAt, done: window.__splashDone })")
        hold = timing["outAt"] - timing["t0"] if timing["outAt"] and timing["t0"] else None
        fade = timing["goneAt"] - timing["outAt"] if timing["goneAt"] and timing["outAt"] else None
        ok("브라우저: 표시 약 0.95초(첫 페인트 기준 outAt-t0 800~1200ms) → 페이드아웃 0.25초(200~450ms) → DOM 제거",
           hold is not None and 800 <= hold <= 1200 and fade is not None and 200 <= fade <= 450 and timing["done"] is True,
           {"t0": round(timing["t0"] or 0), "outAt-t0": round(hold, 1) if hold else None, "goneAt-outAt": round(fade, 1) if fade else None,
            "shownAt-t0": round(timing["shownAt"] - timing["t0"], 1) if timing["shownAt"] else None,
            "nav_to_gone_ms": round((t_gone - t_nav) * 1000)})
        # 스플래시 제거 직후 — 대기 0으로 홈 상태 확인(병렬 렌더 증거) + 세션 표식
        imm = page.evaluate("""() => ({ splash: !!document.getElementById('splash'), ver: VERSION, route: state.route,
          brand: (document.querySelector('.brandName') || {}).innerText || '',
          viewLen: (document.querySelector('#view') || { innerText: '' }).innerText.trim().length,
          tabs: document.querySelectorAll('#tabbar .tab').length,
          session: (() => { try { return sessionStorage.getItem('juchagak.splash.v1'); } catch (e) { return null; } })(),
          overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          errs: (window.__errs || []).slice(0, 5) })""")
        ok("브라우저: 소멸 직후(대기 0) 홈이 이미 표시 — #splash DOM 0 · route=home · 헤더 '주차각' · 본문 · 하단 4탭 · v6.6.28",
           imm["splash"] is False and imm["route"] == "home" and imm["brand"] == "주차각"
           and imm["viewLen"] > 50 and imm["tabs"] == 4 and imm["ver"] == "v6.6.28",
           imm)
        # 홈이 폰트·레이아웃까지 자리를 잡은 뒤 'after' 스크린샷
        page.wait_for_timeout(500)
        try:
            page.evaluate("() => document.fonts.ready")
        except Exception:  # noqa: BLE001
            pass
        page.screenshot(path=SHOT_AFTER)
        shutil.copyfile(SHOT_AFTER, os.path.join(DOWN, "splash_after_390x844@3x.png"))
        after = page.evaluate("""() => ({ splash: !!document.getElementById('splash'), ver: VERSION, route: state.route,
          brand: (document.querySelector('.brandName') || {}).innerText || '',
          viewLen: document.querySelector('#view').innerText.trim().length,
          tabs: document.querySelectorAll('#tabbar .tab').length,
          overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          errs: (window.__errs || []).slice(0, 5) })""")
        ok("브라우저: 소멸 후 홈 정상 표시 — 가로 넘침 0 · 콘솔 오류 0 · 페이지 예외 0 · 로컬 4xx/5xx 0 · 세션 표식 '1'",
           after["splash"] is False and after["viewLen"] > 50 and after["tabs"] == 4 and after["overflowX"] <= 0
           and not after["errs"] and imm["session"] == "1" and not logs["bad"] and not logs["console"] and not logs["pageerror"],
           {"session": imm["session"], "bad": logs["bad"][:4], "console": logs["console"][:4], "pageerror": logs["pageerror"][:3],
            "overflowX": after["overflowX"], "viewLen": after["viewLen"]})

        # ------------------------------------------------------------ 2) 같은 세션 새로고침 — 다시 안 뜸(깜빡임 0)
        page.reload(wait_until="domcontentloaded", timeout=45000)
        rel = page.evaluate("""() => { const el = document.getElementById('splash');
          return { cls: document.documentElement.classList.contains('splashSeen'),
                   attached: !!el, disp: el ? getComputedStyle(el).display : 'absent',
                   shownAt: window.__splashShownAt, brand: (document.querySelector('.brandName') || {}).innerText || '' }; }""")
        ok("브라우저: 같은 세션 새로고침 — html.splashSeen(첫 페인트부터 숨김 · DOM 제거) · 화면 깜빡임 0 · 홈 유지",
           rel["cls"] is True and rel["attached"] is False and rel["shownAt"] is None and rel["brand"] == "주차각",
           rel)
        ctx.close()

        # ------------------------------------------------------------ 3) 'open' 스크린샷 — page.clock 으로 JS 타이머만 멈춰 만개 상태 정지 촬영 (CSS·DOM은 실제 그대로)
        ctxS, logsS = build_ctx(browser, live)
        pageS = ctxS.new_page()
        wire(pageS, logsS)
        tK = datetime(2026, 12, 30, 7, 0, 0, tzinfo=timezone(timedelta(hours=9)))
        pageS.clock.install(time=tK)
        pageS.clock.pause_at(tK + timedelta(seconds=1))
        pageS.goto(base, wait_until="domcontentloaded", timeout=45000)
        pageS.wait_for_function(
            "() => { const s = document.getElementById('splash'); const e = document.querySelector('.splashSlogan');"
            " const m = document.querySelector('.splashMark');"
            " return !!s && getComputedStyle(s).position === 'fixed' && !!e && !!m"
            " && parseFloat(getComputedStyle(e).opacity) >= 0.99 && parseFloat(getComputedStyle(m).opacity) >= 0.99; }",
            timeout=6000)
        pageS.screenshot(path=SHOT_OPEN)
        shutil.copyfile(SHOT_OPEN, os.path.join(DOWN, "splash_open_390x844@3x.png"))
        sarea = pageS.evaluate("""() => { const s = document.getElementById('splash'); if (!s) return null;
          return { gone: !s, bg: getComputedStyle(s).backgroundColor,
                   mark: (() => { const r = document.querySelector('.splashMark').getBoundingClientRect(); return { cx: r.x + r.width / 2, w: r.width }; })(),
                   ver: VERSION }; }""")
        # 픽셀 확인 — 모서리는 #0B0F14(11,15,20), 가운데 영역은 마크/글로우
        try:
            from PIL import Image
            im = Image.open(SHOT_OPEN).convert("RGB")
            px_corner = im.getpixel((10, 10))
            px_edge = im.getpixel((im.size[0] // 2, 60))
            px_mid = im.getpixel((im.size[0] // 2, int(im.size[1] * 0.42)))
            shot_info = {"size": im.size, "corner": px_corner, "topEdge": px_edge, "mid": px_mid}
        except Exception as e:  # noqa: BLE001
            shot_info = {"error": str(e)[:120]}
        ok("스크린샷 open: 390×844@3x(1170×2532) · 모서리 #0B0F14(11,15,20) · 정지 상태에서 스플래시 만개 화면 촬영",
           bool(sarea) and sarea["gone"] is False and sarea["bg"] == "rgb(11, 15, 20)" and sarea["ver"] == "v6.6.28"
           and shot_info.get("size") == (1170, 2532) and shot_info.get("corner") == (11, 15, 20)
           and abs(sarea["mark"]["cx"] - 195) <= 1.5,
           {"sarea": sarea, **shot_info, "path": SHOT_OPEN})
        ctxS.close()

        # ------------------------------------------------------------ 4) 탭 즉시 스킵(새 세션)
        ctx2, logs2 = build_ctx(browser, live)
        page2 = ctx2.new_page()
        wire(page2, logs2)
        page2.goto(base, wait_until="domcontentloaded", timeout=45000)
        page2.wait_for_selector("#splash", timeout=3000)
        page2.wait_for_timeout(100)
        t_tap = time.monotonic()
        page2.touchscreen.tap(195, 422)
        page2.wait_for_function("() => !document.getElementById('splash')", timeout=2000)
        skip_ms = (time.monotonic() - t_tap) * 1000
        sk = page2.evaluate("() => ({ route: state.route, session: sessionStorage.getItem('juchagak.splash.v1'), done: window.__splashDone, splash: !!document.getElementById('splash') })")
        ok("브라우저: 새 세션 + 화면 탭 → 즉시 스킵(0.12s 페이드 뒤 제거, 탭~제거 ≤500ms) · 홈 표시",
           skip_ms <= 500 and sk["splash"] is False and sk["route"] == "home" and sk["session"] == "1" and sk["done"] is True,
           {"skip_ms": round(skip_ms), **sk})
        ctx2.close()

        # ------------------------------------------------------------ 5) 키(Esc) 즉시 스킵(새 세션)
        ctx3, logs3 = build_ctx(browser, live)
        page3 = ctx3.new_page()
        wire(page3, logs3)
        page3.goto(base, wait_until="domcontentloaded", timeout=45000)
        page3.wait_for_selector("#splash", timeout=3000)
        page3.wait_for_timeout(100)
        t_key = time.monotonic()
        page3.keyboard.press("Escape")
        page3.wait_for_function("() => !document.getElementById('splash')", timeout=2000)
        key_ms = (time.monotonic() - t_key) * 1000
        ok("브라우저: 새 세션 + Esc 키 → 즉시 스킵(≤500ms) · 콘솔 오류 0",
           key_ms <= 500 and not logs3["console"] and not logs3["pageerror"], {"key_ms": round(key_ms)})
        ctx3.close()

        # ------------------------------------------------------------ 6) prefers-reduced-motion: reduce
        ctx4, logs4 = build_ctx(browser, live, reduced="reduce")
        page4 = ctx4.new_page()
        wire(page4, logs4)
        page4.goto(base, wait_until="commit", timeout=45000)
        rm = None
        for _ in range(400):
            try:
                rm = page4.evaluate("""() => { const s = document.getElementById('splash'); if (!s) return null;
                  const m = document.querySelector('.splashMark'); if (!m) return null;
                  return { anim: getComputedStyle(m).animationName, trans: getComputedStyle(s).transitionDuration,
                           disp: getComputedStyle(s).display, out: s.classList.contains('is-out') }; }""")
            except Exception:  # noqa: BLE001
                rm = None
            if rm and not rm["out"] and rm["disp"] == "flex":
                break
            time.sleep(0.012)
        ok("브라우저(reduced-motion: reduce): 움직임 0 — 마크 animation none · 오버레이 transition 0s · 정지 화면 표시",
           bool(rm) and rm["anim"] == "none" and rm["trans"] == "0s" and rm["disp"] == "flex", rm)
        page4.wait_for_function("() => !document.getElementById('splash')", timeout=4000)
        rm2 = page4.evaluate("() => ({ t0: window.__splashT0, outAt: window.__splashOutAt, goneAt: window.__splashGoneAt, route: state.route, errs: (window.__errs || []).slice(0, 3) })")
        rm_hold = (rm2["outAt"] - rm2["t0"]) if rm2["outAt"] and rm2["t0"] else None
        ok("브라우저(reduced-motion: reduce): 약 0.95초 정지 화면 뒤 즉시 닫힘(페이드 없음: goneAt-outAt ≤ 60ms) · 홈 표시",
           rm_hold is not None and 800 <= rm_hold <= 1200 and (rm2["goneAt"] - rm2["outAt"]) <= 60
           and rm2["route"] == "home" and not rm2["errs"],
           {"hold": round(rm_hold, 1) if rm_hold else None, "close": round(rm2["goneAt"] - rm2["outAt"], 1) if rm2["goneAt"] else None})
        ctx4.close()

        # ------------------------------------------------------------ 7) 다크 모드 — 같은 브랜드 다크 톤
        ctx5, logs5 = build_ctx(browser, live, scheme="dark", theme="auto")
        page5 = ctx5.new_page()
        wire(page5, logs5)
        page5.goto(base, wait_until="domcontentloaded", timeout=45000)
        try:
            page5.wait_for_function("() => { const e = document.querySelector('.splashSlogan'); return !e || parseFloat(getComputedStyle(e).opacity) >= 0.9; }", timeout=1500)
        except Exception:  # noqa: BLE001
            pass
        dk = page5.evaluate("""() => { const s = document.getElementById('splash'); if (!s) return null;
          return { theme: document.documentElement.getAttribute('data-theme'), bg: getComputedStyle(s).backgroundColor }; }""")
        page5.screenshot(path=os.path.join(DOWN, "splash_open_dark_390x844@3x.png"))
        ok("브라우저(밤 모드): 다크 테마에서도 같은 브랜드 다크 스플래시(#0B0F14) — 색·구도 동일 · 콘솔 오류 0",
           bool(dk) and dk["theme"] == "dark" and dk["bg"] == "rgb(11, 15, 20)" and not logs5["console"] and not logs5["pageerror"],
           dk)
        page5.wait_for_function("() => !document.getElementById('splash')", timeout=5000)
        ctx5.close()

        browser.close()
    if httpd:
        httpd.shutdown()
    out.update({"logs": logs, "shots": {"open": SHOT_OPEN, "after": SHOT_AFTER}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="https://davidok7.github.io/juchagak/")
    a = ap.parse_args()
    if not a.live:
        static_checks()
    out = run(a.live, a.url)
    json.dump(out, open(os.path.join(DOWN, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(results, open(os.path.join(DOWN, "checks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {'LIVE' if a.live else 'LOCAL'}: {len(results) - len(fail)}/{len(results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
