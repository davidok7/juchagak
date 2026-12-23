#!/usr/bin/env python3
"""주차각 v6.6.25 검증 — 정식 출시 기념 · 실사용 후기 무료 이벤트 하단 슬림 배너 (v4 실크 이미지 · ?reviewPreview=1)

확인 항목
  [정적]
   · 기본 OFF(REVIEW_EVENT_ENABLED = false) · 기간 상수(출시일 ~ +30일, KST) · 로컬 전용 ?reviewEvent=1 미리보기
   · 대표님 전용 ?reviewPreview=1 — 배포 주소에서도 강제 표시(호스트 검사 없음) · SWITCH OFF·날짜 우회 · ?reviewReset=1 숨김 저장 초기화
   · index.html 배너 마크업(hidden · 본문 2줄 · ✕ · 오늘 하루 열지 않기) · 차분한 문구(과장 표현 0)
   · CSS v4 실크 이미지: assets/review_banner_silk_bg.jpg (Gemini 생성 · 1480×284 · 5.2:1 · ≤200KB)
     + 좌→우·하단 얇은 스크림(rgba(62,10,32)) + text-shadow, 다크는 어두운 틴트 오버레이(로즈 와인 실크),
     합성 후 흰 글씨 평균 대비 4.5+, 높이 64~72px, 터치 타깃 32px, 지도(mapmode) 숨김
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
스크린샷: downloads/juchagak_v6624_review_banner/ · downloads/juchagak_review_banner_v4_silk_390.png / _dark.png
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
    bgSize: cs ? cs.backgroundSize : '', bgPos: cs ? cs.backgroundPosition : '', bgRepeat: cs ? cs.backgroundRepeat : '',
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


SILK_FILE = "assets/review_banner_silk_bg.jpg"
SILK_W, SILK_H = 1480, 284


def silk_asset_stats():
    """실크 배너 원본 이미지 — 크기·용량·평균 RGB(밝은 미디엄 더스티 로즈인지)."""
    from PIL import Image
    p = os.path.join(ROOT, SILK_FILE)
    if not os.path.isfile(p):
        return {"exists": False}
    im = Image.open(p).convert("RGB")
    w, h = im.size
    small = im.resize((740, 142), Image.LANCZOS)
    px = list(small.getdata())
    n = len(px)
    mean = [round(sum(c[i] for c in px) / n) for i in range(3)]
    return {"exists": True, "bytes": os.path.getsize(p), "w": w, "h": h,
            "ratio": round(w / h, 2), "meanRGB": mean}


def silk_scrim_stats(theme="light"):
    """CSS 와 같은 스크림을 실크 이미지에 합성 → 글자 영역(왼쪽 74%) 흰 글씨 평균 대비·평균 RGB."""
    import numpy as np
    from PIL import Image
    im = Image.open(os.path.join(ROOT, SILK_FILE)).convert("RGB").resize((740, 142), Image.LANCZOS)
    a = np.asarray(im).astype(float) / 255.0
    H, W, _ = a.shape
    def lin(v):
        return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    def lum(rgb):
        L = lin(rgb)
        return 0.2126 * L[..., 0] + 0.7152 * L[..., 1] + 0.0722 * L[..., 2]
    def comp(out, alpha, color):
        c = np.array(color) / 255.0
        return out * (1 - alpha[..., None]) + c * alpha[..., None]
    xs = np.linspace(0, 1, W); ys = np.linspace(0, 1, H)
    ramp = lambda v, stops: np.interp(v, [s[0] for s in stops], [s[1] for s in stops])
    out = a.copy()
    if theme == "light":
        # CSS: linear-gradient(90deg, rgba(62,10,32,.38→.28→.12→.22)) + linear-gradient(180deg, 0→40%→.20)
        ay = ramp(ys, [(0, 0), (.40, 0), (1, .20)])
        ax = ramp(xs, [(0, .38), (.36, .28), (.64, .12), (1, .22)])
        out = comp(out, np.tile(ay[:, None], (1, W)), (62, 10, 32))
        out = comp(out, np.tile(ax, (H, 1)), (62, 10, 32))
    else:
        # CSS: 다크 = 오버레이 rgba(34,8,20,.34) + (22,5,13) 스크림 2겹
        out = comp(out, np.full((H, W), .34), (34, 8, 20))
        ay = ramp(ys, [(0, 0), (.34, 0), (1, .32)])
        ax = ramp(xs, [(0, .56), (.36, .44), (.64, .30), (1, .40)])
        out = comp(out, np.tile(ay[:, None], (1, W)), (22, 5, 13))
        out = comp(out, np.tile(ax, (H, 1)), (22, 5, 13))
    tz = out[:, :int(W * 0.74)]
    L = lum(tz)
    mean_cr = 1.05 / (float(L.mean()) + 0.05)
    p90_cr = 1.05 / (float(np.percentile(L, 90)) + 0.05)
    mean_rgb = out.reshape(-1, 3).mean(0) * 255
    return {"meanCR": round(mean_cr, 2), "p90CR": round(p90_cr, 2),
            "meanRGB": [round(float(x)) for x in mean_rgb]}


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
    _silk = silk_asset_stats()
    _sc_l = silk_scrim_stats("light")
    _sc_d = silk_scrim_stats("dark")
    ok("정적: 실크 이미지 assets/review_banner_silk_bg.jpg — 1480×284(가로 5.2:1) · 20~200KB · 파일명에 피클/pickle 없음 · 원본이 밝은 미디엄 더스티 로즈(평균 R≥160 — v3 #7C1030 R=124보다 밝음)",
       _silk.get("exists") and _silk.get("w") == SILK_W and _silk.get("h") == SILK_H
       and 4.8 <= _silk.get("ratio", 0) <= 5.6
       and 20 * 1024 <= _silk.get("bytes", 0) <= 200 * 1024
       and "pickle" not in SILK_FILE.lower() and "피클" not in SILK_FILE
       and _silk["meanRGB"][0] >= 160 and _silk["meanRGB"][0] > _silk["meanRGB"][1] + 30
       and _silk["meanRGB"][1] > 100, _silk)
    ok("정적: CSS v4 실크 이미지 — background-image = 좌→우 스크림 rgba(62,10,32 .38→.28→.12→.22) + 하단 스크림(0→40%→.20) + url(review_banner_silk_bg.jpg) · cover/center/no-repeat · background-color #C9647F · text-shadow 3종(제목 .58/.32 · 보조 .52/.26 · 숨김 .52) · v3 그라데이션 잔재 0",
       ".reviewBar{" in css
       and 'url("assets/review_banner_silk_bg.jpg")' in css
       and "linear-gradient(90deg,rgba(62,10,32,.38) 0%,rgba(62,10,32,.28) 36%,rgba(62,10,32,.12) 64%,rgba(62,10,32,.22) 100%)" in css
       and "linear-gradient(180deg,rgba(62,10,32,0) 40%,rgba(62,10,32,.20) 100%)" in css
       and "background-size:cover" in css and "background-position:center" in css and "background-repeat:no-repeat" in css
       and "background-color:#C9647F" in css
       and "border:1px solid rgba(255,255,255,.28)" in css
       and "inset 0 1px 0 rgba(255,232,238,.60)" in css
       and "color:#FFFFFF" in css
       and "text-shadow:0 1px 2px rgba(64,10,32,.58), 0 0 7px rgba(64,10,32,.32)" in css
       and "text-shadow:0 1px 2px rgba(64,10,32,.52), 0 0 6px rgba(64,10,32,.26)" in css
       and "text-shadow:0 1px 2px rgba(64,10,32,.52)" in css
       and "background:rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.30); color:#FFFFFF;" in css
       and "color:rgba(255,255,255,.95)" in css
       and "repeating-linear-gradient(112deg" not in css
       and "#7C1030" not in css and "#A61D45" not in css and "#C93B60" not in css
       and "@media (max-width:374px){" in css
       and ".rvTitle{font-size:13px; letter-spacing:-.04em}" in css)
    ok("정적: 실크+스크림 합성 후 흰 글씨 대비 — 라이트 평균 %.2f:1 (≥4.5 · p90 %.2f은 text-shadow 보강) · 다크 평균 %.2f:1 · 합성 평균색 라이트 RGB %s(밝은 더스티 로즈 · 어두운 버건디 아님) / 다크 RGB %s"
       % (_sc_l["meanCR"], _sc_l["p90CR"], _sc_d["meanCR"], _sc_l["meanRGB"], _sc_d["meanRGB"]),
       _sc_l["meanCR"] >= 4.5 and _sc_l["p90CR"] >= 2.5 and _sc_d["meanCR"] >= 4.5
       and 130 <= _sc_l["meanRGB"][0] <= 185 and _sc_l["meanRGB"][0] > _sc_l["meanRGB"][1] + 25
       and _sc_d["meanRGB"][0] <= 115 and _sc_d["meanRGB"][0] > _sc_d["meanRGB"][1] + 15,
       {"light": _sc_l, "dark": _sc_d})
    _dark_block = css.split('[data-theme="dark"] .reviewBar{')[1].split("}")[0] if '[data-theme="dark"] .reviewBar{' in css else ""
    ok("정적: CSS 다크 — 실크 이미지 + 어두운 틴트 오버레이(rgba(34,8,20,.34)) + (22,5,13) 스크림 2겹(#431226 바탕) · 지도(mapmode) 숨김 · 높이 64px~ · 터치 타깃 32px · 토스트/복귀 배너 겹침 보정",
       '[data-theme="dark"] .reviewBar{' in css and _dark_block != ""
       and 'background-color:#431226' in _dark_block
       and 'url("assets/review_banner_silk_bg.jpg")' in _dark_block
       and "linear-gradient(90deg,rgba(22,5,13,.56) 0%,rgba(22,5,13,.44) 36%,rgba(22,5,13,.30) 64%,rgba(22,5,13,.40) 100%)" in _dark_block
       and "linear-gradient(180deg,rgba(22,5,13,0) 34%,rgba(22,5,13,.32) 100%)" in _dark_block
       and "linear-gradient(rgba(34,8,20,.34),rgba(34,8,20,.34))" in _dark_block
       and "background-size:cover" in _dark_block
       and ".app.mapmode .reviewBar{display:none}" in css
       and "min-height:64px" in css
       and ".rvX{" in css and "width:32px; height:32px" in css
       and ".rvHide{" in css and "height:32px" in css
       and "body.hasReviewBar .toast{" in css and "body.hasReviewBar .returnCue{" in css, {"dark": _dark_block[:160]})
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
                    imgload = page.evaluate("""() => new Promise((res) => {
                        const bg = getComputedStyle(document.getElementById('reviewBar')).backgroundImage;
                        const mm = bg.match(/url\\(["']?(.*?)["']?\\)/);
                        if (!mm) { res({ok:false}); return; }
                        const im = new Image();
                        im.onload = () => res({ok:true, w: im.naturalWidth, h: im.naturalHeight, name: mm[1].split('?')[0].split('/').pop()});
                        im.onerror = () => res({ok:false, name: mm[1].split('?')[0].split('/').pop()});
                        im.src = mm[1];
                    })""")
                    if theme == "light":
                        ok(f"[{pfx}] 라이트 실크 v4 — 실크 이미지 로드(1480×284) + 좌→우/하단 스크림 + url(review_banner_silk_bg.jpg) + cover/center · 테두리 rgba(255,255,255,.28) · 화이트 글씨",
                           imgload["ok"] and imgload["w"] == SILK_W and imgload["h"] == SILK_H and imgload["name"] == "review_banner_silk_bg.jpg"
                           and "review_banner_silk_bg.jpg" in m["bg"]
                           and "linear-gradient(90deg, rgba(62, 10, 32, 0.38) 0%" in m["bg"]
                           and "linear-gradient(rgba(62, 10, 32, 0) 40%, rgba(62, 10, 32, 0.2) 100%)" in m["bg"]
                           and m["bg"].startswith("linear-gradient(90deg")
                           and m["bgSize"].split(",")[-1].strip() == "cover"
                           and m["bgPos"].split(",")[-1].strip() == "50% 50%"
                           and m["bgRepeat"].split(",")[-1].strip() == "no-repeat"
                           and m["border"] == "rgba(255, 255, 255, 0.28)"
                           and m["titleColor"] == "rgb(255, 255, 255)"
                           and m["metaColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["hideColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["badgeColor"] == "rgb(255, 255, 255)"
                           and m["badgeBg"] == "rgba(255, 255, 255, 0.18)"
                           and m["xColor"] == "rgb(255, 255, 255)"
                           and _sc_l["meanCR"] >= 4.5,
                           {"img": imgload, "bg": m["bg"][:150], "bgSize": m["bgSize"], "bgPos": m["bgPos"],
                            "border": m["border"], "cMean": _sc_l["meanCR"], "cP90": _sc_l["p90CR"]})
                    else:
                        ok(f"[{pfx}] 다크 로즈 와인 실크 — 실크 이미지 + 어두운 틴트 오버레이(rgba(34,8,20,.34)) + (22,5,13) 스크림 + url · cover/center · 테두리 rgba(255,255,255,.24) · 화이트 글씨",
                           imgload["ok"] and imgload["name"] == "review_banner_silk_bg.jpg"
                           and "review_banner_silk_bg.jpg" in m["bg"]
                           and "linear-gradient(90deg, rgba(22, 5, 13, 0.56) 0%" in m["bg"]
                           and "linear-gradient(rgba(34, 8, 20, 0.34), rgba(34, 8, 20, 0.34))" in m["bg"]
                           and m["bgSize"].split(",")[-1].strip() == "cover"
                           and m["bgPos"].split(",")[-1].strip() == "50% 50%"
                           and m["border"] == "rgba(255, 255, 255, 0.24)"
                           and m["titleColor"] == "rgb(255, 255, 255)"
                           and m["metaColor"] == "rgba(255, 255, 255, 0.95)"
                           and m["hideColor"] == "rgba(255, 255, 255, 0.95)"
                           and _sc_d["meanCR"] >= 4.5,
                           {"img": imgload, "bg": m["bg"][:150], "border": m["border"], "cMean": _sc_d["meanCR"]})
                    if (w, h) in ((360, 800), (390, 844)) or theme == "dark":
                        page.screenshot(path=os.path.join(OUT, f"banner_{w}_{theme}.png"))
                    if (w, h) == (390, 844):
                        page.screenshot(path=os.path.join(DOWN, f"juchagak_review_banner_v4_silk_{w}{'_dark' if theme == 'dark' else ''}.png"))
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
                   and "review_banner_silk_bg.jpg" in m["bg"] and m["bgSize"].split(",")[-1].strip() == "cover"
                   and (("linear-gradient(90deg, rgba(62, 10, 32, 0.38) 0%" in m["bg"]
                         and "linear-gradient(rgba(62, 10, 32, 0) 40%" in m["bg"]) if theme == "light"
                        else ("linear-gradient(90deg, rgba(22, 5, 13, 0.56) 0%" in m["bg"]
                              and "linear-gradient(rgba(34, 8, 20, 0.34), rgba(34, 8, 20, 0.34))" in m["bg"])),
                   {"h": m["bar"]["h"], "ovX": m["overflowX"], "bg": m["bg"][:120], "bgSize": m["bgSize"]})
                page.screenshot(path=os.path.join(DOWN, f"juchagak_review_banner_v4_silk_390{'_dark' if theme == 'dark' else ''}.png"))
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
    summary = {"version": "v6.6.25-review-banner-v4", "total": len(results), "pass": len(results) - len(fail),
               "fail": len(fail), "results": results}
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n== {summary['pass']}/{summary['total']} PASS · FAIL {summary['fail']} ==")
    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
