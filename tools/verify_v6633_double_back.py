#!/usr/bin/env python3
"""주차각 v6.6.34 검증 — 홈 뒤로가기 토스트(2.5초 종료 창) · 차단 모달 제거 (2027-01-01)

배민·네이버·티맵·카카오T 식 「뒤로가기 한 번 더 → 종료」 UX
  · 홈에서 뒤로가기 1회: '앱을 닫을까요?' 모달 대신 비차단 토스트
    「뒤로가기를 한 번 더 누르면 종료됩니다」 + 홈 가드 해제(exitReleased) → 기준 칸(i:0)
  · 2.5초 안의 2번째 뒤로가기: 가로채지 않고 OS/브라우저가 앱 종료(또는 이전 페이지로 이탈)
  · 2.5초가 지나면(홈·오버레이 없음·문서 활성 상태일 때만) 홈 가드를 자동 재무장
  · 모달·바텀시트·드로어·메뉴는 뒤로가기로 그것만 닫힘(종료 토스트 없음) · 하위 화면은 홈으로
  · 홈→지도→홈 처럼 내부 칸이 남아 있으면 기준 칸(i:0)으로 접어 2번째 뒤로가기가 #/map 을 다시 열지 않음

확인 항목
  · 정적: 버전·캐시 6.6.34 일괄 · 차단 모달 잔재 0 · 새 토스트/종료 창 코드 · CSS 불투명 토스트 · node --check
  · 실브라우저(로컬, 외부 요청 스텁 격리):
      [T1/T2] 390×844 · 360×780: 뒤로가기 1회 → 모달 0 · 토스트 문구/대비/위치 · 홈 유지 ·
              2.5초 뒤 자동 재무장(hg=guard) → 다시 뒤로가기 → 토스트 재등장 · 캡처
      [T3]    이전 페이지(외부) → 앱 → 뒤로가기 1회 → 2회(2.5초 안) → 이전 페이지로 이탈(내부 #/map 안 거침)
              (a) 바로  (b) 홈→지도→홈 경유
      [T4]    홈→지도→홈 → 뒤로가기 1회 → 홈에 토스트(지도 아님) · 내부 칸 접힘(i:0) · 재무장 뒤 다시 토스트
      [T5]    정보 시트·내비 안내 모달·메뉴·드로어 열고 뒤로가기 → 그것만 닫힘 · 종료 토스트 0 · 홈 가드 유지
      [T6]    딥링크(?v=olpark) 진입(기준 칸 i:0 = #/map) → 홈 → 뒤로가기 1회 → 기준 칸을 홈으로 접고 토스트 · 지도 안 열림 · 재무장
      [T7]    종료 창(2.5초) 안에 ⓘ 시트를 열고 뒤로가기 → 시트만 닫힘 · 창 마감 뒤 가드 재무장
  · [--live] 실배포 390×844: v6.6.34 · 뒤로가기 토스트 · 재무장 · 재등장 · 캡처

실행
  python3 tools/verify_v6633_double_back.py
  python3 tools/verify_v6633_double_back.py --live --url https://davidok7.github.io/juchagak/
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
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))
DOWN = os.path.join(WS, "downloads", "juchagak_v6633_double_back")
PORT = 8198
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"
TOAST_MSG = "뒤로가기를 한 번 더 누르면 종료됩니다"
EXTERNAL_PATH = "/external.html"
EXTERNAL_BODY = ("<!doctype html><html lang='ko'><head><meta charset='utf-8'><title>EXTERNAL PREV</title></head>"
                 "<body><h1 id='ext'>EXTERNAL_PREV_PAGE</h1></body></html>")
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

    def do_GET(self):  # noqa: N802
        if self.path.split("?")[0] == EXTERNAL_PATH:
            body = EXTERNAL_BODY.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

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


INIT_JS = """try {
  localStorage.setItem('juchagak.intro.v1', '2026-12-20');
  sessionStorage.setItem('juchagak.splash.v1', '1');
} catch (e) {}
window.__modalSeen = false;
window.__navLog = [];
/* v6.6.34 — 제스처(user activation) 없는 pushState 계측 */
window.__psLog = [];
(function () {
  try {
    const ps = History.prototype.pushState;
    History.prototype.pushState = function (st) {
      try {
        window.__psLog.push({
          active: navigator.userActivation ? navigator.userActivation.isActive : null,
          has: navigator.userActivation ? navigator.userActivation.hasBeenActive : null,
          hg: st && st.hg ? st.hg : null, key: st && st.key ? st.key : null
        });
      } catch (e) {}
      return ps.apply(this, arguments);
    };
  } catch (e) {}
})();
try {
  window.addEventListener('hashchange', () => window.__navLog.push(location.hash));
  document.addEventListener('DOMContentLoaded', () => {
    try {
      new MutationObserver(() => { if (document.querySelector('#modalWrap')) window.__modalSeen = true; })
        .observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) {}
  });
} catch (e) {}
"""


def make_ctx(browser, width=390, height=844, live=False, dark=False):
    kw = dict(viewport={"width": width, "height": height}, device_scale_factor=2,
              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
              timezone_id="Asia/Seoul", color_scheme="dark" if dark else "light")
    ctx = browser.new_context(**kw)
    ctx.add_init_script(INIT_JS)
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
        ctx.route(re.compile(r"https://.*basemaps\.cartocdn\.com/.*"), lambda r: r.abort())
        ctx.route(re.compile(r"https://tile\.openstreetmap\.org/.*"), lambda r: r.abort())
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)[:200]))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:160])) if r.status >= 400 else None)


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


def static_checks():
    def read(f):
        p = os.path.join(ROOT, f)
        return open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    idx, appjs, sw, man, css = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest"), read("style.css")
    pr, tr, an, legal = read("privacy.html"), read("terms.html"), read("analytics.js"), read("legal.js")

    ok("정적: 버전·캐시 6.6.35 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
       all(s in idx for s in ("style.css?v=6.6.35", "legal.js?v=6.6.35", "analytics.js?v=6.6.35", "app.js?v=6.6.35",
                              "sw.js?v=6.6.35", "manifest.webmanifest?v=6.6.35"))
       and "const VERSION = 'juchagak-6.6.35';" in sw and '"version": "6.6.35"' in man
       and "const VERSION = 'v6.6.35';" in appjs and "PRODID:-//juchagak//v6.6.35//KO" in appjs)
    ok("정적: privacy.html·terms.html legal.js?v=6.6.35 · 시행일 2026-12-30 그대로",
       "legal.js?v=6.6.35" in pr and "legal.js?v=6.6.35" in tr
       and "개정 공고 2026-12-30 · 시행일 2026-12-30" in pr and "개정 공고 2026-12-30 · 시행일 2026-12-30" in tr)
    ok("정적: analytics.js·법적 고지 시행일·후기 배너 가드 무변경 (GA4 G-CG581YNZ52 · announced/updated 2026-12-30 · REVIEW_EVENT_ENABLED=false)",
       "var GA4_MEASUREMENT_ID = 'G-CG581YNZ52';" in an
       and "window.gtag('set', 'send_page_view', false);" in an
       and "var announced = '2026-12-30';" in legal and "var updated = '2026-12-30';" in legal
       and "const REVIEW_EVENT_ENABLED = false;" in appjs)
    ok("정적: 차단형 종료 모달 잔재 0 — openExitConfirm·closeExitAndLeave·finishExitReleased·EXIT_RELEASED_MSG·exit-yes/exit-no·leavingApp·exitAttempt·옛 문구 0건",
       all(x not in appjs for x in ("openExitConfirm", "closeExitAndLeave", "finishExitReleased", "EXIT_RELEASED_MSG",
                                     'data-mact="exit-yes"', 'data-mact="exit-no"', "leavingApp", "exitAttempt",
                                     "앱을 닫을까요", "네, 닫아 주세요", "아니요, 계속 보기")))
    ok("정적: 새 비차단 토스트 — EXIT_TOAST_MSG='뒤로가기를 한 번 더 누르면 종료됩니다' · EXIT_WINDOW_MS=2500 · beginExitWindow/maybeRearmHomeGuard/cancelExitWindow/collapseHistoryToBase · toast(msg, ms)",
       "const EXIT_TOAST_MSG = '뒤로가기를 한 번 더 누르면 종료됩니다';" in appjs
       and "const EXIT_WINDOW_MS = 2500;" in appjs
       and "function beginExitWindow()" in appjs and "function maybeRearmHomeGuard()" in appjs
       and "function cancelExitWindow()" in appjs and "function collapseHistoryToBase()" in appjs
       and "function toast(msg, ms)" in appjs
       and "toast(EXIT_TOAST_MSG, EXIT_WINDOW_MS + 150);" in appjs)
    ok("정적: 가드 해제·재무장 — maybeArmHomeGuard 의 exitReleased 차단 · 재무장은 홈·오버레이 없음·visible 일 때만 · 2번째 뒤로가기는 exitReleased 로 통과 · onRoute 의 cancelExitWindow",
       "if (exitReleased) return;   /* v6.6.34 — 종료 창 동안에는 가드를 다시 걸지 않음" in appjs
       and "if (state.route !== 'home' || overlayStack.length) return;" in appjs
       and "document.visibilityState !== 'visible'" in appjs
       and "if (exitReleased) return;      /* v6.6.33 — 종료 창 안의 2번째 뒤로가기는" in appjs
       and "if (state.route === 'home' && history.state.hg !== 'guard') {" in appjs
       and appjs.count("cancelExitWindow();") >= 2)
    ok("정적: 접기(collapse) 안전장치 — exitNormalizing popstate 처리 · hashchange 1회 무시(exitSuppressRoute) · replaceState({hg:'route',i:0},'#/home') · 토스트 겹침 제거",
       "if (exitNormalizing) {" in appjs and "if (hashChanged) exitSuppressRoute = true;" in appjs
       and "history.replaceState({ hg: 'route', i: 0 }, '', '#/home')" in appjs
       and "if (exitSuppressRoute) {" in appjs
       and "$$('.toast').forEach((old) => old.remove());" in appjs
       and "t.setAttribute('role', 'status');" in appjs)
    ok("정적: CSS — 토스트 불투명 다크 슬레이트(#0d1b2a)+흰 글씨 · 13px · 이전 반투명(rgba(13,27,42,.86)/.93) 0건 · 다크도 불투명(#16202e)",
       "background:#0d1b2a;" in css and "color:#fff;" in css and "font-size:13px" in css
       and "rgba(13,27,42,.86)" not in css and "rgba(13,27,42,.93)" not in css
       and "background:#16202e" in css)
    ok("정적: v6.6.34 제스처 가드 — armHomeGuardFromGesture(pointerup/touchend/click/keydown 캡처) · gestureActivationActive(제스처 5초 창 && userActivation.isActive && !backFwdSinceGesture) · maybeRearmHomeGuard 에 pushHomeGuard 없음",
       "function armHomeGuardFromGesture(ev)" in appjs
       and "['pointerup', 'touchend', 'click', 'keydown'].forEach((ev) => window.addEventListener(ev, armHomeGuardFromGesture, { capture: true, passive: true }));" in appjs
       and "function gestureActivationActive()" in appjs
       and "const GESTURE_ACTIVE_MS = 5000;" in appjs
       and "if (performance.now() - gestureAt >= GESTURE_ACTIVE_MS) return false;" in appjs
       and "if (ua && !ua.isActive) return false;" in appjs
       and "return !backFwdSinceGesture;" in appjs
       and "if (ev && ev.isTrusted === false) return;" in appjs
       and re.search(r"function maybeRearmHomeGuard\(\) \{.*?\n\}", appjs, re.S).group(0).count("pushHomeGuard();") == 0
       and re.search(r"function maybeArmHomeGuard\(\) \{.*?\n\}", appjs, re.S).group(0).count("gestureActivationActive()") == 1
       and "if (hi != null) { docIdx = hi; backFwdSinceGesture = true; }" in appjs)
    ok("정적: v6.6.34 자동 오픈 오버레이는 히스토리 칸을 쌓지 않음(nohist) — historyPushOverlay 의 gestureActivationActive 가드 · historyPopOverlay/historyReplaceOverlay 의 nohist 처리",
       "if (!gestureActivationActive()) { overlayStack.push({ key: key, id: id, nohist: true }); return; }" in appjs
       and "if (top.nohist) return true;" in appjs
       and "if (rec.nohist) { maybeArmHomeGuard(); return; }" in appjs)

    node = os.environ.get("NODE") or shutil_which("node")
    if node:
        for f in ("app.js", "sw.js", "legal.js", "analytics.js"):
            r = subprocess.run([node, "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
            if r.returncode != 0:
                ok("정적: node --check " + f, False, r.stderr.strip()[:200])
                return
        ok("정적: JS 문법(node --check) app.js·legal.js·sw.js·analytics.js", True)


SNAP_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const t = q('.toast');
  const cs = t ? getComputedStyle(t) : null;
  const r = t ? t.getBoundingClientRect() : null;
  const m = q('#modalWrap');
  const sw = q('#sheetWrap'), dr = q('#drawer'), mn = q('#menuWrap');
  const view = q('#view');
  return {
    hash: location.hash, route: (typeof state !== 'undefined') ? state.route : null,
    ver: (typeof VERSION !== 'undefined') ? VERSION : null,
    exitReleased: (typeof exitReleased !== 'undefined') ? exitReleased : null,
    exitWindowMs: (typeof EXIT_WINDOW_MS !== 'undefined') ? EXIT_WINDOW_MS : null,
    docIdx: (typeof docIdx !== 'undefined') ? docIdx : null,
    overlayLen: (typeof overlayStack !== 'undefined') ? overlayStack.length : null,
    hg: history.state ? history.state.hg : null,
    hi: history.state ? history.state.i : null,
    modal: !!(m && m.querySelector('.modalBox')),
    modalText: m ? (m.innerText || '').replace(/\s+/g, ' ').slice(0, 120) : '',
    sheetOpen: !!(sw && !sw.hidden),
    drawerOpen: !!(dr && !dr.hidden),
    menuOpen: !!(mn && !mn.hidden),
    toast: t ? (t.innerText || '').replace(/\s+/g, ' ').trim() : null,
    toastOn: t ? t.classList.contains('on') : false,
    toastRole: t ? t.getAttribute('role') : null,
    toastBg: cs ? cs.backgroundColor : null,
    toastColor: cs ? cs.color : null,
    toastOpacity: cs ? parseFloat(cs.opacity) : null,
    toastZ: cs ? parseInt(cs.zIndex || '0', 10) : null,
    toastBox: r ? {t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right),
      w: Math.round(r.width), h: Math.round(r.height)} : null,
    toastSw: t ? t.scrollWidth : null, toastCw: t ? t.clientWidth : null,
    toastSh: t ? t.scrollHeight : null, toastCh: t ? t.clientHeight : null,
    vw: innerWidth, vh: innerHeight,
    docSw: document.documentElement.scrollWidth, docCw: document.documentElement.clientWidth,
    modalSeen: !!window.__modalSeen,
    homeShown: !!q('.heroCard') && !q('.mapPage'),
    mapShown: !!q('.mapPage') && !!q('.mapStage'),
    scripts: Array.from(document.scripts).map((s) => s.getAttribute('src') || '').filter(Boolean),
    navs: (window.__navLog || []).slice(-8),
    psLog: (window.__psLog || []).slice(-60),
    psBad: (window.__psLog || []).filter((x) => x.active === false).length,
    psN: (window.__psLog || []).length,
  };
}"""


