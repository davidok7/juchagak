#!/usr/bin/env python3
"""주차각 v6.6.26 검증 — 정식 출시 기념 · 실사용 후기 무료 이벤트 하단 슬림 배너 (v3 실크 · 미디엄 로즈 · ?reviewPreview=1)

확인 항목
  [정적]
   · 기본 OFF(REVIEW_EVENT_ENABLED = false) · 기간 상수(출시일 ~ +30일, KST) · 로컬 전용 ?reviewEvent=1 미리보기
   · 대표님 전용 ?reviewPreview=1 — 배포 주소에서도 강제 표시(호스트 검사 없음) · SWITCH OFF·날짜 우회 · ?reviewReset=1 숨김 저장 초기화
   · index.html 배너 마크업(hidden · 본문 2줄 · ✕ · 오늘 하루 열지 않기) · 차분한 문구(과장 표현 0)
   · CSS v3 실크(미디엄 로즈): 미세 사선 실크 결(repeating-linear-gradient 1px 0.03) + 대각선 실크 하이라이트 3겹(106deg)
     + 타원형 radial-gradient 광택·깊이 2겹 + 미디엄 로즈~더스티 로즈 3스톱(#983860→#AA4265→#BD4664),
     다크 더스티 로즈 실크(#7D2A45→#9B3958→#B24E6B), 밝은 끝단 대비 4.5+, 높이 64~72px, 터치 타깃 32px, 지도(mapmode) 숨김
   · 제목 '실사용 후기 무료 이벤트' — 360·390·412 한 줄 팃(FIT) · 모달 h2 동일 · 가운데 점 없음
   · legal.js 방침 2③ + verify_legal_sync.py 키 목록 · resetKeys/RESET_LABELS에 배너 숨김 포함
   · 접수 폼 URL 상수 비면 mailto:oring9@naver.com 폴백 + ① 거점 ② 도움 된 점 ③ 이메일(선택) 양식
  [브라우저 — 로컬 127.0.0.1]
   · 기본 로드(파라미터 없음): 배너 숨김(출시 전 노출 0) · 날짜 밖·스위치 OFF 가드
   · ?reviewEvent=1(로컬 전용): 360·390·412 × 낮·밤 — 높이 60~72px · 본문/탭바와 겹침 0 · 가로 넘침 0 · 터치 타깃 ≥32
   · ✕만: 이번 화면에서만 숨김(저장 0) → 새로 열면 다시 표시
   · '오늘 하루 열지 않기' 체크 + ✕: localStorage에 Date.now()+86400000 저장 → 새로 열어도 숨김 → 만료되면 다시 표시
   · 배너 본문 클릭 → 안내 모달(①②③ · 추첨 10명 PRO 1년 무료 · 정가 12,900원 → 0원 · mailto 양식) · 닫기
   · 지도 화면(.app.mapmode)에서는 숨김 · 콘솔 오류 0
  [브라우저 — 로컬 서버를 외부 도메인처럼 매핑(preview.test)한 배포 주소 시뮬레이션]
   · 기본 로드: 숨김 · ?reviewEvent=1: 숨김(localhost 전용 유지) · ?reviewPreview=1: 표시(날짜·스위치 우회)
   · ?reviewPreview=1&reviewReset=1: '오늘 하루 열지 않기' 저장 삭제 후 표시 · ✕ 닫기 정상 작동
스크린샷: downloads/juchagak_v6624_review_banner/ · downloads/juchagak_review_banner_v3_silk_390.png / _dark.png
실행: python3 tools/verify_v6624_review_banner.py
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6624_review_banner")
DOWN = os.path.dirname(OUT)
PORT = 8186
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
KEY = "juchagak.reviewBanner.hideUntil.v1"
LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": [],
}
results = []


def ok(name, cond, extra=""):
    results.append({"ok": bool(cond), "name": name})
    print(("PASS " if cond else "FAIL ") + name + (("  — " + json.dumps(extra, ensure_ascii=False)) if extra else ""), flush=True)


def read(f):
    return open(os.path.join(ROOT, f), encoding="utf-8").read()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    handler = lambda *a, **k: Quiet(*a, directory=ROOT, **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def weather_payload(temp=-3.0, pp=10, code=1, wind=5.0):
    now = datetime.now(KST)
    t0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    times = [(t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(48)]
    n = len(times)
    return {"latitude": 37.5, "longitude": 127.1, "timezone": "Asia/Seoul",
            "current": {"temperature_2m": temp, "precipitation": 0, "rain": 0, "snowfall": 0,
                        "weather_code": code, "wind_speed_10m": wind},
            "hourly": {"time": times, "precipitation_probability": [pp] * n,
                       "precipitation": [0] * n, "snowfall": [0] * n}}


def build_ctx(browser, w, h, theme, init_extra=None):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme=theme)
    ctx.add_init_script(
        "try { if (!localStorage.getItem('juchagak.intro.v1')) localStorage.setItem('juchagak.intro.v1', '2026-12-20');"
        " localStorage.setItem('juchagak.theme.v1', '\"%s\"'); } catch (e) {}" % theme
    )
    if init_extra:
        ctx.add_init_script(init_extra)
    logs = {"console": [], "pageerror": [], "bad": []}

    ctx.route(re.compile(r".*/api/live$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE)))
    ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
    ctx.route(re.compile(r".*/api/promo(\?.*)?$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
    ctx.route(re.compile(r".*/api/anon(\?.*)?$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
    ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
    ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
    ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
    ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
    ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:160])) if r.status >= 400 else None)


MEASURE = """() => {
  const q = (s) => document.querySelector(s);
  const r = (s) => { const e = q(s); if (!e) return null; const b = e.getBoundingClientRect();
    return {x:+b.x.toFixed(1), y:+b.y.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1),
            t:+b.top.toFixed(1), r:+b.right.toFixed(1), b:+b.bottom.toFixed(1), l:+b.left.toFixed(1)}; };
  const bar = q('#reviewBar');
  const cs = bar ? getComputedStyle(bar) : null;
  const title = q('.rvTitle'), meta = q('.rvMeta'), x = q('#reviewBarClose'), hide = q('#reviewBarHide'), open = q('#reviewBarOpen');
  const view = q('#view'), tab = q('#tabbar');
  return {
    hidden: bar ? bar.hidden : null,
    display: cs ? cs.display : null,
    hasClass: document.body.classList.contains('hasReviewBar'),
    bar: r('#reviewBar'), view: r('#view'), tab: r('#tabbar'), x: r('#reviewBarClose'), hide: r('#reviewBarHide'),
    open: r('#reviewBarOpen'),
    text: bar ? bar.innerText : '',
    badge: (q('.rvBadge') || {}).innerText || '',
    titleTxt: (q('.rvTitle') || {}).innerText || '',
    metaTxt: (q('.rvMeta') || {}).innerText || '',
    bg: cs ? cs.backgroundImage : '', bgColor: cs ? cs.backgroundColor : '',
    border: cs ? cs.borderTopColor : '',
    titleColor: title ? getComputedStyle(title).color : '',
    metaColor: meta ? getComputedStyle(meta).color : '',
    hideColor: hide ? getComputedStyle(hide).color : '',
    badgeColor: q('.rvBadge') ? getComputedStyle(q('.rvBadge')).color : '',
    badgeBg: q('.rvBadge') ? getComputedStyle(q('.rvBadge')).backgroundColor : '',
    xColor: x ? getComputedStyle(x).color : '',
    checkBg: q('.rvHide i') ? getComputedStyle(q('.rvHide i')).backgroundColor : '',
    titleFit: title ? { sw: title.scrollWidth, cw: title.clientWidth,
      h: +title.getBoundingClientRect().height.toFixed(1), fs: parseFloat(getComputedStyle(title).fontSize) } : null,
    hideChecked: hide ? hide.getAttribute('aria-checked') : null,
    hideBg: hide ? getComputedStyle(hide).backgroundColor : '',
    xBg: x ? getComputedStyle(x).backgroundColor : '',
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    vh: innerHeight, vw: innerWidth,
    modal: !!q('#modalWrap'),
    modalH2: (q('#modalWrap h2') || {}).innerText || '',
    modalText: q('#modalWrap') ? q('#modalWrap').innerText : '',
    modalList: Array.from(document.querySelectorAll('#modalWrap .mdList li')).map(e => e.innerText),
    goHref: (q('#reviewGo') || {}).getAttribute ? q('#reviewGo').getAttribute('href') : '',
    goTarget: (q('#reviewGo') || {}).getAttribute ? q('#reviewGo').getAttribute('target') : '',
    ls: (() => { try { return localStorage.getItem('juchagak.reviewBanner.hideUntil.v1'); } catch (e) { return null; } })(),
    toast: (q('.toast') || {}).innerText || ''
  };
}"""


def contrast_rgb(fg, bg):
    def lin(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    def lum(c):
        return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])
    a, b = lum(fg), lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def rgb(s):
    m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def composite(fg, alpha, bg):
    return tuple(round(fg[i] * alpha + bg[i] * (1 - alpha)) for i in range(3))


def cr_rgba(fg_str, bg):
    """rgba() 글자색을 배경 위에 합성했을 때의 대비."""
    m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)", fg_str or "")
    if not m:
        return 0
    c = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    a = float(m.group(4)) if m.group(4) is not None else 1.0
    return contrast_rgb(composite(c, a, bg), bg)


def main():
    os.makedirs(OUT, exist_ok=True)
    idx, appjs, css, legal = read("index.html"), read("app.js"), read("style.css"), read("legal.js")

    # ------------------------------------------------------------ 정적 검사
    ok("정적: 기본 OFF + REVIEW_EVENT_ENABLED=false · REVIEW_EVENT_START/END · REVIEW_BANNER_KEY · 24시간 상수",
       "const REVIEW_EVENT_ENABLED = false;" in appjs
       and "const REVIEW_EVENT_START = '2027-01-02T00:00:00+09:00';" in appjs
       and "const REVIEW_EVENT_END = '2027-02-01T23:59:59+09:00';" in appjs
       and "const REVIEW_BANNER_KEY = 'juchagak.reviewBanner.hideUntil.v1';" in appjs
       and "const REVIEW_BANNER_HIDE_MS = 24 * 60 * 60 * 1000;" in appjs
       and "const REVIEW_FORM_URL = '';" in appjs
       and "const REVIEW_MAIL_TO = 'oring9@naver.com';" in appjs)
    sd = datetime.fromisoformat("2027-01-02T00:00:00+09:00")
    ed = datetime.fromisoformat("2027-02-01T23:59:59+09:00")
    ok("정적: 기간 = 출시일(2027-01-02) ~ +30일(2027-02-01 23:59:59) · 30일 뒤 종료",
       (ed.date() - sd.date()).days == 30, {"days": (ed.date() - sd.date()).days})
    ok("정적: 로컬(localhost·127.0.0.1)에서만 ?reviewEvent=1 강제 — 배포 주소에서는 무시",
       "function reviewBannerDevForce()" in appjs and "reviewEvent=1" in appjs
       and "localhost|127\\.0\\.0\\.1" in appjs and "if (!REVIEW_EVENT_ENABLED && !forced) return false;" in appjs
       and "if (!forced && !reviewEventWindow(now)) return false;" in appjs)
    ok("정적: 대표님 전용 ?reviewPreview=1 — 호스트 검사 없음(배포 주소에서도 강제) · SWITCH OFF·날짜 우회 · ?reviewReset=1 저장 초기화",
       "function reviewBannerPreviewForce()" in appjs and "reviewPreview=1" in appjs
       and "function reviewBannerResetParam()" in appjs and "reviewReset=1" in appjs
       and "const forced = reviewBannerDevForce() || reviewBannerPreviewForce();" in appjs
       and "reviewBannerApplyReset();" in appjs
       and "localStorage.removeItem(REVIEW_BANNER_KEY)" in appjs)
    _pv = appjs.split("function reviewBannerPreviewForce()")[1].split("function reviewBannerResetParam()")[0] if "function reviewBannerPreviewForce()" in appjs else ""
    ok("정적: ?reviewPreview=1 은 location.search 만 검사(hostname 제한 없음) · REVIEW_EVENT_ENABLED 는 여전히 false",
       _pv != "" and "location.search" in _pv and "hostname" not in _pv
       and "const REVIEW_EVENT_ENABLED = false;" in appjs, {"pv": _pv.strip()[:200]})
    ok("정적: ✕만 → 이번 화면만 닫기(reviewBannerClosed) · 체크+✕ → Date.now()+REVIEW_BANNER_HIDE_MS 저장",
       "let reviewBannerClosed = false;" in appjs
       and "localStorage.setItem(REVIEW_BANNER_KEY, String(Date.now() + REVIEW_BANNER_HIDE_MS))" in appjs
       and "if (until && Date.now() < until) return false;" in appjs
       and "localStorage.removeItem(REVIEW_BANNER_KEY)" in appjs)
    ok("정적: index.html 배너 마크업 — hidden 기본 · 본문 2줄 · ✕ · 오늘 하루 열지 않기(role=checkbox)",
       'class="reviewBar" id="reviewBar" hidden' in idx
       and 'id="reviewBarOpen"' in idx and 'class="rvBadge">정식 출시 기념<' in idx
       and 'class="rvTitle">실사용 후기 무료 이벤트<' in idx
       and 'class="rvMeta">추첨 10명 PRO 1년 무료 · <span class="nw">정가 12,900원 → 0원</span></span>' in idx
       and 'id="reviewBarClose"' in idx and '>✕<' in idx
       and 'id="reviewBarHide"' in idx and 'role="checkbox" aria-checked="false"' in idx
       and '<span>오늘 하루 열지 않기</span>' in idx)
    ok("정적: 과장·호객 문구 0 (공짜 · 대박 · 12,900원 이득 · 선착순 · 한정)",
       all(s not in idx for s in ("공짜", "대박", "12,900원 이득", "선착순", "한정"))
       and all(s not in appjs for s in ("공짜", "대박", "12,900원 이득"))
       and all(s not in legal for s in ("공짜", "대박")))
    ok("정적: 제목 문구 — 배너 '실사용 후기 무료 이벤트' · 모달 h2·modalOpen 제목 동일 · 가운데 점 없음 · 배지 '정식 출시 기념' 유지",
       'class="rvTitle">실사용 후기 무료 이벤트<' in idx
       and '<h2>실사용 후기 무료 이벤트</h2>' in appjs
       and "modalOpen('', inner, '실사용 후기 무료 이벤트');" in appjs
       and 'class="rvBadge">정식 출시 기념<' in idx
       and "실사용 후기 · 무료" not in idx and "실사용 후기 · 무료" not in appjs
       and 'class="rvMeta">추첨 10명 PRO 1년 무료 · <span class="nw">정가 12,900원 → 0원</span></span>' in idx)
    ok("정적: CSS v3 실크(미디엄 로즈) — 미세 사선 실크 결(repeating-linear-gradient 112deg 1px 0.03) + 대각선 실크 하이라이트 3겹(106deg, alpha 0.45배) + 타원형 radial 광택·깊이 2겹 + 미디엄 로즈 베이스(#983860→#AA4265→#BD4664)",
       ".reviewBar{" in css
       and "repeating-linear-gradient(112deg,rgba(255,255,255,.03) 0 1px,rgba(255,255,255,0) 1px 4px)" in css
       and "linear-gradient(106deg," in css and "rgba(255,214,226,.099) 15%" in css and "rgba(255,214,226,.081) 57%" in css and "rgba(255,214,226,.054) 91%" in css
       and "radial-gradient(130% 160% at 18% -40%,rgba(255,232,238,.152) 0%,rgba(255,232,238,.048) 30%,rgba(255,255,255,0) 58%)" in css
       and "radial-gradient(90% 140% at 92% 140%,rgba(52,2,20,.36) 0%,rgba(52,2,20,0) 60%)" in css
       and "linear-gradient(135deg,#983860 0%,#AA4265 46%,#BD4664 100%)" in css
       and "border:1px solid rgba(255,255,255,.28)" in css
       and "inset 0 1px 0 rgba(255,232,238,.38)" in css
       and "color:#FFFFFF" in css
       and "background:rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.30); color:#FFFFFF;" in css
       and "color:rgba(255,255,255,.95)" in css
       and "@media (max-width:374px){" in css
       and ".rvTitle{font-size:13px; letter-spacing:-.04em}" in css)
    ok("정적: CSS 다크 — 더스티 로즈 실크(#7D2A45→#9B3958→#B24E6B) · 실크 결·하이라이트·radial 2겹 유지 · 지도(mapmode) 숨김 · 높이 64px~ · 터치 타깃 32px · 토스트/복귀 배너 겹침 보정",
       '[data-theme="dark"] .reviewBar{' in css
       and "linear-gradient(135deg,#7D2A45 0%,#9B3958 48%,#B24E6B 100%)" in css
       and "repeating-linear-gradient(112deg,rgba(255,255,255,.025) 0 1px,rgba(255,255,255,0) 1px 4px)" in css
       and "radial-gradient(130% 160% at 18% -40%,rgba(255,206,220,.20) 0%,rgba(255,206,220,.06) 30%,rgba(255,255,255,0) 58%)" in css
       and "linear-gradient(106deg,rgba(255,255,255,0) 0%,rgba(255,196,212,.14) 15%" in css
       and ".app.mapmode .reviewBar{display:none}" in css
       and "min-height:64px" in css
       and ".rvX{" in css and "width:32px; height:32px" in css
       and ".rvHide{" in css and "height:32px" in css
       and "body.hasReviewBar .toast{" in css and "body.hasReviewBar .returnCue{" in css)
    ok("정적: legal.js 방침 2③에 후기 이벤트 배너 숨김 만료 시각 기재 · resetKeys/RESET_LABELS 포함",
       "실사용 후기 이벤트 배너의 ‘오늘 하루 열지 않기’ 숨김 만료 시각(24시간)" in legal
       and "DISCOUNT_KEY, PRO_KEY, REVIEW_BANNER_KEY]" in appjs
       and "후기 이벤트 배너 숨김'" in appjs)
    ok("정적: 안내 모달 3항목(① 거점 ② 도움 된 점 ③ 이메일 선택) · 추첨 10명 PRO 1년 무료 · 정가 12,900원 → 0원",
       "다녀온 공연·행사장" in appjs and "기존 내비 대신 도움 된 점 한 줄" in appjs
       and "추첨 안내 받을 이메일" in appjs and "10분께 주차각 프로 1년 무료" in appjs
       and "정가 12,900원 → 0원" in appjs
       and "return `mailto:${REVIEW_MAIL_TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;" in appjs)
    ok("정적: 배너 클릭 → openReviewModal · boot에서 syncReviewBanner + 이벤트 위임",
       "if (e.target.closest('#reviewBarOpen')) { openReviewModal(); return; }" in appjs
       and "if (e.target.closest('#reviewBarClose')) { closeReviewBanner(); return; }" in appjs
       and "if (e.target.closest('#reviewBarHide')) { toggleReviewHideChoice(); return; }" in appjs
       and "syncReviewBanner();" in appjs)

    from playwright.sync_api import sync_playwright
    srv = serve()
    base = f"http://127.0.0.1:{PORT}/"
    try:
        with sync_playwright() as p:
            _sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
            _env = ({**os.environ, "LD_LIBRARY_PATH": _sysroot} if os.path.isdir(_sysroot) else None)
            browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage",
                                                "--host-resolver-rules=MAP preview.test 127.0.0.1"], env=_env)
            all_console, all_pageerr, all_bad = [], [], []

            def open_page(w, h, theme, qs=""):
                ctx, logs = build_ctx(browser, w, h, theme)
                page = ctx.new_page()
                wire(page, logs)
                page.goto(base + qs, wait_until="load")
                page.wait_for_timeout(1300)
                return ctx, page, logs

            # ---------------------------------------------- A. 기본 OFF (출시 전 노출 0)
            ctx, page, logs = open_page(390, 844, "light")
            m = page.evaluate(MEASURE)
            ok("[기본] 출시 전(파라미터 없음) 배너 숨김 · hasReviewBar 없음 · 저장값 없음",
               m["hidden"] is True and m["display"] == "none" and not m["hasClass"] and not m["ls"], m)
            guard = page.evaluate("""() => ({
                enabled: REVIEW_EVENT_ENABLED,
                jan20: reviewEventWindow(new Date('2027-01-20T12:00:00+09:00')),
                visJan20: reviewBannerVisible(new Date('2027-01-20T12:00:00+09:00')),
                force: reviewBannerDevForce(),
                resetHas: resetKeys().includes('juchagak.reviewBanner.hideUntil.v1')
            })""")
            ok("[기본] 스위치 OFF → 출시 기간이어도 숨김(가드) · ?reviewEvent 없음 · resetKeys 포함",
               guard["enabled"] is False and guard["jan20"] is True and guard["visJan20"] is False
               and guard["force"] is False and guard["resetHas"] is True, guard)
            page.screenshot(path=os.path.join(OUT, "default_390_light_no_banner.png"))
            all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
            ctx.close()

            # ---------------------------------------------- B. 360·390·412 × 낮·밤
            for (w, h) in ((360, 800), (390, 844), (412, 915)):
                for theme in ("light", "dark"):
                    ctx, page, logs = open_page(w, h, theme, "?reviewEvent=1")
                    m = page.evaluate(MEASURE)
                    pfx = f"{w}_{theme}"
                    ok(f"[{pfx}] ?reviewEvent=1 → 배너 표시 · 문구 정확",
                       m["hidden"] is False and m["display"] == "grid" and m["hasClass"]
                       and m["badge"] == "정식 출시 기념" and m["titleTxt"] == "실사용 후기 무료 이벤트"
                       and m["metaTxt"] == "추첨 10명 PRO 1년 무료 · 정가 12,900원 → 0원",
                       {"hidden": m["hidden"], "badge": m["badge"], "title": m["titleTxt"], "meta": m["metaTxt"]})
                    ok(f"[{pfx}] 높이 60~72px 슬림 바 카드",
                       60 <= m["bar"]["h"] <= 72.5, {"h": m["bar"]["h"], "w": m["bar"]["w"]})
                    ok(f"[{pfx}] 제목 한 줄 — '실사용 후기 무료 이벤트' 잘림(…)·2줄 깨짐 없이 한 줄에 들어감",
                       m["titleFit"] and m["titleFit"]["sw"] <= m["titleFit"]["cw"] + 1
                       and m["titleFit"]["h"] <= m["titleFit"]["fs"] * 1.45,
                       m["titleFit"])
                    ok(f"[{pfx}] 겹침 0 — 본문(.scroll) 아래·탭바 위 · 화면 안 · 가로 넘침 0",
                       m["view"]["b"] <= m["bar"]["t"] + 0.5
                       and m["bar"]["b"] <= m["tab"]["t"] + 0.5
                       and m["tab"]["b"] <= m["vh"] + 0.5
                       and m["bar"]["l"] >= 0 and m["bar"]["r"] <= m["vw"] + 0.5
                       and m["overflowX"] <= 0,
                       {"viewB": m["view"]["b"], "barT": m["bar"]["t"], "barB": m["bar"]["b"], "tabT": m["tab"]["t"],
                        "overflowX": m["overflowX"]})
                    ok(f"[{pfx}] 터치 타깃 — ✕ 32×32 이상 · '오늘 하루 열지 않기' 높이 32 이상",
                       m["x"]["w"] >= 32 and m["x"]["h"] >= 32 and m["hide"]["h"] >= 32
                       and m["hide"]["w"] >= 80 and m["open"]["w"] >= 120,
                       {"x": m["x"], "hide": m["hide"], "open": m["open"]})
                    if theme == "light":
                        ok(f"[{pfx}] 라이트 미디엄 로즈 실크 — 베이스 #983860→#AA4265→#BD4664 · 사선 결(repeating-linear) + 하이라이트(106deg) + 타원형 radial 2겹 · 테두리 rgba(255,255,255,.28) · 화이트 글씨 · 밝은 끝단 대비 4.5+",
                           all(s in m["bg"] for s in ("rgb(152, 56, 96)", "rgb(170, 66, 101)", "rgb(189, 70, 100)"))
                           and "repeating-linear-gradient(112deg" in m["bg"]
                           and "linear-gradient(106deg" in m["bg"]
                           and m["bg"].count("radial-gradient") >= 2
                           and m["border"] == "rgba(255, 255, 255, 0.28)"
                           and m["titleColor"] == "rgb(255, 255, 255)"
                           and m["metaColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["hideColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["badgeColor"] == "rgb(255, 255, 255)"
                           and m["badgeBg"] == "rgba(255, 255, 255, 0.18)"
                           and m["xColor"] == "rgb(255, 255, 255)"
                           and contrast_rgb((255, 255, 255), (189, 70, 100)) >= 4.5
                           and cr_rgba(m["metaColor"], (189, 70, 100)) >= 4.5
                           and cr_rgba(m["hideColor"], (189, 70, 100)) >= 4.5
                           and contrast_rgb((255, 255, 255), composite((255, 255, 255), 0.18, (152, 56, 96))) >= 4.5,
                           {"bg": m["bg"][:150], "border": m["border"], "title": m["titleColor"], "meta": m["metaColor"],
                            "hide": m["hideColor"], "badgeBg": m["badgeBg"],
                            "cTitle": round(contrast_rgb((255, 255, 255), (189, 70, 100)), 2),
                            "cMeta": round(cr_rgba(m["metaColor"], (189, 70, 100)), 2),
                            "cBadge": round(contrast_rgb((255, 255, 255), composite((255, 255, 255), 0.18, (152, 56, 96))), 2)})
                    else:
                        ok(f"[{pfx}] 다크 더스티 로즈 실크 — #7D2A45→#9B3958→#B24E6B · 사선 결 + 하이라이트 + radial 2겹 · 테두리 rgba(255,255,255,.24) · 화이트 글씨 · 대비 4.5+",
                           all(s in m["bg"] for s in ("rgb(125, 42, 69)", "rgb(155, 57, 88)", "rgb(178, 78, 107)"))
                           and "repeating-linear-gradient(112deg" in m["bg"] and m["bg"].count("radial-gradient") >= 2
                           and m["border"] == "rgba(255, 255, 255, 0.24)"
                           and m["titleColor"] == "rgb(255, 255, 255)"
                           and m["metaColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["hideColor"] == "rgba(255, 255, 255, 0.95)"
                           and contrast_rgb((255, 255, 255), (178, 78, 107)) >= 4.5
                           and cr_rgba(m["metaColor"], (178, 78, 107)) >= 4.5
                           and cr_rgba(m["hideColor"], (178, 78, 107)) >= 4.5,
                           {"bg": m["bg"][:150], "border": m["border"], "title": m["titleColor"], "meta": m["metaColor"],
                            "cTitle": round(contrast_rgb((255, 255, 255), (178, 78, 107)), 2),
                            "cMeta": round(cr_rgba(m["metaColor"], (178, 78, 107)), 2)})
                    if (w, h) in ((360, 800), (390, 844)) or theme == "dark":
                        page.screenshot(path=os.path.join(OUT, f"banner_{w}_{theme}.png"))
                    if (w, h) == (390, 844):
                        page.screenshot(path=os.path.join(DOWN, f"juchagak_review_banner_v3_silk_{w}{'_dark' if theme == 'dark' else ''}.png"))
                    all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
                    ctx.close()

            # ---------------------------------------------- C. 기간 가드 (날짜 경계)
            ctx, page, logs = open_page(390, 844, "light", "?reviewEvent=1")
            dates = page.evaluate("""() => ({
                before: reviewEventWindow(new Date('2027-01-01T23:59:59+09:00')),
                start: reviewEventWindow(new Date('2027-01-02T00:00:00+09:00')),
                mid: reviewEventWindow(new Date('2027-01-20T12:00:00+09:00')),
                end: reviewEventWindow(new Date('2027-02-01T23:59:59+09:00')),
                after: reviewEventWindow(new Date('2027-02-02T00:00:00+09:00'))
            })""")
            ok("[기간] 시작 전·종료 후 숨김 · 출시일 00:00 ~ +30일 23:59:59 노출",
               dates == {"before": False, "start": True, "mid": True, "end": True, "after": False}, dates)
            ctx.close()

            # ---------------------------------------------- D. ✕만 → 이번 화면만 · 새로 열면 재노출
            ctx, page, logs = open_page(390, 844, "light", "?reviewEvent=1")
            page.click("#reviewBarClose")
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            ok("[✕만] 클릭 즉시 숨김 · localStorage 저장 0",
               m["hidden"] is True and m["display"] == "none" and not m["hasClass"] and not m["ls"],
               {"hidden": m["hidden"], "ls": m["ls"]})
            page.reload(wait_until="load")
            page.wait_for_timeout(1300)
            m2 = page.evaluate(MEASURE)
            ok("[✕만] 새로 열면 다시 표시",
               m2["hidden"] is False and m2["display"] == "grid" and m2["hasClass"],
               {"hidden": m2["hidden"]})
            ctx.close()

            # ---------------------------------------------- E. 오늘 하루 열지 않기 + ✕ → 24시간 숨김 → 만료 재노출
            ctx, page, logs = open_page(390, 844, "light", "?reviewEvent=1")
            page.click("#reviewBarHide")
            page.wait_for_timeout(120)
            m = page.evaluate(MEASURE)
            ok("[오늘 하루] 체크만 하면 배너 유지 · 저장 0 · aria-checked=true",
               m["hidden"] is False and m["hideChecked"] == "true" and not m["ls"],
               {"checked": m["hideChecked"], "ls": m["ls"]})
            page.click("#reviewBarHide")
            page.wait_for_timeout(80)
            m_t = page.evaluate(MEASURE)
            ok("[오늘 하루] 다시 누르면 체크 해제(aria-checked=false)",
               m_t["hideChecked"] == "false", {"checked": m_t["hideChecked"]})
            page.click("#reviewBarHide")
            t0 = page.evaluate("() => Date.now()")
            page.click("#reviewBarClose")
            page.wait_for_timeout(200)
            m = page.evaluate(MEASURE)
            v = int(m["ls"] or 0)
            ok("[오늘 하루+✕] 숨김 · localStorage에 Date.now()+86400000 저장(±5초)",
               m["hidden"] is True and m["display"] == "none" and abs(v - (t0 + 86400000)) < 5000,
               {"until": v, "delta": v - t0})
            page.reload(wait_until="load")
            page.wait_for_timeout(1300)
            m2 = page.evaluate(MEASURE)
            ok("[오늘 하루+✕] 새로 열어도 24시간 안에는 숨김",
               m2["hidden"] is True and m2["display"] == "none" and not m2["hasClass"]
               and (int(m2["ls"] or 0) == v),
               {"hidden": m2["hidden"], "ls": m2["ls"]})
            # 만료 시뮬레이션
            page.evaluate("(k) => localStorage.setItem(k, String(Date.now() - 1000))", KEY)
            page.reload(wait_until="load")
            page.wait_for_timeout(1300)
            m3 = page.evaluate(MEASURE)
            ok("[오늘 하루] 만료 시각이 지나면 다시 표시 · 만료 저장값 정리",
               m3["hidden"] is False and m3["display"] == "grid" and not m3["ls"],
               {"hidden": m3["hidden"], "ls": m3["ls"]})
            ctx.close()

            # ---------------------------------------------- F. 배너 클릭 → 안내 모달 · mailto 폴백
            ctx, page, logs = open_page(390, 844, "light", "?reviewEvent=1")
            page.click("#reviewBarOpen")
            page.wait_for_timeout(350)
            m = page.evaluate(MEASURE)
            href_dec = urllib.parse.unquote(m["goHref"] or "")
            ok("[모달] 배너 클릭 → 안내 모달 · 제목 '실사용 후기 무료 이벤트' · 3항목(①거점 ②도움 된 점 ③이메일 선택)",
               m["modal"] and m["modalH2"] == "실사용 후기 무료 이벤트" and len(m["modalList"]) == 3
               and "다녀온 공연·행사장" in m["modalList"][0]
               and "기존 내비 대신 도움 된 점 한 줄" in m["modalList"][1]
               and "(선택) 추첨 안내 받을 이메일" in m["modalList"][2],
               {"h2": m["modalH2"], "list": m["modalList"]})
            ok("[모달] 추첨 10명 PRO 1년 무료 · 정가 12,900원 → 0원 · 차분한 문구(과장 0)",
               "10분께 주차각 프로 1년 무료" in m["modalText"] and "정가 12,900원 → 0원" in m["modalText"]
               and not any(s in m["modalText"] for s in ("공짜", "대박", "이득")), m["modalText"][:160])
            ok("[모달] 접수 폼 URL 비어 있음 → mailto:oring9@naver.com · 제목·양식 자동 채움(①②③)",
               (m["goHref"] or "").startswith("mailto:oring9@naver.com?subject=")
               and "body=" in (m["goHref"] or "")
               and "1) 다녀온 공연·행사장:" in href_dec and "2) 기존 내비 대신 도움 된 점 한 줄:" in href_dec
               and "3) (선택) 추첨 안내 받을 이메일:" in href_dec
               and "메일로 후기 보내기" in m["modalText"] and m["goTarget"] in ("", None),
               {"href": href_dec[:200], "target": m["goTarget"]})
            page.screenshot(path=os.path.join(OUT, "review_modal_390_light.png"))
            page.click("#modalWrap .modalBox [data-mclose]")
            page.wait_for_timeout(300)
            m2 = page.evaluate(MEASURE)
            ok("[모달] 닫으면 모달 제거 · 배너 유지",
               (not m2["modal"]) and m2["hidden"] is False and m2["display"] == "grid",
               {"modal": m2["modal"], "hidden": m2["hidden"]})
            ctx.close()

            # ---------------------------------------------- G. 지도 화면에서는 숨김
            ctx, page, logs = open_page(390, 844, "light", "?reviewEvent=1")
            page.evaluate("() => { location.hash = '#/map'; }")
            page.wait_for_timeout(500)
            m = page.evaluate(MEASURE)
            mapmode = page.evaluate("() => document.getElementById('app').classList.contains('mapmode')")
            ok("[지도] 지도 전체 화면(.app.mapmode)에서는 배너 숨김",
               mapmode and m["display"] == "none", {"mapmode": mapmode, "display": m["display"]})
            page.evaluate("() => { location.hash = '#/home'; }")
            page.wait_for_timeout(500)
            m2 = page.evaluate(MEASURE)
            ok("[지도] 홈으로 돌아오면 배너 다시 표시",
               m2["hidden"] is False and m2["display"] == "grid", {"display": m2["display"], "hidden": m2["hidden"]})
            ctx.close()

            # ---------------------------------------------- P. 배포 주소 시뮬레이션(preview.test → 127.0.0.1) — ?reviewPreview=1 비밀 미리보기
            pbase = f"http://preview.test:{PORT}/"

            def open_host(url, theme="light"):
                ctx, logs = build_ctx(browser, 390, 844, theme)
                page = ctx.new_page()
                wire(page, logs)
                page.goto(url, wait_until="load")
                page.wait_for_timeout(1300)
                return ctx, page, logs

            # P1. 외부 도메인·파라미터 없음 → 숨김 (일반·테스터 기본 상태)
            ctx, page, logs = open_host(pbase)
            m = page.evaluate(MEASURE)
            pv0 = page.evaluate("""() => ({ host: location.hostname, dev: reviewBannerDevForce(), prev: reviewBannerPreviewForce(),
                enabled: REVIEW_EVENT_ENABLED, vis: reviewBannerVisible(new Date('2027-01-20T12:00:00+09:00')) })""")
            ok("[배포시뮬] 외부 도메인 기본 로드 — 배너 숨김 · devForce/previewForce 0 · REVIEW_EVENT_ENABLED=false",
               pv0["host"] == "preview.test" and pv0["dev"] is False and pv0["prev"] is False
               and pv0["enabled"] is False and pv0["vis"] is False
               and m["hidden"] is True and m["display"] == "none" and not m["hasClass"], pv0)
            all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
            ctx.close()

            # P2. 외부 도메인 + ?reviewEvent=1 → 로컬 전용이므로 숨김 유지
            ctx, page, logs = open_host(pbase + "?reviewEvent=1")
            m = page.evaluate(MEASURE)
            pv1 = page.evaluate("() => ({ host: location.hostname, dev: reviewBannerDevForce(), prev: reviewBannerPreviewForce() })")
            ok("[배포시뮬] 외부 도메인 ?reviewEvent=1 — 로컬 전용이라 무시 · 배너 숨김",
               pv1["dev"] is False and pv1["prev"] is False and m["hidden"] is True and m["display"] == "none", pv1)
            all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
            ctx.close()

            # P3. 외부 도메인 + ?reviewPreview=1 → 표시(날짜·스위치 우회) · 라이트·다크 스크린샷
            for theme in ("light", "dark"):
                ctx, page, logs = open_host(pbase + "?reviewPreview=1", theme)
                m = page.evaluate(MEASURE)
                pv2 = page.evaluate("""() => ({ host: location.hostname, prev: reviewBannerPreviewForce(), enabled: REVIEW_EVENT_ENABLED,
                    inWin: reviewEventWindow(new Date('2027-03-01T00:00:00+09:00')),
                    visOut: reviewBannerVisible(new Date('2027-03-01T00:00:00+09:00')) })""")
                ok(f"[배포시뮬 {theme}] ?reviewPreview=1 → 외부 도메인에서도 배너 표시 · REVIEW_EVENT_ENABLED=false 유지 · 날짜 밖이어도 강제",
                   pv2["host"] == "preview.test" and pv2["prev"] is True and pv2["enabled"] is False
                   and pv2["inWin"] is False and pv2["visOut"] is True
                   and m["hidden"] is False and m["display"] == "grid" and m["hasClass"]
                   and m["badge"] == "정식 출시 기념" and m["titleTxt"] == "실사용 후기 무료 이벤트"
                   and m["metaTxt"] == "추첨 10명 PRO 1년 무료 · 정가 12,900원 → 0원",
                   {"pv": pv2, "hidden": m["hidden"], "display": m["display"]})
                ok(f"[배포시뮬 {theme}] 높이 60~72px · 겹침 0 · 가로 넘침 0 · 실크 배경 반영",
                   60 <= m["bar"]["h"] <= 72.5 and m["view"]["b"] <= m["bar"]["t"] + 0.5
                   and m["bar"]["b"] <= m["tab"]["t"] + 0.5 and m["overflowX"] <= 0
                   and "repeating-linear-gradient(112deg" in m["bg"]
                   and (("rgb(152, 56, 96)" in m["bg"] and "rgb(189, 70, 100)" in m["bg"]) if theme == "light"
                        else ("rgb(125, 42, 69)" in m["bg"] and "rgb(178, 78, 107)" in m["bg"])),
                   {"h": m["bar"]["h"], "ovX": m["overflowX"]})
                page.screenshot(path=os.path.join(DOWN, f"juchagak_review_banner_v3_silk_390{'_dark' if theme == 'dark' else ''}.png"))
                all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
                ctx.close()

            # P4. ?reviewPreview=1 에서도 ✕ 닫기 동작 정상 (이번 화면만 닫힘 · 저장 0 → 새로 열면 다시 표시)
            ctx, page, logs = open_host(pbase + "?reviewPreview=1")
            page.click("#reviewBarClose")
            page.wait_for_timeout(250)
            m = page.evaluate(MEASURE)
            ok("[배포시뮬] ?reviewPreview=1 ✕ 클릭 → 즉시 숨김 · localStorage 저장 0",
               m["hidden"] is True and m["display"] == "none" and not m["hasClass"] and not m["ls"],
               {"hidden": m["hidden"], "ls": m["ls"]})
            page.reload(wait_until="load")
            page.wait_for_timeout(1300)
            m2 = page.evaluate(MEASURE)
            ok("[배포시뮬] ?reviewPreview=1 새로 열면 다시 표시",
               m2["hidden"] is False and m2["display"] == "grid", {"hidden": m2["hidden"]})
            # '오늘 하루 열지 않기' + ✕ → 저장 → 새로 열면 숨김 → ?reviewPreview=1&reviewReset=1 → 초기화 후 표시
            page.click("#reviewBarHide")
            t0 = page.evaluate("() => Date.now()")
            page.click("#reviewBarClose")
            page.wait_for_timeout(200)
            m3 = page.evaluate(MEASURE)
            v = int(m3["ls"] or 0)
            ok("[배포시뮬] ?reviewPreview=1 '오늘 하루 열지 않기'+✕ → Date.now()+86400000 저장",
               m3["hidden"] is True and abs(v - (t0 + 86400000)) < 5000, {"delta": v - t0})
            page.reload(wait_until="load")
            page.wait_for_timeout(1300)
            m4 = page.evaluate(MEASURE)
            ok("[배포시뮬] ?reviewPreview=1 새로 열어도 24시간 안에는 숨김(hideUntil 존중)",
               m4["hidden"] is True and m4["display"] == "none" and int(m4["ls"] or 0) == v,
               {"hidden": m4["hidden"], "ls": m4["ls"]})
            page.goto(pbase + "?reviewPreview=1&reviewReset=1", wait_until="load")
            page.wait_for_timeout(1300)
            m5 = page.evaluate(MEASURE)
            ok("[배포시뮬] ?reviewPreview=1&reviewReset=1 → 숨김 저장 삭제 후 배너 다시 표시",
               m5["hidden"] is False and m5["display"] == "grid" and not m5["ls"],
               {"hidden": m5["hidden"], "ls": m5["ls"]})
            all_console += logs["console"]; all_pageerr += logs["pageerror"]; all_bad += logs["bad"]
            ctx.close()

            # ---------------------------------------------- H. 콘솔 오류 0
            leftover = [e for e in all_console if "404" not in e and "abacus" not in e.lower()]
            ok("전체 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0", not leftover and not all_pageerr and not all_bad,
               {"console": leftover[:5], "pageerror": all_pageerr[:5], "bad": all_bad[:5]})

            browser.close()
    finally:
        srv.shutdown()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.24-review-banner", "total": len(results), "pass": len(results) - len(fail),
               "fail": len(fail), "results": results}
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n== {summary['pass']}/{summary['total']} PASS · FAIL {summary['fail']} ==")
    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
