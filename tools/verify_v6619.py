#!/usr/bin/env python3
"""주차각 v6.6.19 검증 — 제미나이 재검수 TOP 4(상태 문구·홈 CTA 위계·사전예약 모달 2줄·종료 안내) + 공유 문구 링크 정리 + v6.6.18 검사 전부 유지

확인 항목
  · (v6.6.17까지의 기존 검사 전부 유지) 버전·캐시 v6.6.19 · 동행자 공유·출발 D-1 알림(.ics)·익명 클릭 카운트 · 프로 사전예약 카드/모달/흐름 · 테스터 초대 페이지 문구 통일 · 실패 폴백
  · v6.6.19 (제미나이 TOP 4 + 공유 문구):
      [F1] 시간대별 상태 문구: 04:15 새벽 '지금(새벽) 한산' + '09:00 개장 전 · 예측 기준' / 08:30 '개장 전 · 한산' / 10:30 '현재 …' + '지금 실시간 기준'
      [F2] 온도 배지: 거점 기준·Open-Meteo·갱신 시각 title/aria + 탭 → ⓘ 시트 (#sheetWx) · 5.4° mock → '5°' 동적 반영
      [CTA] 홈 CTA 위계: 내비 바로 연결(흰 카드+민트 테두리+그림자) → 막힘 제보(연회색 보조·버튼 50px 이하) · hero 공유 버튼 1개 · 제보 카드 공유 0
      [PRO] 모달 2줄 압축: h2 '지금 0원 · 출시 시 알림' · '정가 연 12,900원 예상 → 얼리버드 평생 30% (연 9,000원 수준)' 1줄 · '1기 테스터 별도 무료 · 변동 가능'
      [EXIT] 종료 안내: '주차각을 닫으려면' · '브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요.' · '계속 보기' (docIdx·history.go 동작 유지)
      [SHARE] 동행자·일행 공유 텍스트: map.kakao.com 0건 · 소개 한 줄 바로 아래 '👉 https://davidok7.github.io/juchagak/' 하나만 · share-companion 카운트 유지
  · v6.6.18 정적:
      히스토리 칸 번호 state.i(docIdx·histIdxOf·histPush·histReplace) — pushState/replaceState 는 헬퍼 한 곳만
      closeExitAndLeave: history.go(-steps) 로 이 문서의 칸 전체를 건너뛰어 나가기 · history.back() 2연타 없음
      종료 안내 모달 openExitGuide('이 화면(탭)을 닫아 주세요' · 브라우저 탭 × / 홈 화면 아이콘(앱) 홈 버튼 안내 · exit-guide-ok)
  · 390×844 낮:
      [E1] 새 탭 진입(진입 전 페이지 없음): 홈 → 지도(#/map) → 홈 → 뒤로가기 → '앱을 닫을까요?' → '아니요' → 다시 뒤로가기 → '네, 닫아 주세요'
           → #/map 다시 안 열림(hashchange 0) · 홈 유지 · 종료 안내 모달 · 안내 닫으면 가드 유지 · 다시 뒤로가기 → 확인 모달 재등장
      [E2] 이전 페이지(외부 문서)가 있으면 '네, 닫아 주세요' → 앱 진입 전 페이지로 나감(앱 화면 재방문 0)
      [E3] 무회귀: 상세 → 홈 · 지도 → 홈 · 정보 시트 열기 → 뒤로가기(시트만 닫힘) · 390×844 첫 화면 유지 · 콘솔 오류 0
  · v6.6.17 검사 전부(정적·390×844 렌더/흐름·동행자 공유·.ics·익명 카운트·실패 폴백)
  · [--live --url …] 실배포: v6.6.19 · 닫기 후 지도 재오픈 0 · 종료 안내 · 동행자 공유 · .ics 저장 · 실제 Abacus /hit/share-companion · /hit/save-ics 200 OK · 프로 사전예약 기존 검사
스크린샷·리포트: downloads/juchagak_v6619_verify/
지정 스크린샷: downloads/juchagak_v6619_home.png · juchagak_v6619_live_home.png · juchagak_v6619_exit_guide.png · juchagak_v6619_live_exit_guide.png · juchagak_v6619_pro_modal.png · juchagak_v6619_meet_share.png · juchagak_v6619_info_weather.png · juchagak_v6619_live_pro_modal.png · juchagak_v6619_depart.png · juchagak_v6619_events.png · juchagak_v6619_datepick.png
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6619_verify")
DOWN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads")
PORT = 8183
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")

LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": []
}

# PRO_PLAN 문구 — 사용자 최종 확정(2026-12-20, v6.6.19)
NO_PAY = "지금은 결제되지 않아요 · 프로 기능 출시 전"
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
EXIT_TITLE = "주차각을 닫으려면"
EXIT_BODY = "브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요."
EXIT_OK = "계속 보기"
SHARE_INTRO = "📍 행사장 입구 제일 가까운 주차장 & 쓰던 내비(티맵·네이버·카카오) 바로 연결"
SHARE_LINK = "👉 https://davidok7.github.io/juchagak/"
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
        qnBg: gs(qn) ? gs(qn).backgroundColor : null, qnShadow: gs(qn) ? gs(qn).boxShadow : null,
        jamBgColor: gs(jc) ? gs(jc).backgroundColor : null, jamBgImg: gs(jc) ? gs(jc).backgroundImage : null,
        jamBtnBg: gs(jb) ? gs(jb).backgroundColor : null, jamBtnImg: gs(jb) ? gs(jb).backgroundImage : null,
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


def build_ctx(browser, w, h, theme, intro_key="2026-12-20", anon_get_value=1, anon_hit_value=7, abacus_hit_value=5):
    """로컬 목 서버용 컨텍스트 — 외부 API/카운터를 모두 200으로 응답(오류 0)."""
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
                              timezone_id="Asia/Seoul", color_scheme=theme, accept_downloads=True)
    ctx.add_init_script(
        "try { localStorage.setItem('juchagak.intro.v1', '%s'); localStorage.setItem('juchagak.theme.v1', '\"%s\"'); } catch (e) {}"
        % (intro_key, theme))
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
        jamB: (document.querySelector('.jamMeta') || {getBoundingClientRect: () => ({bottom: 0})}).getBoundingClientRect().bottom,
        tabTop: document.querySelector('#tabbar').getBoundingClientRect().top })""")
    ok("[LIVE] 배포 페이지 v6.6.19 · 프로 예고 카드 · 첫 화면 한 화면 유지",
       st["ver"] == "v6.6.19" and st["hasPro"] and CARD_CTA in st["cta"]
       and all(s in st["proText"] for s in (NO_PAY, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE))
       and not any(s in st["proText"] for s in FORBIDDEN)
       and st["jamB"] <= st["tabTop"] + 0.5,
       {"ver": st["ver"], "cta": st["cta"], "jamB": st["jamB"], "tabTop": st["tabTop"],
        "missing": [s for s in (NO_PAY, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE) if s not in st["proText"]]})
    page.click(".proCta")
    page.wait_for_timeout(600)
    m = page.evaluate(MODAL_MEASURE)
    ok("[LIVE] 실배포 모달: 기능 4 · 이메일(선택) · '사전예약 — 첫 1개월 무료 + 얼리버드' · 결제 입력 0",
       m.get("open") and len(m.get("cbs", [])) == 4 and m.get("emailType") == "email"
       and m.get("submitTxt", "").strip().startswith("사전예약") and SUBMIT_LABEL in m.get("submitTxt", "")
       and m.get("payInputs") == 0 and (m.get("tag", "") or "").startswith("사전예약")
       and m.get("h2") == MODAL_HEAD
       and all(s in m.get("txt", "") for s in (MODAL_LEAD, MODAL_PRICE, MODAL_TINY))
       and BENEFIT not in m.get("txt", "") and PRICE_FINE not in m.get("txt", "")
       and not any(s in m.get("txt", "") for s in FORBIDDEN),
       {k: m.get(k) for k in ("open", "cbs", "emailType", "tag", "submitTxt", "payInputs", "fits")})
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

    # --- v6.6.19 테스터 초대 페이지(test/) 실배포 문구 확인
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

    # --- v6.6.19 실배포: 동행자 공유 카드 · 출발 D-1 알림(.ics) · 실제 Abacus /hit/share-companion · /hit/save-ics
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
    ok("[LIVE] v6.6.19 배포 반영 · '만날 시간 공유' 버튼(hero) · '출발 D-1 알림 저장' 버튼 · 첫 화면 리듬 유지",
       ms17["ver"] == "v6.6.19" and ms17["has"] and ms17["inHero"] and "만날 시간 공유" in ms17["txt"]
       and "우리 몇 시에 만나?" in ms17["txt"] and "출발 D-1 알림 저장" in ms17["icsBtn"]
       and ms17["jamB"] <= ms17["tabTop"] + 0.5, ms17)
    ok("[LIVE] v6.6.19 배포 홈 CTA 위계: 내비 바로 연결 → 막힘 제보 순서 · hero 공유 버튼 1개(만날 시간 공유)만 · 제보 카드 공유 0",
       ms17.get("qBeforeJam") and ms17.get("heroShare") == 0 and ms17.get("compHero") == 1, ms17)
    _pre_ok = (("지금(새벽)" in ms17.get("lvl", "") or ms17.get("lvl", "").startswith("개장 전")) and "현재" not in ms17.get("lvl", "")
               and "개장 전 · 예측 기준" in ms17.get("vBasis", "") and "개장" in ms17.get("vLine", "") and "피크 예상" in ms17.get("vLine", "")) if ms17.get("pre") else (ms17.get("lvl", "").startswith("현재 ") and "지금" in ms17.get("vBasis", ""))
    ok("[LIVE] v6.6.19 배포 상태 문구(현재 시각 기준): 심야·개장 전이면 '지금(새벽)/개장 전' + '09:00 개장 전 · 예측 기준', 개장 후면 '현재 …'",
       _pre_ok, {"pre": ms17.get("pre"), "lvl": ms17.get("lvl"), "basis": ms17.get("vBasis"), "line": ms17.get("vLine")})
    ok("[LIVE] v6.6.19 배포 온도 배지: title에 거점 기준·Open-Meteo 실시간 응답·갱신 시각",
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
    ok("[LIVE] 실배포 '출발 D-1 알림 저장' → .ics 다운로드 · D-1(-P1D)·1시간 전(-PT60M)·출발 시각(PT0M) 알람 · 주차각 URL",
       d17.suggested_filename.endswith(".ics") and "BEGIN:VCALENDAR" in ic17 and "TRIGGER:-P1D" in ic17
       and "TRIGGER:-PT60M" in ic17 and "TRIGGER:PT0M" in ic17
       and "https://davidok7.github.io/juchagak/" in ic17 and "행사 날짜:" in ic17,
       {"file": d17.suggested_filename, "len": len(ic17)})
    ok("[LIVE] 실제 Abacus /hit/juchagak-v66/save-ics → 200 OK · 숫자 응답",
       any("save-ics" in h["url"] and h["status"] == 200 and isinstance(h["body"], dict)
           and isinstance(h["body"].get("value"), int) for h in hits17), hits17[:4])
    page.screenshot(path=os.path.join(OUT_L, "live_v6619_home.png"))
    page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_live_home.png"))

    # --- v6.6.19 실배포: 홈 → 지도 → 홈 → 뒤로가기 → '네, 닫아 주세요' → 지도 재오픈 0 · 종료 안내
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
        yes: (document.querySelector('[data-mact=\"exit-yes\"]') || {}).innerText || '' })""")
    page2.evaluate("() => { window.__routeLog.length = 0; }")
    page2.click('[data-mact="exit-yes"]')
    page2.wait_for_timeout(1300)
    lv2 = page2.evaluate("""() => ({ hash: location.hash, route: state.route, mapStage: !!document.querySelector('#mapStage'),
        modal: !!document.querySelector('#modalWrap'), h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
        txt: (document.querySelector('#modalWrap .modalBox') || {}).innerText || '',
        routeLog: window.__routeLog.slice(), appHome: document.querySelector('#app').classList.contains('home'),
        errs: (window.__errs || []).slice(0, 3) })""")
    ok("[LIVE] v6.6.19 실배포: 홈 → 지도 → 홈 → 뒤로가기 → '네, 닫아 주세요' → #/map 다시 안 열림 · 홈 유지 · '주차각을 닫으려면' 종료 안내",
       lv0["ver"] == "v6.6.19" and lv1["h2"] == "앱을 닫을까요?" and "네, 닫아 주세요" in lv1["yes"]
       and lv2["hash"] == "#/home" and lv2["route"] == "home" and not lv2["mapStage"]
       and lv2["modal"] and lv2["h2"] == EXIT_TITLE and EXIT_BODY in lv2["txt"]
       and EXIT_OK in lv2["txt"] and "이 화면(탭)" not in lv2["txt"] and "×" not in lv2["txt"]
       and lv2["routeLog"] == [] and lv2["appHome"]
       and not lv2["errs"] and not ce2 and not pe2,
       {"ver": lv0["ver"], "h2": lv1["h2"], "after": lv2, "ce2": ce2[:3], "pe2": pe2[:2]})
    page2.screenshot(path=os.path.join(OUT_L, "live_exit_guide.png"))
    page2.screenshot(path=os.path.join(DOWN, "juchagak_v6619_live_exit_guide.png"))
    console_errors.extend(ce2)
    page_errors.extend(pe2)
    page2.close()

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
    ok("버전·캐시 v6.6.19 일괄 반영",
       "const VERSION = 'v6.6.19'" in appjs and "juchagak-6.6.19" in sw and man.get("version") == "6.6.19"
       and "app.js?v=6.6.19" in idx and "style.css?v=6.6.19" in idx and "sw.js?v=6.6.19" in idx
       and "?v=6619" in idx and "legal.js?v=6.6.19" in terms and "legal.js?v=6.6.19" in privacy,
       {"app": "v6.6.19" in appjs, "sw": "juchagak-6.6.19" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "index.html", "test/index.html") if "6.6.17" in read(f)]
    stale_tok = [t for t in ("?v=6.6.17", "v=6617") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(?v=6.6.17·v=6617)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})

    ok("PRO_PLAN 확정 문구 상수(결제 없음·프로 기능 출시 전·사전예약 앞세움·연간 가격·1기 테스터 구분)",
       all(('"' + s + '"') in appjs or ("'" + s + "'") in appjs for s in
           (NO_PAY, BENEFIT, PRICE, PRICE2, PRICE_FINE, TESTER_NOTE, DONE_TITLE, BADGE, CARD_TITLE, CARD_CTA, SUBMIT_LABEL))
       and all(x in appjs for x in (MODAL_HEAD, MODAL_LEAD, MODAL_PRICE, MODAL_TINY)),
       {"noPay": NO_PAY in appjs, "benefit": BENEFIT in appjs, "badge": BADGE in appjs, "modal": MODAL_HEAD in appjs,
        "title": CARD_TITLE in appjs, "price": PRICE in appjs, "price2": PRICE2 in appjs, "fine": PRICE_FINE in appjs})

    ok("금지 표현 없음: '정식 출시' · '수요 조사' · '월 2,900' · '첫 달' (앱·약관·방침)",
       not any(s in appjs for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달"))
       and not any(s in legal for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달"))
       and not any(s in terms + privacy for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달")),
       {"app": [s for s in ("정식 출시", "수요 조사", "월 2,900", "첫 달") if s in appjs],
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
    ok("법적 고지(2026-12-20): 프로 사전예약 이메일 서버 미전송 · 익명 클릭(의향) 고지 · 약관 결제 없는 사전예약 접수",
       "var updated = '2026-12-20'" in legal and "프로 사전예약 이메일(선택)" in seg
       and "출시 알림 신청 의향" in seg and "이메일은 서버로 전송되거나 저장되지 않습니다" in legal
       and "결제가 이루어지지 않는 사전예약 접수" in legal and "프로 기능 출시 시 안내" in legal
       and "사전예약 — 첫 1개월 무료 + 얼리버드" in legal
       and "시행일 2026-12-20" in terms and "시행일 2026-12-20" in privacy,
       {"updated": "var updated = '2026-12-20'" in legal,
        "email": "프로 사전예약 이메일(선택)" in legal, "termsPre": "결제가 이루어지지 않는 사전예약 접수" in legal})
    ok("정적 HTML: 공개 카운터 숫자·결제 입력 없음(약관·방침 페이지)",
       not any(s in legal for s in ("선착순", "1/100", "남은 자리")), {"ok": True})

    # --------------------------------------------------- v6.6.19 테스터 초대 페이지 문구 통일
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

    # ------------------------------------------- v6.6.19 동행자 공유·출발 D-1 알림·익명 카운트(정적)
    ok("v6.6.19 정적: 동행자 공유 버튼('만날 시간 공유'·'우리 몇 시에 만나?') · buildCompanionShare · shareCompanion · data-act='companion'",
       "만날 시간 공유" in appjs and "우리 몇 시에 만나?" in appjs and "function buildCompanionShare" in appjs
       and "function shareCompanion" in appjs and 'data-act="companion"' in appjs
       and "if (act === 'companion') { shareCompanion(); return; }" in appjs
       and "meetShareHTML(v)" in appjs and "SHARE_APP_URL" in appjs
       and "https://davidok7.github.io/juchagak/" in appjs,
       {"share": "만날 시간 공유" in appjs, "fn": "function buildCompanionShare" in appjs})
    ok("v6.6.19 정적: .ics — 출발 D-1 알림 저장 라벨 · VALARM 3개(-P1D·-PT60M·PT0M) · 행사 날짜·목표 입차·추천 진입·URL",
       "출발 D-1 알림 저장" in appjs and "TRIGGER:-P1D" in appjs and "TRIGGER:-PT60M" in appjs and "TRIGGER:PT0M" in appjs
       and appjs.count("'BEGIN:VALARM'") >= 3 and "행사 날짜:" in appjs and "목표 입차:" in appjs
       and "출발 D-1 알림: 하루 전(D-1) · 1시간 전 · 출발 시각에 캘린더가 알려 줍니다" in appjs
       and "D-1 알림" in appjs,
       {"p1d": "TRIGGER:-P1D" in appjs, "pt60": "TRIGGER:-PT60M" in appjs})
    ok("v6.6.19 정적: 익명 클릭 키 'share-companion'·'save-ics' — anonBump → anonHitRemote(/hit) 만 사용, 개인정보 없음",
       "const COMPANION_ANON_KEY = 'share-companion';" in appjs and "const ICS_ANON_KEY = 'save-ics';" in appjs
       and "anonBump(COMPANION_ANON_KEY)" in appjs and "anonBump(ICS_ANON_KEY)" in appjs
       and "anonGetRemote(COMPANION_ANON_KEY)" not in appjs and "anonGetRemote(ICS_ANON_KEY)" not in appjs
       and "/hit/' + ANON_NS" in appjs,
       {"keys": True})
    ok("v6.6.19 정적: 날짜 시트 '다가오는 행사'마다 📅 D-1 저장 버튼(date-ics) · 행사 줄 D-1 알림",
       'data-mact="date-ics"' in appjs and "if (k === 'date-ics') { makeAlarm(a.dataset.d, a.dataset.i, false); return; }" in appjs
       and "dpIcs" in appjs and "dpRowItem" in appjs,
       {"dateIcs": "date-ics" in appjs})

    # ------------------------------------------- v6.6.19 닫기 후 지도 버그 수정(정적)
    i_ce = appjs.index("function closeExitAndLeave()")
    ce_src = appjs[i_ce:appjs.index("/* 아주 짧은 안내", i_ce)]
    ok("v6.6.19 정적: closeExitAndLeave — 히스토리 칸 번호 i로 이 문서 전체를 건너뛰기(history.go(-steps)) · history.back() 2연타 없음",
       "let docIdx = 0;" in appjs and "function histIdxOf" in appjs and "history.go(-steps)" in ce_src
       and "history.back()" not in ce_src and "docIdx" in ce_src and "openExitGuide()" in ce_src
       and "window.close()" in ce_src,
       {"go": "history.go(-steps)" in ce_src, "backInClose": "history.back()" in ce_src})
    ok("v6.6.19 정적: 모든 히스토리 항목 state에 칸 번호 i — pushState/replaceState 직접 호출은 헬퍼(histPush·histReplace·markRouteEntry·boot)만",
       appjs.count("history.pushState(") == 1 and appjs.count("history.replaceState(") == 3
       and "histPush({ hg: 'guard' })" in appjs
       and "histPush({ hg: 'overlay', key: key, id: id })" in appjs
       and "histReplace({ hg: 'overlay', key: key, id: id })" in appjs
       and "history.replaceState({ hg: 'route', i: i }, '', location.href)" in appjs
       and "history.replaceState({ hg: 'route', i: 0 }, '', location.hash ? location.href : '#/home')" in appjs
       and "if (hi != null) docIdx = hi;" in appjs,
       {"push": appjs.count("history.pushState("), "replace": appjs.count("history.replaceState(")})
    ok("v6.6.19 정적: 종료 안내 모달 openExitGuide — '주차각을 닫으려면' · '브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요.' · '계속 보기' · 옛 문구 0 · docIdx/history.go 유지",
       "function openExitGuide()" in appjs and EXIT_TITLE in appjs and EXIT_BODY in appjs and EXIT_OK in appjs
       and "이 화면(탭)을 닫아 주세요" not in appjs and "브라우저 탭의 <b>×</b> 버튼" not in appjs
       and 'data-mact="exit-guide-ok"' in appjs and "if (k === 'exit-guide-ok') { modalClose(); return; }" in appjs
       and "history.go(-steps)" in appjs and "let docIdx = 0;" in appjs,
       {"guide": "function openExitGuide()" in appjs})

    i_pm = appjs.index("function proModalFormHTML()")
    pm_src = appjs[i_pm:appjs.index("let proDoneInfo = null;", i_pm)]
    ok("v6.6.19 정적: 사전예약 모달 2줄 압축 — h2 PRO_PLAN.modalHead · proPriceNow·proTiny · 옛 긴 혜택 문단(benefit·benefitFine·testerNote) 모달에서 제거 · 카드 문구는 유지",
       "PRO_PLAN.modalHead" in pm_src and "class=\"proPriceNow\"" in pm_src and "class=\"proTiny\"" in pm_src
       and "PRO_PLAN.modalPriceLine" in pm_src and "PRO_PLAN.modalTiny" in pm_src and "PRO_PLAN.modalLead" in pm_src
       and "proBenefitSub" not in pm_src and "PRO_PLAN.benefitFine" not in pm_src and "PRO_PLAN.testerNote" not in pm_src
       and "proBenefitHTML()" not in pm_src
       and "proBenefitHTML()" in appjs.split("function proCardHTML()")[1].split("function proMailto")[0],
       {"planHead": "PRO_PLAN.modalHead" in pm_src, "cardKeep": "proBenefitHTML()" in appjs})
    ok("v6.6.19 정적: 시간대별 상태 문구 — preOpenInfo·verdictHead·basisLabel(pre) · home·상세 모두 verdictHead 사용 · peak 시각 HH:MM · 옛 '현재 ' 하드코딩 0",
       "function preOpenInfo(" in appjs and "function verdictHead(" in appjs and "ver.basis === 'pre'" in appjs
       and "beforeOpen" in appjs and "deepNight" in appjs and "beforeEvent" in appjs and "v.openFrom" in appjs
       and appjs.count("${verdictHead(ver)}") == 4 and "ver.basis === 'peak' ? '' : '현재 '" not in appjs
       and "hhmm(pk.h * 60)" in appjs and "pad(pk.h)}시" not in appjs and "pad(st.peak.h)" not in appjs,
       {"preOpenInfo": "function preOpenInfo(" in appjs, "verdictHead": appjs.count("${verdictHead(ver)}")})
    ok("v6.6.19 정적: 온도 배지 — wxChip 버튼·title·aria-label 동적(거점 기준·Open-Meteo·갱신 시각) · 탭 → openSheet · info 시트 날씨 줄에 거점·갱신·Open-Meteo",
       "<button class=\"chip wx\" type=\"button\" id=\"wxChip\"" in idx and "wxChip.title = wxBadgeNote" in appjs
       and "wxChip.setAttribute('aria-label'" in appjs and "실시간 응답" in appjs and "const wxSrc" in appjs and "'Open-Meteo'" in appjs
       and "wxChipEl.addEventListener('click', openSheet)" in appjs
       and "state.wxAppliedAt" in appjs and "갱신" in appjs and "헤더의 온도 배지" in appjs,
       {"button": "id=\"wxChip\"" in idx, "title": "wxChip.title" in appjs})
    ok("v6.6.19 정적: 홈 CTA 위계 — 막힘 제보 카드에서 '일행에게 공유하기'(data-act=share) 제거 · 만날 시간 공유(companion) 1개로 통일 · CSS 홈 전용 보조 스타일",
       'data-act="share" data-mode="default"' not in appjs and "jamShare" not in appjs.split("function blockedNowHTML")[1].split("function reportJamOnly")[0]
       and "만날 시간 공유" in appjs and "meetShareHTML(v)" in appjs
       and "#app.home .jamNowCard.inHero" in css and "#app.home .quickNav" in css and "background:#fff; border:1.5px solid #9FDFD5" in css,
       {"shareGone": 'data-act="share" data-mode="default"' not in appjs})
    ok("v6.6.19 정적: 공유 문구 — 카카오맵 긴 URL('내비 링크') 제거 · 소개 한 줄(SHARE_INTRO_LINE) 바로 아래 '👉 ${SHARE_APP_URL}' 하나만(buildCompanionShare·buildShareData)",
       "SHARE_INTRO_LINE" in appjs and "🧭 내비 링크" not in appjs
       and "navUrls" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and "u.web" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and appjs.count("lines.push(SHARE_INTRO_LINE);") == 2 and appjs.count("👉 ${SHARE_APP_URL}") == 1 and appjs.count("👉 ${url}") == 1
       and "map.kakao.com" not in appjs.split("function buildCompanionShare")[1].split("function copyCompanionShare")[0]
       and "map.kakao.com" not in appjs.split("function buildShareData")[1].split("function copyTextFallback")[0]
       and "주차각 앱 다운받기" not in appjs,
       {"intro": appjs.count("lines.push(SHARE_INTRO_LINE);")})

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        if args.url:
            live_check(base, browser, results, ok, console_errors, page_errors)
            browser.close()
            leftover = [e for e in console_errors if "404" not in e and "abacus" not in e.lower()]
            ok("[LIVE] 전체 콘솔 오류(기존 abacus 404 제외) 0", not leftover, leftover[:5])
            ok("[LIVE] 페이지 예외 0", not page_errors, page_errors[:5])
            fail = [r for r in results if not r["ok"]]
            summary = {"version": "v6.6.19-live", "base": base, "total": len(results),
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

                ok(f"[{pfx}] v6.6.19 · 헤더 브랜드 정중앙 유지(Δ{m['centerDelta']}px)",
                   m["ver"] == "v6.6.19" and abs(m["centerDelta"]) <= 0.6, {"ver": m["ver"], "d": m["centerDelta"]})
                if (w, h) == (390, 844):
                    ok(f"[{pfx}] 첫 화면 한 화면 유지: 신호등·내비 3종·지금 막히나요? 카드가 탭바 위로(처음 그대로)",
                       m["filter"]["b"] <= m["tabTop"] and m["quickNav"]["b"] <= m["tabTop"]
                       and m["jamBtn"]["b"] <= m["tabTop"] and m["jamMeta"]["b"] <= m["tabTop"],
                       {"filterB": m["filter"]["b"], "navB": m["quickNav"]["b"], "jamBtnB": m["jamBtn"]["b"],
                        "jamMetaB": m["jamMeta"]["b"], "tabTop": m["tabTop"]})
                cm = m.get("cta") or {}
                ok(f"[{pfx}] v6.6.19 홈 CTA 위계: 내비 바로 연결 → 막힘 제보 순서 · hero 공유 버튼은 '만날 시간 공유' 1개만 · 제보 카드 안 공유 0 · 내비 3버튼 유지",
                   cm.get("quickBeforeJam") and cm.get("shareInHero") == 0 and cm.get("companionInHero") == 1
                   and "일행에게 공유하기" not in cm.get("jamMetaTxt", "") and cm.get("navBtns") == 3,
                   {"quickBeforeJam": cm.get("quickBeforeJam"), "shareInHero": cm.get("shareInHero"),
                    "companionInHero": cm.get("companionInHero"), "navBtns": cm.get("navBtns"), "jamMeta": cm.get("jamMetaTxt")})
                if theme == "light":
                    ok(f"[{pfx}] v6.6.19 CTA 스타일: 내비 카드 흰 바탕+그림자(메인) · 막힘 제보 카드는 연회색+흰 보조 버튼 {cm.get('jamBtnH')}px(≤50)",
                       cm.get("qnBg") == "rgb(255, 255, 255)" and cm.get("qnShadow") not in (None, "none")
                       and cm.get("jamBgImg") == "none" and cm.get("jamBtnBg") == "rgb(255, 255, 255)" and cm.get("jamBtnImg") == "none"
                       and (cm.get("jamBtnH") or 99) <= 50 and (cm.get("navBtnH") or 0) >= 40,
                       {"qnBg": cm.get("qnBg"), "qnShadow": (cm.get("qnShadow") or "")[:46], "jamBgColor": cm.get("jamBgColor"),
                        "jamBgImg": cm.get("jamBgImg"), "jamBtnBg": cm.get("jamBtnBg"), "jamBtnH": cm.get("jamBtnH"), "navBtnH": cm.get("navBtnH")})
                if cm.get("preActive"):
                    ok(f"[{pfx}] v6.6.19 심야·개장 전 상태 문구: '지금(새벽)'/'개장 전' + '09:00 개장 전 · 예측 기준' + 개장·첫 행사·피크 기준 · '현재'/'지금 실시간 기준' 0",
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
                ok(f"[{pfx}] v6.6.19 온도 배지: 거점 기준·Open-Meteo·갱신 시각이 title·aria-label에 동적 반영(-3° mock)",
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
                ok(f"[{pfx}] 카드 문구: 결제 없음·프로 기능 출시 전·연간 가격·1기 테스터 구분·금지 표현 0(정식 출시·수요 조사·월 2,900)",
                   all(s in pt for s in (NO_PAY, BENEFIT, PRICE, PRICE2, PRICE_FINE, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE))
                   and not any(s in pt for s in FORBIDDEN),
                   {"len": len(pt), "missing": [s for s in (NO_PAY, BENEFIT, PRICE_LINE, TESTER_NOTE, BADGE, CARD_TITLE) if s not in pt],
                    "forbidden": [s for s in FORBIDDEN if s in pt]})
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
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_home.png"))
                el = page.query_selector(".proCard")
                if el:
                    el.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_procard.png"))
                    if (w, theme) == (390, "light"):
                        el.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_card.png"))
                        el.screenshot(path=os.path.join(DOWN, "juchagak_v6619_pro_card.png"))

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
                  return { card: ratio('.proCta'), submit: ratio('[data-mact="pro-submit"]') };
                }""")
                ok(f"[{pfx}] 프로 버튼 글자 대비 4.5:1 이상(낮·밤 모두) — 카드 {ct['card']['ratio']} · 모달 {ct['submit']['ratio']}",
                   ct["card"] and ct["submit"] and ct["card"]["ratio"] >= 4.5 and ct["submit"]["ratio"] >= 4.5, ct)
                mt = mm.get("txt", "")
                ok(f"[{pfx}] v6.6.19 모달 문구 2줄 압축: 최상단 '지금 0원 · 출시 시 알림' · 가격 요약 · 1기 테스터 보조줄 · 옛 긴 혜택 문단 0 · 이메일 서버 미전송 안내 · 금지 표현 0",
                   mm.get("h2") == MODAL_HEAD
                   and all(s in mt for s in (MODAL_LEAD, MODAL_PRICE, MODAL_TINY,
                                             "이메일은 서버에 저장하지 않아요", "카드·결제 정보는 받지 않아요"))
                   and BENEFIT not in mt and PRICE_FINE not in mt and "제휴 혜택 추가" not in mt and "proBenefitSub" not in appjs
                   and not any(s in mt for s in FORBIDDEN),
                   {"h2": mm.get("h2"), "missing": [s for s in (MODAL_LEAD, MODAL_PRICE, MODAL_TINY) if s not in mt],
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
                ok(f"[{pfx}] v6.6.19 모달 혜택 상자: 가격 요약 1줄 + 보조줄 1줄(총 2줄) · 상자 높이 70px 이하 · h2가 상자 위 최상단",
                   laym["h2Txt"] == MODAL_HEAD and laym["priceTxt"] == MODAL_PRICE and laym["tinyTxt"] == MODAL_TINY
                   and laym["priceLines"] == 1 and laym["tinyLines"] == 1 and laym["boxH"] <= 70
                   and laym["h2Top"] < laym["boxTop"] and laym["tagTxt"].strip().startswith("사전예약"),
                   laym)
                ok(f"[{pfx}] 모달 화면 안 · 가로 넘침 0 · 390×844 스크롤 없이 전체 표시",
                   mm["x"] >= -0.6 and mm["r"] <= w + 0.6 and mm["docOverflowX"] <= 0 and mm["overflowX"] <= 0
                   and (w != 390 or mm["fits"]),
                   {"x": mm["x"], "r": mm["r"], "docOvX": mm["docOverflowX"], "boxOvX": mm["overflowX"],
                    "fits": mm["fits"], "scrollH": mm["scrollH"], "clientH": mm["clientH"]})
                page.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_modal.png"))
                if (w, theme) == (390, "light"):
                    page.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_modal.png"))
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_pro_modal.png"))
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
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6619_test_landing.png"), full_page=True)
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6619_test_landing_top.png"))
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

        # ======================================================== D. v6.6.19 동행자 공유 · 출발 D-1 알림(.ics) · 익명 카운트
        ctx, logs = build_ctx(browser, 390, 844, "light")
        ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        wire(page, logs)
        page.goto(base, wait_until="load")
        page.wait_for_timeout(1900)
        dismiss_modal(page)
        page.wait_for_timeout(2600)
        dismiss_modal(page)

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
           lay["ver"] == "v6.6.19" and lay["ms"] is not None and lay["inHero"]
           and "만날 시간 공유" in lay["txt"] and "우리 몇 시에 만나?" in lay["txt"]
           and lay["act"] == "companion" and "동행자에게 공유" in (lay["aria"] or "")
           and lay["jamMeta"]["b"] <= lay["tabTop"] and lay["ms"]["y"] >= lay["tabTop"]
           and lay["ms"]["y"] >= lay["evStrip"]["b"] - 1 and lay["heroCta"]["y"] >= lay["ms"]["b"]
           and lay["ovX"] <= 0 and (lay["msOv"] or 0) <= 0, lay)
        page.evaluate("() => document.querySelector('.meetShare').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_meet_share.png"))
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
        ok("[D] v6.6.19 요약 카드: 거점·추천 주차·입차 목표·행사 + 소개 한 줄 바로 아래 주차각 링크 하나(카카오맵 긴 URL 0 · http 1개)",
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
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_companion_toast.png"))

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
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_depart.png"))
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
           ics1.startswith("BEGIN:VCALENDAR\r\n") and "VERSION:2.0" in ics1 and "PRODID:-//juchagak//v6.6.19//KO" in ics1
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
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_events.png"))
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
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_datepick.png"))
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

        # ======================================================== E. v6.6.19 닫기 후 지도 버그 수정 (히스토리 칸 번호)
        # E1 — 진입 전 페이지가 없는 '새 탭' 환경(about:blank → location.replace): 지도가 절대 다시 열리지 않고 종료 안내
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
        ok("[E1] 새 탭 진입(진입 전 페이지 없음): 홈 · v6.6.19 · 첫 문서 칸 i=0 위에 홈 가드(i=1)",
           e0["ver"] == "v6.6.19" and e0["hash"] == "#/home" and e0["route"] == "home"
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
        ok("[E1] 홈에서 뒤로가기 → '앱을 닫을까요?' 확인 모달(네, 닫아 주세요 / 아니요, 계속 보기)",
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
        page.wait_for_timeout(1300)
        e_yes = page.evaluate("""() => ({ hash: location.hash, route: state.route, modal: !!document.querySelector('#modalWrap'),
            h2: (document.querySelector('#modalWrap h2') || {}).textContent || '',
            txt: (document.querySelector('#modalWrap .modalBox') || {}).innerText || '',
            okBtn: (document.querySelector('[data-mact="exit-guide-ok"]') || {}).innerText || '',
            mapStage: !!document.querySelector('#mapStage'), appHome: document.querySelector('#app').classList.contains('home'),
            routeLog: window.__routeLog.slice(), hg: history.state && history.state.hg,
            overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            errs: (window.__errs || []).slice(0, 3) }) """)
        ok("[E1] v6.6.19 '네, 닫아 주세요' → #/map 이 다시 열리지 않음(hashchange 0 · 지도 없음) · 홈 유지 · '주차각을 닫으려면' 순화된 종료 안내 모달('계속 보기')",
           e_conf2 == "앱을 닫을까요?" and e_yes["hash"] == "#/home" and e_yes["route"] == "home"
           and not e_yes["mapStage"] and e_yes["appHome"] and e_yes["routeLog"] == []
           and e_yes["modal"] and e_yes["h2"] == EXIT_TITLE and EXIT_BODY in e_yes["txt"]
           and "이 화면(탭)" not in e_yes["txt"] and "×" not in e_yes["txt"] and "탭의" not in e_yes["txt"]
           and e_yes["okBtn"].strip() == EXIT_OK and e_yes["hg"] == "overlay"
           and e_yes["overflowX"] <= 0 and not e_yes["errs"], e_yes)
        page.screenshot(path=os.path.join(OUT, "e_exit_guide.png"))
        page.screenshot(path=os.path.join(DOWN, "juchagak_v6619_exit_guide.png"))
        # 안내 닫기 → 홈·가드 그대로 → 다시 뒤로가기 → 확인 모달 재등장
        page.click('[data-mact="exit-guide-ok"]')
        page.wait_for_timeout(450)
        e_ok = page.evaluate("""() => ({ modal: !!document.querySelector('#modalWrap'), route: state.route,
            hash: location.hash, hg: history.state && history.state.hg, i: history.state && history.state.i }) """)
        page.evaluate("() => history.back()")
        page.wait_for_timeout(550)
        e_re = page.evaluate("() => ({ h2: (document.querySelector('#modalWrap h2') || {}).textContent || '' })")
        ok("[E1] 종료 안내 '계속 보기' → 홈·가드 유지 · 다시 뒤로가기 → '앱을 닫을까요?' 재등장",
           (not e_ok["modal"]) and e_ok["route"] == "home" and e_ok["hash"] == "#/home" and e_ok["hg"] == "guard"
           and e_re["h2"] == "앱을 닫을까요?", {"ok": e_ok, "re": e_re})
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
           e_first["ver"] == "v6.6.19" and e_first["jamMeta"] <= e_first["tabTop"] + 0.5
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

        # ======================================================== F. v6.6.19 TOP1 — 시간대별 상태 문구 · 온도 배지ⓘ 시트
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
          const night = run('2026-12-20T04:15:00+09:00');
          const early = run('2026-12-20T08:30:00+09:00');
          const open = run('2026-12-20T10:30:00+09:00');
          state.date = isoDate(); render(null);
          return { night, early, open };
        }""")
        ok("[F1] 04:15 새벽(개장 전·첫 행사 전): '지금(새벽) 한산' · '09:00 개장 전 · 예측 기준' · '09:00 개장 · 첫 행사 14:00 · 오늘 14:00 피크 예상(100%)' · '12:30 이전 도착 권장 · HH:MM 기준 실시간 집계 812 / 2,200대 (37%)' · '지금 실시간 기준' 0",
           "지금(새벽)" in td["night"]["lvl"] and "현재" not in td["night"]["lvl"]
           and td["night"]["basis"] == "pre" and "09:00 개장 전 · 예측 기준" in td["night"]["vBasis"]
           and "09:00 개장" in td["night"]["vLine"] and "첫 행사 14:00" in td["night"]["vLine"]
           and "오늘 14:00 피크 예상(100%)" in td["night"]["vLine"]
           and "12:30 이전 도착 권장" in td["night"]["vMeta"]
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
        pg.screenshot(path=os.path.join(DOWN, "juchagak_v6619_info_weather.png"))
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

        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.19", "base": base, "total": len(results), "pass": len(results) - len(fail),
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