def snap(page):
    return page.evaluate(SNAP_JS)


def back(page):
    """하드웨어/브라우저 뒤로가기 — history.back() (Playwright 페이지 내 evaluate 로 비동기 실행)."""
    page.evaluate("() => { setTimeout(() => history.back(), 0); }")


def boot_page(ctx, url, logs):
    page = ctx.new_page()
    wire(page, logs)
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=25000)
    page.wait_for_timeout(1200)
    return page


def neutral_point(page):
    return page.evaluate("""() => {
      const vw = innerWidth, vh = innerHeight;
      for (let y = 150; y < vh - 120; y += 12) for (let x = 24; x < vw - 24; x += 24) {
        const el = document.elementFromPoint(x, y);
        if (!el) continue;
        if (el.closest('button,a,input,select,textarea,[data-act],[data-tab],[data-mact],[data-mclose],[role=button],#tabbar')) continue;
        if (el.closest('#modalWrap,#sheetWrap,#drawer,#menuWrap')) continue;
        return {x, y};
      }
      return null;
    }""")


def tap_neutral(page):
    """v6.6.34 — 진짜 사용자 제스처(터치). 홈 가드는 이 제스처 안에서만 장전됩니다."""
    pt = neutral_point(page)
    if not pt:
        raise RuntimeError("neutral point not found")
    page.touchscreen.tap(pt["x"], pt["y"])
    page.wait_for_timeout(250)
    return pt


