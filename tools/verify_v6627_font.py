#!/usr/bin/env python3
"""주차각 v6.6.27 검증 — Pretendard 웹폰트 정식 연결 (로컬 다이나믹 서브셋 · variable)

확인 항목
  · index.html · privacy.html · terms.html — Pretendard Variable @font-face CSS 연결 · style.css/--font 폴백 체인(세리프 폴백 0)
  · 로컬 자산 assets/fonts/pretendard/ (woff2-dynamic-subset 92개 · pretendard-variable.css · LICENSE) 전부 존재·200
  · 브라우저(390×844 @3x): document.fonts 'Pretendard Variable' status loaded · document.fonts.check true
  · CDP CSS.getPlatformFontsForNode — 실제 래스터 폰트 familyName 'Pretendard Variable' (isCustomFont True)
  · woff2 요청 수·전송 바이트(다이나믹 서브셋: 쓰인 글자 범위만 받음) · 콘솔 오류 0 · 4xx/5xx 0 · 가로 넘침 0
  · 스크린샷: 홈 · 요금비교 — before/after 비교용(--tag)
  · [--live] 실배포 https://davidok7.github.io/juchagak/ 같은 검사

실행
  python3 tools/verify_v6627_font.py --tag before
  python3 tools/verify_v6627_font.py --tag after
  python3 tools/verify_v6627_font.py --tag live --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6627_font")
PORT = 8191
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
FONT_CSS = "assets/fonts/pretendard/pretendard-variable.css"
LIVE_STUB = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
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
            "current": {"temperature_2m": -3.0, "precipitation": 0, "rain": 0, "snowfall": 0,
                        "weather_code": 1, "wind_speed_10m": 5.0},
            "hourly": {"time": times, "precipitation_probability": [10] * n,
                       "precipitation": [0] * n, "snowfall": [0] * n}}


def build_ctx(browser, live):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light", accept_downloads=True)
    ctx.add_init_script(
        "try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); localStorage.setItem('juchagak.theme.v1', '\"light\"'); } catch (e) {}")
    logs = {"console": [], "pageerror": [], "bad": [], "woff2": [], "fontcss": []}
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
    page.on("request", lambda r: logs["woff2"].append(r.url) if ".woff2" in r.url else None)
    page.on("request", lambda r: (logs["fontcss"].append(r.url) if "pretendard" in r.url.lower() and ".css" in r.url else None))


def measure(page, cdp, cdp_ready):
    st = page.evaluate("""async () => {
      try { await document.fonts.ready; } catch (e) {}
      const faces = Array.from(document.fonts).filter(f => /pretendard/i.test(f.family));
      const res = performance.getEntriesByType('resource').filter(e => /\\.woff2(\\?|$)/.test(e.name));
      const bs = getComputedStyle(document.body);
      return {
        faces: faces.length,
        loadedFaces: faces.filter(f => f.status === 'loaded').length,
        loadedFamilies: Array.from(new Set(faces.filter(f => f.status === 'loaded').map(f => f.family))),
        faceStatus: faces.length ? faces[0].status : null,
        faceWeight: faces.length ? faces[0].weight : null,
        faceDisplay: faces.length ? faces[0].display : null,
        check: document.fonts.check('800 15px "Pretendard Variable"', '주차각'),
        bodyFont: bs.fontFamily,
        bodyRenderedFont: bs.fontFamily,
        woff2: res.map(e => ({name: e.name.split('/').pop(), kb: Math.round((e.encodedBodySize || 0) / 102.4) / 10, tr: Math.round((e.transferSize || 0) / 102.4) / 10})),
        overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        errs: (window.__errs || []).slice(0, 5),
      };
    }""")
    nodes = {}
    if cdp_ready:
        for sel in [".brandName", ".heroTitle h1", ".heroTitle p", ".vWord", ".b4m", "[data-tab='calc'] span", ".secHead h2"]:
            try:
                doc = cdp.send("DOM.getDocument", {"depth": 0})
                nid = cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": sel})["nodeId"]
                if not nid:
                    continue
                pf = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": nid})
                nodes[sel] = [{"family": f["familyName"], "glyphs": f["glyphCount"], "custom": f["isCustomFont"]} for f in pf.get("fonts", [])]
            except Exception as e:  # noqa: BLE001
                nodes[sel] = [{"error": str(e)[:120]}]
    st["platformFonts"] = nodes
    return st


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, css, terms, privacy, sw = read("index.html"), read("style.css"), read("terms.html"), read("privacy.html"), read("sw.js")
    css_font = read(FONT_CSS)
    fontdir = os.path.join(ROOT, "assets", "fonts", "pretendard", "woff2-dynamic-subset")
    woff = sorted(f for f in os.listdir(fontdir) if f.endswith(".woff2")) if os.path.isdir(fontdir) else []
    urls = sorted(set(re.findall(r"url\(\./woff2-dynamic-subset/([^)]+\.woff2)\)", css_font)))
    ok("정적: 로컬 Pretendard Variable 다이나믹 서브셋 — CSS 1 · woff2 92 · CSS가 가리키는 파일 전부 존재 · LICENSE 동봉",
       len(woff) == 92 and len(urls) == 92 and set(urls) <= set(woff)
       and os.path.exists(os.path.join(ROOT, "assets", "fonts", "pretendard", "LICENSE")),
       {"woff": len(woff), "urls": len(urls), "missing": sorted(set(urls) - set(woff))[:5]})
    ok("정적: @font-face — font-family 'Pretendard Variable' · font-weight 45 920 · font-display swap",
       "font-family: 'Pretendard Variable'" in css_font and "font-weight: 45 920" in css_font
       and "font-display: swap" in css_font and css_font.count("@font-face") == 92)
    ok("정적: index.html — Pretendard CSS 링크가 style.css 보다 먼저 · ?v=6.6.27 · style.css/app.js 캐시 쿼리는 최신(v6.6.28)",
       ('href="' + FONT_CSS + '?v=6.6.27"') in idx
       and idx.find(FONT_CSS) < idx.find('href="style.css')
       and "style.css?v=6.6.28" in idx and "app.js?v=6.6.28" in idx)
    css_norm = re.sub(r"\s+", " ", css)
    chain = "'Pretendard Variable', Pretendard, -apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', system-ui, sans-serif;"
    ok("정적: privacy.html · terms.html — 같은 Pretendard CSS · 폴백 체인 동일(세리프 폴백 0)",
       all(('href="' + FONT_CSS + '?v=6.6.27"') in h for h in (terms, privacy))
       and chain in css_norm
       and terms.count("'Pretendard Variable', Pretendard,") == 1 and privacy.count("'Pretendard Variable', Pretendard,") == 1
       and "--font:'Pretendard Variable', Pretendard, -apple-system" in terms
       and "--font:'Pretendard Variable', Pretendard, -apple-system" in privacy
       and "sans-serif" in css_norm and "serif" in css_norm, {"css_chain": chain in css_norm})
    ok("정적: sw.js CORE — Pretendard CSS 프리캐시 포함(오프라인에서도 @font-face 규칙 유지) · 후기 배너 스위치 OFF 유지",
       "assets/fonts/pretendard/pretendard-variable.css" in sw
       and "const REVIEW_EVENT_ENABLED = false;" in read("app.js"))
    return {"woff2_files": len(woff), "woff2_bytes": sum(os.path.getsize(os.path.join(fontdir, f)) for f in woff) if woff else 0,
            "css_bytes": len(css_font)}


def run(tag, live, url, clean, sub=False):
    import tempfile
    from playwright.sync_api import sync_playwright
    os.makedirs(DOWN, exist_ok=True)
    httpd = None if live else serve(ROOT)
    base = url if live else f"http://127.0.0.1:{PORT}/"
    out = {"tag": tag, "base": base, "clean_fonts": clean}
    if clean:
        tag = tag + "_clean"
    with sync_playwright() as p:
        _sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        _env = {**os.environ}
        if os.path.isdir(_sysroot):
            _env["LD_LIBRARY_PATH"] = _sysroot
        if clean:
            # "Pretendard가 기기에 깔려 있지 않은 사용자" 재현 — 사용자 홈 폰트(~/.local/share/fonts)를 보지 않게
            fake = tempfile.mkdtemp(prefix="jh_fonts_")
            _env["HOME"] = fake
            _env["XDG_DATA_HOME"] = os.path.join(fake, ".local", "share")
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=_env)
        ctx, logs = build_ctx(browser, live)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(".brandName", timeout=20000)
        page.wait_for_timeout(2500)
        page.evaluate("() => document.fonts.ready")
        try:
            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            cdp.send("CSS.enable")
            cdp_ok = True
        except Exception as e:  # noqa: BLE001
            print("CDP 미사용:", e)
            cdp, cdp_ok = None, False
        home = measure(page, cdp, cdp_ok)
        shot_home = os.path.join(DOWN, f"{tag}_home_390x844@3x.png")
        page.screenshot(path=shot_home)
        # 요금비교 탭
        page.click("[data-tab='calc']")
        page.wait_for_timeout(1800)
        page.evaluate("() => document.fonts.ready")
        calc = measure(page, cdp, cdp_ok)
        shot_calc = os.path.join(DOWN, f"{tag}_calc_390x844@3x.png")
        page.screenshot(path=shot_calc)
        # 홈으로 복귀
        page.click("[data-tab='home']")
        page.wait_for_timeout(800)
        out.update({"home": home, "calc": calc, "logs": logs, "shots": {"home": shot_home, "calc": shot_calc}})
        page.close(); ctx.close()
        if sub:
            subpages(browser, base, tag, live)
        browser.close()
    if httpd:
        httpd.shutdown()
    json.dump(out, open(os.path.join(DOWN, f"report_{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def subpages(browser, base, tag, live):
    """privacy.html · terms.html — 같은 Pretendard Variable 웹폰트가 실제로 래스터되는지."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme="light")
    for name in ("privacy.html", "terms.html"):
        page = ctx.new_page()
        page.goto(base + name, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector(".legal", timeout=15000)
        page.wait_for_timeout(1200)
        page.evaluate("() => document.fonts.ready")
        m = page.evaluate("""() => {
          const faces = Array.from(document.fonts).filter(f => /pretendard/i.test(f.family));
          return {faces: faces.length, loadedFaces: faces.filter(f => f.status === 'loaded').length,
                  check: document.fonts.check('500 13px \"Pretendard Variable\"', '개인정보'),
                  overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        try:
            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable"); cdp.send("CSS.enable")
            doc = cdp.send("DOM.getDocument", {"depth": 0})
            nid = cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": ".legal p"})["nodeId"]
            pf = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": nid}).get("fonts", [])
            fonts = [{"family": f["familyName"], "glyphs": f["glyphCount"], "custom": f["isCustomFont"]} for f in pf]
        except Exception as e:  # noqa: BLE001
            fonts = [{"error": str(e)[:120]}]
        shot = os.path.join(DOWN, f"{tag}_{name.replace('.html', '')}_390x844@3x.png")
        page.screenshot(path=shot)
        ok(f"{name}: Pretendard Variable 웹폰트 로드({m['loadedFaces']}/{m['faces']}) · CDP 래스터 = Pretendard Variable(custom) · 가로 넘침 0",
           m["loadedFaces"] > 0 and m["check"] is True and bool(fonts)
           and all(f.get("family") == "Pretendard Variable" and f.get("custom") for f in fonts if "family" in f)
           and m["overflowX"] <= 0, {"m": m, "fonts": fonts, "shot": shot})
        page.close()
    ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="before")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default="https://davidok7.github.io/juchagak/")
    ap.add_argument("--clean-fonts", action="store_true",
                    help="기기에 Pretendard가 없는 사용자 재현(홈 폰트 폴더 숨김) — before/after 비교용")
    ap.add_argument("--subpages", action="store_true", help="privacy.html · terms.html 도 검증")
    a = ap.parse_args()
    if not a.live:
        st = static_checks()
        print("static:", json.dumps(st, ensure_ascii=False))
    out = run(a.tag, a.live, a.url, a.clean_fonts, a.subpages)
    tagf = a.tag + ("_clean" if a.clean_fonts else "")
    h, c, logs = out["home"], out["calc"], out["logs"]
    pfx = "[LIVE] " if a.live else ""
    for nm, m in (("홈", h), ("요금비교", c)):
        pf = m["platformFonts"]
        flat = [f for v in pf.values() for f in v]
        ok(f"{pfx}{nm}: Pretendard Variable 로드 — faces {m['loadedFaces']}/{m['faces']} loaded · check={m['check']} · font-display={m['faceDisplay']} · weight={m['faceWeight']}",
           m["loadedFaces"] > 0 and "Pretendard Variable" in m["loadedFamilies"] and m["check"] is True and m["faceDisplay"] == "swap",
           {"loadedFamilies": m["loadedFamilies"], "faceStatus": m["faceStatus"], "check": m["check"]})
        ok(f"{pfx}{nm}: CDP 실제 래스터 폰트 = Pretendard Variable (isCustomFont True) · 시스템 폰트 0",
           bool(flat) and all(f.get("family") == "Pretendard Variable" and f.get("custom") for f in flat if "family" in f)
           and not any("error" in f for f in flat),
           {k: v for k, v in pf.items() if v})
        ok(f"{pfx}{nm}: woff2 다이나믹 서브셋만 받음 — {len(m['woff2'])}개 · {round(sum(x['kb'] for x in m['woff2']), 1)}KB",
           len(m["woff2"]) > 0 and all("PretendardVariable.subset." in x["name"] for x in m["woff2"]),
           {"count": len(m["woff2"]), "kb": round(sum(x["kb"] for x in m["woff2"]), 1)})
        ok(f"{pfx}{nm}: 가로 넘침 0 · 콘솔 오류 0 · 페이지 예외 0",
           m["overflowX"] <= 0 and not m["errs"],
           {"overflowX": m["overflowX"], "errs": m["errs"]})
    ok(f"{pfx}요청/응답 이상 없음 — 4xx·5xx 0 · 콘솔 오류 0 · 페이지 예외 0",
       not logs["bad"] and not logs["console"] and not logs["pageerror"],
       {"bad": logs["bad"][:5], "console": logs["console"][:5], "pageerror": logs["pageerror"][:3]})
    if not a.live:
        ok("로컬: Pretendard CSS 요청 1건 · woff2 전부 같은 출처(127.0.0.1) · 외부 CDN 의존 0",
           len(logs["fontcss"]) == 1 and all("127.0.0.1" in x for x in logs["fontcss"])
           and logs["woff2"] and all(x.startswith(f"http://127.0.0.1:{PORT}/assets/fonts/pretendard/woff2-dynamic-subset/") for x in logs["woff2"]),
           {"fontcss": logs["fontcss"], "woff2": len(logs["woff2"]), "woff2_other": [x for x in logs["woff2"] if f"127.0.0.1:{PORT}" not in x][:3]})
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {tagf}: {len(results) - len(fail)}/{len(results)} PASS ===")
    json.dump(results, open(os.path.join(DOWN, f"checks_{tagf}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
