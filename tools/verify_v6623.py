#!/usr/bin/env python3
"""주차각 v6.6.23 검증 — 닫기 무한 루프 수정(홈 가드 해제 · 토스트 · 차단 안내 모달 제거)

확인 항목
  · (v6.6.22 검사 258개 전부 승계·갱신) 글래스모피즘·마이크로 인터랙션·시트/모달·카드·딥링크·공유·.ics·익명 카운트 등
  · v6.6.23 닫기 무한 루프 수정:
      [정적] openExitGuide('주차각을 닫으려면'·'계속 보기'·exit-guide-ok) 제거 · closeExitAndLeave — leavingApp 먼저 · removeModalDom(true) 즉시 제거 · window.close() → history.go(-steps) 이탈 · 가드 재장전 0 · 진입 전 페이지 없으면 첫 칸(i:0) + replaceState(exitReleased:true) + 토스트 1회 · onOverlayPopState(leavingApp·exitReleased 방어) · onRoute(해제 표식 리셋·종료 중 재렌더 금지) · pagehide/pageshow · '앱을 닫을까요?' 확인 모달(네, 닫아 주세요 / 아니요, 계속 보기) 유지
      [E1 새 탭] 홈 → 지도 → 홈 → 뒤로가기 → '앱을 닫을까요?' → '아니요, 계속 보기' → 모달 닫힘·가드 유지 → 다시 뒤로가기 → '네, 닫아 주세요' → 모달 즉시 제거 · #/map 재오픈 0 · '주차각을 닫으려면' 차단 모달 0 · hg≠guard(가드 재장전 0) · 토스트 '한 번 더 뒤로가기를 누르면 닫혀요' → 한 번 더 뒤로가기: 확인 모달 재등장 0 · 무한 루프 0 → 지도→홈 복귀 시 가드 정상 재장전
      [E2 이전 페이지] '네, 닫아 주세요' → 진입 전 페이지(https://prev.example/)로 이탈 · #/map 재방문 0
      [E3 무회귀] 상세→홈 · 지도→홈 · 정보 시트 뒤로가기 · 360×800/390×844/412×915 낮·밤 · 글래스·밤 테마·딥링크 등
  · [--live --url …] 실배포: v6.6.23 · 닫기 흐름(토스트·차단 모달 0·가드 재장전 0·한 번 더 뒤로가기 무한 루프 0) · 이전 검사 전부
스크린샷·리포트: downloads/juchagak_v6623_verify/
지정 스크린샷: downloads/juchagak_v6623_exit_toast.png(토스트) · juchagak_v6623_exit_released_home.png(가드 해제된 홈 상태) · 실배포 juchagak_v6623_live_exit_toast.png
"""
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6623_verify")
DOWN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads")
PORT = 8185
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")

LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": []
}

# PRO_PLAN 문구 — 사용자 최종 확정(2026-12-20, v6.6.23)
NO_PAY = "지금은 결제되지 않아요 · 프로 기능 출시 전"
KEEP_FREE = "지금 기능은 계속 무료 · 추가 기능만 PRO"
MODAL_FREE = "지금 쓰는 기능(지도·입구 추천·내비·요금비교·공유)은 계속 무료예요."
# v6.6.18에서 복원한 막힘 제보 카드 색상(라이트: 진한 네이비 그라데이션 / 밤: #0A121B · 민트 버튼 그라데이션)
JAM_BG_IMG = "linear-gradient(145deg, rgb(15, 27, 45) 0%, rgb(18, 55, 71) 100%)"
JAM_BTN_IMG = "linear-gradient(135deg, rgb(37, 220, 203) 0%, rgb(15, 181, 166) 100%)"
JAM_BTN_COLOR = "rgb(5, 38, 43)"
JAM_DARK_BG = "rgb(10, 18, 27)"
BENEFIT = "사전예약 · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인"
PRICE = "정가 연 12,900원 예상"
PRICE2 = "얼리버드 연 9,000원 수준"
PRICE_FINE = "(제휴 혜택 추가에 따라 변동될 수 있음 · 얼리버드 평생 30% 유지)"
PRICE_LINE = PRICE + " → " + PRICE2 + " " + PRICE_FINE
TESTER_NOTE = "1기 테스터는 별도로 기존 무료 혜택 유지"
DONE_TITLE = "신청 의향이 기록됐어요! 프로 기능 출시 때 알려드릴게요."
BADGE = "PRO 사전예약"
CARD_TITLE = "주차각 프로 사전예약"
CARD_CTA = "사전예약 (첫 1개월 무료)"
SUBMIT_LABEL = "사전예약 — 첫 1개월 무료 + 얼리버드"
MODAL_HEAD = "지금 0원 · 출시 시 알림"
MODAL_LEAD = "프로 기능 출시 전에 필요한 기능을 골라 주세요"
MODAL_PRICE = "정가 연 12,900원 예상 → 얼리버드 평생 30% (연 9,000원 수준)"
MODAL_TINY = "1기 테스터 별도 무료 · 변동 가능"
# v6.6.23 — 닫기 무한 루프 수정: 차단형 종료 안내 모달(openExitGuide) 제거 · 1회 비차단 토스트
EXIT_TITLE = "주차각을 닫으려면"          # v6.6.23부터 앱에 남아 있으면 안 되는 옛 안내 모달 제목
EXIT_BODY = "브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요."  # v6.6.23부터 앱에 남아 있으면 안 됨
EXIT_GUIDE_OK = "계속 보기"               # 옛 안내 버튼(확인 모달의 '아니요, 계속 보기'와 별개)
EXIT_MSG = "한 번 더 뒤로가기를 누르면 닫혀요"
SHARE_INTRO = "📍 행사장 입구 제일 가까운 주차장 & 쓰던 내비(티맵·네이버·카카오) 바로 연결"
SHARE_LINK = "👉 https://davidok7.github.io/juchagak/?v=olpark&lot=P2"
DEEPLINK_BASE = "https://davidok7.github.io/juchagak/?v=olpark&lot=P2"
PLAY_STORE = "https://play.google.com/store/apps/details?id=com.juchagak.app"
TWA_REF = "android-app://com.juchagak.app"
IOS_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
COUNTER_KEY = "pro-preorder"
FORBIDDEN = ["선착순", "100명", "/100", "남은 자리", "1/100", "카드번호", "수요 조사", "정식 출시", "월 2,900", "첫 달"]
OLD_TEST = ("20명", "20 명", "선착순", "1일 패스", "1,900", "월 구독", "창립 테스터", "프리미엄 서비스")

MEASURE = """() => {
  const sy = document.querySelector('#view') ? document.querySelector('#view').scrollTop : 0;
  const box = (s, doc) => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect();
    return doc
      ? {x:+b.x.toFixed(1), y:+(b.y + sy).toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1), r:+b.right.toFixed(1), b:+(b.bottom + sy).toFixed(1), vb:+b.bottom.toFixed(1)}
      : {x:+b.x.toFixed(1), y:+b.y.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1), r:+b.right.toFixed(1), b:+b.bottom.toFixed(1)}; };
  const brand = box('#brand'), hstat = box('.hstat'), menu = box('#menuBtn');
  const pro = document.querySelector('.proCard');
  const hero = document.querySelector('.heroCard');
  return {
    vw: innerWidth, vh: innerHeight, theme: document.documentElement.getAttribute('data-theme'),
    ver: (typeof VERSION !== 'undefined' ? VERSION : null),
    bar: box('.bar'), brand, hstat, menu,
    centerDelta: brand ? +(brand.x + brand.w / 2 - innerWidth / 2).toFixed(2) : null,
    filter: box('.filterBar'), heroPhoto: box('.heroPhoto'), quickNav: box('.quickNav'),
    jam: box('.jamNowCard'), jamBtn: box('.jamNowCard .jamBig'), jamMeta: box('.jamMeta'),
    tabTop: +(document.querySelector('#tabbar').getBoundingClientRect().top.toFixed(1)),
    heroDoc: box('.heroCard', true), proDoc: box('.proCard', true),
    proAfterHero: !!(hero && pro && hero.nextElementSibling === pro),
    proText: pro ? pro.innerText : '',
    proCtaText: document.querySelector('.proCta') ? document.querySelector('.proCta').innerText : '',
    proTag: (document.querySelector('.proTag') || {}).innerText || '',
    proTitle: (document.querySelector('.proTitle') || {}).innerText || '',
    proTitleFont: document.querySelector('.proTitle') ? parseFloat(getComputedStyle(document.querySelector('.proTitle')).fontSize) : 0,
    proBenefit: (document.querySelector('.proBenefit') || {}).innerText || '',
    proKey: (document.querySelector('.proBenefit .proKey') || {}).innerText || '',
    proKeyFont: document.querySelector('.proBenefit .proKey') ? parseFloat(getComputedStyle(document.querySelector('.proBenefit .proKey')).fontSize) : 0,
    proFreeText: (document.querySelector('.proFreeNote') || {}).innerText || '',
    proFreeFont: document.querySelector('.proFreeNote') ? parseFloat(getComputedStyle(document.querySelector('.proFreeNote')).fontSize) : 0,
    proFreeAfterTitle: (() => { const t = document.querySelector('.proTitle'), f = document.querySelector('.proFreeNote'); return !!(t && f && t.nextElementSibling === f); })(),
    proFreeBeforeFeat: (() => { const f = document.querySelector('.proFreeNote'), ft = document.querySelector('.proFeat'); return !!(f && ft && (f.compareDocumentPosition(ft) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    proOverflow: pro ? (pro.scrollWidth - pro.clientWidth) : null,
    proChildOverflow: pro ? Array.from(pro.querySelectorAll('*')).filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow === 'visible').map(e => e.className).slice(0, 5) : [],
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    viewScrollTop: sy,
    cta: (() => {
      const q = (s) => document.querySelector(s);
      const gs = (e) => e ? getComputedStyle(e) : null;
      const follows = (a, b) => { const x = q(a), y = q(b); return !!(x && y && (x.compareDocumentPosition(y) & Node.DOCUMENT_POSITION_FOLLOWING)); };
      const qn = q('.quickNav'), jc = q('.jamNowCard'), jb = q('.jamNowCard .jamBig'), nb = q('.nav3.home .navBtn');
      return {
        quickBeforeJam: follows('.quickNav', '.jamNowCard'),
        shareInHero: document.querySelectorAll('.heroCard [data-act="share"]').length,
        companionInHero: document.querySelectorAll('.heroCard [data-act="companion"]').length,
        jamMetaTxt: (q('.jamMeta') || {}).innerText || '',
        navBtns: document.querySelectorAll('.nav3.home .navBtn').length,
        qnBg: gs(qn) ? gs(qn).backgroundColor : null, qnShadow: gs(qn) ? gs(qn).boxShadow : null, qnBgImg: gs(qn) ? gs(qn).backgroundImage : null,
        jamBgColor: gs(jc) ? gs(jc).backgroundColor : null, jamBgImg: gs(jc) ? gs(jc).backgroundImage : null,
        jamBtnBg: gs(jb) ? gs(jb).backgroundColor : null, jamBtnImg: gs(jb) ? gs(jb).backgroundImage : null,
        jamBtnColor: gs(jb) ? gs(jb).color : null,
        jamBtnH: jb ? +jb.getBoundingClientRect().height.toFixed(1) : null, navBtnH: nb ? +nb.getBoundingClientRect().height.toFixed(1) : null,
        lvlTxt: ((q('.heroCard .lvlBadge') || {}).innerText || '').trim(),
        vWordTxt: ((q('.vWord') || {}).innerText || '').trim(),
        vBasisTxt: ((q('.vBasis') || {}).innerText || '').trim(),
        vLineTxt: ((q('.vLine') || {}).innerText || '').trim(),
        vMetaTxt: ((q('.vMeta') || {}).innerText || '').trim(),
        wxTitle: (q('#wxChip') || {}).title || '',
        wxAria: q('#wxChip') ? q('#wxChip').getAttribute('aria-label') : '',
        preActive: (typeof preOpenInfo === 'function') ? preOpenInfo(venue(), statusNow(venue(), state.date)).active : null,
      };
    })(),
    errs: (window.__errs || []).slice(0, 5),
  };
}"""