def parse_rgb(s):
    m = re.match(r"rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)", s or "")
    if not m:
        return None
    a = float(m.group(4)) if m.group(4) is not None else 1.0
    return float(m.group(1)), float(m.group(2)), float(m.group(3)), a


def rel_lum(r, g, b):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(fg, bg):
    l1, l2 = rel_lum(*fg[:3]), rel_lum(*bg[:3])
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def toast_style_ok(s, pfx):
    bg = parse_rgb(s["toastBg"])
    fg = parse_rgb(s["toastColor"])
    ratio = contrast(fg, bg) if (bg and fg) else 0
    opaque = bool(bg and bg[3] >= 0.999)
    ok(pfx + " 토스트 가독성 — 불투명 다크 배경(알파 1) · 흰 글씨 · 명도 대비 %.1f:1(≥10) · z-index 130" % ratio,
       opaque and bool(fg and min(fg[:3]) >= 240) and ratio >= 10 and s["toastZ"] == 130,
       {"bg": s["toastBg"], "fg": s["toastColor"], "a": bg[3] if bg else None, "ratio": round(ratio, 1), "z": s["toastZ"]})


def toast_fit_ok(s, pfx):
    b = s["toastBox"] or {}
    ok(pfx + " 토스트 배치 — 화면 안 · 한 줄(높이 ≤ 48px) · 가로 넘침 0 · 잘림 0",
       bool(b) and b["l"] >= 0 and b["r"] <= s["vw"] and b["t"] >= 0 and b["b"] <= s["vh"]
       and b["h"] <= 48 and s["toastSw"] <= s["toastCw"] + 1 and s["toastSh"] <= s["toastCh"] + 1
       and s["docSw"] <= s["docCw"],
       {"box": b, "sw": s["toastSw"], "cw": s["toastCw"], "sh": s["toastSh"], "ch": s["toastCh"], "vw": s["vw"]})


