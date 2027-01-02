#!/usr/bin/env python3
"""주차각 v6.6.39 검증(구 v6.6.35 스플래시 검증서 갱신) — 민트 받침 ㄱ 여유 진입(0.30→0.75s·브레이크 0.75→1.03s) + 정차 순간 뿌연 웜 옐로우 아우라(치링—) + 2.2초 홀드 + '외 N건' 행사 전체 모달 (2027-01-02)

확인 항목
  · 정적: 버전·캐시 6.6.39 일괄(index/sw/manifest/app/legal/privacy/terms) · SPLASH_HOLD_MS=2200 · SPLASH_OUT_MS=250 · SPLASH_SKIP_MS=120
          · index.html 스플래시 SVG — gTop·gAhV·gAhH·gBot + 광택 스위프(clipPath#splashBotClip · linearGradient#splashSheenGrad · gBotSheen/gBotSheenBar)
            + 웜 옐로우 아우라(clipPath#splashCardClip · radialGradient#splashAuraGrad #FFE58F/#FFD454 · circle.gBotAura — gBot 뒤(배경)에 깔림)
          · style.css — .splash overflow:hidden · .splashMark overflow:visible · gBotIn(0.30s 출발, 0.45s cubic-bezier(.22,.61,.36,1), calc(-62vw * 12)·skewX(-8deg)·scaleX(1.14) — 왼쪽 바깥→오른쪽) ·
            gBotBrake(0.75s 출발, 0.28s, skewX(+6deg) 오른쪽 쏠림 → skewX(-2.5deg) 서스펜션 반동 → 1.03s 정차) · gBotGlow(웜 옐로우 drop-shadow .70s .75s) ·
            gBotAuraPulse(뿌연 아우라 opacity 0→.68→0 · .70s .75s) · gBotSheenShow/Sweep(부드러운 웜 화이트 .38s .75s, 700→1380 좌→우) ·
            splashMarkKick(.42s .75s — 민트 링 제거·은은한 웜 림만, 오른쪽 +4px 먼저) · 텍스트 지연 .98s/1.12s · prefers-reduced-motion 전역 규칙 유지 · v6.6.34 제스처 가드 잔존
          · 행사일 카드 — '+${extra}' 제거 · '외 ${extra}건' · button.vEvent[data-mact=day-events] · openDayEvents() · '행사 전체 (총 ${evs.length}건)' · .vEvent 버튼 CSS
  · 로컬 브라우저:
      [S1] 자동 종료 실측 — 첫 페인트 기준 ~2.2초 홀드 → 0.25초 페이드 → ~2.45초 DOM 제거 · 애니메이션 배선(gBotIn·gBotBrake·gBotGlow·gBotAuraPulse·gBotSheen*) · 텍스트 지연 0.98s/1.12s
      [S2] 탭 스킵 즉시 — 탭 뒤 ~0.12초 페이드로 즉시 사라짐 (2.2초 홀드 전)
      [S3] 같은 세션 재방문 시 스플래시 없음
      [S4] prefers-reduced-motion — 애니메이션 없음(정적 완성 로고 · 광택 opacity 0 · 아우라 opacity 0) · ~2.2초 뒤 즉시 닫힘
      [S5] 여유 진입·브레이크 기하 실측 — 0.30s 화면 바깥(왼쪽) 출발 / 0.38s 화면 안·로고 박스 왼쪽 바깥에서 오른쪽으로 진입 중(횡 skew<0) /
           0.48s·0.52s 전진 진입 중(제자리 왼쪽, 아우라 꺼짐) / 0.82s 브레이크 앞쏠림 피크(skewX+6°·translateX>0)+카드 반동(scale>1.015·translateX>0, 민트 링 없음) /
           0.86s·0.92s 부드러운 광택 스위프 + 뿌연 웜 옐로우 아우라(opacity .55~.70 · warm drop-shadow · 민트 색 아님) / 1.55s 완성(텍스트·아우라 꺼짐·제자리) · 가로 스크롤 0
      [S5] 캡처 6장(380ms 진입 · 480ms 진입 중 · 820ms 브레이크 피크 · 860ms 브레이크+광택+아우라 · 920ms 아우라 피크 · 1550ms 완성) → downloads/juchagak_v6638_splash/
      [S5] 아우라 픽셀 실측 — 캡처 820/860/920ms에서 웜 옐로우 픽셀(≥1500) 확실히 보이고 380/480/1550ms에서는 0
      [D1] 행사일 카드 탭 → '오늘 행사 전체 (총 N건)' 모달 · N행(홀 배지·시간·행사명) · 규모 큰 순 정렬 · 닫기·백드롭·뒤로가기 닫기
  · [--live] 실배포: app.js?v=6.6.39 · 실측 ~2.45초 · 캡처 6장(live_splash_0480ms.png · live_splash_0860ms.png · live_splash_0920ms.png 포함) + live_day_events_modal.png · 탭 스킵 · 행사 전체 모달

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
DOWN = os.path.join(WS, "downloads", "juchagak_v6638_splash")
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
        aura: cs('.gBotAura').animationName,
        auraDelay: cs('.gBotAura').animationDelay,
        auraDur: cs('.gBotAura').animationDuration,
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
  const m = document.querySelector('.splashMark'), g = document.querySelector('.gBot'), sh = document.querySelector('.gBotSheen'), au = document.querySelector('.gBotAura');
  const M = (e) => { const t = getComputedStyle(e).transform; if (!t || t === 'none') return { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 }; const v = t.slice(7, -1).split(',').map(Number); return { a: v[0], b: v[1], c: v[2], d: v[3], e: v[4], f: v[5] }; };
  return {
    vw: innerWidth, vh: innerHeight, scrollW: document.documentElement.scrollWidth,
    mark: R(m), gBot: R(g), markM: M(m), gBotM: M(g),
    auraOp: au ? +getComputedStyle(au).opacity : null, auraM: au ? M(au) : null,
    sheenOp: +getComputedStyle(sh).opacity, markShadow: getComputedStyle(m).boxShadow, gBotFilter: getComputedStyle(g).filter,
    nameOp: +getComputedStyle(document.querySelector('.splashName')).opacity,
    sloganOp: +getComputedStyle(document.querySelector('.splashSlogan')).opacity
  };
}"""


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest")
    css, pr, tr = read("style.css"), read("privacy.html"), read("terms.html")
    P.ok("정적: 버전·캐시 6.6.39 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
         all(s in idx for s in ("style.css?v=6.6.39", "legal.js?v=6.6.39", "analytics.js?v=6.6.39", "app.js?v=6.6.39",
                                "sw.js?v=6.6.39", "manifest.webmanifest?v=6.6.39"))
         and "const VERSION = 'juchagak-6.6.39';" in sw and '"version": "6.6.39"' in man
         and "const VERSION = 'v6.6.39';" in appjs and "PRODID:-//juchagak//v6.6.39//KO" in appjs)
    P.ok("정적: privacy.html·terms.html legal.js?v=6.6.39",
         "legal.js?v=6.6.39" in pr and "legal.js?v=6.6.39" in tr)
    P.ok("정적: SPLASH_HOLD_MS = 2200 · SPLASH_OUT_MS = 250 · SPLASH_SKIP_MS = 120 · 최소 홀드 220 유지",
         "const SPLASH_HOLD_MS = 2200;" in appjs and "const SPLASH_OUT_MS = 250;" in appjs
         and "const SPLASH_SKIP_MS = 120;" in appjs and "Math.max(220, SPLASH_HOLD_MS - elapsed)" in appjs)
    P.ok("정적: v6.6.34 제스처 가드·종료 창·첫 실행 안내 타이밍 무손상",
         "function gestureActivationActive()" in appjs and "function armHomeGuardFromGesture" in appjs and "function maybeArmHomeGuard()" in appjs
         and "Math.max(700, splashMs + 300)" in appjs)
    s0 = idx.index('<svg class="splashMark"'); s1 = idx.index('</svg>', s0)
    svg = idx[s0:s1]
    P.ok("정적: index.html 스플래시 SVG — gTop·gAhV·gAhH·gBot 순서 유지 + 광택 스위프(clipPath#splashBotClip·linearGradient#splashSheenGrad·gBotSheen·gBotSheenBar) + 웜 옐로우 아우라(clipPath#splashCardClip·radialGradient#splashAuraGrad #FFE58F/#FFD454·circle.gBotAura — gBot 뒤 배경)",
         'class="gTop"' in svg and 'class="gAhV"' in svg and 'class="gAhH"' in svg and 'class="gBot"' in svg
         and svg.index('class="gTop"') < svg.index('class="gAhV"') < svg.index('class="gAhH"') < svg.index('class="gBot"')
         and '<clipPath id="splashBotClip">' in svg and '<linearGradient id="splashSheenGrad"' in svg
         and 'class="gBotSheen"' in svg and 'class="gBotSheenBar"' in svg and 'clip-path="url(#splashBotClip)"' in svg
         and svg.index('class="gBot"') < svg.index('class="gBotSheen"')
         and '<clipPath id="splashCardClip">' in svg and '<radialGradient id="splashAuraGrad"' in svg
         and 'stop-color="#FFE58F"' in svg and 'stop-color="#FFD454"' in svg
         and '<circle class="gBotAura" cx="471" cy="705" r="430" fill="url(#splashAuraGrad)"/>' in svg
         and 'stop-color="#FFF3C4" stop-opacity=".55"' in svg
         and svg.index('<rect width="1024" height="1024" rx="224" fill="#0F172A"/>') < svg.index('class="gBotAura"') < svg.index('class="gBot"'))
    P.ok("정적: style.css — .splash overflow:hidden(뷰포트 밖 클립·가로 스크롤 0) · .splashMark overflow:visible(로고 박스 밖 비행)",
         "position:fixed; inset:0; z-index:9999; overflow:hidden;" in css
         and "display:block; border-radius:22%; overflow:visible;" in css)
    P.ok("정적: 여유 진입·브레이크·아우라 배선 — gBotIn .45s .3s / gBotBrake .28s .75s forwards / gBotGlow .70s .75s / gBotAuraPulse .70s .75s / sheen .38s .75s / splashMarkKick .42s .75s",
         "gBotIn .45s cubic-bezier(.22,.61,.36,1) .3s both" in css
         and "gBotBrake .28s cubic-bezier(.3,.6,.35,1) .75s forwards" in css
         and "gBotGlow .70s ease-out .75s both" in css
         and ".splashMark .gBotAura{transform-box:fill-box; transform-origin:center; opacity:0; animation:gBotAuraPulse .70s cubic-bezier(.16,.68,.32,1) .75s both}" in css
         and "gBotSheenShow .38s linear .75s both" in css
         and "gBotSheenSweep .38s cubic-bezier(.3,.5,.5,1) .75s both" in css
         and "splashMarkKick .42s cubic-bezier(.25,.6,.35,1) .75s" in css
         and "transform-box:fill-box" in css)
    P.ok("정적: 키프레임 — gBotIn calc(-62vw * 12)·skewX(-8deg)·scaleX(1.14)(좌→우 유지) / gBotBrake skewX(+6deg)→skewX(-2.5deg)→정차 / 카드 반동+은은한 웜 림(민트 링 제거) / gBotAuraPulse 0→.68→0 · scale .70→1.12 / gBotGlow 웜 옐로우 drop-shadow / gBotSheenShow 부드러운 .55 · Sweep 700→1380 유지",
         "from{transform:translateX(calc(-62vw * 12)) skewX(-8deg) scaleX(1.14)}" in css
         and "25%{transform:translateX(28%) skewX(6deg) scaleX(.93)}" in css
         and "58%{transform:translateX(-8%) skewX(-2.5deg) scaleX(1.04)}" in css
         and "82%{transform:translateX(3%) skewX(1deg) scaleX(.99)}" in css
         and "14%{transform:scale(1.045) translateX(4px); box-shadow:0 0 0 1px rgba(255,240,200,.20)" in css
         and "30%{transform:scale(1.012) translateX(-2.5px)}" in css
         and "@keyframes gBotAuraPulse{0%{opacity:0; transform:scale(.70)} 20%{opacity:.68; transform:scale(.96)} 55%{opacity:.42; transform:scale(1.04)} 100%{opacity:0; transform:scale(1.12)}}" in css
         and "@keyframes gBotGlow{0%{filter:drop-shadow(0 0 0 rgba(255,229,143,0))} 24%{filter:drop-shadow(0 0 10px rgba(255,229,143,.75)) drop-shadow(0 0 28px rgba(255,212,84,.45))} 100%{filter:drop-shadow(0 0 0 rgba(255,229,143,0))}}" in css
         and "@keyframes gBotSheenShow{0%{opacity:0} 8%{opacity:.55} 70%{opacity:.42} 100%{opacity:0}}" in css
         and "@keyframes gBotSheenSweep{from{transform:translateX(700px)} to{transform:translateX(1380px)}}" in css
         and "0 0 0 2px rgba(47,217,200" not in css and "0 0 34px 6px rgba(47,217,200" not in css
         and "rgba(47,217,200,.95)" not in css and "rgba(47,217,200,.6)" not in css
         and "translateX(calc(62vw * 12))" not in css and "translateX(-28%) skewX(-6deg)" not in css
         and "translateX(-4px); box-shadow" not in css)
    P.ok("정적: 텍스트 지연 — 주차각 .98s · 슬로건 1.12s · reduced-motion 전역 규칙 유지",
         "animation:splashUp .42s cubic-bezier(.2,.7,.2,1) .98s both" in css
         and "animation:splashUp .35s cubic-bezier(.2,.7,.2,1) 1.12s both" in css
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
    P.ok(pfx + "[S1] 애니메이션 배선 — gBot(gBotIn,gBotBrake,gBotGlow) · gBotAura(gBotAuraPulse .70s .75s) · gBotSheen · gBotSheenBar · 텍스트 지연 0.98s/1.12s · overflow(visible/hidden)",
         all(k in (a.get("gBot") or "") for k in ("gBotIn", "gBotBrake", "gBotGlow"))
         and a.get("aura") == "gBotAuraPulse" and a.get("auraDur") == "0.7s" and a.get("auraDelay") == "0.75s"
         and a.get("sheen") == "gBotSheenShow" and a.get("bar") == "gBotSheenSweep"
         and all(a.get(k) and a.get(k) != "none" for k in ("gTop", "gAhV", "gAhH"))
         and a.get("name") == "0.98s" and a.get("slogan") == "1.12s"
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
      aura: q('.gBotAura').animationName, auraOp: +q('.gBotAura').opacity,
      sheenOp: +q('.gBotSheen').opacity, mark: q('.splashMark').animationName, gTop: q('.gTop').animationName,
      gBotM: getComputedStyle(document.querySelector('.gBot')).transform }; }""")
    page.wait_for_function("() => window.__sp && window.__sp.goneAt", timeout=9000)
    sp4 = page.evaluate("() => window.__sp")
    rm_total = sp4["goneAt"] - sp4["t0"]
    P.ok(pfx + "[S4] reduced-motion — animation none(정적 완성 로고) · 광택·아우라 opacity 0 · 페이드 없이 ~2.2초 뒤 즉시 닫힘",
         all(rm_geom[k] == "none" for k in ("gBot", "sheen", "bar", "aura", "mark", "gTop")) and rm_geom["sheenOp"] == 0 and rm_geom["auraOp"] == 0
         and rm_geom["gBotM"] in ("none", "matrix(1, 0, 0, 1, 0, 0)")
         and 2050 <= rm_total <= 3100 and (sp4["goneAt"] - sp4["outAt"]) <= (220 if live else 60),
         {"geom": rm_geom, "goneAt-t0": round(rm_total), "close": round(sp4["goneAt"] - sp4["outAt"])})
    ctx.close()

    # ---------- S5: 여유 진입·브레이크·아우라 기하 실측 ----------
    frames = {}
    for ms in (300, 380, 480, 520, 820, 860, 920, 1550):
        ctx, page, g = probe_frame(browser, base, live, ms)
        frames[ms] = g
        ctx.close()
    g300, g380, g480, g520, g820, g860, g920, g1550 = (frames[k] for k in (300, 380, 480, 520, 820, 860, 920, 1550))
    homeL, homeR = g1550["gBot"]["l"], g1550["gBot"]["r"]
    P.ok(pfx + "[S5] 0.30s 출발 — 화면 바깥(왼쪽): gBot 오른쪽 끝 ≤ 0 · skewX(-8deg)·scaleX(1.14) 스트레치 상태",
         g300["gBot"]["r"] <= 1 and g300["gBotM"]["a"] > 1.05 and g300["gBotM"]["c"] < -0.03,
         {"gBot": g300["gBot"], "vw": g300["vw"], "m": g300["gBotM"]})
    P.ok(pfx + "[S5] 0.38s — 화면 안 + 로고 박스 왼쪽 바깥에서 오른쪽으로 감속 진입 중(오른쪽 끝 < 로고 왼쪽 끝 · 화면 밖으로 잘리지 않음 · 왼쪽 기울어짐 skewX<0 유지)",
         g380["gBot"]["r"] < g380["mark"]["l"] - 4 and 0 < g380["gBot"]["r"] and g380["gBot"]["l"] >= -1
         and g380["gBotM"]["c"] < -0.01 and g380["gBotM"]["a"] > 1.01 and g380["scrollW"] == g380["vw"],
         {"markL": g380["mark"]["l"], "gBot": g380["gBot"], "vw": g380["vw"], "m": g380["gBotM"], "scrollW": g380["scrollW"]})
    P.ok(pfx + "[S5] 0.48s 전진 진입 중 — 제자리보다 왼쪽 30px 이상 · 화면 안 · skewX<0 · 아직 아우라·광택 꺼짐",
         homeL - g480["gBot"]["l"] >= 30 and g480["gBot"]["l"] > 0 and g480["gBotM"]["c"] < -0.01
         and g480["auraOp"] == 0 and g480["sheenOp"] == 0 and g480["scrollW"] == g480["vw"],
         {"homeL": homeL, "g480": g480["gBot"], "m": g480["gBotM"], "auraOp": g480["auraOp"], "sheenOp": g480["sheenOp"]})
    P.ok(pfx + "[S5] 0.52s 거의 제자리 직전 — 제자리보다 왼쪽 20px 이상 · 오른쪽 끝이 제자리 오른쪽 끝보다 왼쪽 · skewX<0 · scale>1 · 아우라 꺼짐",
         homeL - g520["gBot"]["l"] >= 20 and g520["gBot"]["r"] < homeR and g520["gBotM"]["c"] < -0.01 and g520["gBotM"]["a"] > 1.005
         and g520["auraOp"] == 0,
         {"homeL": homeL, "homeR": homeR, "g520": g520["gBot"], "m": g520["gBotM"], "auraOp": g520["auraOp"]})
    P.ok(pfx + "[S5] 0.82s 브레이크 앞쏠림 피크 — gBot 오른쪽 쏠림(skewX +6°·translate>0·scaleX .93) + 카드 오른쪽 반동(scale>1.015 · translateX>0) · 민트 링 없음(은은한 웜 림만)",
         g820["gBotM"]["c"] > 0.03 and g820["gBotM"]["e"] > 30 and g820["gBotM"]["a"] < 0.97
         and g820["markM"]["a"] > 1.015 and g820["markM"]["e"] >= 0.8
         and "47, 217, 200" not in g820["markShadow"] and "255, 240, 202" in g820["markShadow"],
         {"gBotM": g820["gBotM"], "markM": g820["markM"], "shadow": g820["markShadow"][:120]})
    P.ok(pfx + "[S5] 0.86s 브레이크+광택+아우라 — 부드러운 광택 스위프(0.35≤opacity≤0.60) · 뿌연 웜 옐로우 아우라(0.55≤opacity≤0.70) · 웜 drop-shadow 켜짐 · 민트 링 0",
         0.35 <= g860["sheenOp"] <= 0.60 and 0.55 <= g860["auraOp"] <= 0.70
         and "255, 229, 143" in g860["gBotFilter"] and "0px 0px 0px" not in g860["gBotFilter"]
         and "47, 217, 200" not in g860["markShadow"] and "255, 243, 209" in g860["markShadow"],
         {"sheenOp": g860["sheenOp"], "auraOp": g860["auraOp"], "auraM": g860["auraM"],
          "filter": g860["gBotFilter"][:140], "shadow": g860["markShadow"][:100]})
    P.ok(pfx + "[S5] 0.92s 아우라 뚜렷 — 뿌연 웜 옐로우 아우라 0.50≤opacity≤0.70 · scale≈1 · 부드러운 광택·웜 글로우 계속",
         0.50 <= g920["auraOp"] <= 0.70 and 0.97 <= g920["auraM"]["a"] <= 1.02
         and g920["sheenOp"] >= 0.35 and "255, 229, 143" in g920["gBotFilter"],
         {"auraOp": g920["auraOp"], "auraM": g920["auraM"], "sheenOp": g920["sheenOp"], "filter": g920["gBotFilter"][:140]})
    P.ok(pfx + "[S5] 1.55s 완성 — 주차각·슬로건 보임 · 광택·아우라·글로우 꺼짐 · gBot·카드 제자리(transform 원복) · 가로 넘침 0",
         g1550["nameOp"] >= 0.99 and g1550["sloganOp"] >= 0.99 and g1550["sheenOp"] == 0 and g1550["auraOp"] == 0
         and "0px 0px 0px" in g1550["gBotFilter"]
         and abs(g1550["gBotM"]["e"]) < 0.5 and abs(g1550["gBotM"]["c"]) < 0.005
         and abs(g1550["markM"]["a"] - 1) < 0.005 and g1550["scrollW"] == g1550["vw"],
         {"nameOp": g1550["nameOp"], "sloganOp": g1550["sloganOp"], "sheenOp": g1550["sheenOp"], "auraOp": g1550["auraOp"],
          "gBotM": g1550["gBotM"], "markM": g1550["markM"], "scrollW": g1550["scrollW"]})

    # ---------- S5 캡처 6장: 380ms 진입 · 480ms 진입 중 · 820ms 브레이크 피크 · 860ms 브레이크+광택+아우라 · 920ms 아우라 · 1550ms 완성 ----------
    from PIL import Image
    import numpy as np
    caps = []
    for ms in (380, 480, 820, 860, 920, 1550):
        ctx, page, g = probe_frame(browser, base, live, ms)
        out = os.path.join(DOWN, ("live_" if live else "local_") + f"splash_{ms:04d}ms.png")
        page.screenshot(path=out)
        caps.append({"ms": ms, "path": out, "anims": g["anims"]})
        ctx.close()
    arrs = [np.asarray(Image.open(c["path"]).convert("RGB")).astype(int) for c in caps]
    diffs = []
    for a, b in zip(arrs, arrs[1:]):
        diffs.append(int((a[::4, ::4] != b[::4, ::4]).any(axis=-1).sum()))
    P.ok(pfx + "[S5] 캡처 6장(380ms 진입 · 480ms 진입 중 · 820ms 브레이크 피크 · 860ms 브레이크+광택+아우라 · 920ms 아우라 · 1550ms 완성) — 프레임마다 그림이 달라 모션이 진행됨",
         len(caps) == 6 and all(d > 50 for d in diffs),
         {"diffs": diffs, "dir": DOWN, "files": [os.path.basename(c["path"]) for c in caps]})
    warm = {}
    for c, a in zip(caps, arrs):
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        warm[c["ms"]] = int(((R - B >= 15) & (R >= 40)).sum())
    P.ok(pfx + "[S5] 아우라 픽셀 실측 — 웜 옐로우 픽셀(R−B≥15·R≥40) 820/860/920ms 모두 ≥1500개(뿌연 노란빛 확인) · 380/480/1550ms 0개",
         warm[820] >= 1500 and warm[860] >= 1500 and warm[920] >= 1500 and warm[380] == 0 and warm[480] == 0 and warm[1550] == 0,
         {"warm_px": warm, "files": [c["path"] for c in caps if c["ms"] in (480, 860, 920)]})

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
    print(f"\n=== v6.6.39 SPLASH {'LIVE' if a.live else 'LOCAL'}: {len(P.results) - len(fail)}/{len(P.results)} PASS ===")
    json.dump({"results": P.results}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
