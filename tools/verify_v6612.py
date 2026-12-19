#!/usr/bin/env python3
"""주차각 v6.6.12 검증 — 상단 헤더 3열 정중앙 [각] 주차각 + ● 방금 확인 아래줄 + 햄버거 단정 확대

확인 항목
  · 버전·캐시 v6.6.12 일괄 반영 · 예전 토큰(?v=6.6.11·v=6611) 잔재 없음
  · 360×800 · 390×844 · 412×915 (낮·밤)에서:
      헤더 첫 줄: [≡] · [각] 주차각(정중앙, |중심-화면중심| ≤ 0.6px) · [온도][ⓘ]
      아래 줄: ● 방금 확인 HH:MM (가운데, 헤더 안)
      [각] 37.8 / 40.9 / 42 · 주차각 22.7 / 24.6 / 26 · 800 · 한 줄 · 말줄임 없음
      햄버거 31 / 33.5 / 34 · 아이콘 17 / 18.3 / 19 · 선 2.3 (과하게 키우지 않음)
      온도·ⓘ·방금 확인 칩은 v6.6.11 크기 그대로(28px·30px·113.6px)
      겹침 없음(브랜드–햄버거·브랜드–오른쪽 칩·아래줄 간격>0) · 화면 밖 잘림 없음 · 가로 넘침 0
  · 390×844 홈 첫 화면: 스크롤 0에서 신호등 + 내비 3종 + 지금 막히나요? 카드가 탭바 위로(실시간·폴백 모두)
  · 하위 화면(.sub: 거점 상세)은 한 줄(뒤로가기 + 제목 + 방금 확인·온도·ⓘ) · 바 52 · 제목 안 잘림
  · 루트 화면(우회·요금비교)도 정중앙 그대로 · 지도는 공통 헤더 숨김(기존 설계)
  · 메뉴 열림 · 방금 확인 클릭 시 새로고침 · 콘솔·페이지 오류 0
스크린샷·리포트: downloads/juchagak_v6612_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6612_verify")
PORT = 8167
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": []
}

MEASURE = """() => {
  const box = (s) => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect();
    return {x:+b.x.toFixed(1), y:+b.y.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1), r:+b.right.toFixed(1), b:+b.bottom.toFixed(1)}; };
  const cs = (s, k) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[k] : null; };
  const name = document.querySelector('.brandName');
  const range = document.createRange(); range.selectNodeContents(name);
  const rects = Array.from(range.getClientRects()).filter(x => x.width > 0);
  const path = document.querySelector('#menuBtn svg path');
  const bar = box('.bar'), menu = box('#menuBtn'), brand = box('#brand'), hstat = box('.hstat');
  const live = box('#liveChip'), info = box('#infoBtn'), wx = box('#wxChip');
  const liveEl = document.querySelector('#liveChip'), hstatEl = document.querySelector('.hstat');
  const rowBottom = Math.max(menu.b, brand.b, hstat.b);
  return {
    vw: innerWidth, theme: document.documentElement.getAttribute('data-theme'),
    bar, menu, menuSvg: box('#menuBtn svg'), brand, mark: box('.brand .mark'), name, hstat, live, wx, info,
    centerDelta: +(brand.x + brand.w / 2 - innerWidth / 2).toFixed(2),
    liveCenterDelta: +(live.x + live.w / 2 - innerWidth / 2).toFixed(2),
    gapMenuBrand: +(brand.x - menu.r).toFixed(1),
    gapBrandHstat: +(hstat.x - brand.r).toFixed(1),
    liveGapAbove: +(live.y - rowBottom).toFixed(1),
    liveInsideBar: live.b <= bar.b + 0.5,
    liveInHstat: !!(hstatEl && hstatEl.contains(liveEl)),
    liveParentIsBar: !!(liveEl && liveEl.parentElement && liveEl.parentElement.classList.contains('bar')),
    liveTxt: document.querySelector('#liveTxt') ? document.querySelector('#liveTxt').textContent : null,
    wxTxt: document.querySelector('#wxChip') ? document.querySelector('#wxChip').textContent : null,
    menuW: menu ? menu.w : null, menuH: menu ? menu.h : null,
    svgW: parseFloat(cs('#menuBtn svg', 'width')), stroke: path ? path.getAttribute('stroke-width') : null,
    markW: parseFloat(cs('.brand .mark', 'width')),
    nameFont: parseFloat(cs('.brandName', 'fontSize')), nameWeight: cs('.brandName', 'fontWeight'),
    markShadow: cs('.brand .mark', 'boxShadow'), markDisplay: cs('.brand .mark', 'display'),
    nameLines: rects.length, truncated: name.scrollWidth > name.clientWidth + 0.5,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    filter: box('.filterBar'), hero: box('.heroPhoto'), nav: box('.quickNav'), jam: box('.jamNowCard'),
    jamBtn: box('.jamBig'), jamMeta: box('.jamMeta'),
    tabTop: +(document.querySelector('#tabbar').getBoundingClientRect().top.toFixed(1)),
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
    if args.url:
        for f in ("juchagak_v6612_verify/report.json", "juchagak_v6612_verify/live_report.json"):
            pass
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
    ok("버전·캐시 v6.6.12 일괄 반영",
       "const VERSION = 'v6.6.12'" in appjs and "juchagak-6.6.12" in sw and man.get("version") == "6.6.12"
       and "app.js?v=6.6.12" in idx and "style.css?v=6.6.12" in idx and "sw.js?v=6.6.12" in idx,
       {"VERSION": "v6.6.12" in appjs, "sw": "juchagak-6.6.12" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest") if "6.6.11" in read(f)]
    stale_tok = [t for t in ("?v=6.6.11", "v=6611") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(?v=6.6.11·v=6611)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})
    ok("CSS: 3열 정중앙 그리드 · 브랜드 확대 · 햄버거 단정 확대 규칙 존재",
       'grid-template-areas:"left brand right" "live live live"' in css
       and "grid-template-columns:minmax(0,1fr) auto minmax(0,1fr)" in css
       and "width:clamp(32px, 10.5vw, 42px)" in css
       and "font-size:clamp(19px, 6.3vw, 26px)" in css
       and ".app.sub .brandName{font-size:clamp(17px, 5.4vw, 23px)}" in css
       and "width:clamp(30px, 8.6vw, 34px)" in css
       and "width:clamp(17px, 4.7vw, 19px)" in css
       and ".app:not(.sub) .liveChip{grid-area:live; justify-self:center}" in css)
    hs = idx.split('<div class="hstat">', 1)[1].split("</header>", 1)[0] if '<div class="hstat">' in idx else ""
    ok("HTML: ● 방금 확인은 .hstat 밖(헤더 아래줄) · 온도·ⓘ는 .hstat 안 · 햄버거 선 2.3",
       "liveChip" not in hs and 'id="wxChip"' in hs and 'id="infoBtn"' in hs
       and idx.count('id="liveChip"') == 1 and 'stroke-width="2.3"' in idx)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        EXPECT = {360: {"mark": 37.8, "font": 22.68, "menu": 31.0, "svg": 17.0, "gapMB": 83.2, "gapBH": 36.0,
                        "subfont": 19.44},
                  390: {"mark": 40.95, "font": 24.57, "menu": 33.54, "svg": 18.33, "gapMB": 90.9, "gapBH": 46.2,
                        "subfont": 21.06},
                  412: {"mark": 42.0, "font": 25.96, "menu": 34.0, "svg": 19.0, "gapMB": 99.2, "gapBH": 55.0,
                        "subfont": 22.25}}
        for (w, h) in ((360, 800), (390, 844), (412, 915)):
            for theme in ("dark", "light"):
                ctx = browser.new_context(
                    viewport={"width": w, "height": h}, device_scale_factor=2,
                    is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                    timezone_id="Asia/Seoul", color_scheme=theme)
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
                ok(f"[{pfx}] [각] 주차각 정중앙(|중심−화면중심| {m['centerDelta']}px)",
                   abs(m["centerDelta"]) <= 0.6 and m["brand"]["x"] >= 0 and m["brand"]["r"] <= w,
                   {"centerDelta": m["centerDelta"], "brand": m["brand"]})
                ok(f"[{pfx}] [각] 확대({m['markW']}px · v6.6.11 32.4/35.1/36 대비 ↑)",
                   abs(m["markW"] - EXPECT[w]["mark"]) < 0.6 and m["markW"] > {360: 32.4, 390: 35.1, 412: 36}[w],
                   m["markW"])
                ok(f"[{pfx}] 주차각 타이틀 확대({m['nameFont']}px · 800 · 한 줄 · 말줄임 없음)",
                   abs(m["nameFont"] - EXPECT[w]["font"]) < 0.4 and m["nameWeight"] == "800"
                   and m["nameLines"] == 1 and not m["truncated"],
                   {"font": m["nameFont"], "weight": m["nameWeight"], "lines": m["nameLines"], "trunc": m["truncated"]})
                ok(f"[{pfx}] 햄버거 단정 확대({m['menuW']}px · 아이콘 {round(m['svgW'],1)}px · 선 {m['stroke']})",
                   abs(m["menuW"] - EXPECT[w]["menu"]) <= 0.7 and m["menuW"] <= 35
                   and abs(m["svgW"] - EXPECT[w]["svg"]) <= 0.7 and m["stroke"] == "2.3",
                   {"menu": m["menuW"], "svg": m["svgW"], "stroke": m["stroke"]})
                ok(f"[{pfx}] 겹침 없음(브랜드–햄버거 {m['gapMenuBrand']}px · 브랜드–오른쪽 칩 {m['gapBrandHstat']}px)",
                   m["gapMenuBrand"] >= 8 and m["gapBrandHstat"] >= 8,
                   {"gapMB": m["gapMenuBrand"], "gapBH": m["gapBrandHstat"]})
                ok(f"[{pfx}] ● 방금 확인 아래줄 가운데 · 헤더 안(위 여유 {m['liveGapAbove']}px)",
                   m["liveInsideBar"] and m["liveParentIsBar"] and not m["liveInHstat"]
                   and abs(m["liveCenterDelta"]) <= 0.6 and m["liveGapAbove"] >= 1
                   and abs(m["live"]["w"] - 113.6) <= 1 and abs(m["live"]["h"] - 28) <= 0.5
                   and re.match(r"^방금 확인 \d{2}:\d{2}$", m["liveTxt"] or ""),
                   {"inside": m["liveInsideBar"], "dCenter": m["liveCenterDelta"], "gapAbove": m["liveGapAbove"],
                    "live": m["live"], "txt": m["liveTxt"]})
                ok(f"[{pfx}] 온도·ⓘ 크기 그대로(28×{m['wx']['h']} · {m['info']['w']}×{m['info']['h']}) · 화면 안",
                   abs(m["wx"]["h"] - 28) <= 0.5 and abs(m["info"]["w"] - 30) <= 0.5 and abs(m["info"]["h"] - 30) <= 0.5
                   and m["info"]["r"] <= w - 16 + 0.6 and m["menu"]["x"] >= 8 and m["wxTxt"] == "-3°",
                   {"wx": m["wx"], "info": m["info"], "menuX": m["menu"]["x"], "wxTxt": m["wxTxt"]})
                ok(f"[{pfx}] 가로 넘침 0 · 탭바/헤더 겹침 없음", m["overflowX"] <= 0,
                   {"ovX": m["overflowX"], "barH": m["bar"]["h"]})
                if theme == "dark":
                    ok(f"[{pfx}] 밤 테마 [각] 타일 링 유지", "rgba(234, 241, 247" in (m["markShadow"] or ""), m["markShadow"])
                if (w, theme) == (390, "dark"):
                    # 홈 첫 화면 한 화면(390×844) — 실시간
                    ok("[390_dark] 홈 첫 화면(실시간): 신호등 + 내비 3종 + 지금 막히나요? 카드가 탭바 위로",
                       m["jamMeta"]["b"] <= m["tabTop"] and m["jamBtn"]["b"] <= m["tabTop"]
                       and m["nav"]["b"] <= m["tabTop"] and m["filter"]["b"] <= m["tabTop"],
                       {"jamMeta": m["jamMeta"]["b"], "jamBtn": m["jamBtn"]["b"], "nav": m["nav"]["b"],
                        "filter": m["filter"]["b"], "tabTop": m["tabTop"]})
                    # 메뉴 열림
                    page.click("#menuBtn")
                    page.wait_for_timeout(500)
                    menu_open = page.evaluate("() => { const m = document.querySelector('#menuWrap'); return m ? (!m.hidden && getComputedStyle(m).display !== 'none') : false; }")
                    page.evaluate("() => { const m = document.querySelector('#menuWrap'); if (m) { const x = m.querySelector('[data-mnclose]'); if (x) x.click(); } }")
                    page.wait_for_timeout(300)
                    ok("[390_dark] ≡ 메뉴 열림(무회귀)", menu_open)
                    # 방금 확인 클릭 → 새로고침 스핀
                    clicked = page.evaluate("""() => new Promise((res) => {
                        const chip = document.querySelector('#liveChip'); let spun = false;
                        const ob = new MutationObserver(() => { if (chip.classList.contains('spin')) spun = true; });
                        ob.observe(chip, {attributes: true, attributeFilter: ['class']});
                        chip.click();
                        setTimeout(() => { ob.disconnect(); res({spun, txt: document.querySelector('#liveTxt').textContent}); }, 900);
                    })""")
                    ok("[390_dark] ● 방금 확인 클릭 → 실시간 새로고침(스핀)", clicked["spun"] and re.match(r"^방금 확인 \d{2}:\d{2}$", clicked["txt"] or ""), clicked)
                    page.wait_for_timeout(500)
                    # 실시간 미연결(폴백)에서도 한 화면
                    page.evaluate("() => { state.live = { parking: null, at: null }; state.date = isoDate(); render(null); }")
                    page.wait_for_timeout(500)
                    f = page.evaluate(MEASURE)
                    ok("[390_dark] 실시간 미연결 폴백에서도 한 화면(카드 하단 ≤ 탭바)",
                       f["jamMeta"]["b"] <= f["tabTop"] and f["jamBtn"]["b"] <= f["tabTop"],
                       {"jamMeta": f["jamMeta"]["b"], "jamBtn": f["jamBtn"]["b"], "tabTop": f["tabTop"]})
                    ok("[390_dark] 폴백 칩 문구 '예측 기준' · 아래줄 가운데 유지",
                       f["liveTxt"] == "예측 기준" and abs(f["liveCenterDelta"]) <= 0.6, {"txt": f["liveTxt"], "d": f["liveCenterDelta"]})
                    page.reload(wait_until="load")
                    page.wait_for_timeout(1800)
                    page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
                        if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
                    page.wait_for_timeout(3600)
                ok(f"[{pfx}] 콘솔 오류 0 · 앱 오류 0", not ce and not m["errs"], {"console": ce[:3], "errs": m["errs"]})
                console_errors.extend([f"{pfx} {e}" for e in ce])
                page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_full.png"))
                page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_header.png"),
                                clip={"x": 0, "y": 0, "width": w, "height": 118})
                # 루트 화면(우회·요금비교) + 하위 화면(거점 상세) + 지도
                for route in ("alts", "calc"):
                    page.evaluate("(r) => go(r)", route)
                    page.wait_for_timeout(900)
                    t = page.evaluate(MEASURE)
                    ok(f"[{pfx}] {route} 루트 화면도 정중앙·아래줄 유지",
                       abs(t["centerDelta"]) <= 0.6 and t["liveInsideBar"] and not t["liveInHstat"]
                       and abs(t["liveCenterDelta"]) <= 0.6 and t["overflowX"] <= 0 and not t["sub"],
                       {"centerDelta": t["centerDelta"], "liveCenterDelta": t["liveCenterDelta"], "barH": t["bar"]["h"]})
                    if (w, theme) == (390, "dark"):
                        page.screenshot(path=os.path.join(OUT, f"{tag}route_{route}_{w}_{theme}.png"))
                    page.evaluate("() => go('home')")
                    page.wait_for_timeout(500)
                if (w, theme) in ((390, "dark"), (390, "light"), (360, "dark")):
                    page.evaluate("() => go('venue')")
                    page.wait_for_timeout(1000)
                    s = page.evaluate(MEASURE)
                    ok(f"[{pfx}] 하위 화면(거점 상세): 한 줄 유지 · 바 52 · 제목 {s['nameFont']}px 안 잘림 · 방금 확인 오른쪽",
                       s["sub"] and s["markDisplay"] == "none" and abs(s["bar"]["h"] - 52) <= 0.5
                       and abs(s["nameFont"] - EXPECT[w]["subfont"]) < 0.4 and not s["truncated"]
                       and s["live"]["x"] >= s["brand"]["r"] - 0.5 and s["live"]["r"] <= s["hstat"]["x"] + 0.5,
                       {"barH": s["bar"]["h"], "font": s["nameFont"], "trunc": s["truncated"],
                        "gapBrandLive": round(s["live"]["x"] - s["brand"]["r"], 1), "live": s["live"], "hstat": s["hstat"]})
                    page.screenshot(path=os.path.join(OUT, f"{tag}{w}_{theme}_venue.png"))
                    for route in ("map",):
                        page.evaluate("(r) => go(r)", route)
                        page.wait_for_timeout(800)
                        t = page.evaluate(MEASURE)
                        ok(f"[{pfx}] map 화면: 공통 헤더 숨김(지도 자체 UI) · 가로 넘침 0",
                           t["bar"]["h"] == 0 and t["overflowX"] <= 0, {"barH": t["bar"]["h"], "ovX": t["overflowX"]})
                    page.evaluate("() => go('home')")
                    page.wait_for_timeout(400)
                ctx.close()
        browser.close()

    leftover = [e for e in console_errors if "/api/" not in e]
    ok("전체 콘솔 오류 0", not leftover, leftover[:5])
    ok("페이지 예외 0", not page_errors, page_errors[:5])

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.12", "base": base, "total": len(results), "pass": len(results) - len(fail),
               "fail": len(fail), "results": results,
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