def test_home_back_toast(browser, base, w, h, shot_name, live=False):
    tag = "LIVE" if live else "로컬"
    pfx = f"[{tag} {w}×{h}]"
    ctx, logs = make_ctx(browser, width=w, height=h, live=live)
    page = boot_page(ctx, base, logs)
    s0 = snap(page)
    ok(pfx + " [T1] 시작 — 홈 · 부팅 직후 가드 없음(hg≠guard · 제스처 없는 pushState 0) · 토스트/모달 없음 · EXIT_WINDOW_MS 2500 · 버전 v6.6.35",
       s0["route"] == "home" and s0["hg"] != "guard" and s0["modal"] is False and s0["toast"] is None
       and s0["exitWindowMs"] == 2500 and s0["ver"] == "v6.6.35" and s0["psBad"] == 0 and s0["psN"] == 0,
       {"hg": s0["hg"], "hi": s0["hi"], "ver": s0["ver"], "psBad": s0["psBad"], "psN": s0["psN"], "psLog": s0["psLog"][:4]})
    pt = tap_neutral(page)
    s0b = snap(page)
    ok(pfx + " [T1] 첫 터치(진짜 사용자 제스처) → 홈 가드 장전(hg=guard · i=1 · activation 있는 pushState)",
       s0b["hg"] == "guard" and s0b["hi"] == 1 and s0b["psBad"] == 0 and s0b["psN"] == 1,
       {"pt": pt, "hg": s0b["hg"], "hi": s0b["hi"], "psLog": s0b["psLog"]})

    back(page)
    page.wait_for_timeout(420)
    s1 = snap(page)
    ok(pfx + " [T1] 뒤로가기 1회 → 차단 모달 없음(앱을 닫을까요? 0 · modalWrap 생성 기록 0) · 홈 유지(#/home) · 가드 해제(exitReleased)",
       s1["modal"] is False and not s1["modalSeen"] and "앱을 닫을까요" not in (s1["modalText"] or "")
       and s1["hash"] == "#/home" and s1["route"] == "home" and s1["exitReleased"] is True
       and s1["homeShown"], {"modal": s1["modal"], "modalSeen": s1["modalSeen"], "exitReleased": s1["exitReleased"]})
    ok(pfx + " [T1] 비차단 토스트 「뒤로가기를 한 번 더 누르면 종료됩니다」 표시 중(on · opacity 1 · role=status)",
       s1["toast"] == TOAST_MSG and s1["toastOn"] is True and (s1["toastOpacity"] or 0) >= 0.9
       and s1["toastRole"] == "status", {"toast": s1["toast"], "on": s1["toastOn"], "op": s1["toastOpacity"], "role": s1["toastRole"]})
    toast_style_ok(s1, pfx + " [T1]")
    toast_fit_ok(s1, pfx + " [T1]")
    shot = os.path.join(DOWN, shot_name)
    page.screenshot(path=shot)

    page.wait_for_timeout(1100)   # 뒤로가기 후 약 1.5초 — 토스트 유지
    s1b = snap(page)
    ok(pfx + " [T1] 1.5초 시점 — 토스트 여전히 표시(2.5초 창 안) · 홈 유지",
       s1b["toast"] == TOAST_MSG and s1b["toastOn"] is True and s1b["route"] == "home" and not s1b["modalSeen"],
       {"toast": s1b["toast"], "on": s1b["toastOn"]})

    page.wait_for_timeout(1800)   # 뒤로가기 후 약 3.3초
    s2 = snap(page)
    ok(pfx + " [T2] 2.5초 경과 → 타이머는 pushState 하지 않음(hg≠guard · i=0 · 제스처 없는 pushState 0 · exitReleased=false · 토스트 사라짐 · 모달 0 · 홈 유지)",
       s2["hg"] != "guard" and s2["hi"] == 0 and s2["exitReleased"] is False and s2["toast"] is None
       and s2["psBad"] == 0 and not s2["modalSeen"] and s2["route"] == "home" and s2["homeShown"],
       {"hg": s2["hg"], "hi": s2["hi"], "exitReleased": s2["exitReleased"], "toast": s2["toast"], "psBad": s2["psBad"], "psN": s2["psN"]})
    tap_neutral(page)
    s2b = snap(page)
    ok(pfx + " [T2] 만료 뒤 다음 터치(제스처) → 홈 가드 재장전(hg=guard · 제스처 없는 pushState 0)",
       s2b["hg"] == "guard" and s2b["psBad"] == 0, {"hg": s2b["hg"], "hi": s2b["hi"], "psLog": s2b["psLog"][-2:]})

    back(page)
    page.wait_for_timeout(420)
    s3 = snap(page)
    ok(pfx + " [T2] 재장전 뒤 뒤로가기 1회 → 모달 없이 토스트 재등장 · 홈 유지(앱 즉시 종료 아님)",
       s3["toast"] == TOAST_MSG and s3["toastOn"] is True and s3["exitReleased"] is True
       and s3["route"] == "home" and s3["hash"] == "#/home" and not s3["modalSeen"],
       {"toast": s3["toast"], "exitReleased": s3["exitReleased"], "route": s3["route"]})
    if live:
        page.screenshot(path=os.path.join(DOWN, "live_390x844_exit_toast_2nd.png"))
    page.wait_for_timeout(2900)
    ok(pfx + " [공통] 콘솔 오류·페이지 예외 0 (뒤로가기 흐름 전체)",
       not logs["pageerror"] and not logs["console"], {"pageerror": logs["pageerror"][:2], "console": logs["console"][:2]})
    ctx.close()


