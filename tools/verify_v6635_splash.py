#!/usr/bin/env python3
"""주차각 v6.6.35 검증 — 브랜드 스플래시 1.2초 홀드 + [각] 조립 애니메이션 (2027-01-02)

확인 항목
  · 정적: 버전·캐시 6.6.35 일괄(index/sw/manifest/app/legal/privacy/terms) · SPLASH_HOLD_MS=1200 · SPLASH_OUT_MS=250 · SPLASH_SKIP_MS=120
          · index.html 스플래시 SVG path 4개 클래스(gTop·gAhV·gAhH·gBot) · style.css 조립 키프레임(gTopIn·gAhVIn·gAhHIn·gBotIn·gBotGlow·splashMarkKick)
          · 텍스트 지연 .5s / .62s · prefers-reduced-motion 전역 규칙 유지 · 절대 건드리지 않는 제스처 가드(v6.6.34) 잔존
  · 로컬 브라우저:
      [S1] 자동 종료 실측 — 첫 페인트 기준 ~1.45초(홀드 1.2초 + 페이드 0.25초) 뒤 DOM 제거
      [S2] 탭 스킵 즉시 — 탭 뒤 ~0.12초 페이드로 즉시 사라짐 · splash_skip 기록
      [S3] 같은 세션 재방문 시 스플래시 없음
      [S4] prefers-reduced-motion — 애니메이션 없음(정적 완성 로고) · ~1.2초 뒤 즉시 닫힘
      [S5] 조립 중간 프레임 캡처(0.18s / 0.40s / 0.47s 안착 / 0.95s 완성) → downloads/juchagak_v6635_splash/
  · [--live] 실배포: app.js?v=6.6.35 · SPLASH_HOLD_MS 1200 · 조립 클래스/키프레임 · 실측 ~1.45초 · 탭 스킵

실행: python3 tools/verify_v6635_splash.py
      python3 tools/verify_v6635_splash.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_v6631_patch as P  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

WS = P.WS
DOWN = os.path.join(WS, "downloads", "juchagak_v6635_splash")
os.makedirs(DOWN, exist_ok=True)
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"

SP_OBS = """(() => {
  window.__sp = { t0: null, outAt: null, goneAt: null, anim: {} };
  const hook = () => {
    const s = document.getElementById('splash');
    if (!s) return;
    window.__sp.t0 = window.__splashT0 || 0;
    try {
      window.__sp.anim = {
        gTop: getComputedStyle(s.querySelector('.gTop')).animationName,
        gAhV: getComputedStyle(s.querySelector('.gAhV')).animationName,
        gAhH: getComputedStyle(s.querySelector('.gAhH')).animationName,
        gBot: getComputedStyle(s.querySelector('.gBot')).animationName,
        name: getComputedStyle(s.querySelector('.splashName')).animationDelay,
        slogan: getComputedStyle(s.querySelector('.splashSlogan')).animationDelay
      };
    } catch (e) {}
    new MutationObserver(() => {
      if (s.classList.contains('is-out') && !window.__sp.outAt) window.__sp.outAt = performance.now();
    }).observe(s, { attributes: true, attributeFilter: ['class'] });
    new MutationObserver(() => {
      if (!document.getElementById('splash') && !window.__sp.goneAt) window.__sp.goneAt = performance.now();
    }).observe(document.body, { childList: true });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hook);
  else hook();
})();"""

FREEZE_JS = """(t) => {
  for (let i = 1; i < 100000; i++) clearTimeout(i);
  const s = document.getElementById('splash');
  if (!s) return 0;
  let n = 0;
  const anims = document.getAnimations ? document.getAnimations() : [];
  for (const a of anims) {
    try { a.pause(); a.currentTime = t; n++; } catch (e) {}
  }
  return n;
}"""


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest")
    css, pr, tr = read("style.css"), read("privacy.html"), read("terms.html")
    P.ok("정적: 버전·캐시 6.6.35 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
         all(s in idx for s in ("style.css?v=6.6.35", "legal.js?v=6.6.35", "analytics.js?v=6.6.35", "app.js?v=6.6.35",
                                "sw.js?v=6.6.35", "manifest.webmanifest?v=6.6.35"))
         and "const VERSION = 'juchagak-6.6.35';" in sw and '"version": "6.6.35"' in man
         and "const VERSION = 'v6.6.35';" in appjs and "PRODID:-//juchagak//v6.6.35//KO" in appjs)
    P.ok("정적: privacy.html·terms.html legal.js?v=6.6.35",
         "legal.js?v=6.6.35" in pr and "legal.js?v=6.6.35" in tr)
    P.ok("정적: SPLASH_HOLD_MS = 1200 · SPLASH_OUT_MS = 250 · SPLASH_SKIP_MS = 120 · 최소 홀드 220 유지",
         "const SPLASH_HOLD_MS = 1200;" in appjs and "const SPLASH_OUT_MS = 250;" in appjs
         and "const SPLASH_SKIP_MS = 120;" in appjs and "Math.max(220, SPLASH_HOLD_MS - elapsed)" in appjs)
    P.ok("정적: v6.6.34 제스처 가드·종료 창·첫 실행 안내 타이밍 무손상",
         "function gestureActivationActive()" in appjs and "function armHomeGuardFromGesture" in appjs and "function maybeArmHomeGuard()" in appjs
         and "Math.max(700, splashMs + 300)" in appjs)
    s0 = idx.index('<svg class="splashMark"'); s1 = idx.index('</svg>', s0)
    svg = idx[s0:s1]
    P.ok("정적: index.html 스플래시 SVG path 4개 클래스 — gTop(ㄱ 흰색) · gAhV/gAhH(ㅏ) · gBot(받침 민트 #0FB5A6)",
         'class="gTop"' in svg and 'class="gAhV"' in svg and 'class="gAhH"' in svg and 'class="gBot"' in svg
         and svg.index('class="gTop"') < svg.index('class="gAhV"') < svg.index('class="gAhH"') < svg.index('class="gBot"'))
    P.ok("정적: style.css [각] 조립 애니메이션 — gTopIn 0s · gAhVIn .16s · gAhHIn .2s · gBotIn .34s(오버슈트) · gBotGlow .44s · splashMarkKick .44s",
         "animation:gTopIn .24s cubic-bezier(.2,.8,.2,1) 0s both" in css
         and "animation:gAhVIn .2s cubic-bezier(.2,.8,.2,1) .16s both" in css
         and "animation:gAhHIn .2s cubic-bezier(.2,.8,.2,1) .2s both" in css
         and "gBotIn .24s cubic-bezier(.5,0,.28,1.5) .34s both" in css
         and "gBotGlow .42s ease-out .44s both" in css
         and "splashMarkKick .3s cubic-bezier(.3,.7,.3,1) .44s" in css
         and "transform-box:fill-box" in css)
    P.ok("정적: 텍스트 지연 — 주차각 .5s · 슬로건 .62s · reduced-motion 전역 규칙 유지",
         "animation:splashUp .4s cubic-bezier(.2,.7,.2,1) .5s both" in css
         and "animation:splashUp .36s cubic-bezier(.2,.7,.2,1) .62s both" in css
         and "@media (prefers-reduced-motion:reduce){\n  *{animation:none !important; transition:none !important}" in css)


def measure(ctx, page, base, live, wait_gone=True):
    page.add_init_script(SP_OBS)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => window.__sp && window.__sp.t0", timeout=15000)
    if wait_gone:
        page.wait_for_function("() => window.__sp.goneAt", timeout=8000)
    return page.evaluate("() => window.__sp")


def check_browser(browser, base, live, tag="LOCAL"):
    pfx = ("[LIVE] " if live else "")
    # ---------- S1: 자동 종료 실측 ----------
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    page = ctx.new_page(); P.wire(page, logs)
    sp = measure(ctx, page, base, live)
    hold = (sp["outAt"] - sp["t0"]) if sp["outAt"] else None
    total = (sp["goneAt"] - sp["t0"]) if sp["goneAt"] else None
    P.ok(pfx + "[S1] 자동 종료 — 홀드 ~1.2초(outAt−t0 1050~1500ms) · 페이드 0.25초 · 총 ~1.45초(goneAt−t0 1300~2100ms) · 오류 0",
         hold is not None and total is not None and 1050 <= hold <= 1500 and 1300 <= total <= 2100
         and not logs["console"] and not logs["pageerror"],
         {"outAt-t0": round(hold) if hold else None, "goneAt-t0": round(total) if total else None,
          "out-gone": round(sp["goneAt"] - sp["outAt"]) if sp["outAt"] else None, "anim": sp["anim"]})
    P.ok(pfx + "[S1] 조립 애니메이션 적용 — gTop·gAhV·gAhH·gBot 모두 애니메이션 · 텍스트 지연 0.5s/0.62s",
         all(sp["anim"].get(k) and sp["anim"].get(k) != "none" for k in ("gTop", "gAhV", "gAhH", "gBot"))
         and sp["anim"].get("name") == "0.5s" and sp["anim"].get("slogan") == "0.62s", sp["anim"])
    # 같은 세션 재방문 → 스플래시 없음
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(300)
    again = page.evaluate("() => ({ has: !!document.getElementById('splash'), seen: document.documentElement.classList.contains('splashSeen') })")
    P.ok(pfx + "[S3] 같은 세션 재방문 — 스플래시 즉시 숨김(splashSeen)", again["has"] is False and again["seen"] is True, again)
    ctx.close()

    # ---------- S2: 탭 스킵 즉시 ----------
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    page = ctx.new_page(); P.wire(page, logs)
    page.add_init_script(SP_OBS)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#splash", timeout=5000)
    page.wait_for_timeout(120)
    t_tap = page.evaluate("() => performance.now()")
    page.touchscreen.tap(195, 420)
    page.wait_for_function("() => window.__sp && window.__sp.goneAt", timeout=3000)
    sp2 = page.evaluate("() => window.__sp")
    skip_ms = sp2["goneAt"] - t_tap
    fade_ms = (sp2["outAt"] - t_tap) if sp2["outAt"] else None
    P.ok(pfx + "[S2] 탭 스킵 즉시 — 탭 직후 .is-out(0.12s 스킵 페이드) · 탭 뒤 0.2초 안 제거 · 1.2초 홀드 전에 끝남",
         skip_ms is not None and skip_ms < 260 and fade_ms is not None and 0 <= fade_ms < 150
         and t_tap - sp2["t0"] < 1000 and not logs["pageerror"],
         {"tap→gone": round(skip_ms), "tap→out": round(fade_ms) if fade_ms is not None else None,
          "tap_elapsed": round(t_tap - sp2["t0"])})
    ctx.close()

    # ---------- S4: prefers-reduced-motion ----------
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    ctx.close()
    kw = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
              user_agent=P.UA, locale="ko-KR", timezone_id="Asia/Seoul", color_scheme="light", reduced_motion="reduce")
    ctx = browser.new_context(**kw)
    ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); } catch (e) {}")
    if not live:
        ctx.route(P.re.compile(r"https://www\.googletagmanager\.com/gtag/js.*"),
                  lambda r: r.fulfill(status=200, content_type="application/javascript", body=P.GTAG_STUB))
        ctx.route(P.re.compile(r"https://[a-z0-9.]*google-analytics\.com/.*"), lambda r: r.fulfill(status=204, content_type="text/plain", body=""))
    page = ctx.new_page()
    page.add_init_script(SP_OBS)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => window.__sp && window.__sp.goneAt", timeout=8000)
    sp4 = page.evaluate("() => window.__sp")
    rm_total = sp4["goneAt"] - sp4["t0"]
    P.ok(pfx + "[S4] reduced-motion — animation none(정적 완성 로고) · 페이드 없이 ~1.2초 뒤 즉시 닫힘",
         all(sp4["anim"].get(k) == "none" for k in ("gTop", "gAhV", "gAhH", "gBot"))
         and 1050 <= rm_total <= 1750 and (sp4["goneAt"] - sp4["outAt"]) <= (220 if live else 60),
         {"anim": sp4["anim"], "goneAt-t0": round(rm_total), "close": round(sp4["goneAt"] - sp4["outAt"])})
    ctx.close()

    # ---------- S5: 조립 중간 프레임 캡처 ----------
    from PIL import Image
    frames = []
    for ms in (180, 400, 470, 950):
        ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
        page = ctx.new_page()
        page.goto(base, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("#splash .gBot", timeout=5000)
        n = page.evaluate(FREEZE_JS, ms)
        page.wait_for_timeout(60)
        out = os.path.join(DOWN, ("live_" if live else "local_") + f"splash_{ms:04d}ms.png")
        page.screenshot(path=out)
        frames.append({"ms": ms, "path": out, "anims": n})
        ctx.close()
    # 프레임별 픽셀 차이 — 조립이 실제로 진행되는지(서로 다른 그림인지) 확인
    imgs = [Image.open(f["path"]).convert("RGB") for f in frames]
    diffs = []
    for a, b in zip(imgs, imgs[1:]):
        pa, pb = a.load(), b.load()
        cnt = 0
        step = 4
        for y in range(0, a.height, step):
            for x in range(0, a.width, step):
                if pa[x, y] != pb[x, y]:
                    cnt += 1
        diffs.append(cnt)
    P.ok(pfx + "[S5] 조립 프레임 4장 캡처(0.18s / 0.40s / 0.47s 안착 / 0.95s 완성) — 프레임마다 그림이 달라 조립이 진행됨",
         len(frames) == 4 and all(d > 50 for d in diffs), {"diffs": diffs, "dir": DOWN})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default=LIVE_URL_DEFAULT)
    a = ap.parse_args()
    if not a.live:
        static_checks()
        httpd = P.serve(ROOT)
        base = f"http://127.0.0.1:{P.PORT}/"
    else:
        base = a.url
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        check_browser(browser, base, a.live)
        browser.close()
    if not a.live:
        httpd.shutdown()
    fail = [r for r in P.results if not r["ok"]]
    print(f"\n=== v6.6.35 SPLASH {'LIVE' if a.live else 'LOCAL'}: {len(P.results) - len(fail)}/{len(P.results)} PASS ===")
    json.dump({"results": P.results}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
