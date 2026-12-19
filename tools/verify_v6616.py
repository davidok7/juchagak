#!/usr/bin/env python3
"""주차각 v6.6.16 검증 — 테스터 초대 페이지 옛 문구(20명 한정) 제거·혜택 문구 통일 · 사전예약 문구 정정 유지('프로 기능 출시 전') · '수요 조사' 제거 · 사전예약 앞세움 · 연간 패스 가격

확인 항목
  · 버전·캐시 v6.6.16 일괄 반영 · 예전 토큰(?v=6.6.14·v=6614) 잔재 없음
  · '정식 출시' · '수요 조사' · '월 2,900' · '첫 달' 표현이 화면·약관·mailto 어디에도 없음
  · 문구(상수 PRO_PLAN): 지금은 결제되지 않아요 · 프로 기능 출시 전
      · 사전예약 · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인
      · 정가 연 12,900원 예상 → 얼리버드 연 9,000원 수준 (제휴 혜택 추가에 따라 변동될 수 있음 · 얼리버드 평생 30% 유지)
      · 1기 테스터는 별도로 기존 무료 혜택 유지 · 완료 '…프로 기능 출시 때 알려드릴게요.'
  · 사전예약이 맨 앞·크게: 배지 'PRO 사전예약' · 카드 제목 '주차각 프로 사전예약'(18px) · 혜택 첫 단어 '사전예약'(proKey)
      · 모달 태그 '사전예약 · 주차각 프로' · 예약 버튼 '사전예약 — 첫 1개월 무료 + 얼리버드'
  · 공개 카운터 없음(선착순·남은 자리·1/N명 표기 0) · 실제 결제/카드 입력 UI 0
  · 360×800 · 390×844 · 412×915 낮·밤 6조합:
      첫 화면 핵심 동선(헤더·날짜·신호등·내비 3종·지금 막히나요? 카드) 그대로(390×844 한 화면)
      프로 예고 카드 1개가 heroCard 바로 아래·첫 화면 밖(스크롤 아래)에 배치 · 넘침·잘림 0
      카드 → 모달 열림: 기능 체크 4 · 이메일(선택) · '사전예약 — 첫 1개월 무료 + 얼리버드' 버튼
      모달에 결제 입력 없음·공개 카운터 없음 · 닫기 동작 · 콘솔·페이지 오류 0
  · 390×844 낮 전체 흐름:
      로드·모달 열기까지 pro-preorder 요청 0(없는 키 GET 404 없음)
      기능 선택(실시간 빈자리 진입 알림·다중 거점 비교) → 이메일 입력 → 예약
      → 완료 문구 '신청 의향이 기록됐어요! 프로 기능 출시 때 알려드릴게요.'
      → mailto:davidok7@naver.com 제목·본문 미리 채움(기능·이메일·연간 가격·혜택 포함)
      → 익명 카운터 /hit 1회(본문에 이메일 등 개인정보 없음) · 이 기기 저장에 이메일 원문 없음
      → 화면에 신청 횟수·남은 자리 숫자 표시 없음
      잘못된 이메일 → 안내 후 진행 안 함 · 이메일 없이 → 의향만 기록(메일 0회)
      '이메일 남기고 알림 받기' → 폼으로 복귀(고른 기능 유지) · 다시 열면 고른 기능 체크 유지
  · ≡ 메뉴에 진입점 1개(주차각 프로 사전예약) → 모달 → 닫으면 메뉴로 복귀
  · 정적 검토: 법적 고지(개인정보처리방침·이용약관)에 프로 사전예약 이메일·익명 클릭 고지 반영(2026-12-20) · '사전예약 접수'
  · [--live --url …] 실배포: v6.6.16 반영 · 프로 카드/모달 · 실제 Abacus /hit/pro-preorder 200 OK
스크린샷·리포트: downloads/juchagak_v6616_verify/
지정 스크린샷: downloads/juchagak_pro_preorder_card.png · downloads/juchagak_pro_preorder_modal.png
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
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6616_verify")
DOWN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads")
PORT = 8170
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")

LIVE = {
    "weather": {"current": {"temperature_2m": -3.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812},
    "sources": []
}

# PRO_PLAN 문구 — 사용자 최종 확정(2026-12-20, v6.6.16)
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
MODAL_LEAD = "지금은 결제되지 않아요. 프로 기능 출시 전에 필요한 기능을 골라 주세요"
COUNTER_KEY = "pro-preorder"
FORBIDDEN = ["선착순", "100명", "/100", "남은 자리", "1/100", "카드번호", "수요 조사", "정식 출시", "월 2,900", "첫 달"]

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
                              timezone_id="Asia/Seoul", color_scheme=theme)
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
                              timezone_id="Asia/Seoul")
    ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-20'); } catch (e) {}")
    page = ctx.new_page()
    ce, pe, badres, hits = [], [], [], []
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
    page.on("response", on_resp)
    page.goto(base, wait_until="load")
    page.wait_for_timeout(2600)
    dismiss_modal(page)
    page.wait_for_timeout(2600)
    st = page.evaluate("""() => ({ ver: VERSION, hasPro: !!document.querySelector('.proCard'),
        cta: (document.querySelector('.proCta') || {}).innerText || '',
        proText: (document.querySelector('.proCard') || {}).innerText || '',
        jamB: (document.querySelector('.jamMeta') || {getBoundingClientRect: () => ({bottom: 0})}).getBoundingClientRect().bottom,
        tabTop: document.querySelector('#tabbar').getBoundingClientRect().top })""")
    ok("[LIVE] 배포 페이지 v6.6.16 · 프로 예고 카드 · 첫 화면 한 화면 유지",
       st["ver"] == "v6.6.16" and st["hasPro"] and CARD_CTA in st["cta"]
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
       and all(s in m.get("txt", "") for s in (MODAL_LEAD, BENEFIT, PRICE_LINE))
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

    # --- v6.6.16 테스터 초대 페이지(test/) 실배포 문구 확인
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
    ok("버전·캐시 v6.6.16 일괄 반영",
       "const VERSION = 'v6.6.16'" in appjs and "juchagak-6.6.16" in sw and man.get("version") == "6.6.16"
       and "app.js?v=6.6.16" in idx and "style.css?v=6.6.16" in idx and "sw.js?v=6.6.16" in idx
       and "?v=6616" in idx and "legal.js?v=6.6.16" in terms and "legal.js?v=6.6.16" in privacy,
       {"app": "v6.6.16" in appjs, "sw": "juchagak-6.6.16" in sw, "manifest": man.get("version")})
    stale = [f for f in ("terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "index.html", "test/index.html") if "6.6.15" in read(f)]
    stale_tok = [t for t in ("?v=6.6.15", "v=6615") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(?v=6.6.15·v=6615)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})

    ok("PRO_PLAN 확정 문구 상수(결제 없음·프로 기능 출시 전·사전예약 앞세움·연간 가격·1기 테스터 구분)",
       all(('"' + s + '"') in appjs or ("'" + s + "'") in appjs for s in
           (NO_PAY, BENEFIT, PRICE, PRICE2, PRICE_FINE, TESTER_NOTE, DONE_TITLE, BADGE, CARD_TITLE, CARD_CTA, SUBMIT_LABEL))
       and MODAL_LEAD in appjs,
       {"noPay": NO_PAY in appjs, "benefit": BENEFIT in appjs, "badge": BADGE in appjs,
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

    # --------------------------------------------------- v6.6.16 테스터 초대 페이지 문구 통일
    testidx = read("test/index.html")
    OLD_TEST = ("20명", "20 명", "선착순", "1일 패스", "1,900", "월 구독", "창립 테스터", "프리미엄 서비스")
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

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

        if args.url:
            live_check(base, browser, results, ok, console_errors, page_errors)
            browser.close()
            leftover = [e for e in console_errors if "404" not in e and "abacus" not in e.lower()]
            ok("[LIVE] 전체 콘솔 오류(기존 abacus 404 제외) 0", not leftover, leftover[:5])
            ok("[LIVE] 페이지 예외 0", not page_errors, page_errors[:5])
            fail = [r for r in results if not r["ok"]]
            summary = {"version": "v6.6.16-live", "base": base, "total": len(results),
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

                ok(f"[{pfx}] v6.6.16 · 헤더 브랜드 정중앙 유지(Δ{m['centerDelta']}px)",
                   m["ver"] == "v6.6.16" and abs(m["centerDelta"]) <= 0.6, {"ver": m["ver"], "d": m["centerDelta"]})
                if (w, h) == (390, 844):
                    ok(f"[{pfx}] 첫 화면 한 화면 유지: 신호등·내비 3종·지금 막히나요? 카드가 탭바 위로(처음 그대로)",
                       m["filter"]["b"] <= m["tabTop"] and m["quickNav"]["b"] <= m["tabTop"]
                       and m["jamBtn"]["b"] <= m["tabTop"] and m["jamMeta"]["b"] <= m["tabTop"],
                       {"filterB": m["filter"]["b"], "navB": m["quickNav"]["b"], "jamBtnB": m["jamBtn"]["b"],
                        "jamMetaB": m["jamMeta"]["b"], "tabTop": m["tabTop"]})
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
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6616_home.png"))
                el = page.query_selector(".proCard")
                if el:
                    el.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_procard.png"))
                    if (w, theme) == (390, "light"):
                        el.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_card.png"))
                        el.screenshot(path=os.path.join(DOWN, "juchagak_v6616_pro_card.png"))

                # 카드 버튼 → 모달
                page.click(".proCta")
                page.wait_for_timeout(500)
                mm = page.evaluate(MODAL_MEASURE)
                ok(f"[{pfx}] 카드 클릭 → 모달 열림(태그 '사전예약 · 주차각 프로' · 기능 체크 4 · 이메일 선택 · '사전예약 — 첫 1개월 무료 + 얼리버드' · 결제 입력 0)",
                   mm.get("open") and len(mm.get("cbs", [])) == 4 and mm.get("emailType") == "email"
                   and mm.get("payInputs") == 0 and SUBMIT_LABEL in mm.get("submitTxt", "")
                   and mm.get("submitTxt", "").strip().startswith("사전예약")
                   and mm.get("tag", "").strip().startswith("사전예약") and "출시 알림 신청" in mm.get("submitTxt", "")
                   and MODAL_LEAD in mm.get("txt", ""),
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
                ok(f"[{pfx}] 모달 문구: 결제 없음·프로 기능 출시 전·연간 가격·1기 테스터 구분·이메일 서버 미전송 안내·금지 표현 0",
                   all(s in mt for s in (MODAL_LEAD, BENEFIT, PRICE, PRICE2, PRICE_FINE, PRICE_LINE, TESTER_NOTE,
                                         "이메일은 서버에 저장하지 않아요", "카드·결제 정보는 받지 않아요"))
                   and not any(s in mt for s in FORBIDDEN),
                   {"missing": [s for s in (MODAL_LEAD, BENEFIT, PRICE_LINE, TESTER_NOTE) if s not in mt],
                    "forbidden": [s for s in FORBIDDEN if s in mt]})
                ok(f"[{pfx}] 모달 화면 안 · 가로 넘침 0 · 390×844 스크롤 없이 전체 표시",
                   mm["x"] >= -0.6 and mm["r"] <= w + 0.6 and mm["docOverflowX"] <= 0 and mm["overflowX"] <= 0
                   and (w != 390 or mm["fits"]),
                   {"x": mm["x"], "r": mm["r"], "docOvX": mm["docOverflowX"], "boxOvX": mm["overflowX"],
                    "fits": mm["fits"], "scrollH": mm["scrollH"], "clientH": mm["clientH"]})
                page.screenshot(path=os.path.join(OUT, f"{tag}{pfx}_modal.png"))
                if (w, theme) == (390, "light"):
                    page.screenshot(path=os.path.join(DOWN, "juchagak_pro_preorder_modal.png"))
                    page.screenshot(path=os.path.join(DOWN, "juchagak_v6616_pro_modal.png"))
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
           not err["hidden"] and "이메일 주소 형식" in err["txt"] and err["h2"] == "어떤 기능이 필요하세요?"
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
           back["h2"] == "어떤 기능이 필요하세요?" and back["checked"] == ["vacancy", "multi"] and back["email"] == "", back)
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
        ok("[메뉴] 메뉴 위에 사전예약 모달 열림", on_top["modal"] and on_top["menuStill"] and on_top["h2"] == "어떤 기능이 필요하세요?", on_top)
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
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6616_test_landing.png"), full_page=True)
        tpage.screenshot(path=os.path.join(DOWN, "juchagak_v6616_test_landing_top.png"))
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

        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.16", "base": base, "total": len(results), "pass": len(results) - len(fail),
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