def test_map_home(browser, base):
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = boot_page(ctx, base, logs)
    page.click('#tabbar .tab[data-tab="map"]')
    page.wait_for_timeout(750)
    sm = snap(page)
    ok("[T4] 홈→지도 탭 → #/map 지도 화면", sm["route"] == "map" and sm["hash"] == "#/map", {"route": sm["route"], "hg": sm["hg"], "hi": sm["hi"]})
    page.evaluate("() => { go('home'); }")
    page.wait_for_timeout(750)
    s0 = snap(page)
    ok("[T4] 지도→홈(#/home) → 홈 · 가드 장전(직전 탭 제스처의 activation 이 살아 있음 · 제스처 없는 pushState 0)", s0["route"] == "home" and s0["hg"] == "guard" and s0["homeShown"] and s0["psBad"] == 0,
       {"route": s0["route"], "hg": s0["hg"], "hi": s0["hi"], "psBad": s0["psBad"]})

    back(page)
    page.wait_for_timeout(650)
    s1 = snap(page)
    ok("[T4] 홈→지도→홈 뒤 뒤로가기 1회 → 지도가 아니라 홈에 토스트 · 모달 없음 · exitReleased",
       s1["toast"] == TOAST_MSG and s1["route"] == "home" and s1["hash"] == "#/home"
       and s1["homeShown"] and not s1["mapShown"] and not s1["modalSeen"] and s1["exitReleased"] is True,
       {"toast": s1["toast"], "route": s1["route"], "hash": s1["hash"], "home": s1["homeShown"], "map": s1["mapShown"]})
    ok("[T4] 종료 창이 내부 칸(지도 등)을 기준 칸(i:0)으로 접음 — docIdx 0 · history.state.i 0 · 모달 기록 0",
       s1["docIdx"] == 0 and s1["hi"] == 0 and not s1["modalSeen"],
       {"docIdx": s1["docIdx"], "hi": s1["hi"]})
    toast_fit_ok(s1, "[T4]")

    page.wait_for_timeout(2700)   # 뒤로가기 후 약 3.35초
    s2 = snap(page)
    ok("[T4] 2.5초 경과 → 타이머는 pushState 하지 않음(hg≠guard · i=0 · 제스처 없는 pushState 0 · exitReleased=false)",
       s2["hg"] != "guard" and s2["hi"] == 0 and s2["exitReleased"] is False and s2["psBad"] == 0 and s2["route"] == "home",
       {"hg": s2["hg"], "hi": s2["hi"], "exitReleased": s2["exitReleased"], "psBad": s2["psBad"]})
    tap_neutral(page)
    s2b = snap(page)
    ok("[T4] 만료 뒤 터치(제스처) → 기준 칸 위에 가드 재장전(hg=guard · i=1)", s2b["hg"] == "guard" and s2b["hi"] == 1,
       {"hg": s2b["hg"], "hi": s2b["hi"]})
    back(page)
    page.wait_for_timeout(450)
    s3 = snap(page)
    ok("[T4] 재장전 뒤 다시 뒤로가기 → 토스트 재등장 · 여전히 홈(지도 아님)",
       s3["toast"] == TOAST_MSG and s3["route"] == "home" and not s3["mapShown"] and s3["exitReleased"] is True,
       {"toast": s3["toast"], "route": s3["route"], "map": s3["mapShown"]})
    ok("[T4] 페이지 예외 0", not logs["pageerror"], logs["pageerror"][:2])
    page.wait_for_timeout(2900)
    ctx.close()


