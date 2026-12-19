#!/usr/bin/env python3
"""주차각 v6.6.11 검증 — 상단 헤더 [각] 로고·주차각 타이틀 확대 (오른쪽 칩과 겹침·줄바꿈 없음)

확인 항목
  · 버전·캐시 v6.6.11 일괄 반영 · 예전 토큰(?v=6.6.10·v=6610) 잔재 없음
  · 360×800 · 390×844 · 412×915 (낮·밤)에서:
      [각] 아이콘 26 → 32.4 / 35.1 / 36,  타이틀 17px/700 → 19.4 / 21.1 / 22.2px · 800
      브랜드와 오른쪽 칩(방금 확인 HH:MM · 온도 · ⓘ) 사이 여유 > 0, 겹침 없음
      타이틀 한 줄 · 말줄임 없음 · 오른쪽 칩이 화면 밖으로 잘리지 않음 · 가로 넘침 0
  · 상단 바 높이 홈·하위 화면 모두 52px (하위 화면에서 [각] 숨김)
  · 밤 테마 [각] 타일 링(contrast 보정) · 낮 테마 그림자 적용
  · 하위 화면(거점 상세·지도·우회·요금비교) 헤더 무회귀
  · 콘솔·페이지·앱 내 오류 0
스크린샷·리포트: downloads/juchagak_v6611_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6611_verify")
PORT = 8166
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": []
}

MEASURE = """() => {
  const r = (s) => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect(); return {x: +b.x.toFixed(1), w: +b.width.toFixed(1), r: +b.right.toFixed(1), h: +b.height.toFixed(1), y: +b.y.toFixed(1)}; };
  const cs = (s, k) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[k] : null; };
  const name = document.querySelector('.brandName');
  const range = document.createRange(); range.selectNodeContents(name);
  const rects = Array.from(range.getClientRects()).filter(x => x.width > 0);
  const mark = document.querySelector('.brand .mark');
  return {
    vw: innerWidth, theme: document.documentElement.getAttribute('data-theme'),
    bar: r('.bar'), menu: r('#menuBtn'), brand: r('#brand'), mark: r('.brand .mark'), name: r('.brandName'),
    hstat: r('.hstat'), live: r('#liveChip'), wx: r('#wxChip'), info: r('#infoBtn'),
    liveTxt: document.querySelector('#liveTxt') ? document.querySelector('#liveTxt').textContent : null,
    wxTxt: document.querySelector('#wxChip') ? document.querySelector('#wxChip').textContent : null,
    nameFont: parseFloat(cs('.brandName', 'fontSize')), nameWeight: cs('.brandName', 'fontWeight'),
    markW: parseFloat(cs('.brand .mark', 'width')),
    markDisplay: mark ? cs('.brand .mark', 'display') : null,
    markShadow: cs('.brand .mark', 'boxShadow'),
    gap: +(document.querySelector('.hstat').getBoundingClientRect().left - document.querySelector('#brand').getBoundingClientRect().right).toFixed(1),
    nameLines: rects.length, nameRectH: rects.length ? +rects[0].height.toFixed(1) : null,
    truncated: name.scrollWidth > name.clientWidth + 0.5,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    sub: document.querySelector('#app').classList.contains('sub'),
    errs: (window.__errs || []).slice(0, 5),
  };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = lambda *a, **k: Quiet(*a, directory=ROOT, **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    results, console_errors, page_errors = [], [], []

    def ok(name, cond, extra=""):
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:700]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, css, idx, sw = read("app.js"), read("style.css"), read("index.html"), read("sw.js")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    # ------------------------------------------------------------------ 정적 검사
    ok("버전·캐시 v6.6.11 일괄 반영",
       "const VERSION = 'v6.6.11'" in appjs and "juchagak-6.6.11" in sw and man.get("version") == "6.6.11"
       and "app.js?v=6.6.11" in idx and "style.css?v=6.6.11" in idx and "sw.js?v=6.6.11" in idx,
       {"VERSION": "v6.6.11" in appjs, "sw": "juchagak-6.6.11" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest") if "6.6.10" in read(f)]
    stale_tok = [t for t in ("?v=6.6.10", "v=6610") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(?v=6.6.10·v=6610)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})
    ok("CSS: 브랜드 확대 규칙(clamp·800·밤 링) 존재",
       "width:clamp(28px, 9vw, 36px)" in css and "font-size:clamp(17px, 5.4vw, 23px)" in css
       and ".bar .brandName{font-weight:800}" in css
       and '[data-theme="dark"] .brand .mark{box-shadow:0 0 0 1px rgba(234,241,247,.18)' in css
       and "min-height:calc(52px + env(safe-area-inset-top))" in css)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        EXPECT = {360: {"mark": 32.4, "font": 19.44}, 390: {"mark": 35.1, "font": 21.06}, 412: {"mark": 36.0, "font": 22.25}}
        for (w, h) in ((360, 800), (390, 844), (412, 915)):
            for theme in ("dark", "light"):
                ctx = browser.new_context(
                    viewport={"width": w, "height": h}, device_scale_factor=2,
                    is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                    timezone_id="Asia/Seoul", color_scheme=theme,
                    permissions=["clipboard-read", "clipboard-write"])
                if not args.url:
                    ctx.add_init_script("try { localStorage.setItem('juchagak.theme.v1', '\"%s\"'); } catch (e) {}" % theme)
                    ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE)))
                    ctx.route("**/api/promo*", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
                    ctx.route("**/api/anon*", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
                    ctx.route("https://api.open-meteo.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE["weather"])))
                    ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
                    ctx.route("https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
                    ctx.route("https://raw.githubusercontent.com/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
                    ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"value": 1}'))
                page = ctx.new_page()
                ce = []
                page.on("console", lambda m: ce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
                page.on("pageerror", lambda e: page_errors.append(str(e)))
                page.goto(base, wait_until="load")
                page.wait_for_timeout(1800)
                page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
                    if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
                page.wait_for_timeout(3600)
                page.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 0; }")
                page.wait_for_timeout(200)
                m = page.evaluate(MEASURE)
                print(f"--- {w}x{h} {theme}: {json.dumps(m, ensure_ascii=False)}", flush=True)
                pfx = f"{w}_{theme}"
                ok(f"[{pfx}] [각] 아이콘 확대({m['markW']}px · 이전 26px)", m["markW"] >= EXPECT[w]["mark"] - 0.6 and m["markW"] > 26, m["markW"])
                ok(f"[{pfx}] 타이틀 확대({m['nameFont']}px · 800 · 이전 17px·700)",
                   abs(m["nameFont"] - EXPECT[w]["font"]) < 0.5 and m["nameWeight"] == "800", {"font": m["nameFont"], "weight": m["nameWeight"]})
                ok(f"[{pfx}] 브랜드–오른쪽 칩 겹침 없음(여유 {m['gap']}px)", m["gap"] >= 8, m["gap"])
                ok(f"[{pfx}] 타이틀 한 줄·말줄임 없음", m["nameLines"] == 1 and not m["truncated"], {"lines": m["nameLines"], "trunc": m["truncated"]})
                ok(f"[{pfx}] 오른쪽 칩(방금 확인·온도·ⓘ) 화면 안에 온전히",
                   m["info"]["r"] <= w - 16 + 0.6 and re.match(r"^방금 확인 \d{2}:\d{2}$", m["liveTxt"] or "") and m["wxTxt"] == "-3°",
                   {"infoR": m["info"]["r"], "live": m["liveTxt"], "wx": m["wxTxt"]})
                ok(f"[{pfx}] 가로 넘침 없음 · 상단 바 높이 52", m["overflowX"] <= 0 and abs(m["bar"]["h"] - 52) <= 0.5,
                   {"ovX": m["overflowX"], "barH": m["bar"]["h"]})
                if theme == "dark":
                    ok(f"[{pfx}] 밤 테마 [각] 타일 링 적용", "rgba(234, 241, 247" in (m["markShadow"] or ""), m["markShadow"])
                ok(f"[{pfx}] 콘솔 오류 0 · 앱 오류 0", not ce and not m["errs"], {"console": ce[:3], "errs": m["errs"]})
                console_errors.extend([f"{pfx} {e}" for e in ce])
                page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_full.png"))
                page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_header.png"),
                                clip={"x": 0, "y": 0, "width": w, "height": 110})
                if (w, theme) == (390, "dark") or (w, theme) == (390, "light"):
                    # 하위 화면(거점 상세) — [각] 숨김, 바 높이 유지
                    page.evaluate("() => go('venue')")
                    page.wait_for_timeout(1100)
                    s = page.evaluate(MEASURE)
                    print(f"--- {w}x{h} {theme} sub: {json.dumps(s, ensure_ascii=False)}", flush=True)
                    ok(f"[{pfx}] 하위 화면: [각] 숨김 · 바 높이 52 유지 · 타이틀 말줄임 없음",
                       s["sub"] and s["markDisplay"] == "none" and abs(s["bar"]["h"] - 52) <= 0.5
                       and not s["truncated"] and s["nameLines"] == 1,
                       {"sub": s["sub"], "mark": s["markDisplay"], "barH": s["bar"]["h"], "trunc": s["truncated"]})
                    page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_venue.png"))
                    for route in ("map", "alts", "calc"):
                        page.evaluate("(r) => go(r)", route)
                        page.wait_for_timeout(800)
                        t = page.evaluate(MEASURE)
                        if route == "map":
                            # 지도 탭은 자체 상단 바(.mapTop)를 쓰고 공통 .bar 를 숨기는 화면(기존 설계)
                            ok(f"[{pfx}] map 화면: 공통 헤더 숨김(지도 자체 UI) · 가로 넘침 0",
                               t["bar"]["h"] == 0 and t["overflowX"] <= 0, {"barH": t["bar"]["h"], "ovX": t["overflowX"]})
                        else:
                            ok(f"[{pfx}] {route} 화면 헤더 정상(바 52 · 말줄임 없음 · 넘침 0)",
                               abs(t["bar"]["h"] - 52) <= 0.5 and not t["truncated"] and t["overflowX"] <= 0 and t["gap"] >= 0,
                               {"barH": t["bar"]["h"], "trunc": t["truncated"], "ovX": t["overflowX"], "gap": t["gap"]})
                    page.evaluate("() => go('home')")
                    page.wait_for_timeout(500)
                ctx.close()
        browser.close()

    leftover = [e for e in console_errors if "/api/" not in e]
    ok("전체 콘솔 오류 0", not leftover, leftover[:5])
    ok("페이지 예외 0", not page_errors, page_errors[:5])

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.11", "base": base, "total": len(results), "pass": len(results) - len(fail),
               "fail": len(fail), "results": results,
               "console_errors": console_errors[:10], "page_errors": page_errors[:10]}
    with open(os.path.join(OUT, f"{tag}report.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n== {summary['pass']}/{summary['total']} 통과 · 실패 {summary['fail']} · 스크린샷 {OUT}")
    if srv:
        srv.shutdown()
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