MODAL_MEASURE = """() => {
  const w = document.querySelector('#modalWrap');
  const box = document.querySelector('#modalWrap .modalBox');
  if (!w || !box) return { open: false };
  const b = box.getBoundingClientRect();
  const txt = box.innerText || '';
  const cbs = Array.from(box.querySelectorAll('input[type="checkbox"][name="proPick"]')).map(x => x.value);
  const email = box.querySelector('#proEmail');
  const inputs = Array.from(box.querySelectorAll('input')).map(x => ({type: x.type, name: x.name, id: x.id, ac: x.autocomplete || ''}));
  const payInputs = box.querySelectorAll('input[type="password"], input[autocomplete^="cc-"], input[name*="card" i], input[name*="cvc" i]').length;
  return {
    open: true, label: w.querySelector('.modalBox').getAttribute('aria-label') || '',
    x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), r: +b.right.toFixed(1),
    scrollH: box.scrollHeight, clientH: box.clientHeight, fits: box.scrollHeight <= box.clientHeight + 1,
    overflowX: box.scrollWidth - box.clientWidth, docOverflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    h2: box.querySelector('h2') ? box.querySelector('h2').textContent : '',
    tag: box.querySelector('.mdTag') ? box.querySelector('.mdTag').textContent : '',
    freeTxt: (box.querySelector('.proFreeNow') || {}).innerText || '',
    freeFont: box.querySelector('.proFreeNow') ? parseFloat(getComputedStyle(box.querySelector('.proFreeNow')).fontSize) : 0,
    freeAfterHead: (() => { const h = box.querySelector('h2'), f = box.querySelector('.proFreeNow'); return !!(h && f && (h.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    freeBeforeBox: (() => { const f = box.querySelector('.proFreeNow'), p = box.querySelector('.proPayBox'); return !!(f && p && (f.compareDocumentPosition(p) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    freeH: box.querySelector('.proFreeNow') ? +box.querySelector('.proFreeNow').getBoundingClientRect().height.toFixed(1) : null,
    freeLineH: box.querySelector('.proFreeNow') ? parseFloat(getComputedStyle(box.querySelector('.proFreeNow')).lineHeight) : null,
    freePadY: box.querySelector('.proFreeNow') ? parseFloat(getComputedStyle(box.querySelector('.proFreeNow')).paddingTop) * 2 : null,
    freeFontW: box.querySelector('.proFreeNow') ? getComputedStyle(box.querySelector('.proFreeNow')).fontWeight : '',
    payBoxH: box.querySelector('.proPayBox') ? +box.querySelector('.proPayBox').getBoundingClientRect().height.toFixed(1) : null,
    txt, cbs, inputs, payInputs,
    emailType: email ? email.type : null, emailValue: email ? email.value : null,
    submitTxt: (box.querySelector('[data-mact="pro-submit"]') || {}).innerText || '',
    hasCheckboxLabels: box.querySelectorAll('.proOpt').length,
    mailtoAgain: (box.querySelector('a.proMailAgain') || {}).getAttribute ? box.querySelector('a.proMailAgain').getAttribute('href') : null,
    backBtn: !!box.querySelector('[data-mact="pro-back"]'),
    bodyOverflow: document.body.style.overflow,
    errs: (window.__errs || []).slice(0, 5),
  };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


# v6.6.23 — PLAY_PUBLIC_RELEASE = true 목 시뮬레이션: 서버가 app.js 요청 때만 상수를 true로 바꿔 내려 줍니다.
MOCK_STATE = {"public": False}


class MockableHandler(Quiet):
    def do_GET(self):
        if MOCK_STATE["public"] and urllib.parse.urlparse(self.path).path == "/app.js":
            src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
            assert "const PLAY_PUBLIC_RELEASE = false;" in src
            body = src.replace("const PLAY_PUBLIC_RELEASE = false;", "const PLAY_PUBLIC_RELEASE = true;", 1).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()


def serve():
    handler = lambda *a, **k: MockableHandler(*a, directory=ROOT, **k)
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


def build_ctx(browser, w, h, theme, intro_key="2026-12-20", anon_get_value=1, anon_hit_value=7, abacus_hit_value=5,
              ua=UA, extra_init=None):
    """로컬 목 서버용 컨텍스트 — 외부 API/카운터를 모두 200으로 응답(오류 0)."""
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=ua, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme=theme, accept_downloads=True)
    ctx.add_init_script(
        "try { localStorage.setItem('juchagak.intro.v1', '%s'); localStorage.setItem('juchagak.theme.v1', '\"%s\"'); } catch (e) {}"
        % (intro_key, theme))
    if extra_init:
        ctx.add_init_script(extra_init)
    logs = {"anon_reqs": [], "abacus_reqs": [], "console": [], "pageerror": [], "bad": [], "mailto": []}

    def on_anon(route):
        req = route.request
        logs["anon_reqs"].append({"method": req.method, "url": req.url, "post": req.post_data or ""})
        if req.method == "POST":
            body = json.dumps({"value": anon_hit_value})
        else:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(req.url).query)
            key = q.get("key", [""])[0]
            body = json.dumps({"value": anon_hit_value if key == COUNTER_KEY else anon_get_value})
        route.fulfill(status=200, content_type="application/json", body=body)

    def on_abacus(route):
        req = route.request
        logs["abacus_reqs"].append({"method": req.method, "url": req.url})
        val = abacus_hit_value if "/hit/" in req.url else 1
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"value": val}))

    ctx.route(re.compile(r".*/api/live$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE)))
    ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
    ctx.route(re.compile(r".*/api/promo(\?.*)?$"),
              lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
    ctx.route(re.compile(r".*/api/anon(\?.*)?$"), on_anon)
    ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
    ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps([{"parking_sum": 812}])))
    ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
    ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
              lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
    ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"), on_abacus)
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:180])) if r.status >= 400 else None)
    page.on("request", lambda r: logs["mailto"].append(r.url) if r.url.startswith("mailto:") else None)


def dismiss_modal(page):
    page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
        if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
    page.wait_for_timeout(250)


def live_check(base, browser, results, ok, console_errors, page_errors):
    OUT_L = OUT
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                              timezone_id="Asia/Seoul", accept_downloads=True)
    ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); } catch (e) {}")
    page = ctx.new_page()
    ce, pe, badres, hits, hits17 = [], [], [], [], []
    page.on("console", lambda m: ce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: pe.append(str(e)))
    page.on("response", lambda r: badres.append((r.status, r.url[:200])) if r.status >= 400 else None)

    def on_resp(r):
        if "abacus.jasoncameron.dev" in r.url and COUNTER_KEY in r.url:
            try:
                j = r.json()
            except Exception:
                j = None
            hits.append({"url": r.url, "status": r.status, "body": j})
    def on_resp17(r):
        if "abacus.jasoncameron.dev" in r.url and ("share-companion" in r.url or "save-ics" in r.url):
            try:
                j = r.json()
            except Exception:
                j = None
            hits17.append({"url": r.url, "status": r.status, "body": j})
    page.on("response", on_resp)
    page.on("response", on_resp17)
    page.goto(base, wait_until="load")
    page.wait_for_timeout(2600)
    dismiss_modal(page)
    page.wait_for_timeout(2600)
    st = page.evaluate("""() => ({ ver: VERSION, hasPro: !!document.querySelector('.proCard'),
        cta: (document.querySelector('.proCta') || {}).innerText || '',
        proText: (document.querySelector('.proCard') || {}).innerText || '',
        proFree: (document.querySelector('.proFreeNote') || {}).innerText || '',
        jamB: (document.querySelector('.jamMeta') || {getBoundingClientRect: () => ({bottom: 0})}).getBoundingClientRect().bottom,
        jamCardB: (document.querySelector('.jamNowCard') || {getBoundingClientRect: () => ({bottom: 0})}).getBoundingClientRect().bottom,
        tabTop: document.querySelector('#tabbar').getBoundingClientRect().top,
        jamBgImg: (() => { const e = document.querySelector('.jamNowCard'); return e ? getComputedStyle(e).backgroundImage : ''; })(),
        jamBtnImg: (() => { const e = document.querySelector('.jamBig'); return e ? getComputedStyle(e).backgroundImage : ''; })(),
        jamBtnColor: (() => { const e = document.querySelector('.jamBig'); return e ? getComputedStyle(e).color : ''; })(),
        jamBtnH: (() => { const e = document.querySelector('.jamBig'); return e ? +e.getBoundingClientRect().height.toFixed(1) : null; })(),
        jamShare: document.querySelectorAll('.jamShare').length,
        qnBg: (() => { const e = document.querySelector('.quickNav'); return e ? getComputedStyle(e).backgroundColor : ''; })(),
        qnShadow: (() => { const e = document.querySelector('.quickNav'); return e ? getComputedStyle(e).boxShadow : ''; })() })""")
    ok("[LIVE] 배포 페이지 v6.6.23 · 프로 예고 카드('지금 기능은 계속 무료 · 추가 기능만 PRO') · 첫 화면 한 화면 유지",
       st["ver"] == "v6.6.23" and st["hasPro"] and CARD_CTA in st["cta"]
       and st["proFree"] == KEEP_FREE
       and all(s in st["proText"] for s in (NO_PAY, KEEP_FREE, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE))
       and not any(s in st["proText"] for s in FORBIDDEN)
       and st["jamB"] <= st["tabTop"] + 0.5 and st["jamCardB"] <= st["tabTop"] + 0.5,
       {"ver": st["ver"], "cta": st["cta"], "proFree": st["proFree"], "jamB": st["jamB"], "jamCardB": st["jamCardB"], "tabTop": st["tabTop"],
        "missing": [s for s in (NO_PAY, KEEP_FREE, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE) if s not in st["proText"]]})
    ok("[LIVE] 실배포 홈 막힘 제보(v6.6.18 색 복원): 진한 네이비 그라데이션 카드 + 민트 그라데이션 버튼(굵은 다크 글자·높이 ≥52) · '일행에게 공유하기' 0 · 내비 바로 연결 흰 바탕+그림자 유지",
       st["jamBgImg"] == JAM_BG_IMG and st["jamBtnImg"] == JAM_BTN_IMG and st["jamBtnColor"] == JAM_BTN_COLOR
       and (st["jamBtnH"] or 0) >= 52 and st["jamShare"] == 0
       and st["qnBg"] == "rgb(255, 255, 255)" and st["qnShadow"] not in ("", "none"),
       {k: st[k] for k in ("jamBgImg", "jamBtnImg", "jamBtnColor", "jamBtnH", "jamShare", "qnBg", "qnShadow")})
    jcl = page.query_selector(".jamNowCard")
    if jcl:
        jcl.screenshot(path=os.path.join(OUT_L, "live_jam_card.png"))
        jcl.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_jam_card.png"))
    page.click(".proCta")
    page.wait_for_timeout(600)
    m = page.evaluate(MODAL_MEASURE)
    ok("[LIVE] 실배포 모달: 기능 4 · 이메일(선택) · '사전예약 — 첫 1개월 무료 + 얼리버드' · 결제 입력 0 · h2 바로 아래 '지금 쓰는 기능(…)은 계속 무료예요.'",
       m.get("open") and len(m.get("cbs", [])) == 4 and m.get("emailType") == "email"
       and m.get("submitTxt", "").strip().startswith("사전예약") and SUBMIT_LABEL in m.get("submitTxt", "")
       and m.get("payInputs") == 0 and (m.get("tag", "") or "").startswith("사전예약")
       and m.get("h2") == MODAL_HEAD
       and m.get("freeTxt") == MODAL_FREE and m.get("freeAfterHead") and m.get("freeBeforeBox")
       and all(s in m.get("txt", "") for s in (MODAL_FREE, MODAL_LEAD, MODAL_PRICE, MODAL_TINY))
       and BENEFIT not in m.get("txt", "") and PRICE_FINE not in m.get("txt", "")
       and m.get("payBoxH") is not None and m.get("payBoxH") <= 70
       and not any(s in m.get("txt", "") for s in FORBIDDEN),
       {k: m.get(k) for k in ("open", "cbs", "emailType", "tag", "submitTxt", "payInputs", "fits", "freeTxt", "freeAfterHead", "freeBeforeBox", "payBoxH")})
    page.screenshot(path=os.path.join(OUT_L, "live_pro_modal.png"))
    page.check('input[name="proPick"][value="vacancy"]')
    page.wait_for_timeout(150)
    page.click('[data-mact="pro-submit"]')
    page.wait_for_timeout(3500)
    d = page.evaluate(MODAL_MEASURE)
    ok("[LIVE] 실배포 예약(이메일 없이) → 완료 문구 · 공개 카운터 숫자 없음",
       d.get("open") and d.get("h2") == DONE_TITLE and "이메일을 남기지 않아" in d.get("txt", "")
       and not re.search(r"지금까지|\d+\s*번|1\s*/\s*100|선착순|남은 자리", d.get("txt", "")),
       {"h2": d.get("h2"), "txt": d.get("txt", "")[:240]})
    ok("[LIVE] 실제 Abacus /hit/pro-preorder → 200 OK · 숫자 응답(공개 표시는 안 함)",
       len(hits) >= 1 and all(h["status"] == 200 and isinstance(h["body"], dict) and isinstance(h["body"].get("value"), int) for h in hits),
       hits[:3])
    abacus_bad = [b for b in badres if "abacus.jasoncameron.dev" in b[1]]
    other_bad = [b for b in badres if "abacus.jasoncameron.dev" not in b[1]]
    abacus_ce = [e for e in ce if "404" in e or "abacus" in e.lower()]
    other_ce = [e for e in ce if e not in abacus_ce]
    ok("[LIVE] 그 밖 콘솔 오류 0 · 4xx/5xx 응답 0 (abacus 기존 move-<거점> GET 404 제외)",
       not other_ce and not other_bad,
       {"other_console": other_ce[:3], "other_bad": other_bad[:4], "abacus_404_기존": len(abacus_bad)})
    ok("[LIVE] 페이지 예외 0", not pe, pe[:3])
    page.screenshot(path=os.path.join(OUT_L, "live_pro_done.png"))

    # --- v6.6.23 테스터 초대 페이지(test/) 실배포 문구 확인
    tp = ctx.new_page()
    tbad = []
    tp.on("response", lambda r: tbad.append((r.status, r.url[:160])) if r.status >= 400 else None)
    tp.goto(base.rstrip("/") + "/test/", wait_until="load")
    tp.wait_for_timeout(700)
    tt = tp.evaluate("""() => ({ txt: document.body.innerText,
        ogAlt: (document.querySelector('meta[property=\"og:image:alt\"]') || {}).content || '',
        imgAlt: (document.querySelector('.banner img') || {}).alt || '',
        links: Array.from(document.querySelectorAll('.steps .btn')).map(a => a.href) })""")
    ok("[LIVE] 테스터 초대 페이지(test/): '20명 한정' 0 · 통일 문구 '기간 내 참여 후 14일 유지 시 무료 혜택' · 3단계 링크 유지",
       not any(s in (tt["txt"] + tt["ogAlt"] + tt["imgAlt"]) for s in OLD_TEST)
       and "기간 내 참여" in tt["txt"] and "14일 유지" in tt["txt"] and "무료 혜택" in tt["txt"]
       and len(tt["links"]) == 3 and not tbad,
       {"title": tt["txt"][:80].replace("\n", " "), "ogAlt": tt["ogAlt"], "links": len(tt["links"]), "bad": tbad[:3]})
    tp.screenshot(path=os.path.join(OUT_L, "live_test_landing.png"), full_page=True)
    tp.close()

    # --- v6.6.23 실배포: 동행자 공유 카드 · 출발 D-1 알림(.ics) · 실제 Abacus /hit/share-companion · /hit/save-ics
    page.goto(base, wait_until="load")
    page.wait_for_timeout(2600)
    dismiss_modal(page)
    page.wait_for_timeout(2600)
    dismiss_modal(page)
    ms17 = page.evaluate("""() => { const e = document.querySelector('.meetShare');
        const b = e ? e.getBoundingClientRect() : null;
        return { ver: VERSION, has: !!e, txt: e ? e.innerText : '', inHero: !!document.querySelector('.heroBody .meetShare'),
                 y: b ? +b.top.toFixed(1) : null,
                 jamB: (document.querySelector('.jamMeta') || {getBoundingClientRect: () => ({bottom: 0})}).getBoundingClientRect().bottom,
                 tabTop: document.querySelector('#tabbar').getBoundingClientRect().top,
                 icsBtn: (document.querySelector('.depart [data-act=\"ics\"]') || {}).innerText || '',
                 heroShare: document.querySelectorAll('.heroCard [data-act=\"share\"]').length,
                 compHero: document.querySelectorAll('.heroCard [data-act=\"companion\"]').length,
                 qBeforeJam: (() => { const a = document.querySelector('.quickNav'), b = document.querySelector('.jamNowCard'); return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
                 lvl: ((document.querySelector('.heroCard .lvlBadge') || {}).innerText || '').trim(),
                 vBasis: ((document.querySelector('.vBasis') || {}).innerText || '').trim(),
                 vLine: ((document.querySelector('.vLine') || {}).innerText || '').trim(),
                 wxTitle: (document.querySelector('#wxChip') || {}).title || '',
                 pre: (typeof preOpenInfo === 'function') ? preOpenInfo(venue(), statusNow(venue(), state.date)).active : null }; }""")
    ok("[LIVE] v6.6.23 배포 반영 · '만날 시간 공유' 버튼(hero) · '출발 D-1 알림 저장' 버튼 · 첫 화면 리듬 유지",
       ms17["ver"] == "v6.6.23" and ms17["has"] and ms17["inHero"] and "만날 시간 공유" in ms17["txt"]
       and "우리 몇 시에 만나?" in ms17["txt"] and "출발 D-1 알림 저장" in ms17["icsBtn"]
       and ms17["jamB"] <= ms17["tabTop"] + 0.5, ms17)
    ok("[LIVE] v6.6.23 배포 홈 CTA 위계: 내비 바로 연결 → 막힘 제보 순서 · hero 공유 버튼 1개(만날 시간 공유)만 · 제보 카드 공유 0",
       ms17.get("qBeforeJam") and ms17.get("heroShare") == 0 and ms17.get("compHero") == 1, ms17)
    # v6.6.23 — 오늘 행사가 없는 날(실데이터)은 '오늘 행사 없음 · 오늘 최고 HH:MM NN%' 문구가 나오므로 날짜 의존 보정
    _pre_line = ms17.get("vLine", "")
    _pre_ok = (("지금(새벽)" in ms17.get("lvl", "") or ms17.get("lvl", "").startswith("개장 전")) and "현재" not in ms17.get("lvl", "")
               and "개장 전 · 예측 기준" in ms17.get("vBasis", "") and "09:00 개장" in _pre_line
               and ("피크 예상" in _pre_line or ("행사 없음" in _pre_line and "오늘 최고" in _pre_line))) if ms17.get("pre") else (ms17.get("lvl", "").startswith("현재 ") and "지금" in ms17.get("vBasis", ""))
    ok("[LIVE] v6.6.23 배포 상태 문구(현재 시각 기준): 심야·개장 전이면 '지금(새벽)/개장 전' + '09:00 개장 전 · 예측 기준', 개장 후면 '현재 …'",
       _pre_ok, {"pre": ms17.get("pre"), "lvl": ms17.get("lvl"), "basis": ms17.get("vBasis"), "line": ms17.get("vLine")})
    ok("[LIVE] v6.6.23 배포 온도 배지: title에 거점 기준·Open-Meteo 실시간 응답·갱신 시각",
       "올림픽공원 기준" in ms17.get("wxTitle", "") and "Open-Meteo 실시간 응답" in ms17.get("wxTitle", "")
       and re.search(r"\d\d:\d\d 갱신", ms17.get("wxTitle", "")), {"title": ms17.get("wxTitle")})
    page.evaluate("() => document.querySelector('.meetShare').scrollIntoView({block: 'center'})")
    page.wait_for_timeout(300)
    page.click(".meetShare")
    page.wait_for_timeout(1800)
    lc = page.evaluate("""() => ({ toast: (document.querySelector('.toast') || {}).innerText || '',
        info: (typeof state !== 'undefined' && state.companionInfo && state.companionInfo.text) || '',
        ver: VERSION })""")
    ok("[LIVE] 실배포 동행자 공유 클릭 → 요약 카드(거점·추천 주차·입차 목표·소개 한 줄·주차각 링크) · 카카오맵 URL 0 · 복사/공유 안내 토스트",
       all(s in lc["info"] for s in ("우리 몇 시에 만나?", "추천 주차:", "입차 목표:", SHARE_INTRO, SHARE_LINK))
       and (SHARE_INTRO + "\n" + SHARE_LINK) in lc["info"]
       and "map.kakao.com" not in lc["info"] and "🧭" not in lc["info"]
       and "복사" in lc["toast"],
       {"toast": lc["toast"], "info": lc["info"][:260]})
    ok("[LIVE] 실제 Abacus /hit/juchagak-v66/share-companion → 200 OK · 숫자 응답",
       any("share-companion" in h["url"] and h["status"] == 200 and isinstance(h["body"], dict)
           and isinstance(h["body"].get("value"), int) for h in hits17), hits17[:3])
    page.evaluate("() => document.querySelector('.depart [data-act=\"ics\"]').scrollIntoView({block: 'center'})")
    page.wait_for_timeout(300)
    with page.expect_download() as dl17:
        page.click(".depart [data-act=\"ics\"]")
    d17 = dl17.value
    p17 = d17.path()
    ic17 = open(p17, encoding="utf-8", newline="").read() if p17 else ""
    page.wait_for_timeout(1800)
    # Abacus 응답이 간혹 2초 넘게 걸려서 응답 기록이 늦게 도착 — 최대 6초까지 확인
    for _ in range(12):
        if any("save-ics" in h["url"] for h in hits17):
            break
        page.wait_for_timeout(500)
    ok("[LIVE] 실배포 '출발 D-1 알림 저장' → .ics 다운로드 · D-1(-P1D)·1시간 전(-PT60M)·출발 시각(PT0M) 알람 · 주차각 URL",
       d17.suggested_filename.endswith(".ics") and "BEGIN:VCALENDAR" in ic17 and "TRIGGER:-P1D" in ic17
       and "TRIGGER:-PT60M" in ic17 and "TRIGGER:PT0M" in ic17
       and "https://davidok7.github.io/juchagak/" in ic17 and "행사 날짜:" in ic17,
       {"file": d17.suggested_filename, "len": len(ic17)})
    ok("[LIVE] 실제 Abacus /hit/juchagak-v66/save-ics → 200 OK · 숫자 응답",
       any("save-ics" in h["url"] and h["status"] == 200 and isinstance(h["body"], dict)
           and isinstance(h["body"].get("value"), int) for h in hits17), hits17[:4])
    page.screenshot(path=os.path.join(OUT_L, "live_v6623_home.png"))
    page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_home.png"))

    # --- v6.6.23 실배포: 홈 → 지도 → 홈 → 뒤로가기 → '네, 닫아 주세요' → 지도 재오픈 0 · 차단 모달 0 · 토스트 · 한 번 더 뒤로가기 무한 루프 0
    page2 = ctx.new_page()
    ce2, pe2 = [], []
    page2.on("console", lambda m: ce2.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page2.on("pageerror", lambda e: pe2.append(str(e)))
    page2.goto("about:blank")
    page2.evaluate("(u) => location.replace(u)", base)
    page2.wait_for_load_state("load")
    page2.wait_for_timeout(2600)
    dismiss_modal(page2)
    page2.wait_for_timeout(2600)
    dismiss_modal(page2)
    lv0 = page2.evaluate("() => ({ ver: VERSION, route: state.route, hash: location.hash, hg: history.state && history.state.hg })")
    page2.evaluate("() => { window.__routeLog = []; window.addEventListener('hashchange', () => window.__routeLog.push(location.hash)); }")
    page2.click('#tabbar [data-tab="map"]')
    page2.wait_for_timeout(700)
    page2.click('.mfClose')
    page2.wait_for_timeout(700)
    page2.evaluate("() => history.back()")
    page2.wait_for_timeout(600)
    lv1 = page2.evaluate("""() => ({ h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
        yes: (document.querySelector('[data-mact=\\"exit-yes\\"]') || {}).innerText || '',
        no: (document.querySelector('[data-mact=\\"exit-no\\"]') || {}).innerText || '' })""")
    ok("[LIVE] v6.6.23 실배포 확인 모달 유지: 홈에서 뒤로가기 → '앱을 닫을까요?'(네, 닫아 주세요 / 아니요, 계속 보기)",
       lv1["h2"] == "앱을 닫을까요?" and lv1["yes"].strip() == "네, 닫아 주세요" and lv1["no"].strip() == "아니요, 계속 보기", lv1)
    page2.evaluate("() => { window.__routeLog.length = 0; }")
    page2.click('[data-mact="exit-yes"]')
    page2.wait_for_timeout(150)
    lv_imm = page2.evaluate("""() => ({ modalDom: !!document.querySelector('#modalWrap'), closing: !!document.querySelector('#modalWrap.closing') })""")
    page2.wait_for_timeout(1150)
    lv2 = page2.evaluate("""() => ({ hash: location.hash, route: state.route, mapStage: !!document.querySelector('#mapStage'),
        modal: !!document.querySelector('#modalWrap'), modalCount: document.querySelectorAll('#modalWrap').length,
        h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
        toast: (document.querySelector('.toast') || {}).textContent || '',
        toastOn: !!(document.querySelector('.toast') && document.querySelector('.toast').classList.contains('on')),
        routeLog: window.__routeLog.slice(), appHome: document.querySelector('#app').classList.contains('home'),
        hg: history.state && history.state.hg, i: history.state && history.state.i,
        exitReleased: !!(history.state && history.state.exitReleased),
        errs: (window.__errs || []).slice(0, 3) })""")
    ok("[LIVE] v6.6.23 실배포 '네, 닫아 주세요' → 모달 즉시 제거 · #/map 다시 안 열림 · 차단형 '주차각을 닫으려면' 모달 0 · 가드 재장전 0(hg='route'·i=0·exitReleased) · 홈 유지 · 토스트 '한 번 더 뒤로가기를 누르면 닫혀요'",
       lv0["ver"] == "v6.6.23"
       and (not lv_imm["modalDom"]) and (not lv_imm["closing"])
       and lv2["hash"] == "#/home" and lv2["route"] == "home" and not lv2["mapStage"]
       and (not lv2["modal"]) and lv2["modalCount"] == 0 and lv2["h2"] == ""
       and lv2["toast"] == EXIT_MSG and lv2["toastOn"]
       and lv2["hg"] == "route" and lv2["i"] == 0 and lv2["exitReleased"]
       and lv2["routeLog"] == [] and lv2["appHome"]
       and not lv2["errs"] and not ce2 and not pe2,
       {"ver": lv0["ver"], "imm": lv_imm, "after": lv2, "ce2": ce2[:3], "pe2": pe2[:2]})
    page2.screenshot(path=os.path.join(OUT_L, "live_exit_toast.png"))
    page2.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_exit_toast.png"))
    try:
        page2.go_back(timeout=1500)
    except Exception:
        pass
    page2.wait_for_timeout(650)
    lv3 = page2.evaluate("""() => ({ hash: location.hash, route: state.route, modal: !!document.querySelector('#modalWrap'),
        modalCount: document.querySelectorAll('#modalWrap').length, h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
        mapStage: !!document.querySelector('#mapStage'), routeLog: window.__routeLog.slice(),
        hg: history.state && history.state.hg, i: history.state && history.state.i,
        exitReleased: !!(history.state && history.state.exitReleased), errs: (window.__errs || []).slice(0, 3) })""")
    ok("[LIVE] v6.6.23 실배포 한 번 더 뒤로가기 → 확인 모달·안내 모달 재등장 0 · #/map 재오픈 0 · 가드 재장전 0 · 무한 루프 0(이전 페이지 없으면 종료 허용)",
       (not lv3["modal"]) and lv3["modalCount"] == 0 and lv3["h2"] == ""
       and lv3["hash"] == "#/home" and lv3["route"] == "home" and not lv3["mapStage"] and lv3["routeLog"] == []
       and lv3["hg"] == "route" and lv3["i"] == 0 and lv3["exitReleased"]
       and not lv3["errs"] and not ce2 and not pe2, {"again": lv3})
    page2.screenshot(path=os.path.join(OUT_L, "live_exit_released_home.png"))
    page2.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_exit_released_home.png"))
    console_errors.extend(ce2)
    page_errors.extend(pe2)
    page2.close()

    # --- v6.6.23 실배포: 공유 딥링크 ?v=olpark&lot=P2 → 올림픽공원 지도 · P2 선택/강조 · 내비 3종 · 스위치 false
    dlp = ctx.new_page()
    dlce, dlpe = [], []
    dlp.on("console", lambda m: dlce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    dlp.on("pageerror", lambda e: dlpe.append(str(e)))
    dlp.goto(base + "?v=olpark&lot=P2", wait_until="load")
    dlp.wait_for_timeout(2400)
    dl = dlp.evaluate("""() => ({ ver: VERSION, sw: PLAY_PUBLIC_RELEASE, route: state.route, ven: state.venId,
        pin: state.mapPin, open: state.mapCardOpen, deep: state.deepLink,
        onPin: (document.querySelector('.mp.on') || {}).dataset ? (document.querySelector('.mp.on') || {}).dataset.pin : null,
        head: (document.querySelector('#pinCard .pcHead') || {}).innerText || '',
        nav: Array.from(document.querySelectorAll('#pinCard .nav3 .navBtn')).map(a => ({ app: a.dataset.navApp, href: a.getAttribute('href') || '' })),
        modal: !!document.querySelector('#modalWrap'), url: location.href, errs: (window.__errs || []).slice(0, 3) })""")
    ok("[LIVE] v6.6.23 실배포 딥링크 ?v=olpark&lot=P2 → 올림픽공원 · 지도 · P2 핀 선택(.mp.on)·카드 열림('공유') · 내비 3종(P2 좌표) · 테스터 페이지 이동 0",
       dl["ver"] == "v6.6.23" and dl["sw"] is False and dl["route"] == "map" and dl["ven"] == "olpark"
       and dl["pin"] == "p2" and dl["open"] and dl["onPin"] == "p2"
       and "P2" in dl["head"] and "공유" in dl["head"]
       and len(dl["nav"]) == 3 and [x["app"] for x in dl["nav"]] == ["tmap", "naver", "kakao"]
       and all("37.51485" in x["href"] and "127.12955" in x["href"] for x in dl["nav"])
       and (not dl["modal"]) and "/test/" not in dl["url"] and not dl["errs"] and not dlce and not dlpe,
       {k: dl[k] for k in ("ver", "sw", "route", "ven", "pin", "onPin", "head", "modal", "url")})
    dlp.screenshot(path=os.path.join(OUT_L, "live_deeplink_p2.png"))
    dlp.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_deeplink.png"))
    dlp.close()

    # ---- v6.6.23 실배포: 글래스모피즘 반영 확인 (배경 메시·헤더·플로팅 탭바·탭 인디케이터·시트 유리)
    gp = ctx.new_page()
    gce, gpe, gbad = [], [], []
    gp.on("console", lambda m: gce.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    gp.on("pageerror", lambda e: gpe.append(str(e)))
    gp.on("response", lambda r: gbad.append((r.status, r.url[:160])) if r.status >= 400 and "abacus.jasoncameron.dev" not in r.url else None)
    gp.goto(base, wait_until="load")
    gp.wait_for_timeout(2600)
    dismiss_modal(gp)
    gp.wait_for_timeout(2600)
    dismiss_modal(gp)
    gp.wait_for_timeout(350)
    gl = gp.evaluate("""() => {
      const cs = (s, p) => { const e = document.querySelector(s); return e ? getComputedStyle(e, p || null) : null; };
      const a = (c) => { const m = (c.match(/[\\d.]+/g) || []).map(Number); return m.length >= 4 ? +m[3].toFixed(2) : 1; };
      const ind = document.querySelector('#tabInd');
      return { ver: VERSION, appBg: cs('.app').backgroundImage, barBg: cs('.bar').backgroundColor, barA: a(cs('.bar').backgroundColor),
        barBlur: cs('.bar').backdropFilter, tabBg: cs('#tabbar').backgroundColor, tabA: a(cs('#tabbar').backgroundColor),
        tabBlur: cs('#tabbar').backdropFilter, tabRadius: cs('#tabbar').borderTopLeftRadius, tabMarginL: cs('#tabbar').marginLeft,
        tabInd: !!ind, tabIndW: ind ? +ind.getBoundingClientRect().width.toFixed(1) : 0,
        tabOnColor: cs('.tab.on').color, jamBefore: cs('.jamNowCard', '::before').backgroundImage,
        errs: (window.__errs || []).slice(0, 3) };
    }""")
    ok("[LIVE] v6.6.23 실배포 글래스모피즘: 배경 메시 radial · 헤더 rgba(245,247,249,.66)+blur(14px) saturate(140%) · 플로팅 탭바(margin 10px·radius 22px·rgba(255,255,255,.68)+blur(18px)) · #tabInd · 활성 탭 #06746B · 막힘 카드 ::before sheen",
       gl["ver"] == "v6.6.23" and "radial-gradient" in gl["appBg"] and gl["barA"] == 0.66
       and "blur(14px) saturate(1.4)" in gl["barBlur"]
       and gl["tabA"] == 0.68 and "blur(18px) saturate(1.5)" in gl["tabBlur"]
       and gl["tabRadius"] == "22px" and gl["tabMarginL"] == "10px" and gl["tabInd"] and gl["tabIndW"] > 60
       and gl["tabOnColor"] == "rgb(6, 116, 107)" and "radial-gradient" in gl["jamBefore"]
       and not gl["errs"],
       {k: gl[k] for k in ("ver", "barBg", "barBlur", "tabBg", "tabBlur", "tabRadius", "tabMarginL", "tabIndW", "tabOnColor")})
    gp.screenshot(path=os.path.join(OUT_L, "live_glass_home.png"))
    gp.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_home.png"))
    gp.click("#infoBtn")
    gp.wait_for_timeout(650)
    gls = gp.evaluate("""() => { const s = getComputedStyle(document.querySelector('#sheetWrap .sheet'));
      const b = getComputedStyle(document.querySelector('#sheetWrap .sheetBack'));
      const a = (c) => { const m = (c.match(/[\\d.]+/g) || []).map(Number); return m.length >= 4 ? +m[3].toFixed(2) : 1; };
      return { open: !document.querySelector('#sheetWrap').hidden, bg: s.backgroundColor, a: a(s.backgroundColor),
        blur: s.backdropFilter, backBlur: b.backdropFilter }; }""")
    ok("[LIVE] v6.6.23 실배포 정보 시트 유리: 패널 rgba(255,255,255,.93)+blur(22px) saturate(150%) · 백드롭 blur(10px) · 열림 확인",
       gls["open"] and gls["a"] == 0.93 and "blur(22px) saturate(1.5)" in gls["blur"] and "blur(10px)" in gls["backBlur"], gls)
    gp.screenshot(path=os.path.join(OUT_L, "live_glass_sheet.png"))
    gp.screenshot(path=os.path.join(DOWN, "juchagak_v6623_live_sheet.png"))
    ok("[LIVE] v6.6.23 실배포 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0(abacus 기존 제외) · 앱 오류 0",
       not gce and not gpe and not gbad and not gp.evaluate("() => (window.__errs || []).length"),
       {"ce": gce[:3], "pe": gpe[:2], "bad": gbad[:3]})
    console_errors.extend(gce)
    page_errors.extend(gpe)
    gp.close()

    console_errors.extend(ce)
    page_errors.extend(pe)
    ctx.close()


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
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:900]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, css, idx, sw, legal = read("app.js"), read("style.css"), read("index.html"), read("sw.js"), read("legal.js")
    terms, privacy = read("terms.html"), read("privacy.html")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    # ------------------------------------------------------------------ 정적 검사
    ok("버전·캐시 v6.6.23 일괄 반영",
       "const VERSION = 'v6.6.23'" in appjs and "juchagak-6.6.23" in sw and man.get("version") == "6.6.23"
       # v6.6.26 — 후기 배너 v4(이미지) 롤백 + 미디엄 로즈 톤 배포 시 폰 캐시 갱신용 쿼리스트링만 6.6.26 으로 올림(앱·SW·매니페스트 버전 문자열은 v6.6.23 유지 · legal.js 는 6.6.24 유지)
       and "app.js?v=6.6.26" in idx and "style.css?v=6.6.26" in idx and "legal.js?v=6.6.24" in idx and "sw.js?v=6.6.23" in idx
       and "?v=6623" in idx and "legal.js?v=6.6.23" in terms and "legal.js?v=6.6.23" in privacy,
       {"app": "v6.6.23" in appjs, "sw": "juchagak-6.6.23" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "index.html")
             if "6.6.19" in read(f) or "6.6.20" in read(f) or "6.6.21" in read(f) or "6.6.22" in read(f)]
    stale_tok = [t for t in ("?v=6.6.19", "v=6619", "?v=6.6.20", "v=6620", "?v=6.6.21", "v=6621", "?v=6.6.22", "v=6622") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(앱 파일: ?v=6.6.19·v=6619·…·?v=6.6.22·v=6622 — test/ 초대 페이지는 이번 범위 밖)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})

    ok("PRO_PLAN 확정 문구 상수(결제 없음·프로 기능 출시 전·'지금 기능은 계속 무료'·사전예약 앞세움·연간 가격·1기 테스터 구분)",
       all(('"' + s + '"') in appjs or ("'" + s + "'") in appjs for s in
           (NO_PAY, KEEP_FREE, BENEFIT, PRICE, PRICE2, PRICE_FINE, TESTER_NOTE, DONE_TITLE, BADGE, CARD_TITLE, CARD_CTA, SUBMIT_LABEL))
       and all(x in appjs for x in (MODAL_HEAD, MODAL_FREE, MODAL_LEAD, MODAL_PRICE, MODAL_TINY)),
       {"noPay": NO_PAY in appjs, "keepFree": KEEP_FREE in appjs, "benefit": BENEFIT in appjs, "badge": BADGE in appjs,
        "modal": MODAL_HEAD in appjs, "modalFree": MODAL_FREE in appjs,
        "title": CARD_TITLE in appjs, "price": PRICE in appjs, "price2": PRICE2 in appjs, "fine": PRICE_FINE in appjs})

    ok("v6.6.23 정적: 카드 타이틀 바로 아래 .proFreeNote(proKeepFreeHTML) · 모달 h2 바로 아래 .proFreeNow(proModalFreeHTML) · 같은 문장은 PRO_PLAN 한 곳에서만",
       "function proKeepFreeHTML()" in appjs and "function proModalFreeHTML()" in appjs
       and appjs.count("keepFree: '" + KEEP_FREE + "'") == 1 and appjs.count("modalFree: '" + MODAL_FREE + "'") == 1
       and '<p class="proFreeNote">${proKeepFreeHTML()}</p>' in appjs
       and '<p class="proFreeNow">${proModalFreeHTML()}</p>' in appjs
       and 'PRO_PLAN.keepFree.split(\' · \')' in appjs
       and "replace('계속 무료예요.', '<b>계속 무료예요.</b>')" in appjs
       and "<p class=\"proFreeNote\">" in appjs.split("function proCardHTML()")[1][:900]
       and "<p class=\"proFreeNow\">" in appjs.split("function proModalFormHTML()")[1][:900],
       {"keep": appjs.count("keepFree: '" + KEEP_FREE + "'"), "modalFree": appjs.count("modalFree: '" + MODAL_FREE + "'"), "keepFn": "function proKeepFreeHTML()" in appjs})

    ok("v6.6.23 정적 CSS: .proFreeNote/.proFreeNow 민트 강조(라이트·다크) · v6.6.19 #app.home .jamNowCard.inHero 덮어쓰기 제거 — v6.6.18 진한 네이비 그라데이션 카드 + 민트 그라데이션 버튼 복원 · 내비 카드 흰 바탕+민트 테두리+그림자 유지",
       ".proFreeNote{" in css and ".proFreeNow{" in css
       and 'display:block; width:fit-content; max-width:100%; margin:5px 0 0; padding:4px 9px;' in css
       and '.proFreeNow b{font-weight:900; color:#043C38; white-space:nowrap}' in css
       and '[data-theme="dark"] .proFreeNote,' in css and '[data-theme="dark"] .proFreeNow{' in css
       and "#app.home .jamNowCard.inHero" not in css and '[data-theme="dark"] #app.home .jamNowCard.inHero' not in css
       and "background:linear-gradient(145deg,#0F1B2D 0%,#123747 100%);" in css
       and "background:linear-gradient(135deg,#25DCCB 0%,#0FB5A6 100%); color:#05262B;" in css
       and "#app.home .quickNav{\n  background:#fff; border:1.5px solid #9FDFD5;" in css
       and "#app.home .jamBig{min-height:52px; padding:8px 12px}" in css
       and "#app.home .quickNav{margin-top:5px; padding:6px 10px 6px}" in css
       and "#app.home .jamNowCard{margin-top:4px}" in css
       and "jamShare" not in appjs
       and "일행에게 공유하기" not in appjs.split("function blockedNowHTML")[1].split("function reportJamOnly")[0],
       {"inHeroOverride": "#app.home .jamNowCard.inHero" in css, "freeCss": ".proFreeNow{" in css,
        "quickNav": "#app.home .quickNav{\n  background:#fff; border:1.5px solid #9FDFD5;" in css,
        "jamShareInApp": "jamShare" in appjs})

    # v6.6.24 — 사용자 지시로 하단 '정식 출시 기념 실사용 후기 이벤트' 배너 문구가 추가됨(정식 출시 후 ~30일만 노출, 기본 OFF).
    #   '정식 출시' 금지는 프로 사전예약(PRO) 안내 문구에 대한 것 — 후기 이벤트 배너 블록·주석을 뺀 나머지에서 금지 표현 0을 확인합니다.
    _rev_fn = appjs.find("/* ============================================== 정식 출시 기념 · 실사용 후기 이벤트 배너 (v6.6.24)\n   상수는")
    _rev_fn_end = appjs.find("/* 1초 인지 — 추천 동선을 한 줄 배너로", _rev_fn)
    _app_pro = (appjs[:_rev_fn] + appjs[_rev_fn_end:]) if _rev_fn >= 0 and _rev_fn_end > _rev_fn else appjs
    _app_pro = re.sub(r"/\* =+ 정식 출시 기념.*?\*/", "", _app_pro, count=1, flags=re.S)
    _app_pro = _app_pro.replace("/* v6.6.24 — 정식 출시 기념 후기 이벤트 배너 (기본 OFF · 출시일~+30일 · 24시간 숨김) */", "/* v6.6.24 */")
    ok("금지 표현 없음: '정식 출시' · '수요 조사' · '월 2,900' · '첫 달' (앱·약관·방침 · v6.6.24 후기 배너 블록 제외)",
       not any(s in _app_pro for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달"))
       and not any(s in legal for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달"))
       and not any(s in terms + privacy for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달")),
       {"app": [s for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달") if s in _app_pro],
        "legal": [s for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달") if s in legal]})

    ok("홈 카드 heroCard 바로 아래 + ≡ 메뉴 진입점 · 진입점 2곳",
       "${proCardHTML()}" in appjs and 'data-act="pro"' in appjs and 'data-mnact="pro"' in appjs
       and "if (k === 'pro') { openProModal(); return; }" in appjs and "if (act === 'pro') { openProModal(); return; }" in appjs,
       {"card": "${proCardHTML()}" in appjs, "menu": 'data-mnact="pro"' in appjs})

    ok("모달: 기능 체크 4 · 이메일(선택) · 예약 버튼 · 이메일 서버 미전송 안내 · 결제/카드 입력 없음",
       "proPick" in appjs and 'id="proEmail"' in appjs and 'type="email"' in appjs
       and "data-mact=\"pro-submit\"" in appjs and "이메일은 서버에 저장하지 않아요" in appjs
       and "카드·결제 정보는 받지 않아요" in appjs and "mailto:${BIZ_EMAIL}?subject=" in appjs
       and not any(s in appjs for s in ("type=\"password\"", "autocomplete=\"cc-", "name=\"card")),
       {s: (s in appjs) for s in ("proPick", 'id="proEmail"', "pro-submit", "mailto:${BIZ_EMAIL}?subject=")})

    ok("공개 카운터·남은 자리 숫자 없음(완료 화면에 신청 횟수 표시 없음)",
       'id="proCount"' not in appjs and "지금까지" not in appjs
       and not any(s in appjs for s in ("선착순", "남은 자리", "1/100")),
       {"proCount": 'id="proCount"' in appjs, "지금까지": "지금까지" in appjs})

    ok("익명 카운터는 /hit 만 호출(새 키 /get 404 방지) · 키 'pro-preorder' · 이메일 미전송",
       "const PRO_ANON_KEY = 'pro-preorder'" in appjs and "anonHitRemote(key)" in appjs
       and "anonGetRemote(key)" not in appjs.split("function proHitCounter()")[1].split("function submitPro()")[0]
       and "proHitCounter();" in appjs,
       {"key": "const PRO_ANON_KEY = 'pro-preorder'" in appjs, "hit": "anonHitRemote(key)" in appjs})

    i_pr = legal.index("⑤ 익명 클릭 통계")
    seg = legal[i_pr:i_pr + 1600]
    ok("법적 고지(2026-12-23 개정 공고 · 시행 2026-12-30): 프로 사전예약 이메일 서버 미전송 · 익명 클릭(의향) 고지 · 약관 결제 없는 사전예약 접수",
       "var announced = '2026-12-23'" in legal and "var updated = '2026-12-30'" in legal
       and "프로 사전예약 이메일(선택)" in seg
       and "출시 알림 신청 의향" in seg and "이메일은 서버로 전송되거나 저장되지 않습니다" in legal
       and "결제가 이루어지지 않는 사전예약 접수" in legal and "프로 기능 출시 시 안내" in legal
       and "사전예약 — 첫 1개월 무료 + 얼리버드" in legal
       and "시행일 2026-12-30" in terms and "시행일 2026-12-30" in privacy,
       {"updated": "var updated = '2026-12-30'" in legal,
        "announced": "var announced = '2026-12-23'" in legal,
        "email": "프로 사전예약 이메일(선택)" in legal, "termsPre": "결제가 이루어지지 않는 사전예약 접수" in legal})
    ok("정적 HTML: 공개 카운터 숫자·결제 입력 없음(약관·방침 페이지)",
       not any(s in legal for s in ("선착순", "1/100", "남은 자리")), {"ok": True})

    # --------------------------------------------------- v6.6.23 테스터 초대 페이지 문구 통일
    testidx = read("test/index.html")
    ok("테스터 초대 페이지(test/index.html): 옛 '20명 한정'·'선착순'·'1일 패스 1,900원'·'월 구독'·'창립 테스터'·'프리미엄 서비스' 0",
       not any(s in testidx for s in OLD_TEST),
       {"found": [s for s in OLD_TEST if s in testidx]})
    ok("테스터 초대 페이지: 통일 문구 — '1기 테스터' · '기간 내 참여 후 14일 유지 시 무료 혜택' · 3단계 버튼·스토어 링크 유지",
       "1기 테스터 참여 안내" in testidx and "기간 내 참여" in testidx and "14일 유지" in testidx and "무료 혜택" in testidx
       and testidx.count("기간 내 참여 후 14일 유지 시 무료 혜택") >= 4
       and "groups.google.com/g/juchagak-testers" in testidx
       and "play.google.com/apps/testing/com.juchagak.app" in testidx
       and "play.google.com/store/apps/details?id=com.juchagak.app" in testidx,
       {"unified": testidx.count("기간 내 참여 후 14일 유지 시 무료 혜택")})

    # ------------------------------------------- v6.6.23 동행자 공유·출발 D-1 알림·익명 카운트(정적)
    ok("v6.6.23 정적: 동행자 공유 버튼('만날 시간 공유'·'우리 몇 시에 만나?') · buildCompanionShare · shareCompanion · data-act='companion'",
       "만날 시간 공유" in appjs and "우리 몇 시에 만나?" in appjs and "function buildCompanionShare" in appjs
       and "function shareCompanion" in appjs and 'data-act="companion"' in appjs
       and "if (act === 'companion') { shareCompanion(); return; }" in appjs
       and "meetShareHTML(v)" in appjs and "SHARE_APP_URL" in appjs
       and "https://davidok7.github.io/juchagak/" in appjs,
       {"share": "만날 시간 공유" in appjs, "fn": "function buildCompanionShare" in appjs})
    ok("v6.6.23 정적: .ics — 출발 D-1 알림 저장 라벨 · VALARM 3개(-P1D·-PT60M·PT0M) · 행사 날짜·목표 입차·추천 진입·URL",
       "출발 D-1 알림 저장" in appjs and "TRIGGER:-P1D" in appjs and "TRIGGER:-PT60M" in appjs and "TRIGGER:PT0M" in appjs
       and appjs.count("'BEGIN:VALARM'") >= 3 and "행사 날짜:" in appjs and "목표 입차:" in appjs
       and "출발 D-1 알림: 하루 전(D-1) · 1시간 전 · 출발 시각에 캘린더가 알려 줍니다" in appjs
       and "D-1 알림" in appjs,
       {"p1d": "TRIGGER:-P1D" in appjs, "pt60": "TRIGGER:-PT60M" in appjs})
    ok("v6.6.23 정적: 익명 클릭 키 'share-companion'·'save-ics' — anonBump → anonHitRemote(/hit) 만 사용, 개인정보 없음",
       "const COMPANION_ANON_KEY = 'share-companion';" in appjs and "const ICS_ANON_KEY = 'save-ics';" in appjs
       and "anonBump(COMPANION_ANON_KEY)" in appjs and "anonBump(ICS_ANON_KEY)" in appjs
       and "anonGetRemote(COMPANION_ANON_KEY)" not in appjs and "anonGetRemote(ICS_ANON_KEY)" not in appjs
       and "/hit/' + ANON_NS" in appjs,
       {"keys": True})
    ok("v6.6.23 정적: 날짜 시트 '다가오는 행사'마다 📅 D-1 저장 버튼(date-ics) · 행사 줄 D-1 알림",
       'data-mact="date-ics"' in appjs and "if (k === 'date-ics') { makeAlarm(a.dataset.d, a.dataset.i, false); return; }" in appjs
       and "dpIcs" in appjs and "dpRowItem" in appjs,
       {"dateIcs": "date-ics" in appjs})

    # ------------------------------------------- v6.6.23 닫기 무한 루프 수정(정적)
    i_ce = appjs.index("function closeExitAndLeave()")
    ce_src = appjs[i_ce:appjs.index("/* 아주 짧은 안내", i_ce)]
    ok("v6.6.23 정적: closeExitAndLeave — leavingApp 먼저 · removeModalDom(true) 즉시 제거 · window.close() → history.go(-steps) 이탈 · history.back() 0 · 가드 재장전·openExitGuide 호출 0",
       "let docIdx = 0;" in appjs and "function histIdxOf" in appjs
       and "leavingApp = true;" in ce_src and "removeModalDom(true)" in ce_src
       and "dropOverlayRecord('modal')" in ce_src
       and "history.go(-steps)" in ce_src and "history.back()" not in ce_src
       and "window.close()" in ce_src
       and "maybeArmHomeGuard" not in ce_src and "pushHomeGuard" not in ce_src
       and "openExitGuide" not in ce_src and "function openExitGuide" not in appjs and "openExitGuide()" not in appjs,
       {"go": "history.go(-steps)" in ce_src, "backInClose": "history.back()" in ce_src,
        "guardInClose": "maybeArmHomeGuard" in ce_src, "guideFn": "function openExitGuide" in appjs})
    ok("v6.6.23 정적: 진입 전 페이지가 없어 남으면 — 첫 칸(i:0)으로 되돌아가 replaceState(exitReleased:true) 표식만(스택 증가 0) · 가드 해제 상태 유지 · 토스트 1회 · 차단 안내 모달 문구·버튼 0",
       "history.go(-toFirst)" in ce_src and "finishExitReleased(token)" in ce_src
       and "function finishExitReleased(token)" in appjs
       and "history.replaceState({ hg: 'route', i: 0, exitReleased: true }, '', '#/home')" in appjs
       and "exitReleased = true;" in appjs and "leavingApp = false;" in appjs
       and "toast(EXIT_RELEASED_MSG)" in appjs
       and ("const EXIT_RELEASED_MSG = '" + EXIT_MSG + "';") in appjs
       and EXIT_TITLE not in appjs and EXIT_BODY not in appjs
       and 'data-mact="exit-guide-ok"' not in appjs and "exit-guide-ok" not in appjs
       and "if (k === 'exit-guide-ok')" not in appjs,
       {"toast": "toast(EXIT_RELEASED_MSG)" in appjs, "guideText": EXIT_TITLE in appjs, "guideBtn": "exit-guide-ok" in appjs})
    ok("v6.6.23 정적: onOverlayPopState 방어(leavingApp·exitReleased 면 확인 모달·가드 재장전 금지) · onRoute(종료 중 재렌더 금지 + 라우트 이동 시 해제 표식 리셋 → 홈 가드 정상 복귀) · pagehide/pageshow",
       "if (leavingApp) return;\n  if (exitReleased) return;" in appjs
       and "function onRoute() {\n  if (leavingApp) return;" in appjs
       and "exitReleased = false;" in appjs
       and "window.addEventListener('pagehide', () => { leftDocument = true; });" in appjs
       and "window.addEventListener('pageshow', (e) => {" in appjs and "exitAttempt++" in appjs,
       {"guard": "if (leavingApp) return;\n  if (exitReleased) return;" in appjs,
        "routeGuard": "function onRoute() {\n  if (leavingApp) return;" in appjs})
    ok("v6.6.23 정적: 확인 모달 '앱을 닫을까요?' 유지 — '네, 닫아 주세요'(exit-yes → closeExitAndLeave) · '아니요, 계속 보기'(exit-no → modalClose, 가드 유지)",
       "앱을 닫을까요?" in appjs and 'data-mact="exit-yes"' in appjs and 'data-mact="exit-no"' in appjs
       and "if (k === 'exit-yes') { closeExitAndLeave(); return; }" in appjs
       and "if (k === 'exit-no') { modalClose(); return; }" in appjs
       and "네, 닫아 주세요" in appjs and "아니요, 계속 보기" in appjs,
       {"yes": 'data-mact="exit-yes"' in appjs, "no": 'data-mact="exit-no"' in appjs})
    ok("v6.6.23 정적: 모든 히스토리 항목 state에 칸 번호 i — pushState 직접 호출 1곳 · replaceState 직접 호출은 헬퍼 + 종료 해제 표식 4곳만",
       appjs.count("history.pushState(") == 1 and appjs.count("history.replaceState(") == 4
       and "histPush({ hg: 'guard' })" in appjs
       and "histPush({ hg: 'overlay', key: key, id: id })" in appjs
       and "histReplace({ hg: 'overlay', key: key, id: id })" in appjs
       and "history.replaceState({ hg: 'route', i: i }, '', location.href)" in appjs
       and "history.replaceState({ hg: 'route', i: 0 }, '', location.hash ? location.href : startHash)" in appjs
       and "const startHash = (deep && !location.hash) ? '#/map' : '#/home';" in appjs
       and "if (hi != null) docIdx = hi;" in appjs,
       {"push": appjs.count("history.pushState("), "replace": appjs.count("history.replaceState(")})

    i_pm = appjs.index("function proModalFormHTML()")
    pm_src = appjs[i_pm:appjs.index("let proDoneInfo = null;", i_pm)]
    ok("v6.6.23 정적: 사전예약 모달 2줄 압축 — h2 PRO_PLAN.modalHead · proPriceNow·proTiny · 옛 긴 혜택 문단(benefit·benefitFine·testerNote) 모달에서 제거 · 카드 문구는 유지",
       "PRO_PLAN.modalHead" in pm_src and "class=\"proPriceNow\"" in pm_src and "class=\"proTiny\"" in pm_src
       and "PRO_PLAN.modalPriceLine" in pm_src and "PRO_PLAN.modalTiny" in pm_src and "PRO_PLAN.modalLead" in pm_src
       and "proBenefitSub" not in pm_src and "PRO_PLAN.benefitFine" not in pm_src and "PRO_PLAN.testerNote" not in pm_src
       and "proBenefitHTML()" not in pm_src
       and "proBenefitHTML()" in appjs.split("function proCardHTML()")[1].split("function proMailto")[0],
       {"planHead": "PRO_PLAN.modalHead" in pm_src, "cardKeep": "proBenefitHTML()" in appjs})
    ok("v6.6.23 정적: 시간대별 상태 문구 — preOpenInfo·verdictHead·basisLabel(pre) · home·상세 모두 verdictHead 사용 · peak 시각 HH:MM · 옛 '현재 ' 하드코딩 0",
       "function preOpenInfo(" in appjs and "function verdictHead(" in appjs and "ver.basis === 'pre'" in appjs
       and "beforeOpen" in appjs and "deepNight" in appjs and "beforeEvent" in appjs and "v.openFrom" in appjs
       and appjs.count("${verdictHead(ver)}") == 4 and "ver.basis === 'peak' ? '' : '현재 '" not in appjs
       and "hhmm(pk.h * 60)" in appjs and "pad(pk.h)}시" not in appjs and "pad(st.peak.h)" not in appjs,
       {"preOpenInfo": "function preOpenInfo(" in appjs, "verdictHead": appjs.count("${verdictHead(ver)}")})
    ok("v6.6.23 정적: 온도 배지 — wxChip 버튼·title·aria-label 동적(거점 기준·Open-Meteo·갱신 시각) · 탭 → openSheet · info 시트 날씨 줄에 거점·갱신·Open-Meteo",
       "<button class=\"chip wx\" type=\"button\" id=\"wxChip\"" in idx and "wxChip.title = wxBadgeNote" in appjs
       and "wxChip.setAttribute('aria-label'" in appjs and "실시간 응답" in appjs and "const wxSrc" in appjs and "'Open-Meteo'" in appjs
       and "wxChipEl.addEventListener('click', openSheet)" in appjs
       and "state.wxAppliedAt" in appjs and "갱신" in appjs and "헤더의 온도 배지" in appjs,
       {"button": "id=\"wxChip\"" in idx, "title": "wxChip.title" in appjs})
    ok("v6.6.23 정적: 홈 CTA — 막힘 제보 카드 '일행에게 공유하기'(data-act=share) 제거 유지 · 만날 시간 공유(companion) 1개 · v6.6.18 진한 네이비 복원(연회색 덮어쓰기 0) · 내비 카드 1순위 스타일 유지",
       'data-act="share" data-mode="default"' not in appjs and "jamShare" not in appjs.split("function blockedNowHTML")[1].split("function reportJamOnly")[0]
       and "만날 시간 공유" in appjs and "meetShareHTML(v)" in appjs
       and "#app.home .jamNowCard.inHero" not in css and "#app.home .quickNav" in css and "background:#fff; border:1.5px solid #9FDFD5" in css,
       {"shareGone": 'data-act="share" data-mode="default"' not in appjs, "inHeroOverride": "#app.home .jamNowCard.inHero" in css})
    ok("v6.6.23 정적: 공유 문구 — 카카오맵 긴 URL('내비 링크') 제거 · 소개 한 줄(SHARE_INTRO_LINE) 바로 아래 딥링크(👉 ${url}/${shareUrl}) 하나만(buildCompanionShare·buildShareData)",
       "SHARE_INTRO_LINE" in appjs and "🧭 내비 링크" not in appjs
       and "navUrls" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and "u.web" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and appjs.count("lines.push(SHARE_INTRO_LINE);") == 2
       and appjs.count("👉 ${SHARE_APP_URL}") == 0 and appjs.count("👉 ${url}") == 1 and appjs.count("👉 ${shareUrl}") == 1
       and "const url = deepLinkUrlOf(v, chosen);" in appjs and "const shareUrl = deepLinkUrlOf(v, entry);" in appjs
       and "map.kakao.com" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and "map.kakao.com" not in appjs.split("function buildShareData")[1].split("function copyTextFallback")[0]
       and "주차각 앱 다운받기" not in appjs,
       {"intro": appjs.count("lines.push(SHARE_INTRO_LINE);"), "url": appjs.count("👉 ${url}"), "shareUrl": appjs.count("👉 ${shareUrl}")})

    # ------------------------------------------------ v6.6.23 공유 딥링크 · PLAY_PUBLIC_RELEASE 정적
    ok("v6.6.23 정적: PLAY_PUBLIC_RELEASE = false 한 줄 스위치 · PLAY_STORE_URL · IOS_APP_STORE_URL 자리 · TWA_REFERRER",
       "const PLAY_PUBLIC_RELEASE = false;" in appjs and ("const PLAY_STORE_URL = '" + PLAY_STORE + "';") in appjs
       and "const IOS_APP_STORE_URL = '';" in appjs and ("const TWA_REFERRER = '" + TWA_REF + "';") in appjs
       and appjs.count("const PLAY_PUBLIC_RELEASE = ") == 1
       and "IOS_APP_STORE_URL" in appjs.split("function playPublicGate")[1][:1200],
       {"switch": "const PLAY_PUBLIC_RELEASE = false;" in appjs, "store": PLAY_STORE in appjs, "ios": "IOS_APP_STORE_URL" in appjs})
    ok("v6.6.23 정적: 딥링크 함수 — venueByParam · resolveDeepLinkLot(id/label/name·alt 토큰) · deepLinkTarget(?v=&lot= 폴백) · deepLinkUrlOf(?v=<venue>&lot=<lot>) · shareUrlOf 딥링크",
       all("function " + f in appjs for f in ("venueByParam(", "resolveDeepLinkLot(", "deepLinkTarget(", "deepLinkUrlOf(", "playPublicGate(", "applyPublicReleaseGate(", "isIOSDevice(", "isStandaloneNow("))
       and "if (!q.has('v') && !q.has('lot')) return null;" in appjs
       and "venueByParam(q.get('v')) || venueByParam('olpark')" in appjs
       and "const hit = resolveDeepLinkLot(v, q.get('lot'));" in appjs and "const chosen = hit || rec;" in appjs
       and "return `${SHARE_APP_URL}?v=${encodeURIComponent(v.id)}${lot ? '&lot=' + encodeURIComponent(lot) : ''}`;" in appjs
       and "return deepLinkUrlOf(v, baseEntryPlan(v));" in appjs
       and "state.deepLink = deep;" in appjs and "state.mapPin = deep.pin || null;" in appjs and "state.mapCardOpen = !!deep.pin;" in appjs
       and "const startHash = (deep && !location.hash) ? '#/map' : '#/home';" in appjs,
       {"fns": all(("function " + f) in appjs for f in ("deepLinkTarget(", "deepLinkUrlOf(", "playPublicGate("))})
    ok("v6.6.23 정적: 테스터 페이지(/test/) 리다이렉트 코드 0 · PLAY_PUBLIC_RELEASE=false면 playPublicGate는 항상 'web' · 공유 태그 .pcTag.shared(라이트·다크)",
       "/test/" not in appjs and "test/index" not in appjs and "location.href = '/test" not in appjs
       and "if (!PLAY_PUBLIC_RELEASE) return 'web';" in appjs
       and "if (isIOSDevice(ua, platform, maxTouch)) return 'web';" in appjs
       and "if (!isAndroidDevice(ua)) return 'web';" in appjs
       and "if (standalone || String(ref || '').indexOf(TWA_REFERRER) === 0) return 'web';" in appjs
       and "return 'store';" in appjs and "location.replace(PLAY_STORE_URL)" in appjs
       and ".pcTag.shared" in css and '[data-theme="dark"] .pcTag.shared' in css
       and "state.deepLink && state.deepLink.lotId === p.id" in appjs and "state.deepLink.lotId === 'alt' + pin.i" in appjs,
       {"test": "/test/" in appjs, "gate": "if (!PLAY_PUBLIC_RELEASE) return 'web';" in appjs})

    with sync_playwright() as p:
        # v6.6.23 — 이 작업 환경의 크로미움은 번들 라이브러리(sysroot)가 필요합니다(있을 때만 LD_LIBRARY_PATH 추가)
        _sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        _env = ({**os.environ, "LD_LIBRARY_PATH": _sysroot} if os.path.isdir(_sysroot) else None)
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=_env)

        if args.url:
            live_check(base, browser, results, ok, console_errors, page_errors)
            browser.close()
            leftover = [e for e in console_errors if "404" not in e and "abacus" not in e.lower()]
            ok("[LIVE] 전체 콘솔 오류(기존 abacus 404 제외) 0", not leftover, leftover[:5])
            ok("[LIVE] 페이지 예외 0", not page_errors, page_errors[:5])
            fail = [r for r in results if not r["ok"]]
            summary = {"version": "v6.6.23-live", "base": base, "total": len(results),
                       "pass": len(results) - len(fail), "fail": len(fail), "results": results,
                       "console_errors": console_errors[:10], "page_errors": page_errors[:10]}
            with open(os.path.join(OUT, f"{tag}live_report.json"), "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=1)
            print(f"\n== LIVE {summary['pass']}/{summary['total']} 통과 · 실패 {summary['fail']}")
            sys.exit(1 if fail else 0)

        # ======================================================== A. 360·390·412 × 낮·밤 6조합
        for (w, h) in ((360, 800), (390, 844), (412, 915)):
            for theme in ("light", "dark"):
                ctx, logs = build_ctx(browser, w, h, theme)
                page = ctx.new_page()
                wire(page, logs)
                page.goto(base, wait_until="load")
                page.wait_for_timeout(1900)
                dismiss_modal(page)
                page.wait_for_timeout(2600)
                dismiss_modal(page)
                page.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 0; }")
                page.wait_for_timeout(200)
                m = page.evaluate(MEASURE)
                pfx = f"{w}_{theme}"
                print(f"--- {pfx}: {json.dumps({k: m.get(k) for k in ('ver','theme','centerDelta','jam','tabTop','heroDoc','proDoc','proAfterHero','overflowX','proOverflow')}, ensure_ascii=False)}", flush=True)

                ok(f"[{pfx}] v6.6.23 · 헤더 브랜드 정중앙 유지(Δ{m['centerDelta']}px)",
                   m["ver"] == "v6.6.23" and abs(m["centerDelta"]) <= 0.6, {"ver": m["ver"], "d": m["centerDelta"]})
                if (w, h) == (390, 844):
                    ok(f"[{pfx}] 첫 화면 한 화면 유지: 신호등·내비 3종·지금 막히나요? 카드가 탭바 위로 통째로(처음 그대로)",
                       m["filter"]["b"] <= m["tabTop"] and m["quickNav"]["b"] <= m["tabTop"]
                       and m["jamBtn"]["b"] <= m["tabTop"] and m["jamMeta"]["b"] <= m["tabTop"]
                       and m["jam"]["b"] <= m["tabTop"],
                       {"filterB": m["filter"]["b"], "navB": m["quickNav"]["b"], "jamBtnB": m["jamBtn"]["b"],
                        "jamMetaB": m["jamMeta"]["b"], "jamB": m["jam"]["b"], "tabTop": m["tabTop"]})
                cm = m.get("cta") or {}
                ok(f"[{pfx}] v6.6.23 홈 CTA 위계: 내비 바로 연결 → 막힘 제보 순서 · hero 공유 버튼은 '만날 시간 공유' 1개만 · 제보 카드 안 공유 0 · 내비 3버튼 유지",
                   cm.get("quickBeforeJam") and cm.get("shareInHero") == 0 and cm.get("companionInHero") == 1
                   and "일행에게 공유하기" not in cm.get("jamMetaTxt", "") and cm.get("navBtns") == 3,
                   {"quickBeforeJam": cm.get("quickBeforeJam"), "shareInHero": cm.get("shareInHero"),
                    "companionInHero": cm.get("companionInHero"), "navBtns": cm.get("navBtns"), "jamMeta": cm.get("jamMetaTxt")})
                if theme == "light":
                    ok(f"[{pfx}] v6.6.23 CTA 스타일(복원): 내비 카드 흰 바탕+그림자(1순위) · 막힘 제보 카드는 v6.6.18 진한 네이비 그라데이션 + 민트 그라데이션 버튼(굵은 다크 글씨 {cm.get('jamBtnH')}px ≥52)",
                       cm.get("qnBg") == "rgb(255, 255, 255)" and cm.get("qnShadow") not in (None, "none")
                       and cm.get("jamBgImg") == JAM_BG_IMG and cm.get("jamBtnBg") == "rgba(0, 0, 0, 0)"
                       and cm.get("jamBtnImg") == JAM_BTN_IMG and cm.get("jamBtnColor") == JAM_BTN_COLOR
                       and (cm.get("jamBtnH") or 0) >= 52 and (cm.get("jamBtnH") or 99) <= 58 and (cm.get("navBtnH") or 0) >= 40,
                       {"qnBg": cm.get("qnBg"), "qnShadow": (cm.get("qnShadow") or "")[:46], "jamBgColor": cm.get("jamBgColor"),
                        "jamBgImg": cm.get("jamBgImg"), "jamBtnImg": cm.get("jamBtnImg"), "jamBtnColor": cm.get("jamBtnColor"),
                        "jamBtnH": cm.get("jamBtnH"), "navBtnH": cm.get("navBtnH")})
                else:
                    ok(f"[{pfx}] v6.6.23 CTA 스타일(밤·복원): 막힘 제보 카드 #0A121B + 민트 그라데이션 버튼 {cm.get('jamBtnH')}px(≥52) · 내비 카드 어두운 그라데이션 유지",
                       cm.get("jamBgColor") == JAM_DARK_BG and cm.get("jamBtnImg") == JAM_BTN_IMG
                       and cm.get("jamBtnColor") == JAM_BTN_COLOR and (cm.get("jamBtnH") or 0) >= 52
                       and cm.get("qnBg") == "rgba(0, 0, 0, 0)" and "linear-gradient" in (cm.get("qnBgImg") or ""),
                       {"qnBg": cm.get("qnBg"), "qnBgImg": (cm.get("qnBgImg") or "")[:56], "jamBgColor": cm.get("jamBgColor"),
                        "jamBtnImg": cm.get("jamBtnImg"), "jamBtnColor": cm.get("jamBtnColor"), "jamBtnH": cm.get("jamBtnH")})
                if cm.get("preActive"):
                    ok(f"[{pfx}] v6.6.23 심야·개장 전 상태 문구: '지금(새벽)'/'개장 전' + '09:00 개장 전 · 예측 기준' + 개장·첫 행사·피크 기준 · '현재'/'지금 실시간 기준' 0",
                       ("지금(새벽)" in cm.get("lvlTxt", "") or cm.get("lvlTxt", "").startswith("개장 전")) and "현재" not in cm.get("lvlTxt", "")
                       and "개장 전 · 예측 기준" in cm.get("vBasisTxt", "")
                       and "09:00 개장" in cm.get("vLineTxt", "") and "피크 예상" in cm.get("vLineTxt", "")
                       and "이전 도착 권장" in cm.get("vMetaTxt", "") and "실시간 집계" in cm.get("vMetaTxt", "")
                       and "지금 실시간 기준" not in cm.get("vBasisTxt", "") and "지금 실시간 기준" not in cm.get("vWordTxt", ""),
                       {"lvl": cm.get("lvlTxt"), "basis": cm.get("vBasisTxt"), "line": cm.get("vLineTxt"), "meta": cm.get("vMetaTxt")})
                else:
                    ok(f"[{pfx}] 상태 문구(개장 후 시간대): '현재 …' + '지금 실시간 기준' 또는 '지금 예측 기준'",
                       cm.get("lvlTxt", "").startswith("현재 ") and ("지금 실시간 기준" in cm.get("vBasisTxt", "") or "지금 예측 기준" in cm.get("vBasisTxt", "")),
                       {"lvl": cm.get("lvlTxt"), "basis": cm.get("vBasisTxt")})
                ok(f"[{pfx}] v6.6.23 온도 배지: 거점 기준·Open-Meteo·갱신 시각이 title·aria-label에 동적 반영(-3° mock)",
                   "-3°" in cm.get("wxTitle", "") and "올림픽공원 기준" in cm.get("wxTitle", "")
                   and "Open-Meteo 실시간 응답" in cm.get("wxTitle", "") and "갱신" in cm.get("wxTitle", "")
                   and cm.get("wxAria", "").startswith("현재 날씨 — ") and cm.get("wxTitle", "") in cm.get("wxAria", ""),
                   {"title": cm.get("wxTitle"), "aria": cm.get("wxAria")})
                ok(f"[{pfx}] 프로 예고 카드: heroCard 바로 아래·첫 화면 밖(스크롤 아래) → 핵심 동선 안 밀림",
                   m["proDoc"] is not None and m["proAfterHero"]
                   and m["proDoc"]["y"] >= m["heroDoc"]["b"] - 1 and m["proDoc"]["y"] > h - 40,
                   {"proY": (m["proDoc"] or {}).get("y"), "heroB": m["heroDoc"]["b"], "vh": h,
                    "afterHero": m["proAfterHero"]})
                pt = m["proText"]
                ok(f"[{pfx}] 카드 문구: 결제 없음·'지금 기능은 계속 무료 · 추가 기능만 PRO'·프로 기능 출시 전·연간 가격·1기 테스터 구분·금지 표현 0(정식 출시·수요 조사·월 2,900)",
                   all(s in pt for s in (NO_PAY, KEEP_FREE, BENEFIT, PRICE, PRICE2, PRICE_FINE, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE))
                   and not any(s in pt for s in FORBIDDEN),
                   {"len": len(pt), "missing": [s for s in (NO_PAY, KEEP_FREE, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE) if s not in pt],
                    "forbidden": [s for s in FORBIDDEN if s in pt]})
                ok(f"[{pfx}] v6.6.23 카드 '지금 기능은 계속 무료 · 추가 기능만 PRO': 타이틀 바로 아래·기능 목록 위 · {m['proFreeFont']}px 굵게 · 문구 정확",
                   m["proFreeText"] == KEEP_FREE and m["proFreeAfterTitle"] and m["proFreeBeforeFeat"]
                   and m["proFreeFont"] >= 12.0,
                   {"txt": m["proFreeText"], "font": m["proFreeFont"],
                    "afterTitle": m["proFreeAfterTitle"], "beforeFeat": m["proFreeBeforeFeat"]})
                ok(f"[{pfx}] '사전예약' 맨 앞·크게: 배지 'PRO 사전예약' · 제목 '주차각 프로 사전예약' {m['proTitleFont']}px · 혜택 첫 단어 proKey {m['proKeyFont']}px",
                   m["proTag"].strip() == BADGE and m["proTitle"].strip() == CARD_TITLE and m["proTitleFont"] >= 17.5
                   and re.sub(r"^🎁\s*", "", m["proBenefit"].strip()).startswith("사전예약")
                   and m["proKey"].strip() == "사전예약" and m["proKeyFont"] >= 13.0,
                   {"tag": m["proTag"], "title": m["proTitle"], "titleFont": m["proTitleFont"],
                    "benefitHead": m["proBenefit"][:24], "key": m["proKey"], "keyFont": m["proKeyFont"]})
                ok(f"[{pfx}] 카드 버튼 라벨 '사전예약 (첫 1개월 무료)' — 사전예약이 먼저 보임",
                   CARD_CTA in m["proCtaText"] and m["proCtaText"].strip().startswith("사전예약"), m["proCtaText"])
                ok(f"[{pfx}] 카드 넘침·가로 넘침 0 · 자식 잘림 0",
                   m["overflowX"] <= 0 and (m["proOverflow"] or 0) <= 0 and not m["proChildOverflow"],
                   {"ovX": m["overflowX"], "proOv": m["proOverflow"], "child": m["proChildOverflow"]})
                page.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_home.png"))
                if (w, theme) == (390, "light"):
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_home.png"))
                el = page.query_selector(".proCard")
                if el:
                    el.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_procard.png"))
                    if (w, theme) == (390, "light"):
                        el.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_card.png"))
                        el.screenshot(path=os.path.join(DOWN, "juchagak_v6623_pro_card.png"))
                jc = page.query_selector(".jamNowCard")
                if jc:
                    if (w, theme) == (390, "light"):
                        jc.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_jamcard.png"))
                        jc.screenshot(path=os.path.join(DOWN, "juchagak_v6623_jam_card.png"))

                # 카드 버튼 → 모달
                page.click(".proCta")
                page.wait_for_timeout(500)
                mm = page.evaluate(MODAL_MEASURE)
                ok(f"[{pfx}] 카드 클릭 → 모달 열림(태그 '사전예약 · 주차각 프로' · 기능 체크 4 · 이메일 선택 · '사전예약 — 첫 1개월 무료 + 얼리버드' · 결제 입력 0)",
                   mm.get("open") and len(mm.get("cbs", [])) == 4 and mm.get("emailType") == "email"
                   and mm.get("payInputs") == 0 and SUBMIT_LABEL in mm.get("submitTxt", "")
                   and mm.get("submitTxt", "").strip().startswith("사전예약")
                   and mm.get("tag", "").strip().startswith("사전예약") and "출시 알림 신청" in mm.get("submitTxt", "")
                   and mm.get("h2") == MODAL_HEAD and MODAL_LEAD in mm.get("txt", ""),
                   {k: mm.get(k) for k in ("open", "cbs", "emailType", "payInputs", "tag", "submitTxt")})
                ct = page.evaluate("""() => {
                  const lum = (c) => { const m = (c.match(/[\\d.]+/g) || [0,0,0]).map(Number);
                    const f = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
                    return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
                  const ratio = (sel) => { const e = document.querySelector(sel); if (!e) return null; const s = getComputedStyle(e);
                    const a = lum(s.backgroundColor), b = lum(s.color);
                    return { bg: s.backgroundColor, color: s.color, ratio: +((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)).toFixed(2) }; };
                  return { card: ratio('.proCta'), submit: ratio('[data-mact="pro-submit"]'),
                    freeNoteCol: (() => { const e = document.querySelector('.proFreeNote'); return e ? getComputedStyle(e).color : null; })(),
                    freeNowCol: (() => { const e = document.querySelector('.proFreeNow'); return e ? getComputedStyle(e).color : null; })(),
                    freeNoteBg: (() => { const e = document.querySelector('.proFreeNote'); return e ? getComputedStyle(e).backgroundColor + '|' + getComputedStyle(e).backgroundImage.slice(0, 48) : null; })(),
                    freeNowBg: (() => { const e = document.querySelector('.proFreeNow'); return e ? getComputedStyle(e).backgroundColor + '|' + getComputedStyle(e).backgroundImage.slice(0, 48) : null; })() };
                }""")
                ok(f"[{pfx}] 프로 버튼 글자 대비 4.5:1 이상(낮·밤 모두) — 카드 {ct['card']['ratio']} · 모달 {ct['submit']['ratio']}",
                   ct["card"] and ct["submit"] and ct["card"]["ratio"] >= 4.5 and ct["submit"]["ratio"] >= 4.5, ct)
                if theme == "light":
                    ok(f"[{pfx}] v6.6.23 무료 안내 글자색: 라이트 — 진한 청록 #054B46(rgb(5,75,70))을 연민트 상자 위에(대비 8:1+) · 카드·모달 공통",
                       ct.get("freeNoteCol") == "rgb(5, 75, 70)" and ct.get("freeNowCol") == "rgb(5, 75, 70)"
                       and "rgb(217, 246, 240)" in (ct.get("freeNoteBg") or "") and "rgb(217, 246, 240)" in (ct.get("freeNowBg") or ""),
                       {k: ct.get(k) for k in ("freeNoteCol", "freeNowCol", "freeNoteBg", "freeNowBg")})
                else:
                    ok(f"[{pfx}] v6.6.23 무료 안내 글자색: 밤 — 밝은 민트 #B7F5EE(rgb(183,245,238))을 어두운 민트 상자(rgba(37,205,188,.14)) 위에",
                       ct.get("freeNoteCol") == "rgb(183, 245, 238)" and ct.get("freeNowCol") == "rgb(183, 245, 238)"
                       and "rgba(37, 205, 188, 0.14)" in (ct.get("freeNoteBg") or "") and "rgba(37, 205, 188, 0.14)" in (ct.get("freeNowBg") or ""),
                       {k: ct.get(k) for k in ("freeNoteCol", "freeNowCol", "freeNoteBg", "freeNowBg")})
                mt = mm.get("txt", "")
                ok(f"[{pfx}] v6.6.23 모달 첫머리: '지금 0원 · 출시 시 알림' 바로 아래 '지금 쓰는 기능(…)은 계속 무료예요.' · 가격 요약·1기 테스터 보조줄 유지 · 옛 긴 혜택 문단 0 · 금지 표현 0",
                   mm.get("h2") == MODAL_HEAD and mm.get("freeTxt") == MODAL_FREE
                   and mm.get("freeAfterHead") and mm.get("freeBeforeBox") and mm.get("freeFont") >= 12.0
                   and mm.get("freeFontW") in ("800", "900")
                   and all(s in mt for s in (MODAL_FREE, MODAL_LEAD, MODAL_PRICE, MODAL_TINY,
                                             "이메일은 서버에 저장하지 않아요", "카드·결제 정보는 받지 않아요"))
                   and BENEFIT not in mt and PRICE_FINE not in mt and "제휴 혜택 추가" not in mt and "proBenefitSub" not in appjs
                   and not any(s in mt for s in FORBIDDEN),
                   {"h2": mm.get("h2"), "free": mm.get("freeTxt"), "afterHead": mm.get("freeAfterHead"), "beforeBox": mm.get("freeBeforeBox"),
                    "missing": [s for s in (MODAL_FREE, MODAL_LEAD, MODAL_PRICE, MODAL_TINY) if s not in mt],
                    "forbidden": [s for s in FORBIDDEN if s in mt]})
                laym = page.evaluate("""() => {
                  const q = (s) => document.querySelector(s);
                  const r = (e) => e ? e.getBoundingClientRect() : null;
                  const box = q('.proPayBox'), pr = q('.proPriceNow'), ti = q('.proTiny'), h2 = q('.modalBox h2');
                  return { h2Txt: h2 ? h2.textContent : '', h2Top: h2 ? +r(h2).top.toFixed(1) : null,
                    boxTop: box ? +r(box).top.toFixed(1) : null, boxH: box ? +r(box).height.toFixed(1) : null,
                    priceTxt: pr ? pr.innerText : '', tinyTxt: ti ? ti.innerText : '',
                    priceLines: pr ? Math.round(r(pr).height / parseFloat(getComputedStyle(pr).lineHeight)) : null,
                    tinyLines: ti ? Math.round(r(ti).height / parseFloat(getComputedStyle(ti).lineHeight)) : null,
                    tagTxt: (q('.modalBox .mdTag') || {}).textContent || '' };
                }""")
                ok(f"[{pfx}] v6.6.23 모달 안내 상자 두 개: 무료 안내 2줄 이하({mm.get('freeH')}px) → 혜택 상자 2줄·70px 이하({laym['boxH']}px) · h2가 맨 위",
                   laym["h2Txt"] == MODAL_HEAD and laym["priceTxt"] == MODAL_PRICE and laym["tinyTxt"] == MODAL_TINY
                   and laym["priceLines"] == 1 and laym["tinyLines"] == 1 and laym["boxH"] <= 70
                   and laym["h2Top"] < laym["boxTop"] and laym["tagTxt"].strip().startswith("사전예약")
                   and mm.get("freeH") is not None and mm.get("freeH") <= 64
                   and round((mm["freeH"] - mm["freePadY"]) / mm["freeLineH"]) <= 2
                   and mm.get("freeAfterHead") and mm.get("freeBeforeBox"),
                   {**laym, "freeH": mm.get("freeH"), "freeLines": round((mm.get("freeH", 0) - mm.get("freePadY", 0)) / (mm.get("freeLineH") or 1))})
                ok(f"[{pfx}] 모달 화면 안 · 가로 넘침 0 · 390×844 스크롤 없이 전체 표시",
                   mm["x"] >= -0.6 and mm["r"] <= w + 0.6 and mm["docOverflowX"] <= 0 and mm["overflowX"] <= 0
                   and (w != 390 or mm["fits"]),
                   {"x": mm["x"], "r": mm["r"], "docOvX": mm["docOverflowX"], "boxOvX": mm["overflowX"],
                    "fits": mm["fits"], "scrollH": mm["scrollH"], "clientH": mm["clientH"]})
                page.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_modal.png"))
                if (w, theme) == (390, "light"):
                    page.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_modal.png"))
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_pro_modal.png"))
                # 체크박스 선택 → .on · 다시 해제
                page.check('input[name="proPick"][value="vacancy"]')
                page.wait_for_timeout(120)
                on_cls = page.evaluate("() => document.querySelector('input[name=\"proPick\"][value=\"vacancy\"]').closest('.proOpt').classList.contains('on')")
                page.uncheck('input[name="proPick"][value="vacancy"]')
                page.wait_for_timeout(120)
                off_cls = page.evaluate("() => document.querySelector('input[name=\"proPick\"][value=\"vacancy\"]').closest('.proOpt').classList.contains('on')")
                ok(f"[{pfx}] 기능 체크박스 선택 표시(.on) · 해제 시 해제", on_cls and not off_cls, {"on": on_cls, "off": off_cls})
                # 닫기
                page.click('.modalBox [data-mclose="1"]')
                page.wait_for_timeout(350)
                closed = page.evaluate("() => !document.querySelector('#modalWrap')")
                ok(f"[{pfx}] 모달 닫기 → 닫힘 · body 스크롤 잠금 해제",
                   closed and page.evaluate("() => document.body.style.overflow === ''"), {"closed": closed})
                ok(f"[{pfx}] 콘솔 오류 0 · 페이지 예외 0 · 앱 오류 0",
                   not logs["console"] and not logs["pageerror"] and not logs["bad"] and not m["errs"],
                   {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2], "bad": logs["bad"][:3], "errs": m["errs"]})
                console_errors.extend([f"{pfx} {e}" for e in logs["console"]])
                page_errors.extend(logs["pageerror"])
                ctx.close()

        # ======================================================== B. 390×844 낮 — 전체 흐름
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        pro_reqs = lambda: [r for r in (logs["anon_reqs"] + logs["abacus_reqs"]) if COUNTER_KEY in r["url"] or COUNTER_KEY in (r.get("post") or "")]
        ok("[흐름] 로드·첫 화면에서 pro-preorder 요청 0(없는 키 /get 404 없음)",
           len(pro_reqs()) == 0, pro_reqs()[:3])

        page.click(".proCta")
        page.wait_for_timeout(400)
        ok("[흐름] 모달을 열기만 해도 pro-preorder 요청 0", len(pro_reqs()) == 0, pro_reqs()[:3])

        # ① 기능 선택
        page.check('input[name="proPick"][value="vacancy"]')
        page.check('input[name="proPick"][value="multi"]')
        page.wait_for_timeout(150)
        picked = page.evaluate("() => Array.from(document.querySelectorAll('input[name=\"proPick\"]:checked')).map(x => x.value)")
        ok("[흐름] 원하는 기능 체크(실시간 빈자리 진입 알림·다중 거점 비교)", picked == ["vacancy", "multi"], picked)

        # ② 이메일 입력 → 예약
        page.fill("#proEmail", "tester@example.com")
        page.wait_for_timeout(120)
        n_mailto0 = len(logs["mailto"])
        page.click('[data-mact="pro-submit"]')
        page.wait_for_timeout(900)
        dm = page.evaluate(MODAL_MEASURE)
        ok("[흐름] 예약 → 완료 문구 정확히 '신청 의향이 기록됐어요! 프로 기능 출시 때 알려드릴게요.'",
           dm.get("open") and dm.get("h2") == DONE_TITLE, {"h2": dm.get("h2")})
        ok("[흐름] 완료 화면: 고른 기능·혜택·연간 가격·1기 테스터 구분·결제 없음 · 공개 카운터/신청 횟수 표시 없음",
           all(s in dm.get("txt", "") for s in ("실시간 빈자리 진입 알림", "다중 거점 비교", BENEFIT, PRICE, PRICE2, PRICE_FINE, PRICE_LINE, TESTER_NOTE, NO_PAY))
           and not any(s in dm.get("txt", "") for s in FORBIDDEN)
           and not re.search(r"지금까지|\d+\s*번|1\s*/\s*100|선착순|남은 자리", dm.get("txt", "")),
           {"txt": dm.get("txt", "")[:320]})

        mailtos = logs["mailto"][n_mailto0:]
        ok("[흐름] 이메일 입력 → 메일 앱(mailto:davidok7@naver.com) 1회 열림(제목·본문 미리 채움)",
           len(mailtos) == 1 and mailtos[0].startswith("mailto:davidok7@naver.com?subject="), mailtos[:1] and mailtos[0][:120])
        if mailtos:
            u = urllib.parse.urlparse(mailtos[0])
            q = urllib.parse.parse_qs(u.query)
            subj = q.get("subject", [""])[0]
            body = q.get("body", [""])[0]
            ok("[흐름] mailto 제목 '[주차각 프로] 출시 알림 신청 — 첫 1개월 무료' · 본문에 기능·이메일·혜택·연간 가격·1기 테스터·사전예약 단계 · 금지 표현 0",
               u.scheme == "mailto" and u.path == "davidok7@naver.com"
               and "[주차각 프로]" in subj and "출시 알림 신청" in subj and "첫 1개월 무료" in subj
               and all(s in body for s in ("실시간 빈자리 진입 알림", "다중 거점 비교", "tester@example.com",
                                            BENEFIT, PRICE, PRICE2, PRICE_FINE, PRICE_LINE, TESTER_NOTE,
                                            "결제가 없는 사전예약 단계"))
               and not any(s in body for s in FORBIDDEN)
               and "cc=" not in u.query.lower() and "bcc=" not in u.query.lower(),
               {"subj": subj, "body": body[:260]})
            ok("[흐름] 완료 화면에 '메일 다시 열기' 링크 = 같은 mailto",
               (dm.get("mailtoAgain") or "").startswith("mailto:davidok7@naver.com?subject="), dm.get("mailtoAgain", "")[:100])

        pr = pro_reqs()
        posts = [r for r in pr if r.get("method") == "POST"]
        ok("[흐름] 익명 카운터 /hit 정확히 1회 · 요청에 키만(이메일 등 개인정보 0) · /get 0회",
           len(pr) == 1 and len(posts) == 1 and json.loads(posts[0]["post"] or "{}") == {"key": COUNTER_KEY}
           and "tester@example.com" not in (posts[0]["post"] or ""),
           {"n": len(pr), "posts": posts[:2]})

        stored = page.evaluate("() => localStorage.getItem('juchagak.pro.v1')")
        sj = json.loads(stored or "{}")
        ok("[흐름] 이 기기 저장: 고른 기능·이메일 여부(불리언)만 — 이메일 원문 저장 안 함",
           sj.get("picks") == ["vacancy", "multi"] and sj.get("email") is True and "tester@example.com" not in (stored or ""),
           stored)
        anon = json.loads(page.evaluate("() => localStorage.getItem('juchagak.anon.v1')") or "{}")
        ok("[흐름] 익명 카운터 상태: pro-preorder remote 7 · pending 0(성공 반영)",
           anon.get("remote", {}).get(COUNTER_KEY) == 7 and anon.get("pending", {}).get(COUNTER_KEY, 0) == 0,
           {"remote": anon.get("remote", {}).get(COUNTER_KEY), "pending": anon.get("pending", {}).get(COUNTER_KEY)})
        page.screenshot(path=os.path.join(OUT, f"{tag}flow_done_email.png"))

        # 닫고 다시 열면 고른 기능 유지
        page.click('.modalBox [data-mclose="1"]')
        page.wait_for_timeout(350)
        ok("[흐름] 완료 화면 닫기 → 닫힘", page.evaluate("() => !document.querySelector('#modalWrap')"))

        page.click(".proCta")
        page.wait_for_timeout(400)
        pre = page.evaluate("() => Array.from(document.querySelectorAll('input[name=\"proPick\"]:checked')).map(x => x.value)")
        ok("[흐름] 다시 열면 전에 고른 기능이 체크된 채로 시작", pre == ["vacancy", "multi"], pre)

        # ③ 잘못된 이메일 → 진행 안 함
        n_hit1 = len(pro_reqs())
        n_mail1 = len(logs["mailto"])
        page.fill("#proEmail", "not-an-email")
        page.click('[data-mact="pro-submit"]')
        page.wait_for_timeout(350)
        err = page.evaluate("""() => { const e = document.querySelector('#proErr'); const h = document.querySelector('.modalBox h2');
            return { hidden: !e || e.hidden, txt: e ? e.textContent : '', h2: h ? h.textContent : '', focus: document.activeElement && document.activeElement.id }; }""")
        ok("[흐름] 잘못된 이메일 → 형식 안내 · 진행 안 함 · 추가 요청 0",
           not err["hidden"] and "이메일 주소 형식" in err["txt"] and err["h2"] == MODAL_HEAD
           and len(pro_reqs()) == n_hit1 and len(logs["mailto"]) == n_mail1 and err["focus"] == "proEmail",
           err)
        page.screenshot(path=os.path.join(OUT, f"{tag}flow_email_error.png"))

        # ④ 이메일 없이 → 의향만 기록(메일 0회)
        page.fill("#proEmail", "")
        page.click('[data-mact="pro-submit"]')
        page.wait_for_timeout(700)
        dm2 = page.evaluate(MODAL_MEASURE)
        ok("[흐름] 이메일 비우고 예약 → 의향만 기록(완료 문구 동일) · 메일 앱 0회 · 익명 카운터 +1",
           dm2.get("open") and dm2.get("h2") == DONE_TITLE and "이메일을 남기지 않아" in dm2.get("txt", "")
           and dm2.get("backBtn") is True and len(logs["mailto"]) == n_mail1 and len(pro_reqs()) == n_hit1 + 1,
           {"h2": dm2.get("h2"), "back": dm2.get("backBtn"), "hit": len(pro_reqs()) - n_hit1, "mailto": len(logs["mailto"]) - n_mail1})
        page.screenshot(path=os.path.join(OUT, f"{tag}flow_done_noemail.png"))

        # ⑤ '이메일 남기고 알림 받기' → 폼 복귀(고른 기능 유지)
        page.click('[data-mact="pro-back"]')
        page.wait_for_timeout(350)
        back = page.evaluate("""() => ({ h2: (document.querySelector('.modalBox h2') || {}).textContent || '',
            checked: Array.from(document.querySelectorAll('input[name=\"proPick\"]:checked')).map(x => x.value),
            email: (document.querySelector('#proEmail') || {}).value })""")
        ok("[흐름] '이메일 남기고 알림 받기' → 폼 복귀 · 고른 기능 유지 · 이메일 칸 비어 있음",
           back["h2"] == MODAL_HEAD and back["checked"] == ["vacancy", "multi"] and back["email"] == "", back)
        page.click('.modalBox [data-mclose="1"]')
        page.wait_for_timeout(350)

        # ⑥ ≡ 메뉴 진입점
        page.click("#menuBtn")
        page.wait_for_timeout(450)
        menu_open = page.evaluate("() => !document.querySelector('#menuWrap').hidden && !!document.querySelector('.proMenuRow')")
        menu_txt = page.evaluate("() => (document.querySelector('.proMenuRow') || {}).innerText || ''")
        ok("[메뉴] ≡ 메뉴에 '주차각 프로 사전예약' 진입점 1개 · 결제 없음 안내",
           menu_open and "주차각 프로 사전예약" in menu_txt and NO_PAY in menu_txt, menu_txt[:120])
        page.screenshot(path=os.path.join(OUT, f"{tag}flow_menu.png"))
        page.click(".proMenuRow")
        page.wait_for_timeout(450)
        on_top = page.evaluate("""() => { const m = document.querySelector('#modalWrap'); const mw = document.querySelector('#menuWrap');
            return { modal: !!m, menuStill: !mw.hidden, h2: (document.querySelector('.modalBox h2') || {}).textContent || '' }; }""")
        ok("[메뉴] 메뉴 위에 사전예약 모달 열림", on_top["modal"] and on_top["menuStill"] and on_top["h2"] == MODAL_HEAD, on_top)
        page.click('.modalBox [data-mclose="1"]')
        page.wait_for_timeout(350)
        after = page.evaluate("() => ({ modal: !!document.querySelector('#modalWrap'), menu: !document.querySelector('#menuWrap').hidden })")
        ok("[메뉴] 모달 닫으면 메뉴로 복귀 → 이어서 메뉴 닫기",
           (not after["modal"]) and after["menu"], after)
        page.click('#menuWrap .menuHead [data-mnclose="1"]')
        page.wait_for_timeout(350)
        ok("[메뉴] 메뉴 닫힘", page.evaluate("() => document.querySelector('#menuWrap').hidden"))

        ok("[흐름] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 오류 0",
           not logs["console"] and not logs["pageerror"] and not logs["bad"]
           and not page.evaluate("() => (window.__errs || []).length"),
           {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2], "bad": logs["bad"][:3]})
        console_errors.extend([f"흐름 {e}" for e in logs["console"]])
        page_errors.extend(logs["pageerror"])
        ctx.close()

        # ======================================================== B2. 테스터 초대 페이지(test/) 390×844 — 통일 문구·레이아웃
        ctx2 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                                    timezone_id="Asia/Seoul")
        tpage = ctx2.new_page()
        terr, tbad = [], []
        tpage.on("pageerror", lambda e: terr.append(str(e)))
        tpage.on("console", lambda m: terr.append("console " + m.text) if m.type == "error" else None)
        tpage.on("response", lambda r: tbad.append((r.status, r.url[:160])) if r.status >= 400 and "127.0.0.1" not in r.url else None)
        tpage.goto(base.rstrip("/") + "/test/", wait_until="load")
        tpage.wait_for_timeout(700)
        ts = tpage.evaluate("""() => {
          const t = document.body.innerText;
          const btns = Array.from(document.querySelectorAll('.steps .btn'));
          const b = document.querySelector('.benefit');
          const tag = document.querySelector('.brand-tag');
          return { txt: t, tag: tag ? tag.innerText : '', benefit: b ? b.innerText : '',
            nbtn: btns.length, links: btns.map(a => a.href), ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            ogAlt: (document.querySelector('meta[property="og:image:alt"]') || {}).content || '',
            desc: (document.querySelector('meta[name="description"]') || {}).content || '',
            imgAlt: (document.querySelector('.banner img') || {}).alt || '',
            step1InFirst: btns[0] ? btns[0].getBoundingClientRect().bottom <= innerHeight : false };
        }""")
        ok("[test] 390×844: '20명 한정' 등 옛 문구 0(본문·OG alt·이미지 alt·desc) · 통일 문구 · 3단계 버튼 · 가로 넘침 0",
           not any(s in (ts["txt"] + ts["ogAlt"] + ts["desc"] + ts["imgAlt"]) for s in OLD_TEST)
           and "기간 내 참여 후 14일 유지 시 무료 혜택" in ts["desc"]
           and "기간 내 참여" in ts["benefit"] and "14일 유지" in ts["benefit"] and "무료 혜택" in ts["benefit"]
           and ts["tag"] == "1기 테스터 참여 안내" and ts["nbtn"] == 3 and ts["ovX"] <= 0
           and "groups.google.com/g/juchagak-testers" in ts["links"][0]
           and "play.google.com/apps/testing/com.juchagak.app" in ts["links"][1]
           and "play.google.com/store/apps/details?id=com.juchagak.app" in ts["links"][2],
           {"tag": ts["tag"], "benefit": ts["benefit"], "nbtn": ts["nbtn"], "ovX": ts["ovX"],
            "ogAlt": ts["ogAlt"], "old": [s for s in OLD_TEST if s in (ts["txt"] + ts["ogAlt"] + ts["desc"] + ts["imgAlt"])]})
        ok("[test] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0", not terr and not tbad, {"err": terr[:3], "bad": tbad[:3]})
        tpage.screenshot(path=os.path.join(OUT, "test_landing_390_light.png"))
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6623_test_landing.png"), full_page=True)
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6623_test_landing_top.png"))
        ctx2.close()

        # ======================================================== C. 카운터 실패(fallback) — 오류 0으로 조용히 로컬 기록
        ctx, logs = build_ctx(browser, 390, 844, "light")
        ctx.unroute(re.compile(r".*/api/anon(\?.*)?$"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=500, content_type="application/json", body="{}"))
        page = ctx.new_page()
        logs["console"].clear(); logs["bad"].clear()
        page.on("pageerror", lambda e: page_errors.append("fallback " + str(e)))
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1800)
        dismiss_modal(page)
        page.wait_for_timeout(800)
        page.click(".proCta")
        page.wait_for_timeout(400)
        page.click('[data-mact="pro-submit"]')
        page.wait_for_timeout(800)
        fb = page.evaluate("""() => { const a = JSON.parse(localStorage.getItem('juchagak.anon.v1') || '{}');
            return { h2: (document.querySelector('.modalBox h2') || {}).textContent || '',
                     pending: (a.pending || {})['pro-preorder'] || 0, remote: (a.remote || {})['pro-preorder'] || 0,
                     done: !!document.querySelector('.modalBox .proDoneBox') }; }""")
        ok("[실패폴백] 카운터 서버 오류(500)에도 예약 완료 화면 · 이 기기에 pending 1로 임시 보관 · 페이지 예외 0",
           fb["h2"] == DONE_TITLE and fb["done"] and fb["pending"] == 1 and fb["remote"] == 0, fb)
        ctx.close()

        # ======================================================== D. v6.6.23 동행자 공유 · 출발 D-1 알림(.ics) · 익명 카운트
        ctx, logs = build_ctx(browser, 390, 844, "light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        # v6.6.23 검증 보정 — 오늘 올림픽공원 행사가 없으면(날짜 의존) 가장 가까운 행사 날짜로 맞춰 점검합니다.
        _evdate = page.evaluate("""() => { const v = venue();
            for (let i = 0; i < 120; i++) { const d = isoDate(new Date(Date.now() + i * 864e5)); if (eventsOn(v, d).length) return d; } return isoDate(); }""")
        if _evdate != page.evaluate("() => isoDate()"):
            page.evaluate("(d) => { state.date = d; render(null); }", _evdate)
            page.wait_for_timeout(350)

        lay = page.evaluate("""() => {
          const box = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
            return {y:+b.y.toFixed(1), b:+b.bottom.toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1)}; };
          const ms = document.querySelector('.meetShare');
          return { ver: VERSION, ms: box('.meetShare'), jamMeta: box('.jamMeta'), tabTop: box('#tabbar').y,
            inHero: !!document.querySelector('.heroBody .meetShare'), txt: ms ? ms.innerText : '',
            act: ms ? ms.dataset.act : '', aria: ms ? ms.getAttribute('aria-label') : '',
            ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            msOv: ms ? ms.scrollWidth - ms.clientWidth : null,
            evStrip: box('.vEvent'), heroCta: box('.heroCta') };
        }""")
        ok("[D] 홈 hero(행사 줄 아래)에 '만날 시간 공유' 버튼 — 390×844 첫 화면 리듬 유지(jamMeta 탭바 위 · 버튼은 스크롤 아래) · 넘침 0",
           lay["ver"] == "v6.6.23" and lay["ms"] is not None and lay["inHero"]
           and "만날 시간 공유" in lay["txt"] and "우리 몇 시에 만나?" in lay["txt"]
           and lay["act"] == "companion" and "동행자에게 공유" in (lay["aria"] or "")
           and lay["jamMeta"]["b"] <= lay["tabTop"] and lay["ms"]["y"] >= lay["tabTop"]
           and lay["ms"]["y"] >= lay["evStrip"]["b"] - 1 and lay["heroCta"]["y"] >= lay["ms"]["b"]
           and lay["ovX"] <= 0 and (lay["msOv"] or 0) <= 0, lay)
        page.evaluate("() => document.querySelector('.meetShare').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_meet_share.png"))
        page.screenshot(path=os.path.join(OUT, "d_meet_share.png"))

        exp = page.evaluate("""() => {
          const v = venue(); const date = state.date; const ev = mainEventOf(v, date);
          const plan = ev ? departPlan(v, date, ev) : null; const entry = activeEntryPlan(v);
          const u = navUrls(entry.name, entry.lat, entry.lng);
          return { venue: v.name, ev: ev ? ev.title : '', date: date, md: md(date), day: dayOf(date),
            pair: entry.pair, arrive: plan ? hhmm(plan.arriveBy) : '', leave: plan && plan.leave != null ? hhmm(plan.leave) : '',
            start: ev ? ev.start : '', end: ev ? ev.end : '', hall: ev ? (ev.hall || '') : '',
            web: u.web, shareFn: typeof navigator.share };
        }""")
        n_anon0 = len(logs["anon_reqs"])
        page.click(".meetShare")
        page.wait_for_timeout(900)
        sh = page.evaluate("""async () => {
          let clip = ''; try { clip = await navigator.clipboard.readText(); } catch (e) { clip = 'ERR:' + e; }
          return { toast: (document.querySelector('.toast') || {}).innerText || '',
            info: (state.companionInfo && state.companionInfo.text) || '',
            title: (state.companionInfo && state.companionInfo.title) || '', clip: clip };
        }""")
        ok("[D] '만날 시간 공유' 클릭(Web Share 미지원) → 클립보드 복사 + 토스트 — 복사 내용 = 요약 카드",
           "복사 완료" in sh["toast"] and "카톡" in sh["toast"] and sh["clip"] == sh["info"] and len(sh["info"]) > 80,
           {"toast": sh["toast"], "clipEq": sh["clip"] == sh["info"], "len": len(sh["info"])})
        txt = sh["info"]
        need = [
            "🗓 우리 몇 시에 만나? — " + exp["venue"],
            "🚗 추천 주차: " + exp["pair"],
            "⏰ 입차 목표: " + exp["arrive"],
            "🎤 행사: " + exp["ev"],
            "{} {}요일 {}~{}".format(exp["md"], exp["day"], exp["start"], exp["end"]),
            SHARE_INTRO,
            SHARE_LINK,
        ]
        ok("[D] v6.6.23 요약 카드: 거점·추천 주차·입차 목표·행사 + 소개 한 줄 바로 아래 주차각 링크 하나(카카오맵 긴 URL 0 · http 1개)",
           all(s in txt for s in need) and (SHARE_INTRO + "\n" + SHARE_LINK) in txt
           and "map.kakao.com" not in txt and "🧭" not in txt and txt.count("http") == 1
           and exp["hall"] in txt and "행사 " in txt and "시간 전" in txt
           and "20명" not in txt and "창립" not in txt and "프리미엄" not in txt,
           {"missing": [s for s in need if s not in txt], "txt": txt[:320]})
        sd = page.evaluate("() => buildShareData(venue(), 'default').text")
        ok("[D] \"일행에게 공유\" 기본 텍스트: 카카오맵 URL 0 · 소개 한 줄 바로 아래 주차각 링크 하나(중복 링크 0 · 옛 다운로드 줄 0)",
           SHARE_INTRO in sd and (SHARE_INTRO + "\n" + SHARE_LINK) in sd and sd.count("http") == 1
           and "map.kakao.com" not in sd and "주차각 앱 다운받기" not in sd and "설치 없이 바로 보기" not in sd,
           sd[-260:])
        posts = [json.loads(r["post"] or "{}") for r in logs["anon_reqs"][n_anon0:] if r["method"] == "POST"]
        ok("[D] 익명 카운터: 'share-companion' POST 정확히 1회 · 본문엔 키만(개인정보 0) · /get 0회",
           posts == [{"key": "share-companion"}]
           and not any("share-companion" in r["url"] and r["method"] == "GET" for r in logs["anon_reqs"]),
           {"posts": posts, "reqs": logs["anon_reqs"][n_anon0:]})
        anon = json.loads(page.evaluate("() => localStorage.getItem('juchagak.anon.v1')") or "{}")
        ok("[D] 익명 카운터 상태: share-companion remote 7 · pending 0",
           anon.get("remote", {}).get("share-companion") == 7 and anon.get("pending", {}).get("share-companion", 0) == 0,
           {"remote": anon.get("remote", {}).get("share-companion"), "pending": anon.get("pending", {}).get("share-companion")})
        page.screenshot(path=os.path.join(OUT, "d_companion_toast.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_companion_toast.png"))

        # --- Web Share API 를 지원하는 기기 경로
        ctxs, logss = build_ctx(browser, 390, 844, "light")
        ctxs.add_init_script("try { Object.defineProperty(navigator, 'share', { configurable: true, value: (d) => { window.__shareCalls = (window.__shareCalls || 0) + 1; window.__shared = d; return Promise.resolve(); } }); } catch (e) {}")
        ps = ctxs.new_page()
        wire(ps, logss)
        ps.goto(base, wait_until="load")
        ps.wait_for_timeout(1900)
        dismiss_modal(ps)
        ps.wait_for_timeout(2600)
        dismiss_modal(ps)
        ps.click(".meetShare")
        ps.wait_for_timeout(600)
        ws = ps.evaluate("() => ({ calls: window.__shareCalls || 0, title: (window.__shared || {}).title || '', text: (window.__shared || {}).text || '', toast: (document.querySelector('.toast') || {}).innerText || '', errs: (window.__errs || []).slice(0, 3) })")
        ok("[D] Web Share API 지원 기기: navigator.share({title, text}) 1회 호출 · 복사 토스트 없음 · 요약 카드 내용 동일",
           ws["calls"] == 1 and "만나" in ws["title"] and "추천 주차:" in ws["text"] and "우리 몇 시에 만나?" in ws["text"]
           and SHARE_LINK in ws["text"] and SHARE_INTRO in ws["text"] and "map.kakao.com" not in ws["text"]
           and ws["toast"] == "" and not ws["errs"], ws)
        ok("[D] Web Share API 경로에서도 익명 카운터 'share-companion' 1회",
           [json.loads(r["post"] or "{}") for r in logss["anon_reqs"] if r["method"] == "POST"] == [{"key": "share-companion"}],
           logss["anon_reqs"])
        ctxs.close()

        # --- 행사 당일 출발 카드: '출발 D-1 알림 저장' → .ics 다운로드
        exp_ics = page.evaluate("""() => { const v = venue(); const nx = nextEvent(v, state.date);
            const plan = departPlan(v, nx.date, nx.ev); const dep = plan.leave != null ? plan.leave : plan.arriveBy;
            return { title: nx.ev.title, date: nx.date, day: dayOf(nx.date), stamp: icsStamp(nx.date, dep),
              arrive: hhmm(plan.arriveBy), dep: hhmm(dep), leave: plan.leave, gate: plan.gate,
              fname: 'juchagak-' + v.id + '-' + nx.date.replace(/-/g, '') + '-' + String(nx.ev.start || '').replace(':', '') + '.ics',
              btn: (document.querySelector('.depart [data-act="ics"]') || {}).innerText || '' }; }""")
        page.evaluate("() => document.querySelector('.depart').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_depart.png"))
        page.screenshot(path=os.path.join(OUT, "d_depart.png"))
        n_anon1 = len(logs["anon_reqs"])
        with page.expect_download() as dl:
            page.click('.depart [data-act="ics"]')
        d1 = dl.value
        p1 = d1.path()
        ics1 = open(p1, encoding="utf-8", newline="").read() if p1 else ""
        page.wait_for_timeout(600)
        toast1 = page.evaluate("() => (document.querySelector('.toast') || {}).innerText || ''")
        ok("[D] '출발 D-1 알림 저장' 버튼 라벨 · 클릭 → .ics 다운로드(파일명 juchagak-<거점>-<날짜>-<시각>.ics) · 저장 토스트",
           "출발 D-1 알림 저장" in exp_ics["btn"] and d1.suggested_filename == exp_ics["fname"]
           and "출발 D-1 알림 파일을 저장했어요" in toast1,
           {"btn": exp_ics["btn"], "file": d1.suggested_filename, "want": exp_ics["fname"], "toast": toast1})
        ok("[D] .ics 내용: VCALENDAR·TZID · DTSTART=출발 시각 · SUMMARY·LOCATION · URL 주차각",
           ics1.startswith("BEGIN:VCALENDAR\r\n") and "VERSION:2.0" in ics1 and "PRODID:-//juchagak//v6.6.23//KO" in ics1
           and "TZID:Asia/Seoul" in ics1 and ("DTSTART;TZID=Asia/Seoul:" + exp_ics["stamp"]) in ics1
           and "DTEND;TZID=Asia/Seoul:" in ics1 and "SUMMARY:" in ics1 and "출발" in ics1
           and ("LOCATION:" in ics1) and ("URL:https://davidok7.github.io/juchagak/" in ics1),
           {"stamp": exp_ics["stamp"], "dep": exp_ics["dep"], "len": len(ics1)})
        ok("[D] .ics 알람 3개: D-1(TRIGGER:-P1D) · 1시간 전(TRIGGER:-PT60M) · 출발 시각(TRIGGER:PT0M) — 대화면 설명 포함",
           ics1.count("BEGIN:VALARM") == 3 and ics1.count("END:VALARM") == 3 and ics1.count("ACTION:DISPLAY") == 3
           and "TRIGGER:-P1D" in ics1 and "TRIGGER:-PT60M" in ics1 and "TRIGGER:PT0M" in ics1
           and ("내일 " + exp_ics["title"]) in ics1 and "1시간 뒤" in ics1 and "지금 출발할 시간이에요" in ics1,
           {"valarm": ics1.count("BEGIN:VALARM"), "p1d": "TRIGGER:-P1D" in ics1, "pt60": "TRIGGER:-PT60M" in ics1,
            "pt0": "TRIGGER:PT0M" in ics1})
        ok("[D] .ics DESCRIPTION: 행사 날짜·목표 입차(추천 입차 시각)·추천 진입·출발 D-1 알림 안내·주차각 링크(이스케이프 해제 후)",
           ("행사 날짜: " + exp_ics["date"] + " (" + exp_ics["day"] + ")") in ics1
           and ("목표 입차: " + exp_ics["arrive"] + " (행사 ") in ics1
           and ("추천 진입: " + exp_ics["gate"]) in ics1
           and "출발 D-1 알림: 하루 전(D-1) · 1시간 전 · 출발 시각에 캘린더가 알려 줍니다" in ics1
           and "주차각 바로 열기: https://davidok7.github.io/juchagak/" in ics1,
           {"arrive": exp_ics["arrive"], "gate": exp_ics["gate"], "head": ics1[ics1.find("DESCRIPTION:"):ics1.find("DESCRIPTION:") + 260]})
        posts1 = [json.loads(r["post"] or "{}") for r in logs["anon_reqs"][n_anon1:] if r["method"] == "POST"]
        ok("[D] 익명 카운터: 'save-ics' POST 정확히 1회 · 본문엔 키만 · /get 0회",
           posts1 == [{"key": "save-ics"}]
           and not any("save-ics" in r["url"] and r["method"] == "GET" for r in logs["anon_reqs"]),
           {"posts": posts1})

        # --- 상세 '행사' 카드: 행사 줄 'D-1 알림'
        page.evaluate("() => go('venue')")
        page.wait_for_timeout(700)
        vv = page.evaluate("""() => { const els = Array.from(document.querySelectorAll('.ev .evAl'));
          return { n: els.length, first: els[0] ? els[0].innerText : '', w: els[0] ? +els[0].getBoundingClientRect().width.toFixed(1) : 0,
            clipped: els.filter(e => e.scrollWidth > e.clientWidth + 1).length,
            aria: els[0] ? els[0].getAttribute('aria-label') : '',
            hint: (document.querySelector('.evHint') || {}).innerText || '',
            meets: document.querySelectorAll('.meetShare').length,
            ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok("[D] 상세 '행사' 카드: 행사마다 'D-1 알림' 버튼(46px 유지·잘림 0) · 안내 '하루 전(D-1)·1시간 전·출발 시각' · 공유 버튼 · 넘침 0",
           vv["n"] >= 1 and vv["first"].strip() == "D-1 알림" and abs(vv["w"] - 46) <= 1 and vv["clipped"] == 0
           and "출발 D-1 알림(.ics) 저장" in vv["aria"] and "D-1 알림" in vv["hint"] and "하루 전(D-1)" in vv["hint"]
           and "1시간 전" in vv["hint"] and vv["meets"] >= 1 and vv["ovX"] <= 0, vv)
        page.evaluate("() => document.querySelector('.ev').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_events.png"))
        page.screenshot(path=os.path.join(OUT, "d_events.png"))
        n_anon2 = len(logs["anon_reqs"])
        with page.expect_download() as dl2:
            page.click(".ev .evAl")
        d2 = dl2.value
        p2 = d2.path()
        ics2 = open(p2, encoding="utf-8", newline="").read() if p2 else ""
        page.wait_for_timeout(500)
        posts2 = [json.loads(r["post"] or "{}") for r in logs["anon_reqs"][n_anon2:] if r["method"] == "POST"]
        ok("[D] 상세 행사 줄 'D-1 알림' 클릭 → .ics 저장 · 익명 카운터 save-ics 1회",
           d2.suggested_filename.endswith(".ics") and "BEGIN:VCALENDAR" in ics2 and "TRIGGER:-P1D" in ics2
           and posts2 == [{"key": "save-ics"}],
           {"file": d2.suggested_filename, "posts": posts2})

        # --- '다른 날짜' 시트: 다가오는 행사마다 '📅 D-1 저장'
        page.evaluate("() => go('home')")
        page.wait_for_timeout(600)
        page.click('[data-act="datepick"]')
        page.wait_for_timeout(500)
        dp = page.evaluate("""() => { const box = document.querySelector('#modalWrap .modalBox'); const b = box.getBoundingClientRect();
          const its = Array.from(document.querySelectorAll('.dpRowItem')); const ic = document.querySelector('.dpIcs');
          const ib = ic ? ic.getBoundingClientRect() : null;
          return { open: !!box, n: its.length, x: +b.x.toFixed(1), r: +b.right.toFixed(1),
            boxOv: box.scrollWidth - box.clientWidth, docOv: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            btn: ic ? ic.innerText : '', act: ic ? ic.dataset.mact : '', d: ic ? ic.dataset.d : '',
            note: (document.querySelector('.dpIcsNote') || {}).innerText || '',
            jump: !!document.querySelector('.dpRowItem .dpItem[data-mact="date-jump"]'),
            ib: ib ? {x: +ib.x.toFixed(1), r: +ib.right.toFixed(1), h: +ib.height.toFixed(1)} : null }; }""")
        ok("[D] '다른 날짜' 시트: 다가오는 행사마다 '📅 D-1 저장' 버튼(date-ics) · 안내 문구 · 시트 안 넘침",
           dp["open"] and dp["n"] >= 3 and dp["btn"].strip() == "📅 D-1 저장" and dp["act"] == "date-ics"
           and dp["x"] >= -0.5 and dp["r"] <= 390.5 and dp["boxOv"] <= 0 and dp["docOv"] <= 0
           and "D-1 저장" in dp["note"] and dp["jump"] and dp["ib"] and dp["ib"]["r"] <= dp["r"] + 0.5
           and dp["ib"]["h"] >= 28, dp)
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_datepick.png"))
        page.screenshot(path=os.path.join(OUT, "d_datepick.png"))
        n_anon3 = len(logs["anon_reqs"])
        with page.expect_download() as dl3:
            page.click(".dpIcs")
        d3 = dl3.value
        p3 = d3.path()
        ics3 = open(p3, encoding="utf-8", newline="").read() if p3 else ""
        page.wait_for_timeout(500)
        posts3 = [json.loads(r["post"] or "{}") for r in logs["anon_reqs"][n_anon3:] if r["method"] == "POST"]
        still_open = page.evaluate("() => !!document.querySelector('#modalWrap')")
        ok("[D] '다른 날짜' 시트에서 '📅 D-1 저장' → 시트 그대로 · 그 행사 .ics 저장 · 익명 카운터 save-ics 1회",
           d3.suggested_filename.endswith(".ics") and "BEGIN:VCALENDAR" in ics3 and "TRIGGER:-P1D" in ics3
           and "TRIGGER:-PT60M" in ics3 and "TRIGGER:PT0M" in ics3
           and posts3 == [{"key": "save-ics"}] and still_open,
           {"file": d3.suggested_filename, "posts": posts3, "open": still_open})
        d_target = page.evaluate("() => document.querySelector('.dpRowItem .dpItem').dataset.d")
        page.click(".dpRowItem .dpItem")
        page.wait_for_timeout(500)
        jumped = page.evaluate("() => ({ open: !!document.querySelector('#modalWrap'), date: state.date })")
        ok("[D] 날짜 시트 행사 줄 클릭 → 기존처럼 그 날짜로 이동(무회귀)",
           (not jumped["open"]) and jumped["date"] == d_target, {"d": d_target, "got": jumped})

        # --- 행사 없는 날 동행자 공유
        ne = page.evaluate("""() => { const v = venue(); let d = isoDate();
            for (let i = 1; i < 40; i++) { const dd = isoDate(new Date(Date.now() + i * 864e5)); if (!eventsOn(v, dd).length) { d = dd; break; } }
            state.date = d; render(null); const info = buildCompanionShare(v);
            return { d: d, text: info.text, hasEventLine: /🎤 행사:/.test(info.text), errs: (window.__errs || []).slice(0, 3) }; }""")
        ok("[D] 행사 없는 날 동행자 공유: '잡힌 행사 없음' + 편한 시간 안내 · 거점·추천 주차 + 소개 한 줄·주차각 링크(카카오맵 URL 0)",
           "📅 날짜:" in ne["text"] and "잡힌 행사 없음" in ne["text"] and "⏰ 입차 목표:" in ne["text"]
           and "🚗 추천 주차: " in ne["text"]
           and (SHARE_INTRO + "\n" + SHARE_LINK) in ne["text"]
           and "map.kakao.com" not in ne["text"] and not ne["hasEventLine"], ne)
        page.evaluate("() => { state.date = isoDate(); render(null); }")
        page.wait_for_timeout(300)
        ok("[D] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 오류 0",
           not logs["console"] and not logs["pageerror"] and not logs["bad"]
           and not page.evaluate("() => (window.__errs || []).length"),
           {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2], "bad": logs["bad"][:3]})
        console_errors.extend([f"[D] {e}" for e in logs["console"]])
        page_errors.extend(logs["pageerror"])
        ctx.close()

        # --- 카운터 서버 500 실패 폴백: 동행자 공유·.ics 저장은 그대로, pending 에 보관
        ctxf, logsf = build_ctx(browser, 390, 844, "light")
        ctxf.unroute(re.compile(r".*/api/anon(\?.*)?$"))
        ctxf.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=500, content_type="application/json", body="{}"))
        pf = ctxf.new_page()
        pef = []
        pf.on("pageerror", lambda e: pef.append(str(e)))
        pf.goto(base, wait_until="load")
        pf.wait_for_timeout(1900)
        dismiss_modal(pf)
        pf.wait_for_timeout(2600)
        dismiss_modal(pf)
        pf.evaluate("() => document.querySelector('.meetShare').scrollIntoView({block: 'center'})")
        pf.wait_for_timeout(300)
        pf.click(".meetShare")
        pf.wait_for_timeout(700)
        tof = pf.evaluate("() => (document.querySelector('.toast') || {}).innerText || ''")
        pf.evaluate("() => document.querySelector('.depart [data-act=\"ics\"]').scrollIntoView({block: 'center'})")
        pf.wait_for_timeout(250)
        with pf.expect_download() as dlf:
            pf.click('.depart [data-act="ics"]')
        df = dlf.value
        pf.wait_for_timeout(600)
        fbf = pf.evaluate("""() => { const a = JSON.parse(localStorage.getItem('juchagak.anon.v1') || '{}');
            return { pendingShare: (a.pending || {})['share-companion'] || 0, pendingIcs: (a.pending || {})['save-ics'] || 0,
              remoteShare: (a.remote || {})['share-companion'] || 0, remoteIcs: (a.remote || {})['save-ics'] || 0 }; }""")
        ok("[D-실패폴백] 카운터 서버 500이어도 동행자 공유 토스트·.ics 다운로드 그대로 · pending 에 share-companion 1·save-ics 1 임시 보관 · 페이지 예외 0",
           "복사" in tof and df.suggested_filename.endswith(".ics") and fbf["pendingShare"] == 1 and fbf["pendingIcs"] == 1
           and fbf["remoteShare"] == 0 and fbf["remoteIcs"] == 0 and not pef,
           {"toast": tof, "file": df.suggested_filename, "anon": fbf, "pe": pef[:2]})
        ctxf.close()

        # ======================================================== E. v6.6.23 닫기 무한 루프 수정 (홈 가드 해제 · 토스트)
        # E1 — 진입 전 페이지가 없는 '새 탭' 환경(about:blank → location.replace): 지도 재오픈 0 · 차단 모달 0 · 가드 재장전 0 · 무한 루프 0
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.evaluate(f"() => location.replace({json.dumps(base)})")
        page.wait_for_load_state("load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        e0 = page.evaluate("""() => ({ ver: VERSION, hash: location.hash, route: state.route,
            hg: history.state && history.state.hg, i: history.state && history.state.i }) """)
        ok("[E1] 새 탭 진입(진입 전 페이지 없음): 홈 · v6.6.23 · 첫 문서 칸 i=0 위에 홈 가드(i=1)",
           e0["ver"] == "v6.6.23" and e0["hash"] == "#/home" and e0["route"] == "home"
           and e0["hg"] == "guard" and e0["i"] == 1, e0)
        page.evaluate("() => { window.__routeLog = []; window.addEventListener('hashchange', () => window.__routeLog.push(location.hash)); }")
        page.click('#tabbar [data-tab="map"]')
        page.wait_for_timeout(650)
        e_map = page.evaluate("() => ({ hash: location.hash, route: state.route, stage: !!document.querySelector('#mapStage') })")
        page.click('.mfClose')
        page.wait_for_timeout(650)
        e_home = page.evaluate("() => ({ hash: location.hash, route: state.route, hg: history.state && history.state.hg })")
        ok("[E1] 홈 → 주차지도(#/map) → 홈(#/home) 복귀 · 홈 가드 재장전",
           e_map["hash"] == "#/map" and e_map["route"] == "map" and e_map["stage"]
           and e_home["hash"] == "#/home" and e_home["route"] == "home" and e_home["hg"] == "guard",
           {"map": e_map, "home": e_home})
        page.evaluate("() => history.back()")
        page.wait_for_timeout(550)
        e_conf = page.evaluate("""() => ({ modal: !!document.querySelector('#modalWrap'),
            h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
            yes: (document.querySelector('[data-mact="exit-yes"]') || {}).innerText || '',
            no: (document.querySelector('[data-mact="exit-no"]') || {}).innerText || '' })""")
        ok("[E1] 홈에서 뒤로가기 → '앱을 닫을까요?' 확인 모달(네, 닫아 주세요 / 아니요, 계속 보기) — 기존 그대로 유지",
           e_conf["modal"] and e_conf["h2"] == "앱을 닫을까요?" and e_conf["yes"].strip() == "네, 닫아 주세요"
           and e_conf["no"].strip() == "아니요, 계속 보기", e_conf)
        # '아니요, 계속 보기' — 모달만 닫히고 홈·가드 유지
        page.click('[data-mact="exit-no"]')
        page.wait_for_timeout(450)
        e_no = page.evaluate("""() => ({ modal: !!document.querySelector('#modalWrap'), route: state.route,
            hash: location.hash, hg: history.state && history.state.hg, stage: !!document.querySelector('#mapStage') })""")
        ok("[E1] '아니요, 계속 보기' → 모달 닫힘 · 홈 유지 · 가드 유지(다시 뒤로가기 가능)",
           (not e_no["modal"]) and e_no["route"] == "home" and e_no["hash"] == "#/home"
           and e_no["hg"] == "guard" and not e_no["stage"], e_no)
        # 다시 뒤로가기 → 확인 → '네, 닫아 주세요'
        page.evaluate("() => history.back()")
        page.wait_for_timeout(550)
        e_conf2 = page.evaluate("() => (document.querySelector('#modalWrap h2') || {}).textContent || ''")
        page.evaluate("() => { window.__routeLog.length = 0; }")
        page.click('[data-mact="exit-yes"]')
        page.wait_for_timeout(150)
        e_imm = page.evaluate("""() => ({ modalDom: !!document.querySelector('#modalWrap'),
            closing: !!document.querySelector('#modalWrap.closing'), h2: (document.querySelector('#modalWrap h2') || {}).textContent || '' })""")
        ok("[E1] v6.6.23 '네, 닫아 주세요' → 확인 모달 즉시 제거(removeModalDom(true)) — 150ms 뒤 #modalWrap 0 · .closing 잔재 0",
           (not e_imm["modalDom"]) and (not e_imm["closing"]) and e_imm["h2"] == "", e_imm)
        page.wait_for_timeout(1150)
        e_yes = page.evaluate("""() => ({ hash: location.hash, route: state.route, modal: !!document.querySelector('#modalWrap'),
            modalCount: document.querySelectorAll('#modalWrap').length,
            h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
            toast: (document.querySelector('.toast') || {}).textContent || '',
            toastOn: !!(document.querySelector('.toast') && document.querySelector('.toast').classList.contains('on')),
            mapStage: !!document.querySelector('#mapStage'), appHome: document.querySelector('#app').classList.contains('home'),
            routeLog: window.__routeLog.slice(), hg: history.state && history.state.hg,
            i: history.state && history.state.i, exitReleased: !!(history.state && history.state.exitReleased),
            bodyOverflow: document.body.style.overflow,
            overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            errs: (window.__errs || []).slice(0, 3) }) """)
        ok("[E1] v6.6.23 '네, 닫아 주세요' → #/map 재오픈 0(hashchange 0·지도 없음) · '주차각을 닫으려면' 차단 모달 0 · 가드 재장전 0(hg≠guard) · 홈 유지 · 토스트 '한 번 더 뒤로가기를 누르면 닫혀요'",
           e_conf2 == "앱을 닫을까요?" and e_yes["hash"] == "#/home" and e_yes["route"] == "home"
           and not e_yes["mapStage"] and e_yes["appHome"] and e_yes["routeLog"] == []
           and (not e_yes["modal"]) and e_yes["modalCount"] == 0 and e_yes["h2"] == ""
           and e_yes["toast"] == EXIT_MSG and e_yes["toastOn"]
           and e_yes["hg"] == "route" and e_yes["i"] == 0 and e_yes["exitReleased"]
           and e_yes["bodyOverflow"] == "" and e_yes["overflowX"] <= 0 and not e_yes["errs"], e_yes)
        page.screenshot(path=os.path.join(OUT, "e_exit_toast.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_exit_toast.png"))
        # 그 상태에서 한 번 더 뒤로가기 — 이전 페이지 없음: 앱을 닫을 수 있게 OS에 넘김(확인 모달 재등장 0 · 무한 루프 0)
        try:
            page.go_back(timeout=1500)
        except Exception:
            pass
        page.wait_for_timeout(650)
        e_again = page.evaluate("""() => ({ hash: location.hash, route: state.route, modal: !!document.querySelector('#modalWrap'),
            modalCount: document.querySelectorAll('#modalWrap').length,
            h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
            toast: (document.querySelector('.toast') || {}).textContent || '',
            mapStage: !!document.querySelector('#mapStage'), routeLog: window.__routeLog.slice(),
            hg: history.state && history.state.hg, i: history.state && history.state.i,
            exitReleased: !!(history.state && history.state.exitReleased),
            errs: (window.__errs || []).slice(0, 3) }) """)
        ok("[E1] 그 상태에서 한 번 더 뒤로가기 → '앱을 닫을까요?'·'주차각을 닫으려면' 재등장 0 · #/map 재오픈 0 · 가드 재장전 0 · 무한 루프 0(이전 페이지 없으면 종료 허용)",
           (not e_again["modal"]) and e_again["modalCount"] == 0 and e_again["h2"] == ""
           and e_again["hash"] == "#/home" and e_again["route"] == "home"
           and not e_again["mapStage"] and e_again["routeLog"] == []
           and e_again["hg"] == "route" and e_again["i"] == 0 and e_again["exitReleased"]
           and not e_again["errs"], e_again)
        page.screenshot(path=os.path.join(OUT, "e_exit_released_home.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_exit_released_home.png"))
        # 정상 흐름 복귀: 지도 → 홈으로 돌아오면 가드가 자연스럽게 다시 걸린다
        page.click('#tabbar [data-tab="map"]')
        page.wait_for_timeout(650)
        e_map2 = page.evaluate("() => ({ hash: location.hash, route: state.route, stage: !!document.querySelector('#mapStage') })")
        page.click('.mfClose')
        page.wait_for_timeout(650)
        e_home2 = page.evaluate("() => ({ hash: location.hash, route: state.route, hg: history.state && history.state.hg, exitReleased: !!(history.state && history.state.exitReleased) })")
        page.evaluate("() => history.back()")
        page.wait_for_timeout(600)
        e_re = page.evaluate("() => ({ h2: (document.querySelector('#modalWrap h2') || {}).textContent || '', modal: !!document.querySelector('#modalWrap') })")
        ok("[E1] 가드 해제 뒤에도 지도 → 홈으로 다시 오면 홈 가드 정상 재장전 · 뒤로가기 → '앱을 닫을까요?' 재등장",
           e_map2["hash"] == "#/map" and e_map2["stage"] and e_home2["hash"] == "#/home" and e_home2["hg"] == "guard"
           and not e_home2["exitReleased"] and e_re["modal"] and e_re["h2"] == "앱을 닫을까요?",
           {"map2": e_map2, "home2": e_home2, "re": e_re})
        ok("[E1] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 오류 0",
           not logs["console"] and not logs["pageerror"] and not logs["bad"]
           and not page.evaluate("() => (window.__errs || []).length"),
           {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2], "bad": logs["bad"][:3]})
        console_errors.extend([f"[E1] {e}" for e in logs["console"]])
        page_errors.extend(logs["pageerror"])
        ctx.close()

        # E2 — 이전 페이지(외부 문서)에서 링크로 앱에 들어온 경우: '네, 닫아 주세요' → 이전 페이지로 나감(지도 재오픈 0)
        ctx, logs = build_ctx(browser, 390, 844, "light")
        prev_html = ("<!doctype html><html lang='ko'><meta charset='utf-8'><title>이전 페이지</title>"
                     "<h1 id='prev'>이전 페이지</h1><a id='toapp' href='" + base + "'>주차각 열기</a></html>")
        ctx.route("https://prev.example/", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=prev_html))
        page = ctx.new_page()
        wire(page, logs)
        navs = []
        page.on("framenavigated", lambda f: navs.append(f.url) if f == page.main_frame else None)
        page.goto("https://prev.example/", wait_until="load")
        page.click("#toapp")
        page.wait_for_load_state("load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        page.click('#tabbar [data-tab="map"]')
        page.wait_for_timeout(650)
        page.click('.mfClose')
        page.wait_for_timeout(650)
        page.evaluate("() => history.back()")
        page.wait_for_timeout(550)
        navs.clear()
        page.click('[data-mact="exit-yes"]')
        page.wait_for_timeout(1400)
        e_url = page.url
        ok("[E2] 이전 페이지가 있으면 '네, 닫아 주세요' → 앱 진입 전 페이지(https://prev.example/)로 나감 · #/map 등 앱 화면 재방문 0",
           e_url.rstrip("/") == "https://prev.example" and len(navs) >= 1
           and all("#/map" not in u for u in navs)
           and navs[-1].rstrip("/") == "https://prev.example",
           {"url": e_url, "navs": navs[-4:]})
        console_errors.extend([f"[E2] {e}" for e in logs["console"]])
        page_errors.extend(logs["pageerror"])
        ctx.close()

        # E3 — 무회귀: 상세 → 홈 · 지도 → 홈 · 정보 시트 열기 → 뒤로가기(시트만 닫힘) · 390×844 첫 화면
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        e_first = page.evaluate("""() => { const b = (s) => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().bottom : null; };
            return { ver: VERSION, jamMeta: b('.jamMeta'), quickNav: b('.quickNav'), tabTop: document.querySelector('#tabbar').getBoundingClientRect().top,
                     ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok("[E3] 390×844 첫 화면 유지(신호등·내비 3종·지금 막히나요? 카드가 탭바 위로 · 가로 넘침 0)",
           e_first["ver"] == "v6.6.23" and e_first["jamMeta"] <= e_first["tabTop"] + 0.5
           and e_first["quickNav"] <= e_first["tabTop"] + 0.5 and e_first["ovX"] <= 0, e_first)
        # 상세 → 홈
        page.click('.heroCta [data-route="venue"]')
        page.wait_for_timeout(650)
        e_v = page.evaluate("() => ({ hash: location.hash, route: state.route })")
        page.click('#backBtn')
        page.wait_for_timeout(650)
        e_vh = page.evaluate("() => ({ hash: location.hash, route: state.route, hg: history.state && history.state.hg })")
        ok("[E3] 상세 → 홈(뒤로 버튼): 상세 열림 → #/home 복귀 · 홈 가드 유지",
           e_v["route"] == "venue" and e_v["hash"].startswith("#/venue") and e_vh["route"] == "home"
           and e_vh["hash"] == "#/home" and e_vh["hg"] == "guard", {"venue": e_v, "home": e_vh})
        # 지도 → 홈
        page.click('#tabbar [data-tab="map"]')
        page.wait_for_timeout(650)
        e_m = page.evaluate("() => ({ hash: location.hash, route: state.route, stage: !!document.querySelector('#mapStage') })")
        page.click('.mfClose')
        page.wait_for_timeout(650)
        e_mh = page.evaluate("() => ({ hash: location.hash, route: state.route, hg: history.state && history.state.hg })")
        ok("[E3] 지도 → 홈(지도 닫기 ×): #/map → #/home 복귀 · 홈 가드 유지",
           e_m["hash"] == "#/map" and e_m["route"] == "map" and e_m["stage"]
           and e_mh["hash"] == "#/home" and e_mh["route"] == "home" and e_mh["hg"] == "guard", {"map": e_m, "home": e_mh})
        # 정보 시트 열기 → 뒤로가기(시트만 닫힘)
        page.click('#infoBtn')
        page.wait_for_timeout(450)
        e_sh = page.evaluate("""() => ({ sheetOpen: !document.querySelector('#sheetWrap').hidden,
            hg: history.state && history.state.hg, key: history.state && history.state.key, i: history.state && history.state.i }) """)
        page.evaluate("() => history.back()")
        page.wait_for_timeout(500)
        e_shb = page.evaluate("""() => ({ sheetOpen: !document.querySelector('#sheetWrap').hidden,
            route: state.route, hash: location.hash, modal: !!document.querySelector('#modalWrap'),
            hg: history.state && history.state.hg, i: history.state && history.state.i }) """)
        ok("[E3] 정보 시트 열기 → 뒤로가기: 시트만 닫힘(홈·라우트·가드 유지 · 확인 모달 안 뜸)",
           e_sh["sheetOpen"] and e_sh["hg"] == "overlay" and e_sh["key"] == "sheet"
           and (not e_shb["sheetOpen"]) and e_shb["route"] == "home" and e_shb["hash"] == "#/home"
           and (not e_shb["modal"]) and e_shb["hg"] == "guard", {"open": e_sh, "after": e_shb})
        # 시트 뒤로가기 다음 뒤로가기는 여전히 '앱을 닫을까요?'
        page.evaluate("() => history.back()")
        page.wait_for_timeout(550)
        e_sh2 = page.evaluate("() => (document.querySelector('#modalWrap h2') || {}).textContent || ''")
        ok("[E3] 시트 닫은 뒤 다시 뒤로가기 → '앱을 닫을까요?' 확인 모달(가드 정상)",
           e_sh2 == "앱을 닫을까요?", e_sh2)
        ok("[E3] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 오류 0",
           not logs["console"] and not logs["pageerror"] and not logs["bad"]
           and not page.evaluate("() => (window.__errs || []).length"),
           {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2], "bad": logs["bad"][:3]})
        console_errors.extend([f"[E3] {e}" for e in logs["console"]])
        page_errors.extend(logs["pageerror"])
        ctx.close()

        # ======================================================== F. v6.6.23 TOP1 — 시간대별 상태 문구 · 온도 배지ⓘ 시트
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        td = page.evaluate("""() => {
          const run = (iso) => {
            const Real = window.Date; const T = new Real(iso).getTime();
            class FakeDate extends Real {
              constructor(...a) { if (a.length === 0) super(T); else super(...a); }
              static now() { return T; }
            }
            window.Date = FakeDate;
            let out = null;
            try {
              state.date = isoDate();
              render(null);
              out = {
                lvl: ((document.querySelector('.heroCard .lvlBadge') || {}).innerText || '').trim(),
                vWord: ((document.querySelector('.vWord') || {}).innerText || '').trim(),
                vBasis: ((document.querySelector('.vBasis') || {}).innerText || '').trim(),
                vLine: ((document.querySelector('.vLine') || {}).innerText || '').trim(),
                vMeta: ((document.querySelector('.vMeta') || {}).innerText || '').trim(),
                basis: computeVerdict(venue(), isoDate()).basis,
              };
            } finally { window.Date = Real; }
            return out;
          };
          /* v6.6.23 검증 보정 — 12/20 행사가 지나가 데이터에서 빠졌으므로
             '첫 행사가 14:00에 시작하는 가장 가까운 날'을 골라 같은 문구를 점검합니다. */
          const pick = () => { const v = venue();
            for (let i = 0; i < 120; i++) { const d = isoDate(new Date(Date.now() + i * 864e5));
              const evs = eventsOn(v, d); if (evs.length && evs.map(e => e.start).sort()[0] === '14:00') return d; }
            return isoDate(); };
          const day = pick();
          const night = run(day + 'T04:15:00+09:00');
          const early = run(day + 'T08:30:00+09:00');
          const open = run(day + 'T10:30:00+09:00');
          state.date = isoDate(); render(null);
          return { day, night, early, open };
        }""")
        ok("[F1] 04:15 새벽(개장 전·첫 행사 전): '지금(새벽) 한산' · '09:00 개장 전 · 예측 기준' · '09:00 개장 · 첫 행사 14:00 · 오늘 14:00 피크 예상(100%)' · '12:30 이전 도착 권장 · HH:MM 기준 실시간 집계 812 / 2,200대 (37%)' · '지금 실시간 기준' 0",
           "지금(새벽)" in td["night"]["lvl"] and "현재" not in td["night"]["lvl"]
           and td["night"]["basis"] == "pre" and "09:00 개장 전 · 예측 기준" in td["night"]["vBasis"]
           and "09:00 개장" in td["night"]["vLine"] and "첫 행사 14:00" in td["night"]["vLine"]
           and re.search(r"오늘 14:00 피크 예상\(\d+%\)", td["night"]["vLine"])
           and re.search(r"\d\d:\d\d 이전 도착 권장", td["night"]["vMeta"])
           and re.search(r"\d\d:\d\d 기준 실시간 집계 812 / 2,200대 \(37%\)", td["night"]["vMeta"])
           and "빈자리" not in td["night"]["vMeta"]
           and "지금 실시간 기준" not in td["night"]["vBasis"], td["night"])
        ok("[F1] 08:30 개장 전(새벽 아님): '개장 전 · 한산' · '09:00 개장 전 · 예측 기준' (시각대 구분)",
           td["early"]["basis"] == "pre" and td["early"]["lvl"].startswith("개장 전")
           and "지금(새벽)" not in td["early"]["lvl"] and "09:00 개장 전 · 예측 기준" in td["early"]["vBasis"], td["early"])
        ok("[F1] 10:30 개장 후: 평소처럼 '현재 …' + '지금 실시간 기준' (기존 동작 유지)",
           td["open"]["basis"] == "now" and td["open"]["lvl"].startswith("현재 ")
           and "지금 실시간 기준" in td["open"]["vBasis"], td["open"])
        ok("[F1] 콘솔 오류 0 · 페이지 예외 0 (가짜 시각 왕복 포함)",
           not logs["console"] and not logs["pageerror"] and not page.evaluate("() => (window.__errs || []).length"),
           {"console": logs["console"][:3], "pageerror": logs["pageerror"][:2]})
        # 온도 배지 실제 동적 값: mock 5.4°로 바꾸면 5°로 바뀌고 title·aria·ⓘ 시트가 새로 계산
        ctx2, logs2 = build_ctx(browser, 390, 844, "light")
        ctx2.unroute(re.compile(r"https://api\.open-meteo\.com/.*"))
        ctx2.route(re.compile(r"https://api\.open-meteo\.com/.*"),
                   lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload(temp=5.4))))
        pg = ctx2.new_page()
        wire(pg, logs2)
        pg.goto(base, wait_until="load")
        pg.wait_for_timeout(1900)
        dismiss_modal(pg)
        pg.wait_for_timeout(2600)
        dismiss_modal(pg)
        wb = pg.evaluate("""() => { const e = document.querySelector('#wxChip');
          return { tag: e.tagName, txt: e.innerText.trim(), title: e.title, aria: e.getAttribute('aria-label'), cursor: getComputedStyle(e).cursor }; }""")
        ok("[F2] 온도 배지 동적: Open-Meteo 응답이 5.4°면 배지 '5°' · title/aria '올림픽공원 기준 5° · Open-Meteo 실시간 응답 · HH:MM 갱신' · 버튼(탭 가능)",
           wb["tag"] == "BUTTON" and wb["txt"] == "5°" and "올림픽공원 기준 5°" in wb["title"]
           and "Open-Meteo 실시간 응답" in wb["title"] and re.search(r"\d\d:\d\d 갱신", wb["title"])
           and wb["aria"].startswith("현재 날씨 — ") and "올림픽공원 기준 5°" in wb["aria"] and wb["cursor"] == "pointer", wb)
        pg.click("#wxChip")
        pg.wait_for_timeout(500)
        shw = pg.evaluate("""() => ({ open: !document.querySelector('#sheetWrap').hidden,
          wx: (document.querySelector('#sheetWx') || {}).innerText || '',
          intro: (document.querySelector('#sheetBody') || {}).innerText || '',
          key: history.state && history.state.key })""")
        ok("[F2] 온도 배지 탭 → ⓘ 정보 시트 열림: '날씨' 줄에 '5° … · 올림픽공원 기준 · HH:MM 갱신 · Open-Meteo' + 배지 설명 문구",
           shw["open"] and shw["key"] == "sheet" and "5°" in shw["wx"] and "올림픽공원 기준" in shw["wx"]
           and "갱신" in shw["wx"] and "Open-Meteo" in shw["wx"] and "헤더의 온도 배지" in shw["intro"], shw)
        pg.screenshot(path=os.path.join(OUT, "f_info_weather.png"))
        pg.screenshot(path=os.path.join(DOWN, "juchagak_v6623_info_weather.png"))
        pg.evaluate("() => history.back()")
        pg.wait_for_timeout(500)
        shc = pg.evaluate("() => ({ sheet: !document.querySelector('#sheetWrap').hidden, route: state.route, hash: location.hash })")
        ok("[F2] 정보 시트에서 뒤로가기 → 시트만 닫힘 · 홈 유지",
           (not shc["sheet"]) and shc["route"] == "home" and shc["hash"] == "#/home", shc)
        ok("[F2] 콘솔 오류 0 · 페이지 예외 0",
           not logs2["console"] and not logs2["pageerror"] and not pg.evaluate("() => (window.__errs || []).length"),
           {"c": logs2["console"][:3], "p": logs2["pageerror"][:2]})
        ctx2.close()
        ctx.close()

        # ======================================================== G. v6.6.23 공유 딥링크(?v=<venue>&lot=<lot>) + PLAY_PUBLIC_RELEASE 스위치
        MOCK_STATE["public"] = False
        DEEP_EVAL = r"""() => {
          const on = document.querySelector('.mp.on');
          const pc = document.querySelector('#pinCard');
          const one = (s) => ((document.querySelector(s) || {}).innerText || '').replace(/\s+/g, ' ').trim();
          const vv = VENUES.find(x => x.id === state.venId) || {};
          return {
            ver: VERSION, sw: (typeof PLAY_PUBLIC_RELEASE !== 'undefined') ? PLAY_PUBLIC_RELEASE : null,
            route: state.route, hash: location.hash, ven: state.venId, venName: vv.name || '',
            pin: state.mapPin, open: !!state.mapCardOpen, cardCls: pc ? pc.className : '',
            deep: state.deepLink || null, onPin: on && on.dataset ? on.dataset.pin : null,
            title: one('.mfTitle'), head: one('#pinCard .pcHead'), cardTxt: (pc || {}).innerText || '',
            nav: Array.from(document.querySelectorAll('#pinCard .nav3 .navBtn')).map(a => ({ app: a.dataset.navApp || '', href: a.getAttribute('href') || '', name: a.dataset.navName || '' })),
            altName: (vv.alts && vv.alts[0] && vv.alts[0].name) || '',
            modal: !!document.querySelector('#modalWrap'), url: location.href,
            ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            errs: (window.__errs || []).slice(0, 5)
          };
        }"""
        NAV_APPS = ["tmap", "naver", "kakao"]

        def nav_ok(g, lat, lng):
            apps = [x["app"] for x in g["nav"]]
            return (len(g["nav"]) == 3 and apps == NAV_APPS
                    and all(str(lat) in x["href"] and str(lng) in x["href"] for x in g["nav"])
                    and any(x["href"].startswith("tmap://route?") for x in g["nav"])
                    and any(x["href"].startswith("nmap://route/car?") for x in g["nav"])
                    and any(x["href"].startswith("kakaonavi://navigate?") for x in g["nav"]))

        # ---- G1: ?v=bexco → 부산 벡스코 · 기본 추천 주차장(제1전시장) 선택/강조 + 내비 3종
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=bexco", wait_until="load")
        page.wait_for_timeout(2200)
        g1 = page.evaluate(DEEP_EVAL)
        ok("[G1] ?v=bexco → 부산 벡스코 · 지도(#/map) · 기본 추천 주차장 '제1전시장'(p1) 선택(.mp.on)·카드 열림('공유') · 내비 3종(벡스코 제1전시장 좌표) · 테스터 페이지 이동 0 · 오류 0",
           g1["ver"] == "v6.6.23" and g1["sw"] is False and g1["route"] == "map" and g1["hash"] == "#/map"
           and g1["ven"] == "bexco" and "벡스코" in g1["venName"] and "벡스코" in g1["title"]
           and g1["pin"] == "p1" and g1["onPin"] == "p1" and g1["open"] and "open" in g1["cardCls"]
           and g1["deep"] and g1["deep"].get("venueId") == "bexco" and g1["deep"].get("lotId") == "p1"
           and g1["deep"].get("fallback") is True
           and "제1전시장" in g1["head"] and "공유" in g1["head"]
           and nav_ok(g1, 35.168, 129.13424)
           and (not g1["modal"]) and "/test/" not in g1["url"] and g1["ovX"] <= 0
           and not g1["errs"] and not logs["console"] and not logs["pageerror"],
           {"ver": g1["ver"], "route": g1["route"], "ven": g1["ven"], "pin": g1["pin"], "onPin": g1["onPin"],
            "head": g1["head"], "deep": g1["deep"], "nav": g1["nav"], "modal": g1["modal"], "url": g1["url"],
            "errs": g1["errs"], "ce": logs["console"][:2], "pe": logs["pageerror"][:2]})
        page.screenshot(path=os.path.join(OUT, "g1_deeplink_bexco.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_deeplink_bexco.png"))
        ctx.close()

        # ---- G2: ?v=olpark&lot=P2 → 올림픽공원 P2 강조/선택 + P2 좌표 내비 3종
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(2200)
        g2 = page.evaluate(DEEP_EVAL)
        ok("[G2] ?v=olpark&lot=P2 → 올림픽공원 · P2(p2) 핀 선택(.mp.on)·카드 열림('추천·공유' 태그) · 내비 3종이 P2 좌표(37.51485,127.12955)로 연결 · 첫 안내 모달 없이 바로 · 테스터 페이지 이동 0 · 오류 0",
           g2["ver"] == "v6.6.23" and g2["route"] == "map" and g2["ven"] == "olpark" and "올림픽공원" in g2["title"]
           and g2["pin"] == "p2" and g2["onPin"] == "p2" and g2["open"] and "open" in g2["cardCls"]
           and g2["deep"] and g2["deep"].get("venueId") == "olpark" and g2["deep"].get("lotId") == "p2"
           and g2["deep"].get("fallback") is False
           and "P2" in g2["head"] and "공유" in g2["head"] and "추천" in g2["head"]
           and nav_ok(g2, 37.51485, 127.12955)
           and all(x["name"] == "올림픽공원 P2" for x in g2["nav"])
           and (not g2["modal"]) and "/test/" not in g2["url"] and "?v=olpark&lot=P2" in g2["url"]
           and g2["ovX"] <= 0 and not g2["errs"] and not logs["console"] and not logs["pageerror"],
           {"ver": g2["ver"], "route": g2["route"], "ven": g2["ven"], "pin": g2["pin"], "onPin": g2["onPin"],
            "head": g2["head"], "deep": g2["deep"], "nav": g2["nav"], "url": g2["url"],
            "errs": g2["errs"], "ce": logs["console"][:2], "pe": logs["pageerror"][:2]})
        page.screenshot(path=os.path.join(OUT, "g2_deeplink_p2.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_deeplink_p2.png"))
        ctx.close()

        # ---- G3: 안전 폴백·다른 주차장 선택 — 잘못된 v/lot, 소문자 id, 라벨 이름, 비추천 P5, 우회 alt0
        def deep_page(qs):
            c, lg = build_ctx(browser, 390, 844, "light")
            p = c.new_page()
            wire(p, lg)
            p.goto(base + qs, wait_until="load")
            p.wait_for_timeout(1700)
            d = p.evaluate(DEEP_EVAL)
            c.close()
            return d, lg

        g3a, l3a = deep_page("?v=xxx&lot=yyy")
        ok("[G3] 잘못된 ?v=xxx&lot=yyy → 오류 0 · olpark 기본 거점 + 기본 추천 P2(p2) 안전 폴백 · 카드 열림 · 내비 3종 · 콘솔/예외 0",
           g3a["ver"] == "v6.6.23" and g3a["route"] == "map" and g3a["ven"] == "olpark" and g3a["pin"] == "p2"
           and g3a["onPin"] == "p2" and g3a["open"] and g3a["deep"] and g3a["deep"].get("fallback") is True
           and "P2" in g3a["head"] and "공유" in g3a["head"] and nav_ok(g3a, 37.51485, 127.12955)
           and not g3a["modal"] and "/test/" not in g3a["url"]
           and not g3a["errs"] and not l3a["console"] and not l3a["pageerror"],
           {"ven": g3a["ven"], "pin": g3a["pin"], "deep": g3a["deep"], "head": g3a["head"], "errs": g3a["errs"]})
        g3b, l3b = deep_page("?v=bexco&lot=ZZZ")
        g3c, l3c = deep_page("?v=olpark&lot=ZZZ")
        g3d, l3d = deep_page("?lot=P2")
        ok("[G3] 잘못된 lot(ZZZ) → 그 거점의 기본 추천으로 폴백(bexco→제1전시장 p1 · olpark→P2 p2) · v 없이 ?lot=P2만 → olpark 기본 거점에서 P2 선택 · 모두 오류 0",
           g3b["ven"] == "bexco" and g3b["pin"] == "p1" and "제1전시장" in g3b["head"] and g3b["deep"].get("fallback") is True
           and g3c["ven"] == "olpark" and g3c["pin"] == "p2" and g3c["deep"].get("fallback") is True
           and g3d["ven"] == "olpark" and g3d["pin"] == "p2" and g3d["deep"].get("fallback") is False
           and all(x["open"] and len(x["nav"]) == 3 and not x["errs"] and not x["modal"] for x in (g3b, g3c, g3d))
           and not l3b["console"] and not l3b["pageerror"] and not l3c["console"] and not l3c["pageerror"]
           and not l3d["console"] and not l3d["pageerror"],
           {"bexcoZZZ": {"ven": g3b["ven"], "pin": g3b["pin"], "pref": g3b["head"]},
            "olparkZZZ": {"ven": g3c["ven"], "pin": g3c["pin"]}, "lotOnly": {"ven": g3d["ven"], "pin": g3d["pin"], "deep": g3d["deep"]}})
        g3e, l3e = deep_page("?v=olpark&lot=P5")
        g3f, l3f = deep_page("?v=olpark&lot=p2")
        g3g, l3g = deep_page("?v=jamsil&lot=" + urllib.parse.quote("제2주차장"))
        ok("[G3] 추천이 아닌 P5 선택 · 소문자 id(p2) · 라벨 이름(jamsil 제2주차장) 모두 그 주차장 핀 선택+공유 태그+해당 좌표 내비 3종 · 오류 0",
           g3e["ven"] == "olpark" and g3e["pin"] == "p5" and "P5" in g3e["head"] and "공유" in g3e["head"]
           and g3e["deep"].get("fallback") is False and nav_ok(g3e, 37.51715, 127.12505)
           and ("추천" not in g3e["head"])
           and g3f["ven"] == "olpark" and g3f["pin"] == "p2" and g3f["deep"].get("fallback") is False
           and g3g["ven"] == "jamsil" and g3g["pin"] == "p2" and g3g["deep"].get("lotLabel") == "제2주차장"
           and "부설주차장" in g3g["head"] and "공유" in g3g["head"]
           and g3g["deep"].get("fallback") is False and nav_ok(g3g, 37.51100, 127.07280)
           and all(x["open"] and not x["errs"] and not x["modal"] for x in (g3e, g3f, g3g))
           and not l3e["console"] and not l3e["pageerror"] and not l3f["console"] and not l3f["pageerror"]
           and not l3g["console"] and not l3g["pageerror"],
           {"P5": {"pin": g3e["pin"], "head": g3e["head"], "deep": g3e["deep"]},
            "lower": {"pin": g3f["pin"], "deep": g3f["deep"]},
            "jamsil": {"ven": g3g["ven"], "pin": g3g["pin"], "head": g3g["head"], "deep": g3g["deep"]}})
        g3h, l3h = deep_page("?v=olpark&lot=alt0")
        ok("[G3] 우회 주차장 딥링크(?v=olpark&lot=alt0) → 우회 대상(alt0) 선택·카드 열림('공유')·해당 좌표 내비 3종 · 오류 0",
           g3h["ven"] == "olpark" and g3h["pin"] == "alt0" and g3h["open"] and "open" in g3h["cardCls"]
           and g3h["deep"] and g3h["deep"].get("lotId") == "alt0" and g3h["deep"].get("fallback") is False
           and g3h["altName"] and g3h["altName"] in g3h["head"] and "공유" in g3h["head"]
           and len(g3h["nav"]) == 3 and not g3h["errs"] and not g3h["modal"]
           and not l3h["console"] and not l3h["pageerror"],
           {"pin": g3h["pin"], "onPin": g3h["onPin"], "head": g3h["head"], "altName": g3h["altName"], "deep": g3h["deep"], "errs": g3h["errs"]})

        # ---- G4: PLAY_PUBLIC_RELEASE = true 목 시뮬레이션 — Android 일반 브라우저 / iOS / TWA 분기
        MOCK_STATE["public"] = True

        def play_stub(c, store):
            def h(r):
                store.append(r.request.url)
                r.fulfill(status=200, content_type="text/html; charset=utf-8", body="<h1 id='playstub'>Play Store Stub</h1>")
            c.route(re.compile(r"https://play\.google\.com/.*"), h)

        # Android 일반 브라우저 — 딥링크로 들어와도 Play 스토어로 직행
        ctx, logs = build_ctx(browser, 390, 844, "light")
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(1600)
        g4a = page.evaluate("() => ({ url: location.href, body: (document.body ? document.body.innerText : '').slice(0, 120), hasState: typeof state !== 'undefined' })")
        ok("[G4] PLAY_PUBLIC_RELEASE=true · Android 일반 브라우저(딥링크 ?v=olpark&lot=P2) → Play 스토어(" + PLAY_STORE + ") 직행 · 앱 화면 안 그림",
           store == [PLAY_STORE] and g4a["url"] == PLAY_STORE and "Play Store Stub" in g4a["body"]
           and g4a["hasState"] is False and not logs["pageerror"],
           {"store": store, "url": g4a["url"], "body": g4a["body"][:60], "pe": logs["pageerror"][:2]})
        page.screenshot(path=os.path.join(OUT, "g4_android_store.png"))
        ctx.close()

        # Android 일반 브라우저 — 딥링크 없는 첫 방문도 Play 스토어로
        ctx, logs = build_ctx(browser, 390, 844, "light")
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1400)
        g4a2 = page.evaluate("() => ({ url: location.href, hasState: typeof state !== 'undefined' })")
        ok("[G4] PLAY_PUBLIC_RELEASE=true · Android 일반 브라우저(일반 주소 /)도 Play 스토어로 이동 · 다운로드 우선 유도",
           store == [PLAY_STORE] and g4a2["url"] == PLAY_STORE and g4a2["hasState"] is False and not logs["pageerror"],
           {"store": store, "url": g4a2["url"], "pe": logs["pageerror"][:2]})
        ctx.close()

        # iOS — 앱이 없으므로 예외로 웹 화면 그대로: 해당 주차장 + 내비 3종
        ctx, logs = build_ctx(browser, 390, 844, "light", ua=IOS_UA)
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(2200)
        g4b = page.evaluate(DEEP_EVAL)
        ok("[G4] PLAY_PUBLIC_RELEASE=true · iOS(아이폰) → Play 스토어로 안 보내고 웹 화면 그대로 · 올림픽공원 P2 선택/강조 + 내비 3종 · 오류 0",
           store == [] and g4b["ver"] == "v6.6.23" and g4b["sw"] is True
           and g4b["route"] == "map" and g4b["ven"] == "olpark" and g4b["pin"] == "p2" and g4b["onPin"] == "p2"
           and g4b["open"] and "P2" in g4b["head"] and "공유" in g4b["head"]
           and nav_ok(g4b, 37.51485, 127.12955) and not g4b["modal"]
           and not g4b["errs"] and not logs["console"] and not logs["pageerror"],
           {"store": store, "route": g4b["route"], "ven": g4b["ven"], "pin": g4b["pin"], "head": g4b["head"],
            "nav": [x["app"] for x in g4b["nav"]], "errs": g4b["errs"], "ce": logs["console"][:2], "pe": logs["pageerror"][:2]})
        page.screenshot(path=os.path.join(OUT, "g4_ios_deeplink.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6623_ios_public_deeplink.png"))
        ctx.close()

        # iOS — 딥링크 없는 첫 방문도 웹 홈 그대로 (스토어 이동 0)
        ctx, logs = build_ctx(browser, 390, 844, "light", ua=IOS_UA)
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        g4b2 = page.evaluate("() => ({ ver: VERSION, route: state.route, store: 0, urls: location.href })")
        ok("[G4] PLAY_PUBLIC_RELEASE=true · iOS 일반 주소 → 웹 홈 그대로 · Play 스토어 이동 0 · 오류 0",
           store == [] and g4b2["ver"] == "v6.6.23" and g4b2["route"] == "home" and not logs["console"] and not logs["pageerror"],
           {"store": store, "route": g4b2["route"], "ce": logs["console"][:2]})
        ctx.close()

        # Android TWA(설치된 앱) — display-mode: standalone → 스토어로 보내지 않고 앱 안에서 해당 주차장 열기
        TWA_STANDALONE_INIT = ("try { const _mm = window.matchMedia.bind(window); window.matchMedia = function (q) { "
                               "return q.indexOf('display-mode: standalone') >= 0 ? { matches: true, media: q, addEventListener: function () {}, "
                               "removeEventListener: function () {}, addListener: function () {}, removeListener: function () {} } : _mm(q); }; } catch (e) {}")
        ctx, logs = build_ctx(browser, 390, 844, "light", ua=UA, extra_init=TWA_STANDALONE_INIT)
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(2200)
        g4c = page.evaluate(DEEP_EVAL)
        ok("[G4] PLAY_PUBLIC_RELEASE=true · Android TWA(display-mode: standalone) → 스토어로 안 보내고 앱 안에서 올림픽공원 P2 + 내비 3종 · 오류 0",
           store == [] and g4c["route"] == "map" and g4c["ven"] == "olpark" and g4c["pin"] == "p2"
           and g4c["onPin"] == "p2" and g4c["open"] and nav_ok(g4c, 37.51485, 127.12955)
           and not g4c["errs"] and not logs["console"] and not logs["pageerror"],
           {"store": store, "route": g4c["route"], "ven": g4c["ven"], "pin": g4c["pin"], "errs": g4c["errs"],
            "ce": logs["console"][:2], "pe": logs["pageerror"][:2]})
        ctx.close()

        # Android TWA(설치된 앱) — referrer android-app://com.juchagak.app → 스토어로 보내지 않고 앱 안에서 열기
        TWA_REF_INIT = ("try { Object.defineProperty(document, 'referrer', { configurable: true, get: function () { "
                        "return 'android-app://com.juchagak.app'; } }); } catch (e) {}")
        ctx, logs = build_ctx(browser, 390, 844, "light", ua=UA, extra_init=TWA_REF_INIT)
        store = []
        play_stub(ctx, store)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(2200)
        g4d = page.evaluate(DEEP_EVAL)
        g4d_ref = page.evaluate("() => document.referrer")
        ok("[G4] PLAY_PUBLIC_RELEASE=true · Android TWA(referrer android-app://com.juchagak.app) → 스토어로 안 보내고 올림픽공원 P2 + 내비 3종 · 오류 0",
           store == [] and g4d_ref == TWA_REF and g4d["route"] == "map" and g4d["ven"] == "olpark"
           and g4d["pin"] == "p2" and g4d["onPin"] == "p2" and g4d["open"] and nav_ok(g4d, 37.51485, 127.12955)
           and not g4d["errs"] and not logs["console"] and not logs["pageerror"],
           {"store": store, "ref": g4d_ref, "route": g4d["route"], "pin": g4d["pin"], "errs": g4d["errs"],
            "ce": logs["console"][:2], "pe": logs["pageerror"][:2]})
        ctx.close()

        # playPublicGate 단위 분기표 — 데스크톱(Android 아님)은 mock true에서도 리다이렉트되지 않아 페이지 안에서 직접 호출
        DESKTOP_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ctx, logs = build_ctx(browser, 390, 844, "light", ua=DESKTOP_UA)
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=olpark&lot=P2", wait_until="load")
        page.wait_for_timeout(1600)
        g4u = page.evaluate(r"""() => {
          const AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36';
          const mk = (o) => playPublicGate(Object.assign({ platform: 'Linux armv8l', maxTouch: 5, referrer: '', standalone: false }, o));
          return {
            sw: PLAY_PUBLIC_RELEASE, storeUrl: PLAY_STORE_URL, iosUrl: IOS_APP_STORE_URL,
            andBrowser: mk({ ua: AND }),
            andStandalone: mk({ ua: AND, standalone: true }),
            andTwaRef: mk({ ua: AND, referrer: 'android-app://com.juchagak.app' }),
            andOtherRef: mk({ ua: AND, referrer: 'https://example.com/' }),
            ios: mk({ ua: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1', platform: 'iPhone', maxTouch: 5 }),
            ipadDesktopUA: mk({ ua: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15', platform: 'MacIntel', maxTouch: 5 }),
            desktop: mk({ ua: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36', platform: 'Linux x86_64', maxTouch: 0 }),
            route: state.route, ven: state.venId, pin: state.mapPin, errs: (window.__errs || []).slice(0, 3)
          };
        }""")
        ok("[G4] playPublicGate 분기표: Android 일반 브라우저만 'store' · Android standalone/referrer(TWA) 'web' · iOS·iPadOS 'web' · 데스크톱 'web' · IOS_APP_STORE_URL 자리 '' · PLAY_STORE_URL 정확",
           g4u["sw"] is True and g4u["storeUrl"] == PLAY_STORE and g4u["iosUrl"] == ""
           and g4u["andBrowser"] == "store" and g4u["andStandalone"] == "web" and g4u["andTwaRef"] == "web"
           and g4u["andOtherRef"] == "store" and g4u["ios"] == "web" and g4u["ipadDesktopUA"] == "web"
           and g4u["desktop"] == "web" and g4u["route"] == "map" and g4u["ven"] == "olpark" and g4u["pin"] == "p2"
           and not g4u["errs"] and not logs["console"] and not logs["pageerror"],
           {k: g4u[k] for k in ("sw", "storeUrl", "iosUrl", "andBrowser", "andStandalone", "andTwaRef", "andOtherRef", "ios", "ipadDesktopUA", "desktop", "route", "pin")})
        ctx.close()
        MOCK_STATE["public"] = False

        # ---- G5: 공유 문구에 딥링크(?v=&lot=) 포함 + map.kakao.com 0건 + 실제 스위치 false에서 Android도 웹으로 열림
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)
        g5 = page.evaluate(r"""() => {
          const v = venue();
          const comp = buildCompanionShare(v);
          const baseShare = buildShareData(v, 'default');
          const detShare = buildShareData(v, 'detour');
          const jv = VENUES.find(x => x.id === 'jamsil');
          const bv = VENUES.find(x => x.id === 'bexco');
          const cand = sortedDetourCandidates(v).find(c => c.lotId && c.lotId !== 'p2') || null;
          let detURL = '', compDetURL = '', detPair = '';
          if (cand) {
            setActiveDetour(v, cand);
            detURL = buildShareData(v, 'detour').url;
            compDetURL = buildCompanionShare(v).url;
            detPair = cand.lotLabel || cand.lotId || '';
            clearActiveDetour(v);
          }
          return {
            sw: PLAY_PUBLIC_RELEASE,
            realGate: playPublicGate({ ua: navigator.userAgent, platform: 'Linux armv8l', maxTouch: 5, referrer: '', standalone: false }),
            comp: comp.text, compUrl: comp.url, base: baseShare.text, baseUrl: baseShare.url, det: detShare.text,
            shared: shareUrlOf(v), jamsil: deepLinkUrlOf(jv, baseEntryPlan(jv)), bexco: deepLinkUrlOf(bv, baseEntryPlan(bv)),
            candLot: cand ? (cand.lotLabel || '') : '', candId: cand ? (cand.lotId || '') : '',
            detURL: detURL, compDetURL: compDetURL, hasCand: !!cand,
            errs: (window.__errs || []).slice(0, 3)
          };
        }""")
        comp_line = SHARE_INTRO + "\n" + SHARE_LINK
        ok("[G5] 공유 문구(동행자 '만날 시간 공유'·기본 공유): 소개 한 줄 바로 아래 '👉 https://davidok7.github.io/juchagak/?v=olpark&lot=P2' 하나 · http 1개 · 👉 1개 · map.kakao.com 0건",
           g5["sw"] is False and g5["realGate"] == "web"
           and comp_line in g5["comp"] and "?v=olpark&lot=P2" in g5["comp"] and g5["compUrl"] == DEEPLINK_BASE
           and comp_line in g5["base"] and "?v=olpark&lot=P2" in g5["base"] and g5["baseUrl"] == DEEPLINK_BASE
           and g5["comp"].count("http") == 1 and g5["comp"].count("👉") == 1
           and g5["base"].count("http") == 1 and g5["base"].count("👉") == 1
           and "map.kakao.com" not in g5["comp"] and "map.kakao.com" not in g5["base"]
           and "map.kakao.com" not in g5["det"] and "?v=olpark&lot=" in g5["det"] and g5["det"].count("http") == 1
           and g5["shared"] == DEEPLINK_BASE
           and g5["jamsil"] == "https://davidok7.github.io/juchagak/?v=jamsil&lot=%EC%A0%9C2%EC%A3%BC%EC%B0%A8%EC%9E%A5"
           and g5["bexco"] == "https://davidok7.github.io/juchagak/?v=bexco&lot=%EC%A0%9C1%EC%A0%84%EC%8B%9C%EC%9E%A5"
           and (not g5["hasCand"] or (g5["detURL"].startswith("https://davidok7.github.io/juchagak/?v=olpark&lot=")
                                      and g5["detURL"] == g5["compDetURL"]
                                      and ("&lot=" + urllib.parse.quote(g5["candLot"]) in g5["detURL"] or "&lot=" + urllib.parse.quote(g5["candId"]) in g5["detURL"])))
           and not g5["errs"] and not logs["console"] and not logs["pageerror"],
           {"compTail": g5["comp"][-120:], "baseTail": g5["base"][-120:], "detTail": g5["det"][-120:],
            "jamsil": g5["jamsil"], "bexco": g5["bexco"], "hasCand": g5["hasCand"], "cand": g5["candLot"],
            "detURL": g5["detURL"], "compDetURL": g5["compDetURL"], "errs": g5["errs"]})
        page.screenshot(path=os.path.join(OUT, "g5_share_ready.png"))
        ctx.close()

        # ---- G5b: 보낸 딥링크(jamsil 제2주차장)를 그대로 열면 같은 주차장이 선택됨 (왕복)
        ctx, logs = build_ctx(browser, 390, 844, "light")
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base + "?v=jamsil&lot=%EC%A0%9C2%EC%A3%BC%EC%B0%A8%EC%9E%A5", wait_until="load")
        page.wait_for_timeout(2000)
        g5b = page.evaluate(DEEP_EVAL)
        ok("[G5] 딥링크 왕복: 공유 링크로 만든 ?v=jamsil&lot=제2주차장 → 잠실 제2주차장(p2) 선택(.mp.on)·'공유' 태그·내비 3종 · 오류 0",
           g5b["ven"] == "jamsil" and g5b["pin"] == "p2" and g5b["onPin"] == "p2" and g5b["open"]
           and g5b["deep"].get("lotLabel") == "제2주차장" and "부설주차장" in g5b["head"] and "공유" in g5b["head"]
           and g5b["deep"].get("fallback") is False and nav_ok(g5b, 37.51100, 127.07280)
           and not g5b["modal"] and not g5b["errs"] and not logs["console"] and not logs["pageerror"],
           {"ven": g5b["ven"], "pin": g5b["pin"], "head": g5b["head"], "deep": g5b["deep"], "errs": g5b["errs"]})
        ctx.close()

        # ======================================================== H. v6.6.23 글래스모피즘 · 마이크로 인터랙션
        def _contrast(fg, bg):
            def _lin(v):
                v = v / 255.0
                return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            m1 = [float(x) for x in re.findall(r"[\d.]+", fg or "")][:3] or [0, 0, 0]
            m2 = [float(x) for x in re.findall(r"[\d.]+", bg or "")][:3] or [255, 255, 255]
            l1 = 0.2126 * _lin(m1[0]) + 0.7152 * _lin(m1[1]) + 0.0722 * _lin(m1[2])
            l2 = 0.2126 * _lin(m2[0]) + 0.7152 * _lin(m2[1]) + 0.0722 * _lin(m2[2])
            return round((max(l1, l2) + 0.05) / (min(l1, l2) + 0.05), 2)

        sup_idx = css.find("@supports ((-webkit-backdrop-filter: blur(2px)) or (backdrop-filter: blur(2px)))")
        ok("v6.6.23 정적 CSS: 반투명 유리는 @supports(backdrop-filter) 안에서만(미지원 시 기존 불투명 배경 폴백) · 스크롤 헤더 .bar.is-scrolled · 탭 인디케이터 .tabInd · 닫힘 .closing · riseIn/tabPop/livePulse/dotPulse · 카드 sheen(::before)",
           sup_idx > 0
           and sup_idx < css.find("background:rgba(245,247,249,.66)")
           and sup_idx < css.find("background:rgba(255,255,255,.68)")
           and sup_idx < css.find("background:rgba(255,255,255,.86)")
           and ".bar.is-scrolled{" in css and ".bar.is-scrolled::after{" in css
           and ".tabInd{" in css and "transform:translateX(calc(var(--tabi, 0) * 100%))" in css
           and "backdrop-filter:blur(14px) saturate(140%)" in css and "backdrop-filter:blur(18px) saturate(150%)" in css
           and ".sheetWrap.closing .sheet" in css and ".menuWrap.closing .menuPanel" in css and ".modalWrap.closing .modalBox" in css
           and "@keyframes riseIn{" in css and "@keyframes tabPop{" in css
           and "@keyframes livePulse{" in css and "@keyframes dotPulse{" in css
           and ".jamNowCard::before{" in css and ".proCard::before{" in css and ".quickNav::before{" in css and ".heroCard::before{" in css
           and "@media (prefers-reduced-motion:reduce)" in css
           and "radial-gradient(120% 62% at 4% -10%, rgba(15,181,166,.18)" in css
           and "radial-gradient(120% 62% at 4% -10%, rgba(37,205,188,.18)" in css,
           {"sup": sup_idx, "scrolled": ".bar.is-scrolled{" in css, "tabInd": ".tabInd{" in css,
            "supportsBeforeGlass": sup_idx > 0 and sup_idx < css.find("background:rgba(245,247,249,.66)")})
        ok("v6.6.23 정적 HTML·JS: 탭 인디케이터 #tabInd(aria-hidden) · 헤더 스크롤 동기화(syncBarScroll·passive scroll) · 탭 --tabi 갱신 · 스태거는 라우트 진입(dir)에만 · 닫힘 .closing 뒤 hidden · 기존 닫기 히스토리(docIdx·history.go) 유지",
           '<i class="tabInd" id="tabInd" aria-hidden="true"></i>' in idx
           and "function syncBarScroll()" in appjs and "viewScrollEl.addEventListener('scroll', syncBarScroll, { passive: true })" in appjs
           and "tabbarEl.style.setProperty('--tabi', String(tabActive))" in appjs
           and "if (dir) {" in appjs and "view.classList.add('v-enter')" in appjs
           and "modalHideT = setTimeout(" in appjs and "wrap.classList.add('closing')" in appjs
           and "const PLAY_PUBLIC_RELEASE = false;" in appjs
           and "function closeExitAndLeave()" in appjs and "history.go(-steps)" in appjs,
           {"tabInd": "tabInd" in idx, "sync": "function syncBarScroll()" in appjs,
            "closeTimers": ("modalHideT = setTimeout(" in appjs and "wrap.classList.add('closing')" in appjs)})
        ok("v6.6.23 정적: v6.6.21 캐시 토큰 잔재 없음(파일 토큰 + app.js VERSION·PRODID — 주석 이력은 제외 · test/ 초대 페이지는 이번 범위 밖이라 손대지 않음)",
           not any("6.6.21" in read(f) for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "index.html"))
           and "const VERSION = 'v6.6.21'" not in appjs and "PRODID:-//juchagak//v6.6.21//KO" not in appjs,
           {"left": [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "index.html") if "6.6.21" in read(f)],
            "appVer": "const VERSION = 'v6.6.21'" in appjs, "prodId": "PRODID:-//juchagak//v6.6.21//KO" in appjs})

        def _alpha(c):
            m = [float(x) for x in re.findall(r"[\d.]+", c or "")][:4]
            return round(m[3], 3) if len(m) >= 4 else 1.0

        # ---- H1~H9: 라이트 390×844 홈·시트·모달
        ctxg, logsg = build_ctx(browser, 390, 844, "light")
        pgg = ctxg.new_page()
        wire(pgg, logsg)
        pgg.goto(base, wait_until="load")
        pgg.wait_for_timeout(1900)
        dismiss_modal(pgg)
        pgg.wait_for_timeout(2600)
        dismiss_modal(pgg)
        pgg.wait_for_timeout(350)
        g = pgg.evaluate("""() => {
          const cs = (s, p) => { const e = document.querySelector(s); return e ? getComputedStyle(e, p || null) : null; };
          const bar = cs('.bar'), tabbar = cs('#tabbar'), ind = cs('#tabInd');
          const jamB = cs('.jamNowCard', '::before'), proB = cs('.proCard', '::before'), qnB = cs('.quickNav', '::before'), heroB = cs('.heroCard', '::before');
          const barAfter = cs('.bar', '::after');
          const tb = document.querySelector('#tabbar').getBoundingClientRect();
          const ib = document.querySelector('#tabInd').getBoundingClientRect();
          return {
            ver: VERSION,
            appBgImg: cs('.app').backgroundImage,
            barBg: bar.backgroundColor, barBlur: bar.backdropFilter || bar.webkitBackdropFilter, barShadow: bar.boxShadow,
            barScrolled: document.querySelector('.bar').classList.contains('is-scrolled'),
            barAfterImg: barAfter.backgroundImage, barAfterOp: +parseFloat(barAfter.opacity).toFixed(2),
            tabBg: tabbar.backgroundColor, tabBlur: tabbar.backdropFilter, tabRadius: tabbar.borderTopLeftRadius,
            tabMarginL: tabbar.marginLeft, tabShadow: tabbar.boxShadow, tabOverflow: tabbar.overflow, tabDisplay: tabbar.display,
            tabInd: !!document.querySelector('#tabInd'), indW: +ib.width.toFixed(1), indH: +ib.height.toFixed(1), indX: +ib.x.toFixed(1),
            indTransform: ind.transform, indTransition: ind.transitionProperty, indDur: ind.transitionDuration,
            tabW: +tb.width.toFixed(1), tabX: +tb.x.toFixed(1), tabR: +tb.right.toFixed(1), tabB: +tb.bottom.toFixed(1), vh: innerHeight,
            tabOnColor: cs('.tab.on').color, tabOnIcon: cs('.tab.on svg').color,
            jamBeforeBg: jamB.backgroundImage, jamBeforeShadow: jamB.boxShadow,
            proBeforeBg: proB.backgroundImage, proBeforeShadow: proB.boxShadow,
            qnBeforeBg: qnB.backgroundImage, heroBeforeBg: heroB.backgroundImage,
            tabi: document.querySelector('#tabbar').style.getPropertyValue('--tabi'),
            errs: (window.__errs || []).slice(0, 3)
          };
        }""")
        ok("[H1] 배경 메시(라이트): .app 에 민트 18%·아이스블루 12%·소프트네이비 9% radial-gradient — 흰 배경에서도 유리 질감이 보이도록(본문 대비 유지)",
           g["ver"] == "v6.6.23" and "radial-gradient" in g["appBgImg"]
           and "rgba(15, 181, 166, 0.18)" in g["appBgImg"] and "rgba(47, 107, 255, 0.12)" in g["appBgImg"]
           and "rgba(15, 27, 45, 0.09)" in g["appBgImg"], {"bg": g["appBgImg"][:200]})
        ok("[H2] 헤더 유리: blur(14px) saturate(140%) · rgba(245,247,249,.66) · 상단 inset 하이라이트 · 스크롤 전 is-scrolled=false · 하단 1px 그라데이션 라인",
           "blur(14px) saturate(1.4)" in g["barBlur"] and _alpha(g["barBg"]) == 0.66 and "inset" in g["barShadow"]
           and g["barScrolled"] is False and "linear-gradient" in g["barAfterImg"] and g["barAfterOp"] < 1,
           {k: g[k] for k in ("barBg", "barBlur", "barScrolled", "barAfterOp")})
        ok("[H3] 하단 4탭 플로팅 유리(라이트): margin 10px·radius 22px·blur(18px) saturate(150%)·알파 .68·안쪽 inset 하이라이트·그림자 · 화면 밖으로 안 넘침",
           "blur(18px) saturate(1.5)" in g["tabBlur"] and _alpha(g["tabBg"]) == 0.68
           and g["tabRadius"] == "22px" and g["tabMarginL"] == "10px" and "inset" in g["tabShadow"]
           and g["tabX"] >= 0 and g["tabR"] <= 390.5 and g["tabB"] <= g["vh"] + 0.5 and g["tabOverflow"] == "visible",
           {k: g[k] for k in ("tabBg", "tabBlur", "tabRadius", "tabMarginL", "tabX", "tabR", "tabB")})
        _tab_ratio = _contrast(g["tabOnColor"], "rgb(212, 241, 237)")
        ok(f"[H4] 탭 인디케이터: #tabInd 존재 · 폭=(탭바-12)/4({g['indW']}px) · 홈 위치 --tabi=0 · transform .34s · 활성 탭 글자 #06746B 대비 {_tab_ratio}:1(≥4.5) · 아이콘은 브랜드 민트",
           g["tabInd"] and abs(g["indW"] - (g["tabW"] - 12) / 4) <= 1.5 and g["tabi"] == "0"
           and "matrix" in g["indTransform"] and "transform" in g["indTransition"] and g["indDur"].startswith("0.34s")
           and g["tabOnColor"] == "rgb(6, 116, 107)" and g["tabOnIcon"] == "rgb(15, 181, 166)" and _tab_ratio >= 4.5,
           {k: g[k] for k in ("indW", "indX", "indH", "indTransform", "indTransition", "indDur", "tabi", "tabOnColor", "tabOnIcon")})
        ok("[H5] 핵심 카드 sheen: 막힘 제보 카드 ::before(민트 radial+상단 하이라이트+inset, 기존 진한 네이비 그라데이션은 그대로) · PRO 카드 ::before · 내비 바로 연결 ::before · heroCard ::before",
           "radial-gradient" in g["jamBeforeBg"] and "linear-gradient" in g["jamBeforeBg"] and "inset" in g["jamBeforeShadow"]
           and "radial-gradient" in g["proBeforeBg"] and "inset" in g["proBeforeShadow"]
           and "radial-gradient" in g["qnBeforeBg"] and "linear-gradient" in g["heroBeforeBg"],
           {"jam": g["jamBeforeBg"][:90], "pro": g["proBeforeBg"][:90], "qn": g["qnBeforeBg"][:90]})
        stg = pgg.evaluate("""() => { const v = document.querySelector('#view');
            render(null); const afterRe = v.classList.contains('v-enter');
            render('fade');
            const afterNav = v.classList.contains('v-enter');
            const iHero = (document.querySelector('.heroCard') || { style: { getPropertyValue: () => '' } }).style.getPropertyValue('--i');
            const iList = (document.querySelector('.listCard') || { style: { getPropertyValue: () => '' } }).style.getPropertyValue('--i');
            const anim = getComputedStyle(document.querySelector('.heroCard')).animationName;
            render(null);
            return { afterRe, afterNav, iHero, iList, anim, afterClean: v.classList.contains('v-enter') }; }""")
        ok("[H6] 스태거 등장: 같은 화면 재렌더(render(null))에는 v-enter 없음(깜빡임 0) · 라우트 진입(render('fade'))에만 v-enter + 카드 --i(0,3/4) · riseIn .24s",
           stg["afterRe"] is False and stg["afterNav"] is True and stg["iHero"] == "0" and stg["iList"] in ("3", "4")
           and stg["anim"] == "riseIn" and stg["afterClean"] is False, stg)
        # 탭 전환: --tabi 1 · 인디케이터 이동 transform (지도 탭은 mapmode 에서 탭바를 숨겨 확인 불가 → 우회·카페 탭으로 확인)
        pgg.click('#tabbar [data-tab="alts"]')
        pgg.wait_for_timeout(110)
        tmove = pgg.evaluate("""() => { const tb = document.querySelector('#tabbar'), ind = document.querySelector('#tabInd');
            const m = getComputedStyle(ind).transform.match(/matrix\\(([^)]+)\\)/);
            const tx = m ? +m[1].split(',')[4] : null;
            return { tabi: tb.style.getPropertyValue('--tabi'), tx: tx != null ? +tx.toFixed(1) : null, w: +ind.getBoundingClientRect().width.toFixed(1), route: state.route, hash: location.hash, tabDisplay: getComputedStyle(tb).display }; }""")
        pgg.wait_for_timeout(420)
        tmove_end = pgg.evaluate("""() => { const m = getComputedStyle(document.querySelector('#tabInd')).transform.match(/matrix\\(([^)]+)\\)/);
            return { tx: m ? +(+m[1].split(',')[4]).toFixed(1) : null, tabi: document.querySelector('#tabbar').style.getPropertyValue('--tabi') }; }""")
        ok("[H4b] 탭 전환(홈→우회·카페 = 3번째 탭): --tabi 0→2 · 인디케이터가 2칸(폭만큼) 부드럽게 이동 · #/alts 진입 · 탭바 표시 유지",
           tmove["tabi"] == "2" and tmove["route"] == "alts" and tmove_end["tabi"] == "2"
           and tmove_end["tx"] is not None and abs(tmove_end["tx"] - 2 * tmove["w"]) <= 1.5
           and tmove["tx"] is not None and tmove["tx"] <= 2 * tmove["w"] + 1 and tmove["tabDisplay"] == "grid",
           {"mid": tmove, "end": tmove_end})
        # 홈으로 돌아가 #view 스크롤
        pgg.click('#tabbar [data-tab="home"]')
        pgg.wait_for_timeout(800)
        dismiss_modal(pgg)
        pgg.wait_for_timeout(250)
        pgg.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = 420; }")
        pgg.wait_for_timeout(500)
        sc = pgg.evaluate("""() => { const b = document.querySelector('.bar'); const s = getComputedStyle(b);
            return { cls: b.classList.contains('is-scrolled'), bg: s.backgroundColor, shadow: s.boxShadow,
                     afterOp: +parseFloat(getComputedStyle(b, '::after').opacity).toFixed(2) }; }""")
        ok("[H7] 스크롤 상태(.is-scrolled): scrollTop 420 → 헤더 알파 .66→.86(더 진한 유리) · 아래 그림자 등장 · 하단 라인 진해짐 · 맨 위로 되돌리면 해제",
           sc["cls"] and _alpha(sc["bg"]) == 0.86 and sc["shadow"] not in ("none", "") and sc["afterOp"] > g["barAfterOp"],
           sc)
        pgg.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = 0; }")
        pgg.wait_for_timeout(450)
        sc0 = pgg.evaluate("() => document.querySelector('.bar').classList.contains('is-scrolled')")
        ok("[H7b] 맨 위로 되돌리면 .is-scrolled 해제(스크롤 전 유리로 복귀)", sc0 is False, sc0)
        # 정보 시트 유리 + 닫힘 슬라이드
        pgg.click("#infoBtn")
        pgg.wait_for_timeout(500)
        sh = pgg.evaluate("""() => { const cs = (s, p) => getComputedStyle(document.querySelector(s), p || null);
            const sheet = cs('#sheetWrap .sheet'), back = cs('#sheetWrap .sheetBack');
            return { open: !document.querySelector('#sheetWrap').hidden, bg: sheet.backgroundColor, blur: sheet.backdropFilter,
              shadow: sheet.boxShadow, anim: sheet.animationName, backBg: back.backgroundColor, backBlur: back.backdropFilter,
              grabBg: cs('#sheetWrap .grab').backgroundImage,
              headLine: cs('#sheetWrap .sheetHead', '::after').backgroundImage }; }""")
        ok("[H8] 정보 시트 유리: 패널 rgba(255,255,255,.93)+blur(22px) saturate(150%)+inset 하이라이트 · 백드롭 blur(10px) · 핸들 그라데이션 · 헤더 1px 라인",
           sh["open"] and _alpha(sh["bg"]) == 0.93 and "blur(22px) saturate(1.5)" in sh["blur"] and "inset" in sh["shadow"]
           and "blur(10px)" in sh["backBlur"] and "linear-gradient" in sh["grabBg"] and "linear-gradient" in sh["headLine"],
           {k: sh[k] for k in ("open", "bg", "blur", "backBg", "backBlur", "anim")})
        pgg.evaluate("() => document.querySelector('#sheetWrap [data-close]').click()")
        pgg.wait_for_timeout(60)
        cls1 = pgg.evaluate("() => ({ hidden: document.querySelector('#sheetWrap').hidden, closing: document.querySelector('#sheetWrap').classList.contains('closing') })")
        pgg.wait_for_timeout(340)
        cls2 = pgg.evaluate("() => ({ hidden: document.querySelector('#sheetWrap').hidden, closing: document.querySelector('#sheetWrap').classList.contains('closing'), route: state.route, hash: location.hash, modal: !!document.querySelector('#modalWrap') })")
        ok("[H9] 시트 닫힘: 클릭 60ms 뒤 .closing(슬라이드+페이드 진행 중) → 400ms 뒤 hidden·.closing 제거 · 홈·라우트 유지 · 확인 모달 안 뜸",
           (not cls1["hidden"]) and cls1["closing"] and cls2["hidden"] and (not cls2["closing"])
           and cls2["route"] == "home" and cls2["hash"] == "#/home" and (not cls2["modal"]),
           {"mid": cls1, "end": cls2})
        # ≡ 메뉴 유리 + 닫힘
        pgg.click("#menuBtn")
        pgg.wait_for_timeout(500)
        mn = pgg.evaluate("""() => { const p = getComputedStyle(document.querySelector('#menuWrap .menuPanel'));
            return { open: !document.querySelector('#menuWrap').hidden, bg: p.backgroundColor, blur: p.backdropFilter,
                     anim: p.animationName, backBlur: getComputedStyle(document.querySelector('#menuWrap .menuBack')).backdropFilter }; }""")
        ok("[H9b] ≡ 메뉴 시트 유리: 패널 rgba(255,255,255,.93)+blur(22px) · 백드롭 blur(10px) · sheetIn 애니메이션",
           mn["open"] and _alpha(mn["bg"]) == 0.93 and "blur(22px)" in mn["blur"] and "blur(10px)" in mn["backBlur"] and mn["anim"] == "sheetIn", mn)
        pgg.evaluate("() => document.querySelector('#menuWrap [data-mnclose]').click()")
        pgg.wait_for_timeout(80)
        mn1 = pgg.evaluate("() => ({ hidden: document.querySelector('#menuWrap').hidden, closing: document.querySelector('#menuWrap').classList.contains('closing') })")
        pgg.wait_for_timeout(340)
        mn2 = pgg.evaluate("() => ({ hidden: document.querySelector('#menuWrap').hidden, closing: document.querySelector('#menuWrap').classList.contains('closing') })")
        ok("[H9c] 메뉴 닫힘: 클릭 80ms 뒤 .closing → 420ms 뒤 hidden·.closing 제거",
           (not mn1["hidden"]) and mn1["closing"] and mn2["hidden"] and (not mn2["closing"]), {"mid": mn1, "end": mn2})
        # PRO 모달 유리 + 닫힘
        pgg.evaluate("() => { const pc = document.querySelector('.proCard'); if (pc) pc.scrollIntoView({ block: 'center' }); }")
        pgg.wait_for_timeout(300)
        pgg.click(".proCta")
        pgg.wait_for_timeout(500)
        md = pgg.evaluate("""() => { const box = document.querySelector('#modalWrap .modalBox'); if (!box) return { open: false };
            const s = getComputedStyle(box), b = getComputedStyle(document.querySelector('#modalWrap .modalBack'));
            return { open: true, bg: s.backgroundColor, blur: s.backdropFilter, shadow: s.boxShadow, anim: s.animationName, backBlur: b.backdropFilter }; }""")
        ok("[H8b] PRO 모달 유리: modalBox rgba(255,255,255,.95)+blur(20px) saturate(150%)+inset · 백드롭 blur(10px) · modalIn",
           md.get("open") and _alpha(md.get("bg")) == 0.95 and "blur(20px) saturate(1.5)" in md.get("blur", "")
           and "inset" in md.get("shadow", "") and "blur(10px)" in md.get("backBlur", "") and md.get("anim") == "modalIn", md)
        pgg.evaluate("() => document.querySelector('#modalWrap [data-mclose]').click()")
        pgg.wait_for_timeout(60)
        md1 = pgg.evaluate("() => { const w = document.querySelector('#modalWrap'); return { exists: !!w, closing: !!(w && w.classList.contains('closing')) }; }")
        pgg.wait_for_timeout(300)
        md2 = pgg.evaluate("() => ({ exists: !!document.querySelector('#modalWrap'), route: state.route, hash: location.hash, bodyOverflow: document.body.style.overflow })")
        ok("[H9d] 모달 닫힘: 클릭 60ms 뒤 .closing(modalOut 진행) → 360ms 뒤 DOM 제거 · 홈·라우트 유지 · body 스크롤 잠금 해제",
           md1["exists"] and md1["closing"] and (not md2["exists"]) and md2["route"] == "home" and md2["hash"] == "#/home" and md2["bodyOverflow"] == "",
           {"mid": md1, "end": md2})
        ok("[H14] 콘솔 오류 0 · 페이지 예외 0 · 4xx/5xx 0 · 앱 오류 0 (라이트 홈·시트·메뉴·모달·탭·스크롤)",
           not logsg["console"] and not logsg["pageerror"] and not logsg["bad"] and not g["errs"] and not pgg.evaluate("() => (window.__errs || []).length"),
           {"console": logsg["console"][:3], "pageerror": logsg["pageerror"][:2], "bad": logsg["bad"][:3]})
        console_errors.extend([f"[H] {e}" for e in logsg["console"]])
        page_errors.extend(logsg["pageerror"])
        ctxg.close()

        # ---- H10: 지도 유리(라이트)
        ctxm, logsm = build_ctx(browser, 390, 844, "light")
        pgm = ctxm.new_page()
        wire(pgm, logsm)
        pgm.goto(base + "?v=olpark&lot=P2", wait_until="load")
        pgm.wait_for_timeout(2400)
        mp = pgm.evaluate("""() => { const cs = (s) => getComputedStyle(document.querySelector(s));
            return { ver: VERSION, titleBg: cs('.mfTitle').backgroundColor, titleBlur: cs('.mfTitle').backdropFilter, btnBlur: cs('.mfBtn').backdropFilter,
              flBg: cs('.mapPage .mapTop .filter:not(.on)').backgroundColor, flBlur: cs('.mapPage .mapTop .filter:not(.on)').backdropFilter,
              pinBg: cs('.mapPage .pinCard').backgroundColor, pinBlur: cs('.mapPage .pinCard').backdropFilter, pinShadow: cs('.mapPage .pinCard').boxShadow,
              zcBg: cs('.zoomCtl').backgroundColor, zcBlur: cs('.zoomCtl').backdropFilter, zcBtnBg: cs('.zoomCtl button').backgroundColor,
              lgBg: cs('.mapPage .legendBar').backgroundColor, lgBlur: cs('.mapPage .legendBar').backdropFilter,
              tabDisplay: cs('#tabbar').display, errs: (window.__errs || []).slice(0, 3) }; }""")
        ok("[H10] 지도 유리(라이트): 거점 선택 .mfTitle rgba(255,255,255,.78)+blur(16px) · 필터 .76+blur(12px) · 핀 카드 rgba(255,255,255,.86)+blur(20px)+inset ring · 확대·범례 .76+blur(14px)",
           mp["ver"] == "v6.6.23" and _alpha(mp["titleBg"]) == 0.78 and "blur(16px)" in mp["titleBlur"] and "blur(16px)" in mp["btnBlur"]
           and _alpha(mp["flBg"]) == 0.76 and "blur(12px)" in mp["flBlur"]
           and _alpha(mp["pinBg"]) == 0.86 and "blur(20px)" in mp["pinBlur"] and "inset" in mp["pinShadow"]
           and _alpha(mp["zcBg"]) == 0.76 and "blur(14px)" in mp["zcBlur"] and mp["zcBtnBg"] == "rgba(0, 0, 0, 0)"
           and _alpha(mp["lgBg"]) == 0.76 and "blur(14px)" in mp["lgBlur"] and mp["tabDisplay"] == "none",
           {k: mp[k] for k in ("titleBg", "titleBlur", "flBg", "flBlur", "pinBg", "pinBlur", "zcBg", "zcBlur", "lgBg", "lgBlur")})
        ok("[H10b] 지도 화면 콘솔 오류 0 · 예외 0 · 4xx/5xx 0 · 앱 오류 0",
           not logsm["console"] and not logsm["pageerror"] and not logsm["bad"] and not mp["errs"],
           {"console": logsm["console"][:3], "pageerror": logsm["pageerror"][:2], "bad": logsm["bad"][:3]})
        pgm.screenshot(path=os.path.join(DOWN, "juchagak_v6623_map.png"))
        os.makedirs(os.path.join(DOWN, "qa_glass_20261221"), exist_ok=True)
        pgm.screenshot(path=os.path.join(DOWN, "qa_glass_20261221", "juchagak_after_map.png"))
        pgm.screenshot(path=os.path.join(OUT, "h10_map_glass.png"))
        console_errors.extend([f"[H10] {e}" for e in logsm["console"]])
        page_errors.extend(logsm["pageerror"])
        ctxm.close()

        # ---- H11: prefers-reduced-motion
        ctxr = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                   user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", reduced_motion="reduce")
        ctxr.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); localStorage.setItem('juchagak.theme.v1', '\"light\"'); } catch (e) {}")
        ctxr.route(re.compile(r".*/api/live$"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE)))
        ctxr.route(re.compile(r".*/api/weather(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctxr.route(re.compile(r".*/api/promo(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctxr.route(re.compile(r".*/api/anon(\?.*)?$"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
        ctxr.route(re.compile(r"https://api\.open-meteo\.com/.*"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
        ctxr.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"), lambda r: r.fulfill(status=200, content_type="application/json", body='[{"parking_sum":812}]'))
        ctxr.route(re.compile(r"https://juchagak-seoul-proxy-.*"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctxr.route(re.compile(r"https://raw\.githubusercontent\.com/.*"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctxr.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"), lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
        pr = ctxr.new_page()
        pr.goto(base, wait_until="load")
        pr.wait_for_timeout(1900)
        dismiss_modal(pr)
        pr.wait_for_timeout(2600)
        dismiss_modal(pr)
        pr.wait_for_timeout(350)
        rm = pr.evaluate("""() => { const cs = (s, p) => getComputedStyle(document.querySelector(s), p || null);
            return { reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
              heroAnim: cs('.heroCard').animationName, heroDur: cs('.heroCard').animationDuration,
              tabAnim: cs('.tab svg').animationName, tabTrans: cs('.tab').transitionDuration,
              indTrans: cs('.tabInd').transitionDuration,
              jamAnim: cs('.jamLive i').animationName, lvlAnim: cs('.lvlBadge i').animationName }; }""")
        pr.evaluate("() => document.querySelector('#infoBtn').click()")
        pr.wait_for_timeout(150)
        pr.evaluate("() => document.querySelector('#sheetWrap [data-close]').click()")
        pr.wait_for_timeout(60)
        rm2 = pr.evaluate("() => ({ closing: document.querySelector('#sheetWrap').classList.contains('closing'), hidden: document.querySelector('#sheetWrap').hidden })")
        ok("[H11] prefers-reduced-motion:reduce — 스태거(riseIn)·탭 팝(tabPop)·라이브 펄스·전환 모두 꺼짐 · 시트는 닫힘 애니메이션(.closing) 없이 즉시 hidden",
           rm["reduced"] and rm["heroAnim"] == "none" and rm["tabAnim"] == "none"
           and all(x.strip() == "0s" for x in rm["tabTrans"].split(",")) and all(x.strip() == "0s" for x in rm["indTrans"].split(","))
           and rm["jamAnim"] == "none" and rm["lvlAnim"] == "none"
           and (not rm2["closing"]) and rm2["hidden"],
           {"rm": rm, "close": rm2})
        ctxr.close()

        # ---- H12: 360 폭 넘침·탭바 배치
        ctxs, logss = build_ctx(browser, 360, 800, "light")
        ps = ctxs.new_page()
        wire(ps, logss)
        ps.goto(base, wait_until="load")
        ps.wait_for_timeout(1900)
        dismiss_modal(ps)
        ps.wait_for_timeout(2600)
        dismiss_modal(ps)
        ps.wait_for_timeout(300)
        s360 = ps.evaluate("""() => { const tb = document.querySelector('#tabbar').getBoundingClientRect();
            const ind = document.querySelector('#tabInd').getBoundingClientRect();
            const jam = document.querySelector('.jamMeta').getBoundingClientRect();
            return { ovX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              tabX: +tb.x.toFixed(1), tabR: +tb.right.toFixed(1), tabW: +tb.width.toFixed(1), indW: +ind.width.toFixed(1),
              jamB: +jam.bottom.toFixed(1), tabTop: +tb.top.toFixed(1), vw: innerWidth, errs: (window.__errs || []).slice(0, 3) }; }""")
        ok("[H12] 360×800: 가로 넘침 0 · 플로팅 탭바가 화면 안(x≥0, right≤360) · 인디케이터 폭=(탭바-12)/4 · 오류 0",
           s360["ovX"] <= 0 and s360["tabX"] >= 0 and s360["tabR"] <= 360.5 and abs(s360["indW"] - (s360["tabW"] - 12) / 4) <= 1.5
           and not s360["errs"], s360)
        ps.screenshot(path=os.path.join(OUT, "h12_360_home.png"))
        console_errors.extend([f"[H12] {e}" for e in logss["console"]])
        page_errors.extend(logss["pageerror"])
        ctxs.close()

        # ---- H13: 밤 테마 유리
        ctxd, logsd = build_ctx(browser, 390, 844, "dark")
        pd = ctxd.new_page()
        wire(pd, logsd)
        pd.goto(base, wait_until="load")
        pd.wait_for_timeout(1900)
        dismiss_modal(pd)
        pd.wait_for_timeout(2600)
        dismiss_modal(pd)
        pd.wait_for_timeout(300)
        dk = pd.evaluate("""() => { const cs = (s) => getComputedStyle(document.querySelector(s));
            return { theme: document.documentElement.getAttribute('data-theme'),
              appBg: cs('.app').backgroundImage, barBg: cs('.bar').backgroundColor, barBlur: cs('.bar').backdropFilter,
              tabBg: cs('#tabbar').backgroundColor, tabBlur: cs('#tabbar').backdropFilter, tabOnColor: cs('.tab.on').color,
              indBg: cs('#tabInd').backgroundImage, jamBg: cs('.jamNowCard').backgroundColor, jamImg: cs('.jamNowCard').backgroundImage,
              errs: (window.__errs || []).slice(0, 3) }; }""")
        pd.click("#infoBtn")
        pd.wait_for_timeout(500)
        dks = pd.evaluate("""() => { const s = getComputedStyle(document.querySelector('#sheetWrap .sheet'));
            return { bg: s.backgroundColor, blur: s.backdropFilter, back: getComputedStyle(document.querySelector('#sheetWrap .sheetBack')).backgroundColor }; }""")
        ok("[H13] 밤 테마 유리: 어두운 메시 radial · 헤더 rgba(14,22,33,.64)+blur(14px) · 탭바 rgba(18,26,37,.70)+blur(18px) · 탭 글자 #5FE3D4 · 시트 rgba(22,31,43,.93)+blur(22px) · 막힘 카드 #0A121B 유지",
           dk["theme"] == "dark" and "radial-gradient" in dk["appBg"] and "rgba(37, 205, 188, 0.18)" in dk["appBg"]
           and dk["barBg"] == "rgba(14, 22, 33, 0.64)" and "blur(14px) saturate(1.4)" in dk["barBlur"]
           and dk["tabBg"] == "rgba(18, 26, 37, 0.7)" and "blur(18px) saturate(1.5)" in dk["tabBlur"]
           and dk["tabOnColor"] == "rgb(95, 227, 212)" and "linear-gradient" in dk["indBg"]
           and dk["jamBg"] == "rgb(10, 18, 27)" and dk["jamImg"] == "none"
           and dks["bg"] == "rgba(22, 31, 43, 0.93)" and "blur(22px) saturate(1.5)" in dks["blur"],
           {"dk": {k: dk[k] for k in ("barBg", "tabBg", "tabOnColor", "jamBg", "jamImg")}, "sheet": dks})
        pd.screenshot(path=os.path.join(OUT, "h13_dark_sheet.png"))
        ok("[H13b] 밤 테마 콘솔 오류 0 · 예외 0 · 앱 오류 0",
           not logsd["console"] and not logsd["pageerror"] and not dk["errs"] and not pd.evaluate("() => (window.__errs || []).length"),
           {"console": logsd["console"][:3], "pageerror": logsd["pageerror"][:2]})
        console_errors.extend([f"[H13] {e}" for e in logsd["console"]])
        page_errors.extend(logsd["pageerror"])
        ctxd.close()

        # ---- H15: 전/후 스크린샷(지정 경로) — after 홈·시트
        ctxp, logsp = build_ctx(browser, 390, 844, "light")
        pp = ctxp.new_page()
        wire(pp, logsp)
        pp.goto(base, wait_until="load")
        pp.wait_for_timeout(1900)
        dismiss_modal(pp)
        pp.wait_for_timeout(2600)
        dismiss_modal(pp)
        pp.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 0; }")
        pp.wait_for_timeout(450)
        pp.screenshot(path=os.path.join(DOWN, "qa_glass_20261221", "juchagak_after_home.png"))
        pp.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 520; }")
        pp.wait_for_timeout(500)
        pp.screenshot(path=os.path.join(DOWN, "qa_glass_20261221", "juchagak_after_home_scrolled.png"))
        pp.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 0; }")
        pp.wait_for_timeout(250)
        pp.click("#infoBtn")
        pp.wait_for_timeout(600)
        pp.screenshot(path=os.path.join(DOWN, "qa_glass_20261221", "juchagak_after_sheet.png"))
        pp.evaluate("() => history.back()")
        pp.wait_for_timeout(500)
        pp.click("#menuBtn")
        pp.wait_for_timeout(600)
        pp.screenshot(path=os.path.join(DOWN, "qa_glass_20261221", "juchagak_after_menu.png"))
        ctxp.close()


        console_errors.extend([])

        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.23", "base": base, "total": len(results), "pass": len(results) - len(fail),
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