def test_edge_cases(browser, base):
    # [T6] 딥링크 진입(기준 칸 i:0 이 #/map) → 홈 → 터치로 가드 장전 → 뒤로가기 1회 → 기준 칸을 홈으로 접고 토스트 · 만료 뒤 터치 재장전
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = boot_page(ctx, base + "?v=olpark", logs)
    s0 = snap(page)
    ok("[T6] 딥링크(?v=olpark) 진입 → 기준 칸(i:0)이 #/map 지도 화면 · 부팅 가드 없음",
       s0["route"] == "map" and s0["hash"] == "#/map" and s0["hi"] == 0 and s0["mapShown"] and s0["hg"] != "guard",
       {"route": s0["route"], "hash": s0["hash"], "hi": s0["hi"], "hg": s0["hg"]})
    page.evaluate("() => { go('home'); }")
    page.wait_for_timeout(750)
    s1 = snap(page)
    ok("[T6] 홈으로 이동(제스처 없음) → 가드를 제스처 없이 쌓지 않음(hg≠guard · 제스처 없는 pushState 0)",
       s1["route"] == "home" and s1["hg"] != "guard" and s1["homeShown"] and s1["psBad"] == 0,
       {"route": s1["route"], "hg": s1["hg"], "hi": s1["hi"], "psBad": s1["psBad"]})
    tap_neutral(page)
    s1b = snap(page)
    ok("[T6] 홈에서 터치(제스처) → 가드 장전(hg=guard)", s1b["hg"] == "guard", {"hg": s1b["hg"], "hi": s1b["hi"]})
    back(page)
    page.wait_for_timeout(650)
    s2 = snap(page)
    ok("[T6] 딥링크 기준 칸 위에서 뒤로가기 1회 → 홈에 토스트 · 지도로 안 돌아감 · 기준 칸 i:0 · URL #/home · 모달 0",
       s2["toast"] == TOAST_MSG and s2["toastOn"] is True and s2["route"] == "home" and s2["hash"] == "#/home"
       and not s2["mapShown"] and s2["homeShown"] and s2["hi"] == 0 and s2["docIdx"] == 0
       and s2["exitReleased"] is True and not s2["modalSeen"],
       {"toast": s2["toast"], "route": s2["route"], "hash": s2["hash"], "hi": s2["hi"], "map": s2["mapShown"]})
    page.wait_for_timeout(2700)
    s3 = snap(page)
    ok("[T6] 2.5초 뒤 타이머는 pushState 하지 않음(hg≠guard · i=0 · exitReleased=false) · 해시 이동 기록에 지도 없음(#/map 0)",
       s3["hg"] != "guard" and s3["hi"] == 0 and s3["exitReleased"] is False and s3["psBad"] == 0 and s3["route"] == "home"
       and all(h != "#/map" for h in s3["navs"]),
       {"hg": s3["hg"], "hi": s3["hi"], "navs": s3["navs"]})
    tap_neutral(page)
    s3b = snap(page)
    ok("[T6] 만료 뒤 터치 → 가드 재장전(hg=guard · i=1)", s3b["hg"] == "guard" and s3b["hi"] == 1, {"hg": s3b["hg"], "hi": s3b["hi"]})
    back(page)
    page.wait_for_timeout(500)
    s4 = snap(page)
    ok("[T6] 재장전 뒤 다시 뒤로가기 → 토스트 재등장 · 여전히 홈(지도 아님)",
       s4["toast"] == TOAST_MSG and s4["route"] == "home" and not s4["mapShown"],
       {"toast": s4["toast"], "route": s4["route"]})
    ok("[T6] 페이지 예외 0", not logs["pageerror"], logs["pageerror"][:2])
    page.wait_for_timeout(2900)
    ctx.close()

    # [T7] 종료 창(2.5초) 안에 오버레이를 열고 뒤로가기 → 오버레이만 닫힘 · 창 마감 뒤 가드 유지
    ctx2, logs2 = make_ctx(browser, width=390, height=844)
    page2 = boot_page(ctx2, base, logs2)
    tap_neutral(page2)
    back(page2)
    page2.wait_for_timeout(400)
    sw0 = snap(page2)
    ok("[T7] 터치로 가드 장전 → 뒤로가기 1회 → 종료 창 열림(토스트 · exitReleased)", sw0["toast"] == TOAST_MSG and sw0["exitReleased"] is True,
       {"toast": sw0["toast"], "exitReleased": sw0["exitReleased"]})
    page2.click('#infoBtn')
    page2.wait_for_timeout(400)
    sw1 = snap(page2)
    ok("[T7] 종료 창 안에 ⓘ 시트 열림(터치 제스처 → 종료 대기 취소·가드 재장전 + 오버레이 1칸)", sw1["sheetOpen"] and sw1["overlayLen"] == 1 and sw1["exitReleased"] is False and sw1["hg"] == "overlay",
       {"sheet": sw1["sheetOpen"], "overlay": sw1["overlayLen"], "exitReleased": sw1["exitReleased"], "hg": sw1["hg"]})
    back(page2)
    page2.wait_for_timeout(450)
    sw2 = snap(page2)
    ok("[T7] 창 안의 뒤로가기 → 시트만 닫힘 · 2번째 뒤로가기로 앱 이탈 안 함 · 홈 유지 · 모달 0 · 가드 칸 복귀",
       (not sw2["sheetOpen"]) and sw2["overlayLen"] == 0 and sw2["route"] == "home" and sw2["hash"] == "#/home"
       and not sw2["modalSeen"] and sw2["docIdx"] == 1 and sw2["hg"] == "guard" and sw2["exitReleased"] is False,
       {"sheet": sw2["sheetOpen"], "overlay": sw2["overlayLen"], "route": sw2["route"], "docIdx": sw2["docIdx"], "hg": sw2["hg"]})
    page2.wait_for_timeout(2400)
    sw3 = snap(page2)
    ok("[T7] 창 마감 뒤 홈 가드 유지(hg=guard · exitReleased=false · 토스트 사라짐)",
       sw3["hg"] == "guard" and sw3["exitReleased"] is False and sw3["toast"] is None and sw3["route"] == "home",
       {"hg": sw3["hg"], "hi": sw3["hi"], "exitReleased": sw3["exitReleased"]})
    ok("[T7] 페이지 예외 0", not logs2["pageerror"], logs2["pageerror"][:2])
    ctx2.close()


