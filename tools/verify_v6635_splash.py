#!/usr/bin/env python3
"""주차각 v6.6.37 검증(구 v6.6.35 스플래시 검증서 갱신) — 민트 받침 ㄱ 화면 바깥 왼쪽→오른쪽 고속 진입·주차 브레이크(오른쪽 쏠림)·반짝임 + 2.2초 홀드 + '외 N건' 행사 전체 모달 (2027-01-02)

확인 항목
  · 정적: 버전·캐시 6.6.37 일괄(index/sw/manifest/app/legal/privacy/terms) · SPLASH_HOLD_MS=2200 · SPLASH_OUT_MS=250 · SPLASH_SKIP_MS=120
          · index.html 스플래시 SVG — gTop·gAhV·gAhH·gBot + 광택 스위프용 defs(clipPath#splashBotClip · linearGradient#splashSheenGrad · gBotSheen/gBotSheenBar)
          · style.css — .splash overflow:hidden · .splashMark overflow:visible · gBotIn(0.26s 출발, calc(-62vw * 12)·skewX(-8deg)·scaleX(1.14) — 왼쪽 바깥→오른쪽) ·
            gBotBrake(0.50s, skewX(+6deg) 오른쪽 쏠림 → skewX(-2.5deg) 서스펜션 반동 → 정차) · gBotGlow · gBotSheenShow/Sweep(700→1380 좌→우) · splashMarkKick(민트 링 박스섀도·오른쪽 +4px 먼저) ·
            텍스트 지연 .65s/.77s · prefers-reduced-motion 전역 규칙 유지 · v6.6.34 제스처 가드 잔존
          · 행사일 카드 — '+${extra}' 제거 · '외 ${extra}건' · button.vEvent[data-mact=day-events] · openDayEvents() · '행사 전체 (총 ${evs.length}건)' · .vEvent 버튼 CSS
  · 로컬 브라우저:
      [S1] 자동 종료 실측 — 첫 페인트 기준 ~2.2초 홀드 → 0.25초 페이드 → ~2.45초 DOM 제거 · 애니메이션 배선(gBotIn·gBotBrake·gBotGlow·gBotSheen*) · 텍스트 지연 0.65s/0.77s
      [S2] 탭 스킵 즉시 — 탭 뒤 ~0.12초 페이드로 즉시 사라짐 (2.2초 홀드 전)
      [S3] 같은 세션 재방문 시 스플래시 없음
      [S4] prefers-reduced-motion — 애니메이션 없음(정적 완성 로고 · 광택 opacity 0) · ~2.2초 뒤 즉시 닫힘
      [S5] 고속 진입·브레이크 기하 실측 — 0.20s 화면 바깥(왼쪽) 출발 / 0.34s 화면 안·로고 박스 왼쪽 바깥에서 오른쪽으로 고속 진입(횡 skew<0) /
           0.48s 착지 / 0.54s 브레이크 쏠림(오른쪽: skewX>0·translateX>0)+카드 흔들림(scale>1.02·translateX>0) / 0.56s 광택 스위프·민트 글로우 / 1.05s 완성 · 가로 스크롤 0
      [S5] 캡처 4장(340ms 진입 · 480ms 착지 · 560ms 반짝임 · 1050ms 완성) → downloads/juchagak_v6637_splash/
      [D1] 행사일 카드 탭 → '오늘 행사 전체 (총 N건)' 모달 · N행(홀 배지·시간·행사명) · 규모 큰 순 정렬 · 닫기·백드롭·뒤로가기 닫기
  · [--live] 실배포: app.js?v=6.6.37 · 실측 ~2.45초 · 캡처 4장 + live_day_events_modal.png · 탭 스킵 · 행사 전체 모달

실행: python3 tools/verify_v6635_splash.py
      python3 tools/verify_v6635_splash.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_v6631_patch as P  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

WS = P.WS
DOWN = os.path.join(WS, "downloads", "juchagak_v6637_splash")
os.makedirs(DOWN, exist_ok=True)
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"

SP_OBS = """(() => {
  window.__sp = { t0: null, outAt: null, goneAt: null, anim: {} };
  const hook = () => {
    const s = document.getElementById('splash');
    if (!s) return;
    window.__sp.t0 = window.__splashT0 || 0;
    try {
      const cs = (q) => getComputedStyle(s.querySelector(q));
      window.__sp.anim = {
        gTop: cs('.gTop').animationName,
        gAhV: cs('.gAhV').animationName,
        gAhH: cs('.gAhH').animationName,
        gBot: cs('.gBot').animationName,
        gBotDur: cs('.gBot').animationDuration,
        gBotDelay: cs('.gBot').animationDelay,
        sheen: cs('.gBotSheen').animationName,
        bar: cs('.gBotSheenBar').animationName,
        name: cs('.splashName').animationDelay,
        slogan: cs('.splashSlogan').animationDelay,
        markOverflow: cs('.splashMark').overflow || cs('.splashMark').overflowX,
        splashOverflow: getComputedStyle(s).overflow || getComputedStyle(s).overflowX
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

FREEZE_JS = """(t) => new Promise((resolve) => {
  /* 두 프레임 뒤에 멈춰야 모든 CSS 애니메이션이 시작 시각을 확정한 상태가 됩니다(지연 대기 중인 것 포함) */
  for (let i = 1; i < 100000; i++) clearTimeout(i);
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const s = document.getElementById('splash');
    if (!s) return resolve(0);
    let n = 0;
    const anims = document.getAnimations ? document.getAnimations() : [];
    for (const a of anims) {
      try { a.pause(); a.currentTime = t; n++; } catch (e) {}
    }
    requestAnimationFrame(() => resolve(n));
  }));
})"""

GEOM_JS = """() => {
  const R = (e) => { const b = e.getBoundingClientRect(); return { l: +b.left.toFixed(1), t: +b.top.toFixed(1), r: +b.right.toFixed(1), b: +b.bottom.toFixed(1) }; };
  const m = document.querySelector('.splashMark'), g = document.querySelector('.gBot'), sh = document.querySelector('.gBotSheen');
  const M = (e) => { const t = getComputedStyle(e).transform; if (!t || t === 'none') return { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 }; const v = t.slice(7, -1).split(',').map(Number); return { a: v[0], b: v[1], c: v[2], d: v[3], e: v[4], f: v[5] }; };
  return {
    vw: innerWidth, vh: innerHeight, scrollW: document.documentElement.scrollWidth,
    mark: R(m), gBot: R(g), markM: M(m), gBotM: M(g),
    sheenOp: +getComputedStyle(sh).opacity, markShadow: getComputedStyle(m).boxShadow, gBotFilter: getComputedStyle(g).filter,
    nameOp: +getComputedStyle(document.querySelector('.splashName')).opacity,
    sloganOp: +getComputedStyle(document.querySelector('.splashSlogan')).opacity
  };
}"""


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest")
    css, pr, tr = read("style.css"), read("privacy.html"), read("terms.html")
    P.ok("정적: 버전·캐시 6.6.37 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
         all(s in idx for s in ("style.css?v=6.6.37", "legal.js?v=6.6.37", "analytics.js?v=6.6.37", "app.js?v=6.6.37",
                                "sw.js?v=6.6.37", "manifest.webmanifest?v=6.6.37"))
         and "const VERSION = 'juchagak-6.6.37';" in sw and '"version": "6.6.37"' in man
         and "const VERSION = 'v6.6.37';" in appjs and "PRODID:-//juchagak//v6.6.37//KO" in appjs)
    P.ok("정적: privacy.html·terms.html legal.js?v=6.6.37",
         "legal.js?v=6.6.37" in pr and "legal.js?v=6.6.37" in tr)
    P.ok("정적: SPLASH_HOLD_MS = 2200 · SPLASH_OUT_MS = 250 · SPLASH_SKIP_MS = 120 · 최소 홀드 220 유지",
         "const SPLASH_HOLD_MS = 2200;" in appjs and "const SPLASH_OUT_MS = 250;" in appjs
         and "const SPLASH_SKIP_MS = 120;" in appjs and "Math.max(220, SPLASH_HOLD_MS - elapsed)" in appjs)
    P.ok("정적: v6.6.34 제스처 가드·종료 창·첫 실행 안내 타이밍 무손상",
         "function gestureActivationActive()" in appjs and "function armHomeGuardFromGesture" in appjs and "function maybeArmHomeGuard()" in appjs
         and "Math.max(700, splashMs + 300)" in appjs)
    s0 = idx.index('<svg class="splashMark"'); s1 = idx.index('</svg>', s0)
    svg = idx[s0:s1]
    P.ok("정적: index.html 스플래시 SVG — gTop·gAhV·gAhH·gBot 순서 유지 + 광택 스위프 defs(clipPath#splashBotClip·linearGradient#splashSheenGrad·gBotSheen·gBotSheenBar)",
         'class="gTop"' in svg and 'class="gAhV"' in svg and 'class="gAhH"' in svg and 'class="gBot"' in svg
         and svg.index('class="gTop"') < svg.index('class="gAhV"') < svg.index('class="gAhH"') < svg.index('class="gBot"')
         and '<clipPath id="splashBotClip">' in svg and '<linearGradient id="splashSheenGrad"' in svg
         and 'class="gBotSheen"' in svg and 'class="gBotSheenBar"' in svg and 'clip-path="url(#splashBotClip)"' in svg
         and svg.index('class="gBot"') < svg.index('class="gBotSheen"'))
    P.ok("정적: style.css — .splash overflow:hidden(뷰포트 밖 클립·가로 스크롤 0) · .splashMark overflow:visible(로고 박스 밖 비행)",
         "position:fixed; inset:0; z-index:9999; overflow:hidden;" in css
         and "display:block; border-radius:22%; overflow:visible;" in css)
    P.ok("정적: 고속 진입·주차 브레이크 배선 — gBotIn .24s .26s / gBotBrake .16s .5s forwards / gBotGlow .5s .5s / sheen .3s .48s / splashMarkKick .34s .5s",
         "gBotIn .24s cubic-bezier(.25,.4,.4,1) .26s both" in css
         and "gBotBrake .16s cubic-bezier(.3,.6,.35,1) .5s forwards" in css
         and "gBotGlow .5s ease-out .5s both" in css
         and "gBotSheenShow .3s linear .48s both" in css
         and "gBotSheenSweep .3s cubic-bezier(.3,.5,.5,1) .48s both" in css
         and "splashMarkKick .34s cubic-bezier(.25,.6,.35,1) .5s" in css
         and "transform-box:fill-box" in css)
    P.ok("정적: 키프레임(좌→우 반전) — gBotIn calc(-62vw * 12)·skewX(-8deg)·scaleX(1.14) / gBotBrake skewX(+6deg)→skewX(-2.5deg)→정차 / splashMarkKick 민트 링 box-shadow·+4px 먼저 / sheen translateX 700→1380 유지 · 구 방향(오른쪽 출발) 잔존 0",
         "from{transform:translateX(calc(-62vw * 12)) skewX(-8deg) scaleX(1.14)}" in css
         and "25%{transform:translateX(28%) skewX(6deg) scaleX(.93)}" in css
         and "58%{transform:translateX(-8%) skewX(-2.5deg) scaleX(1.04)}" in css
         and "82%{transform:translateX(3%) skewX(1deg) scaleX(.99)}" in css
         and "14%{transform:scale(1.045) translateX(4px); box-shadow:0 0 0 2px rgba(47,217,200,.9)" in css
         and "30%{transform:scale(1.012) translateX(-2.5px)}" in css
         and "@keyframes gBotSheenSweep{from{transform:translateX(700px)} to{transform:translateX(1380px)}}" in css
         and "@keyframes gBotSheenShow{0%{opacity:0} 4%{opacity:1} 82%{opacity:1} 100%{opacity:0}}" in css
         and "translateX(calc(62vw * 12))" not in css and "translateX(-28%) skewX(-6deg)" not in css
         and "translateX(-4px); box-shadow:0 0 0 2px rgba(47,217,200,.9)" not in css)
    P.ok("정적: 텍스트 지연 — 주차각 .65s · 슬로건 .77s · reduced-motion 전역 규칙 유지",
         "animation:splashUp .42s cubic-bezier(.2,.7,.2,1) .65s both" in css
         and "animation:splashUp .35s cubic-bezier(.2,.7,.2,1) .77s both" in css
         and "@media (prefers-reduced-motion:reduce){\n  *{animation:none !important; transition:none !important}" in css)
    # ---- 행사일 카드: '외 N건' + 눌러서 전체 행사 모달
    P.ok("정적: 행사일 카드 표기 — '+${extra}' 0건 · '외 ${extra}건' · button.vEvent[data-mact=day-events] · 오른쪽 화살표 evAr",
         "+${extra}" not in appjs and "` <em>외 ${extra}건</em>`" in appjs
         and '<button type="button" class="vEvent${tone}" data-mact="day-events"' in appjs
         and 'class="evAr" aria-hidden="true">›</span>' in appjs)
    P.ok("정적: openDayEvents() — eventsOn(v, state.date) 규모(cars) 큰 순→시작 시각 순 · 제목 '행사 전체 (총 ${evs.length}건)' · 홀 배지 evHall · 닫기 more wide · click 위임 day-events",
         "function openDayEvents()" in appjs
         and "const evs = eventsOn(v, date).slice().sort((a, b) => (Number(b.cars) || 0) - (Number(a.cars) || 0)" in appjs
         and "행사 전체 (총 ${evs.length}건)" in appjs
         and 'class="evHall"' in appjs and "modalOpen('sheetish', inner" in appjs
         and "if (k === 'day-events') { openDayEvents(); return; }" in appjs)
    P.ok("정적: .vEvent 버튼 리셋 CSS(width:100%·cursor:pointer·font:inherit) · .evAr · .evDay .evHall · 다크테마 evAr 색 유지",
         ".vEvent{\n  margin-top:9px; display:flex; flex-direction:column; gap:4px; min-width:0; width:100%;" in css
         and "font:inherit; color:inherit; text-align:left; cursor:pointer;" in css
         and ".vEvent .evAr{" in css and ".evDay .evHall{" in css
         and '[data-theme="dark"] .vEvent .evAr{color:#8FA6C8}' in css)


def measure(ctx, page, base, live, wait_gone=True):
    page.add_init_script(SP_OBS)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => window.__sp && window.__sp.t0", timeout=15000)
    if wait_gone:
        page.wait_for_function("() => window.__sp.goneAt", timeout=9000)
    return page.evaluate("() => window.__sp")


def probe_frame(browser, base, live, ms):
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    page = ctx.new_page()
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#splash .gBot", timeout=5000)
    n = page.evaluate(FREEZE_JS, ms)
    page.wait_for_timeout(60)
    g = page.evaluate(GEOM_JS)
    g["anims"] = n
    g["errs"] = logs["pageerror"]
    return ctx, page, g


def check_browser(browser, base, live, tag="LOCAL"):
    pfx = ("[LIVE] " if live else "")
    # ---------- S1: 자동 종료 실측 ----------
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=False, live=live)
    page = ctx.new_page(); P.wire(page, logs)
    sp = measure(ctx, page, base, live)
    hold = (sp["outAt"] - sp["t0"]) if sp["outAt"] else None
    total = (sp["goneAt"] - sp["t0"]) if sp["goneAt"] else None
    P.ok(pfx + "[S1] 자동 종료 — 홀드 ~2.2초(outAt−t0 2050~2900ms) · 페이드 0.25초 · 총 ~2.45초(goneAt−t0 2350~3600ms) · 오류 0",
         hold is not None and total is not None and 2050 <= hold <= 2900 and 2350 <= total <= 3600
         and not logs["console"] and not logs["pageerror"],
         {"outAt-t0": round(hold) if hold else None, "goneAt-t0": round(total) if total else None,
          "out-gone": round(sp["goneAt"] - sp["outAt"]) if sp["outAt"] else None, "anim": sp["anim"]})
    a = sp["anim"]
    P.ok(pfx + "[S1] 애니메이션 배선 — gBot(gBotIn,gBotBrake,gBotGlow) · gBotSheen · gBotSheenBar · 텍스트 지연 0.65s/0.77s · overflow(visible/hidden)",
         all(k in (a.get("gBot") or "") for k in ("gBotIn", "gBotBrake", "gBotGlow"))
         and a.get("sheen") == "gBotSheenShow" and a.get("bar") == "gBotSheenSweep"
         and all(a.get(k) and a.get(k) != "none" for k in ("gTop", "gAhV", "gAhH"))
         and a.get("name") == "0.65s" and a.get("slogan") == "0.77s"
         and a.get("markOverflow") == "visible" and a.get("splashOverflow") == "hidden", a)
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
    P.ok(pfx + "[S2] 탭 스킵 즉시 — 탭 직후 .is-out(0.12s 스킵 페이드) · 탭 뒤 0.3초 안 제거 · 2.2초 홀드 전에 끝남",
         skip_ms is not None and skip_ms < 300 and fade_ms is not None and -50 <= fade_ms < 160
         and t_tap - sp2["t0"] < 1600 and not logs["pageerror"],
         {"tap→gone": round(skip_ms), "tap→out": round(fade_ms) if fade_ms is not None else None,
          "tap_elapsed": round(t_tap - sp2["t0"])})
    ctx.close()

    # ---------- S4: prefers-reduced-motion ----------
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
    page.wait_for_selector("#splash .gBot", timeout=5000)
    rm_geom = page.evaluate("""() => { const q=(s)=>getComputedStyle(document.querySelector(s)); return {
      gBot: q('.gBot').animationName, sheen: q('.gBotSheen').animationName, bar: q('.gBotSheenBar').animationName,
      sheenOp: +q('.gBotSheen').opacity, mark: q('.splashMark').animationName, gTop: q('.gTop').animationName,
      gBotM: getComputedStyle(document.querySelector('.gBot')).transform }; }""")
    page.wait_for_function("() => window.__sp && window.__sp.goneAt", timeout=9000)
    sp4 = page.evaluate("() => window.__sp")
    rm_total = sp4["goneAt"] - sp4["t0"]
    P.ok(pfx + "[S4] reduced-motion — animation none(정적 완성 로고) · 광택 그룹 opacity 0 · 페이드 없이 ~2.2초 뒤 즉시 닫힘",
         all(rm_geom[k] == "none" for k in ("gBot", "sheen", "bar", "mark", "gTop")) and rm_geom["sheenOp"] == 0
         and rm_geom["gBotM"] in ("none", "matrix(1, 0, 0, 1, 0, 0)")
         and 2050 <= rm_total <= 3100 and (sp4["goneAt"] - sp4["outAt"]) <= (220 if live else 60),
         {"geom": rm_geom, "goneAt-t0": round(rm_total), "close": round(sp4["goneAt"] - sp4["outAt"])})
    ctx.close()

    # ---------- S5: 고속 진입·브레이크 기하 실측 ----------
    frames = {}
    for ms in (200, 340, 480, 540, 560, 1050):
        ctx, page, g = probe_frame(browser, base, live, ms)
        frames[ms] = g
        ctx.close()
    g200, g340, g480, g540, g560, g1050 = (frames[k] for k in (200, 340, 480, 540, 560, 1050))
    P.ok(pfx + "[S5] 0.20s 출발은 화면 바깥(왼쪽) — gBot 오른쪽 끝 ≤ 0 · skewX(-8deg)·scaleX(1.14) 스트레치 상태",
         g200["gBot"]["r"] <= 1 and g200["gBotM"]["a"] > 1.05 and g200["gBotM"]["c"] < -0.03,
         {"gBot": g200["gBot"], "vw": g200["vw"], "m": g200["gBotM"]})
    P.ok(pfx + "[S5] 0.34s — 화면 안 + 로고 박스 왼쪽 바깥에서 오른쪽으로 고속 진입 중(오른쪽 끝 < 로고 왼쪽 끝 · 화면 밖으로 잘리지 않음 · 왼쪽 기울어짐 skewX<0 유지)",
         g340["gBot"]["r"] < g340["mark"]["l"] - 4 and 0 < g340["gBot"]["r"] and g340["gBot"]["l"] >= -1
         and g340["gBotM"]["c"] < -0.01 and g340["gBotM"]["a"] > 1.01 and g340["scrollW"] == g340["vw"],
         {"markL": g340["mark"]["l"], "gBot": g340["gBot"], "vw": g340["vw"], "m": g340["gBotM"], "scrollW": g340["scrollW"]})
    P.ok(pfx + "[S5] 0.48s 착지 — gBot이 제자리(최종 위치 ±4px 안)로 들어옴",
         abs(g480["gBot"]["l"] - g1050["gBot"]["l"]) <= 4 and abs(g480["gBot"]["r"] - g1050["gBot"]["r"]) <= 4,
         {"g480": g480["gBot"], "g1050": g1050["gBot"]})
    P.ok(pfx + "[S5] 0.54s 브레이크 '찍' — gBot 오른쪽 쏠림(skewX>0·translate>0, 진행 방향) + 카드도 오른쪽 먼저 흔들림(scale>1.02 · translateX>0) + 민트 링 box-shadow",
         g540["gBotM"]["c"] > 0.03 and g540["gBotM"]["e"] > 30 and g540["markM"]["a"] > 1.02 and g540["markM"]["e"] >= 1
         and "47, 217, 200" in g540["markShadow"],
         {"gBotM": g540["gBotM"], "markM": g540["markM"], "shadow": g540["markShadow"][:120]})
    P.ok(pfx + "[S5] 0.56s 반짝임 — 광택 스위프 opacity 1 + gBot 민트 글로우(drop-shadow) 켜짐",
         g560["sheenOp"] >= 0.99 and "47, 217, 200" in g560["gBotFilter"] and "0px 0px 0px" not in g560["gBotFilter"],
         {"sheenOp": g560["sheenOp"], "filter": g560["gBotFilter"][:120]})
    P.ok(pfx + "[S5] 1.05s 완성 — 주차각·슬로건 보임 · 광택 꺼짐 · gBot·카드 제자리(transform 원복) · 가로 넘침 0",
         g1050["nameOp"] >= 0.99 and g1050["sloganOp"] >= 0.99 and g1050["sheenOp"] == 0
         and abs(g1050["gBotM"]["e"]) < 0.5 and abs(g1050["gBotM"]["c"]) < 0.005
         and abs(g1050["markM"]["a"] - 1) < 0.005 and g1050["scrollW"] == g1050["vw"],
         {"nameOp": g1050["nameOp"], "sloganOp": g1050["sloganOp"], "sheenOp": g1050["sheenOp"],
          "gBotM": g1050["gBotM"], "markM": g1050["markM"], "scrollW": g1050["scrollW"]})

    # ---------- S5 캡처 4장: 340ms(진입 중) · 480ms(착지) · 560ms(반짝임) · 1050ms(완성) ----------
    from PIL import Image
    caps = []
    for ms in (340, 480, 560, 1050):
        ctx, page, g = probe_frame(browser, base, live, ms)
        out = os.path.join(DOWN, ("live_" if live else "local_") + f"splash_{ms:04d}ms.png")
        page.screenshot(path=out)
        caps.append({"ms": ms, "path": out, "anims": g["anims"]})
        ctx.close()
    imgs = [Image.open(c["path"]).convert("RGB") for c in caps]
    diffs = []
    for a, b in zip(imgs, imgs[1:]):
        pa, pb = a.load(), b.load()
        cnt = 0
        for y in range(0, a.height, 4):
            for x in range(0, a.width, 4):
                if pa[x, y] != pb[x, y]:
                    cnt += 1
        diffs.append(cnt)
    P.ok(pfx + "[S5] 캡처 4장(340ms 진입 중 · 480ms 착지 · 560ms 반짝임 · 1050ms 완성) — 프레임마다 그림이 달라 모션이 진행됨",
         len(caps) == 4 and all(d > 50 for d in diffs),
         {"diffs": diffs, "dir": DOWN, "files": [os.path.basename(c["path"]) for c in caps]})

    # ---------- D1~D4: 행사일 카드 → '오늘 행사 전체' 모달 ----------
    ctx, logs = P.make_ctx(browser, skip_intro=True, skip_splash=True, live=live)
    page = ctx.new_page(); P.wire(page, logs)
    page.goto(base + "?v=olpark#/home", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    shown = page.evaluate("""() => {
      const pick = () => { const v = venue(); const today = isoDate();
        const days = [...new Set(allEvents(v).filter((e) => e.date >= today && eventsOn(v, e.date).length > 1).map((e) => e.date))].sort();
        return days.length ? days[0] : null; };
      let d = pick();
      if (d && d !== state.date) { state.date = d; state.pickHour = null; render(null); }
      return { date: state.date, n: eventsOn(venue(), state.date).length };
    }""")
    page.wait_for_selector("#view .vEvent", timeout=5000)
    page.wait_for_timeout(250)
    btn = page.evaluate("""() => { const e = document.querySelector('#view .vEvent'); if (!e) return null;
      const r = e.getBoundingClientRect(); return { tag: e.tagName, mact: e.dataset.mact, text: e.innerText.replace(/\\n+/g, ' | '),
        aria: e.getAttribute('aria-label') || '', arrow: !!e.querySelector('.evAr'), w: Math.round(r.width), sw: document.documentElement.scrollWidth }; }""")
    n = shown["n"]
    P.ok(pfx + "[D1] 행사일 카드가 버튼 — button.vEvent[data-mact=day-events] · '외 N건' 표기(+ 없음) · 화살표 › · 카드 폭 꽉 참 · 가로 넘침 0",
         btn is not None and btn["tag"] == "BUTTON" and btn["mact"] == "day-events" and btn["arrow"]
         and (f"외 {n - 1}건" in btn["text"] if n > 1 else True) and " +" not in btn["text"]
         and "행사 전체 보기" in btn["aria"] and btn["w"] > 280 and btn["sw"] == 390,
         {"shown": shown, "btn": btn})
    page.click("#view .vEvent")
    page.wait_for_selector("#modalWrap", timeout=3000)
    page.wait_for_timeout(350)
    md = page.evaluate("""() => { const w = document.querySelector('#modalWrap');
      const h = w.querySelector('.modalBox h2');
      const rows = [...w.querySelectorAll('.evDay')].map((r) => ({ t: (r.querySelector('.t') || {}).innerText || '',
        n: (r.querySelector('.n') || {}).innerText || '', hall: (r.querySelector('.evHall') || {}).innerText || '' }));
      const want = eventsOn(venue(), state.date).slice().sort((a, b) => (Number(b.cars) || 0) - (Number(a.cars) || 0) || String(a.start || '').localeCompare(String(b.start || ''))).map((e) => e.title);
      return { h2: h ? h.textContent : '', n: rows.length, rows, want, text: w.innerText, close: !!w.querySelector('.more.wide[data-mclose]'),
        back: !!w.querySelector('.modalBack[data-mclose]'), sw: document.documentElement.scrollWidth }; }""")
    out = os.path.join(DOWN, ("live_" if live else "local_") + "day_events_modal.png")
    page.screenshot(path=out)
    P.ok(pfx + "[D2] 카드 탭 → 모달 — 제목 '… 행사 전체 (총 N건)' · N행 전체(홀 배지·시작~종료 시간·행사명) · 규모 큰 순서 · 닫기·백드롭 있음",
         md["h2"].endswith(f"행사 전체 (총 {n}건)") and md["n"] == n
         and [r["n"] for r in md["rows"]] == md["want"]
         and all(r["hall"] and "~" in r["t"] and r["n"] for r in md["rows"])
         and md["close"] and md["back"] and md["sw"] == 390,
         {"h2": md["h2"], "n": md["n"], "first": md["rows"][0] if md["rows"] else None, "shot": out})
    P.ok(pfx + "[D2] 모달에 행사 제목 전부 노출" + (" — '성시경' 포함" if any("성시경" in w for w in md["want"]) else ""),
         all(w in md["text"] for w in md["want"]) and (("성시경" in md["text"]) if any("성시경" in w for w in md["want"]) else True),
         {"want_n": len(md["want"]), "has_sung": "성시경" in md["text"]})
    # 닫기 버튼
    page.click("#modalWrap .more.wide")
    page.wait_for_function("() => !document.querySelector('#modalWrap')", timeout=2000)
    closed1 = True
    # 백드롭
    page.click("#view .vEvent"); page.wait_for_selector("#modalWrap", timeout=3000); page.wait_for_timeout(250)
    page.click("#modalWrap .modalBack", position={"x": 20, "y": 20})
    page.wait_for_function("() => !document.querySelector('#modalWrap')", timeout=2000)
    closed2 = True
    # 뒤로가기
    page.click("#view .vEvent"); page.wait_for_selector("#modalWrap", timeout=3000); page.wait_for_timeout(250)
    page.go_back(); page.wait_for_timeout(450)
    backst = page.evaluate("() => ({ modal: !!document.querySelector('#modalWrap'), route: state.route })")
    P.ok(pfx + "[D3] 모달 닫기 3경로 — '닫기' 버튼 · 백드롭 탭 · 뒤로가기(홈 화면 유지) 모두 닫힘 · 오류 0",
         closed1 and closed2 and backst["modal"] is False and backst["route"] == "home"
         and not logs["pageerror"] and not [c for c in logs["console"] if "favicon" not in c.lower()],
         {"back": backst, "console": logs["console"][:3], "pageerror": logs["pageerror"][:3]})
    ctx.close()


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
    print(f"\n=== v6.6.37 SPLASH {'LIVE' if a.live else 'LOCAL'}: {len(P.results) - len(fail)}/{len(P.results)} PASS ===")
    json.dump({"results": P.results}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