def test_overlay_back(browser, base):
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = boot_page(ctx, base, logs)

    # ① 정보 시트 (터치/클릭 = 진짜 제스처 → 가드 장전 + 오버레이 칸)
    page.click('#infoBtn')
    page.wait_for_timeout(500)
    so = snap(page)
    ok("[T5] ⓘ 정보 시트 열림 — 오버레이 1칸(hg=overlay) · 가드 장전됨", so["sheetOpen"] and so["overlayLen"] == 1 and so["hg"] == "overlay" and so["psBad"] == 0,
       {"sheet": so["sheetOpen"], "overlay": so["overlayLen"], "hg": so["hg"], "psBad": so["psBad"]})
    back(page)
    page.wait_for_timeout(500)
    sb = snap(page)
    ok("[T5] 시트 열고 뒤로가기 → 시트만 닫힘 · 종료 토스트 0 · 모달 0 · 홈 가드 유지(hg=guard)",
       (not sb["sheetOpen"]) and sb["toast"] is None and sb["route"] == "home" and sb["hg"] == "guard"
       and sb["overlayLen"] == 0 and not sb["modalSeen"],
       {"sheet": sb["sheetOpen"], "toast": sb["toast"], "hg": sb["hg"], "overlay": sb["overlayLen"]})

    # ② 내비 안내 모달 (진짜 클릭 — 합성 .click() 은 activation 이 없어 nohist 가 됨)
    page.evaluate("() => { window.__navTestNoJump = true; }")
    page.locator('.quickNav a.navBtn').first.click()
    page.wait_for_timeout(550)
    sm = snap(page)
    ok("[T5] 내비 안내 모달 열림(진짜 클릭 → 오버레이 칸)", sm["modal"] and "도착 전" in (sm["modalText"] or "") and sm["overlayLen"] == 1 and sm["hg"] == "overlay",
       {"modal": sm["modal"], "txt": (sm["modalText"] or "")[:40], "overlay": sm["overlayLen"], "hg": sm["hg"]})
    back(page)
    page.wait_for_timeout(550)
    smb = snap(page)
    ok("[T5] 모달 열고 뒤로가기 → 모달만 닫힘 · 종료 토스트 0 · 홈 가드 유지(hg=guard)",
       (not smb["modal"]) and smb["toast"] is None and smb["route"] == "home" and smb["hg"] == "guard"
       and smb["overlayLen"] == 0,
       {"modal": smb["modal"], "toast": smb["toast"], "hg": smb["hg"], "overlay": smb["overlayLen"]})

    # ③ ≡ 메뉴
    page.click('#menuBtn')
    page.wait_for_timeout(500)
    sn = snap(page)
    ok("[T5] ≡ 메뉴 열림", sn["menuOpen"] and sn["overlayLen"] == 1, {"menu": sn["menuOpen"], "overlay": sn["overlayLen"]})
    back(page)
    page.wait_for_timeout(500)
    snb = snap(page)
    ok("[T5] 메뉴 열고 뒤로가기 → 메뉴만 닫힘 · 종료 토스트 0 · 홈 가드 유지(hg=guard)",
       (not snb["menuOpen"]) and snb["toast"] is None and snb["route"] == "home" and snb["hg"] == "guard"
       and snb["overlayLen"] == 0,
       {"menu": snb["menuOpen"], "toast": snb["toast"], "hg": snb["hg"]})

    # ④ 지역·종류 드로어 (진짜 클릭)
    page.locator('[data-act="drawer"]').first.click()
    page.wait_for_timeout(500)
    sd = snap(page)
    ok("[T5] 지역·종류 드로어 열림(진짜 클릭 → 오버레이 칸)", sd["drawerOpen"] and sd["overlayLen"] == 1 and sd["hg"] == "overlay",
       {"drawer": sd["drawerOpen"], "overlay": sd["overlayLen"], "hg": sd["hg"]})
    back(page)
    page.wait_for_timeout(500)
    sdb = snap(page)
    ok("[T5] 드로어 열고 뒤로가기 → 드로어만 닫힘 · 종료 토스트 0 · 홈 가드 유지(hg=guard)",
       (not sdb["drawerOpen"]) and sdb["toast"] is None and sdb["route"] == "home" and sdb["hg"] == "guard"
       and sdb["overlayLen"] == 0,
       {"drawer": sdb["drawerOpen"], "toast": sdb["toast"], "hg": sdb["hg"]})

    # ⑤ 오버레이를 다 닫은 뒤 다시 뒤로가기 → 종료 토스트
    back(page)
    page.wait_for_timeout(450)
    sf = snap(page)
    ok("[T5] 오버레이 닫은 뒤 다시 뒤로가기 → 종료 토스트 정상 등장 · 모달 0",
       sf["toast"] == TOAST_MSG and sf["toastOn"] is True and sf["exitReleased"] is True
       and sf["route"] == "home" and sf["modal"] is False,
       {"toast": sf["toast"], "exitReleased": sf["exitReleased"]})
    ok("[T5] 페이지 예외 0 · 제스처 없는 pushState 0", not logs["pageerror"] and sf["psBad"] == 0,
       {"pageerror": logs["pageerror"][:2], "psBad": sf["psBad"]})
    page.wait_for_timeout(2900)
    ctx.close()


def test_external_exit(browser, base, ext):
    # (a) 외부 페이지 → 앱 홈 → 터치로 가드 장전 → 뒤로 1회 → 2회(2.5초 안) → 외부 페이지로 이탈
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = ctx.new_page()
    wire(page, logs)
    navs = []
    page.on("framenavigated", lambda f: navs.append(f.url))
    page.goto(ext, wait_until="load", timeout=30000)
    ok("[T3a] 외부 이전 페이지 준비(EXTERNAL_PREV_PAGE)", "EXTERNAL_PREV_PAGE" in page.inner_text("body"))
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=25000)
    page.wait_for_timeout(1200)
    s0 = snap(page)
    ok("[T3a] 앱 홈 진입 · 부팅 직후 가드 없음(hg≠guard · 제스처 없는 pushState 0)", s0["route"] == "home" and s0["hg"] != "guard" and s0["psBad"] == 0,
       {"hg": s0["hg"], "hi": s0["hi"], "psBad": s0["psBad"]})
    tap_neutral(page)
    s0b = snap(page)
    ok("[T3a] 터치(제스처)로 가드 1칸 장전", s0b["hg"] == "guard", {"hg": s0b["hg"], "hi": s0b["hi"]})
    n0 = len(navs)
    back(page)
    page.wait_for_timeout(450)
    s1 = snap(page)
    ok("[T3a] 뒤로가기 1회(2.5초 창) → 토스트 · 문서 유지(홈) · exitReleased",
       s1["toast"] == TOAST_MSG and s1["route"] == "home" and s1["hash"] == "#/home" and s1["exitReleased"] is True,
       {"toast": s1["toast"], "url": page.url})
    back(page)   # 2번째 뒤로가기 — 창 안(약 0.6초 경과)
    try:
        page.wait_for_url(re.compile(r"/external\.html$"), timeout=6000)
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(350)
    body = ""
    try:
        body = page.inner_text("body")
    except Exception:  # noqa: BLE001
        pass
    after = navs[n0:]
    ok("[T3a] 2차 뒤로가기(2.5초 안) → 가로채지 않고 이전 페이지로 이탈 · 내부 #/map 안 거침",
       page.url.rstrip("/").endswith("/external.html") and "EXTERNAL_PREV_PAGE" in body
       and not any("#/map" in u for u in after),
       {"url": page.url, "navs": after})
    ctx.close()

    # (b) 외부 페이지 → 앱 홈 → 지도 → 홈 → 뒤로 1회 → 2회(2.5초 안) → 외부 페이지로 이탈(지도 재열림 0)
    ctx2, logs2 = make_ctx(browser, width=390, height=844)
    page2 = ctx2.new_page()
    wire(page2, logs2)
    navs2 = []
    page2.on("framenavigated", lambda f: navs2.append(f.url))
    page2.goto(ext, wait_until="load", timeout=30000)
    page2.goto(base, wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=25000)
    page2.wait_for_timeout(1200)
    page2.click('#tabbar .tab[data-tab="map"]')
    page2.wait_for_timeout(750)
    page2.evaluate("() => { go('home'); }")
    page2.wait_for_timeout(750)
    s0 = snap(page2)
    ok("[T3b] 외부→앱 홈→지도→홈 · 가드 장전(직전 탭 제스처 activation · 제스처 없는 pushState 0)", s0["route"] == "home" and s0["hg"] == "guard" and s0["homeShown"] and s0["psBad"] == 0,
       {"route": s0["route"], "hg": s0["hg"], "hi": s0["hi"], "psBad": s0["psBad"]})
    n0 = len(navs2)
    back(page2)
    page2.wait_for_timeout(650)
    s1 = snap(page2)
    ok("[T3b] 뒤로가기 1회 → 홈에 토스트 · 내부 칸 접힘(i:0) · 지도 아님",
       s1["toast"] == TOAST_MSG and s1["route"] == "home" and s1["hash"] == "#/home"
       and s1["homeShown"] and not s1["mapShown"] and s1["hi"] == 0 and s1["exitReleased"] is True,
       {"toast": s1["toast"], "route": s1["route"], "hi": s1["hi"], "map": s1["mapShown"]})
    back(page2)   # 2번째 뒤로가기 — 창 안(약 0.9초 경과)
    try:
        page2.wait_for_url(re.compile(r"/external\.html$"), timeout=6000)
    except Exception:  # noqa: BLE001
        pass
    page2.wait_for_timeout(350)
    body2 = ""
    try:
        body2 = page2.inner_text("body")
    except Exception:  # noqa: BLE001
        pass
    after2 = navs2[n0:]
    ok("[T3b] 2차 뒤로가기(2.5초 안) → 이전 페이지로 이탈 · #/map 다시 열지 않음",
       page2.url.rstrip("/").endswith("/external.html") and "EXTERNAL_PREV_PAGE" in body2
       and not any("#/map" in u for u in after2),
       {"url": page2.url, "navs": after2})
    ctx2.close()


def test_live(browser, url):
    ctx, logs = make_ctx(browser, width=390, height=844, live=True)
    page = boot_page(ctx, url, logs)
    s0 = snap(page)
    ok("[LIVE 390×844] v6.6.35 실배포 · app.js?v=6.6.35 로드 · 홈 · 부팅 직후 가드 없음(제스처 없는 pushState 0)",
       s0["ver"] == "v6.6.35" and any("app.js?v=6.6.35" in s for s in s0["scripts"])
       and s0["route"] == "home" and s0["hg"] != "guard" and s0["psBad"] == 0,
       {"ver": s0["ver"], "scripts": [s for s in s0["scripts"] if "app.js" in s], "hg": s0["hg"], "psBad": s0["psBad"]})
    tap_neutral(page)
    s0b = snap(page)
    ok("[LIVE 390×844] 첫 터치(제스처) → 홈 가드 장전(hg=guard)", s0b["hg"] == "guard" and s0b["psBad"] == 0,
       {"hg": s0b["hg"], "hi": s0b["hi"]})
    back(page)
    page.wait_for_timeout(450)
    s1 = snap(page)
    ok("[LIVE 390×844] 뒤로가기 1회 → 모달 없음 · 토스트 「뒤로가기를 한 번 더 누르면 종료됩니다」 · 홈 유지",
       s1["modal"] is False and not s1["modalSeen"] and s1["toast"] == TOAST_MSG and s1["toastOn"] is True
       and s1["route"] == "home" and s1["hash"] == "#/home" and s1["exitReleased"] is True,
       {"toast": s1["toast"], "modal": s1["modal"], "route": s1["route"]})
    toast_style_ok(s1, "[LIVE 390×844]")
    toast_fit_ok(s1, "[LIVE 390×844]")
    page.screenshot(path=os.path.join(DOWN, "live_390x844_exit_toast.png"))

    page.wait_for_timeout(2900)
    s2 = snap(page)
    ok("[LIVE 390×844] 2.5초 경과 → 타이머는 pushState 하지 않음(hg≠guard · exitReleased=false · 제스처 없는 pushState 0)",
       s2["hg"] != "guard" and s2["exitReleased"] is False and s2["route"] == "home" and s2["psBad"] == 0,
       {"hg": s2["hg"], "hi": s2["hi"], "exitReleased": s2["exitReleased"], "psBad": s2["psBad"]})
    tap_neutral(page)
    s2b = snap(page)
    ok("[LIVE 390×844] 만료 뒤 터치(제스처) → 홈 가드 재장전(hg=guard)", s2b["hg"] == "guard", {"hg": s2b["hg"]})
    back(page)
    page.wait_for_timeout(450)
    s3 = snap(page)
    ok("[LIVE 390×844] 재장전 뒤 다시 뒤로가기 → 토스트 재등장 · 홈 유지",
       s3["toast"] == TOAST_MSG and s3["toastOn"] is True and s3["route"] == "home" and s3["exitReleased"] is True,
       {"toast": s3["toast"], "route": s3["route"]})
    ok("[LIVE 390×844] 페이지 예외 0", not logs["pageerror"], logs["pageerror"][:2])
    page.wait_for_timeout(2900)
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
    ext = (base.rstrip("/").rsplit("/", 1)[0] + EXTERNAL_PATH) if a.live else f"http://127.0.0.1:{PORT}{EXTERNAL_PATH}"
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)
        if a.live:
            test_live(browser, base)
        else:
            test_home_back_toast(browser, base, 390, 844, "local_390x844_exit_toast.png")
            test_home_back_toast(browser, base, 360, 780, "local_360x780_exit_toast.png")
            test_map_home(browser, base)
            test_edge_cases(browser, base)
            test_overlay_back(browser, base)
            test_external_exit(browser, base, ext)
        browser.close()
    if httpd:
        httpd.shutdown()
    json.dump({"results": results}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {'LIVE' if a.live else 'LOCAL'}: {len(results) - len(fail)}/{len(results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
