#!/usr/bin/env python3
"""주차각 v6.6.33 검증 — 홈 v3 UI 간결화 (2027-01-01)

승인 시안 `scratch/juchagak-ui-preview/compare_before_after_v3.png` 반영 확인
  ① 홈 거점 레일 위 「좌우로 넘겨 보세요」 문구 제거 (레일 aria-label 유지)
  ② 홈 히어로 사진 위 중복 상태 배지(.lvlBadge 「현재 보통」) 제거 — ☆·제목·시설 줄 유지 (상세 subHero 배지는 유지)
  ③ 신호등 meta 줄 맨 앞에 요금 한 줄 — 거점별 data(price.main)에서 동적 생성, 실시간 없으면 「(예측)」
  ④ 내비 카드 설명 「혼잡 분산 기준 입구 연결」 · 오른쪽 제목에서 「목적지 」 접두 제거
  ⑤ 우회 카드 — 상단 「막힘 제보 · 익명 / 익명 클릭 수만…」 줄 제거 · 버튼 「우회 입구 · 주차장 찾기 ›」
     · 아래 한 줄 「기준: {입구} · {주차장} · 익명 분산 집계」 · 1줄 유지 · 우회 전환 시 「지금 안내: …」 + 「원래 추천으로」
  ⑥ 버전·캐시 6.6.33 일괄 (analytics·법적 고지·후기 배너·data/events_live.json 무변경)

확인 항목
  · 정적: 버전 6.6.33 일괄 · 문구·구조 · 하드코딩 0 · CSS · node --check
  · 실브라우저(로컬, 외부 요청 스텁 격리):
      - 390×844 · 360×780 (낮) · 390×844 (밤): 겹침 0 · 가로 넘침 0 · 1줄 유지 · 첫 화면(막힘 카드/기준 줄) 들어옴 · 캡처
      - 8개 거점 전환: 요금이 거점별로 다름 · 실시간(올림픽공원)=실측 + 기준 / 예측 거점=(예측) · 기준 줄에 입구·주차장
      - 우회 전환: 「지금 안내: …」 + 「원래 추천으로」 → 되돌리기 → 「기준: …」
      - 내비 열기 전 안내 시트: 새 버튼 이름과 같은 문구
      - 내비 복귀 배너(data-rcc=now): 새 버튼 이름
  · [--live] 실배포 390·360 캡처 + 같은 확인 (v6.6.33 · 문구 · 겹침 0)

실행
  python3 tools/verify_v6632_home_v3.py
  python3 tools/verify_v6632_home_v3.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import http.server
import json
import os
import re
import socketserver
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))
DOWN = os.path.join(WS, "downloads", "juchagak_v6632_home_v3")
PORT = 8197
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
KST = ZoneInfo("Asia/Seoul")
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"
GTAG_STUB = "window.__gtagStubLoaded = (window.__gtagStubLoaded || 0) + 1;"
LIVE_STUB = {
    "weather": {"current": {"temperature_2m": 1.0, "weather_code": 0, "precipitation": 0, "wind_speed_10m": 1.0},
                "hourly": {"time": [], "precipitation_probability": [], "precipitation": [], "snowfall": []}},
    "parking": {"olpark": 812}, "sources": [],
}
FEES = {"olpark": "10분 600원", "jamsil": "5분 200원", "gocheok": "5분 150원", "coex": "15분 1,500원",
        "yeouido": "10분 2,000원", "sac": "10분당 1,000원", "bexco": "10분당 450원",
        "seoulgrand": "기본 2시간 3,000원"}
results = []


def ok(name, cond, extra=""):
    results.append({"ok": bool(cond), "name": name})
    print(("PASS " if cond else "FAIL ") + name + (("  — " + json.dumps(extra, ensure_ascii=False)) if extra else ""), flush=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(directory):
    handler = lambda *a, **k: Quiet(*a, directory=directory, **k)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def weather_payload():
    now = datetime.now(KST)
    t0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    times = [(t0 + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(48)]
    n = len(times)
    return {"latitude": 37.5, "longitude": 127.1, "timezone": "Asia/Seoul",
            "current": {"temperature_2m": 1.0, "precipitation": 0, "rain": 0, "snowfall": 0,
                        "weather_code": 1, "wind_speed_10m": 5.0},
            "hourly": {"time": times, "precipitation_probability": [10] * n,
                       "precipitation": [0] * n, "snowfall": [0] * n}}


def make_ctx(browser, width=390, height=844, live=False, dark=False):
    kw = dict(viewport={"width": width, "height": height}, device_scale_factor=2,
              is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
              timezone_id="Asia/Seoul", color_scheme="dark" if dark else "light")
    ctx = browser.new_context(**kw)
    ctx.add_init_script("try { localStorage.setItem('juchagak.intro.v1', '2026-12-20');"
                        " sessionStorage.setItem('juchagak.splash.v1', '1'); } catch (e) {}")
    logs = {"console": [], "pageerror": [], "bad": []}
    if not live:
        ctx.route(re.compile(r"https://www\.googletagmanager\.com/gtag/js.*"),
                  lambda r: r.fulfill(status=200, content_type="application/javascript", body=GTAG_STUB))
        ctx.route(re.compile(r"https://[a-z0-9.]*google-analytics\.com/.*"),
                  lambda r: r.fulfill(status=204, content_type="text/plain", body=""))
        ctx.route(re.compile(r".*/api/live$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE_STUB)))
        ctx.route(re.compile(r".*/api/weather(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"weather":null}'))
        ctx.route(re.compile(r".*/api/promo(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        ctx.route(re.compile(r".*/api/anon(\?.*)?$"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
        ctx.route(re.compile(r"https://api\.open-meteo\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(weather_payload())))
        ctx.route(re.compile(r"https://www\.ksponco\.or\.kr/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='[{"parking_sum":812}]'))
        ctx.route(re.compile(r"https://juchagak-seoul-proxy-.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://raw\.githubusercontent\.com/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"status":"off","rows":[]}'))
        ctx.route(re.compile(r"https://abacus\.jasoncameron\.dev/.*"),
                  lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
        ctx.route(re.compile(r"https://.*basemaps\.cartocdn\.com/.*"), lambda r: r.abort())
        ctx.route(re.compile(r"https://tile\.openstreetmap\.org/.*"), lambda r: r.abort())
    return ctx, logs


def wire(page, logs):
    page.on("console", lambda m: logs["console"].append(f"{m.type}: {m.text[:160]}") if m.type == "error" else None)
    page.on("pageerror", lambda e: logs["pageerror"].append(str(e)[:200]))
    page.on("response", lambda r: logs["bad"].append((r.status, r.url[:160])) if r.status >= 400 else None)


def close_overlays(page):
    page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
      if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
    page.wait_for_timeout(250)


def _extract(src, head):
    i = src.find(head)
    if i < 0:
        return ""
    j = src.find("\nfunction ", i + 5)
    return src[i:j if j > 0 else len(src)]


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man, css = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest"), read("style.css")
    pr, tr, an, legal = read("privacy.html"), read("terms.html"), read("analytics.js"), read("legal.js")
    ok("정적: 버전·캐시 6.6.33 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
       all(s in idx for s in ("style.css?v=6.6.33", "legal.js?v=6.6.33", "analytics.js?v=6.6.33", "app.js?v=6.6.33",
                              "sw.js?v=6.6.33", "manifest.webmanifest?v=6.6.33"))
       and "const VERSION = 'juchagak-6.6.33';" in sw and '"version": "6.6.33"' in man
       and "const VERSION = 'v6.6.33';" in appjs and "PRODID:-//juchagak//v6.6.33//KO" in appjs)
    ok("정적: privacy.html·terms.html legal.js?v=6.6.33 · 시행일 2026-12-30 그대로",
       "legal.js?v=6.6.33" in pr and "legal.js?v=6.6.33" in tr
       and "개정 공고 2026-12-30 · 시행일 2026-12-30" in pr and "개정 공고 2026-12-30 · 시행일 2026-12-30" in tr)
    ok("정적: analytics.js·법적 고지 시행일·후기 배너 가드 무변경 (GA4 G-CG581YNZ52 · announced/updated 2026-12-30 · REVIEW_EVENT_ENABLED=false)",
       "var GA4_MEASUREMENT_ID = 'G-CG581YNZ52';" in an
       and "window.gtag('set', 'send_page_view', false);" in an
       and "var announced = '2026-12-30';" in legal and "var updated = '2026-12-30';" in legal
       and "const REVIEW_EVENT_ENABLED = false;" in appjs)
    ok("정적: ① 「좌우로 넘겨 보세요」 홈 문구 0건 (app.js·index.html)",
       "좌우로 넘겨 보세요" not in appjs and "좌우로 넘겨 보세요" not in idx)
    home = _extract(appjs, "function homeHTML(v)")
    venue = _extract(appjs, "function venueHTML(v)")
    ok("정적: ② 홈 히어로 사진 위 lvlBadge 제거 · ☆ 즐겨찾기 · 제목/시설 줄 유지 · (상세 subHero 배지는 유지)",
       home and "lvlBadge" not in home
       and "favStarBtn(v.id, 'heroFav', v.name)" in home
       and "<h1>${v.name}</h1>" in home and "<p>${typeLabels(v)} · ${v.sub}</p>" in home
       and "lvlBadge" in venue)
    ok("정적: ② 홈 거점 레일 aria-label 유지(「거점 선택 — 좌우로 넘겨 고르세요」)",
       'id="venueRail" role="group" aria-label="거점 선택 — 좌우로 넘겨 고르세요"' in home
       and 'id="dateRail" role="group" aria-label="날짜 선택"' in home)
    ok("정적: ③ 요금 접두 — feeRateShort/withFee 신설 · 5개 meta 경로 모두 withFee · '10분 600원' 하드코딩 0건(app.js)",
       "function feeRateShort(v)" in appjs and "function withFee(v, meta)" in appjs
       and appjs.count("withFee(v,") >= 5
       and "withFee(v, nowParkingMeta(v, st))" in appjs
       and "withFee(v, mbits.join(' · '))" in appjs
       and "withFee(v, `최고 ${pk.pct}% (${hhmm(pk.h * 60)}) · 예상`)" in appjs
       and "10분 600원" not in appjs and "10분 600원" not in idx)
    ok("정적: ④ 내비 카드 — 「혼잡 분산 기준 입구 연결」 · 옛 설명 0건 · 「목적지 」 접두 제거 · 우회 전환 표시 유지",
       "<p class=\"qnWhy\">혼잡 분산 기준 입구 연결</p>" in appjs
       and "행사장 입구에서 제일 가깝고" not in appjs and "덜 막히는" not in appjs.split("function quickNavHTML")[1].split("\nfunction ")[0]
       and "${det ? '우회 전환 · ' : ''}${escH(shortTo)}" in appjs and "'목적지 '" not in appjs)
    jam = _extract(appjs, "function blockedNowHTML(v, inHero)")
    ok("정적: ⑤ 우회 카드 — 상단 「막힘 제보 · 익명 / 익명 클릭 수만…」 줄 제거 · 버튼·기준 줄·원래 추천으로 유지",
       jam and "jamTop" not in jam and "jamLive" not in jam and "jamBadge" not in jam
       and 'data-act="blockednow">${JAM_BTN_HTML}</button>' in jam
       and "익명 분산 집계" in jam and "data-act=\"resetdetour\"" in jam
       and "jamBaseShort(v, cur)" in jam)
    ok("정적: ⑤ 버튼 라벨 — JAM_BTN_HTML 「우회 입구 · 주차장 찾기 ›」 · 옛 라벨(지금 막히나요? 다른…) 0건",
       "const JAM_BTN_HTML = '우회 입구 · 주차장 찾기 <span class=\"jnGo\" aria-hidden=\"true\">›</span>';" in appjs
       and "지금 막히나요? 다른" not in appjs and "주차장 바로 찾기" not in appjs)
    ok("정적: ⑤ 복귀 배너(data-rcc=now)도 같은 JAM_BTN_HTML 사용",
       '<button class="jamBig" type="button" data-rcc="now">${JAM_BTN_HTML}</button>' in appjs)
    ok("정적: ⑤ 내비 열기 전 안내 시트 — 새 버튼 이름과 같은 문구 · 옛 문구 0건",
       "<b>[우회 입구 · 주차장 찾기]</b>를 눌러 주세요" in appjs and "[다른 입출구 · 우회 주차장 바로 찾기]" not in appjs)
    ok("정적: CSS — .jamBig 1줄 고정(white-space:nowrap) · .vMeta .vFee · .jamMeta 가운데 정렬 · .jamAnon 안 잘림",
       ".jamBig{" in css and "white-space:nowrap" in css.split(".jamBig{")[1].split("}")[0]
       and ".vMeta .vFee{" in css
       and ".jamMeta{display:flex; align-items:center; justify-content:center;" in css
       and ".jamAnon{flex:0 0 auto; white-space:nowrap}" in css)
    node = os.environ.get("NODE") or shutil_which("node")
    if node:
        for f in ("app.js", "sw.js", "legal.js", "analytics.js"):
            r = subprocess.run([node, "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
            if r.returncode != 0:
                ok("정적: node --check " + f, False, r.stderr.strip()[:200])
                return
        ok("정적: JS 문법(node --check) app.js·legal.js·sw.js·analytics.js", True)


def shutil_which(name):
    import shutil
    p = shutil.which(name)
    if p:
        return p
    try:
        import playwright
        cand = os.path.join(os.path.dirname(playwright.__file__), "driver", "node")
        if os.path.exists(cand):
            return cand
    except Exception:  # noqa: BLE001
        pass
    return ""


HOME_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const all = (s) => Array.from(document.querySelectorAll(s));
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const txt = (s) => { const e = q(s); return e ? clean(e.innerText) : null; };
  const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect();
    return { t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
      sw: e.scrollWidth, cw: e.clientWidth }; };
  const view = q('#view'); const vb = view ? Math.round(view.getBoundingClientRect().bottom) : innerHeight;
  const seq = ['.verdict2', '.vFallback', '.quickNav', '.jamNowCard', '.vEvent', '.meetShare', '.heroCta'];
  const overlaps = []; let prev = null, prevS = null;
  for (const s of seq) { const b = box(s); if (!b) continue;
    if (prev && b.t < prev.b - 1) overlaps.push([prevS, s, prev.b - b.t]); prev = b; prevS = s; }
  const jb = q('.jamBig');
  const jc = jb ? getComputedStyle(jb) : null;
  const clipped = [];
  ['.vMeta', '.jamCur', '.jamBase', '.jamAnon', '.qnTo', '.qnWhy', '.jamBig'].forEach((s) => {
    const e = q(s); if (!e) return;
    const cs = getComputedStyle(e);
    if (e.scrollWidth > e.clientWidth + 1 && (cs.overflow.includes('hidden') || cs.textOverflow === 'ellipsis')) {
      clipped.push([s, e.scrollWidth, e.clientWidth]);
    }
  });
  return {
    vw: innerWidth, vh: innerHeight, viewBottom: vb,
    docSw: document.documentElement.scrollWidth, docCw: document.documentElement.clientWidth,
    appSw: q('#app') ? q('#app').scrollWidth : null, appCw: q('#app') ? q('#app').clientWidth : null,
    viewSw: view ? view.scrollWidth : null, viewCw: view ? view.clientWidth : null,
    homeLvlBadge: all('.heroCard .heroPhoto .lvlBadge').length,
    subHeroLvlBadge: all('.subHero .lvlBadge').length,
    heroFav: all('.heroPhoto .heroFav').length,
    h1: txt('.heroTitle h1'), sub: txt('.heroTitle p'),
    viewHasHint: (view ? view.innerText : '').includes('좌우로 넘겨 보세요'),
    railLabel: q('#venueRail') ? q('#venueRail').getAttribute('aria-label') : null,
    vMeta: txt('.vMeta'), vMetaBox: box('.vMeta'), vFee: txt('.vMeta .vFee'),
    vMetaStrong: all('.vMeta strong').length, vMetaStrongTxt: txt('.vMeta strong'),
    qnKick: txt('.qnKick'), qnTo: txt('.qnTo'), qnWhy: txt('.qnWhy'), qnWhyBox: box('.qnWhy'), qnToBox: box('.qnTo'),
    jamTop: all('.jamNowCard .jamTop, .jamNowCard .jamLive, .jamNowCard .jamBadge').length,
    jamBig: jb ? clean(jb.innerText) : null, jamBigBox: box('.jamBig'),
    jamBigFs: jc ? jc.fontSize : null,
    jamBigOverflow: jb ? (jb.scrollWidth - jb.clientWidth) : null,
    jamBigScrollH: jb ? jb.scrollHeight : null, jamBigClientH: jb ? jb.clientHeight : null,
    jamMeta: txt('.jamMeta'), jamMetaBox: box('.jamMeta'), jamCurBox: box('.jamCur'),
    jamBase: txt('.jamBase'), jamAnon: txt('.jamAnon'),
    jamReset: all('.jamNowCard .jamReset').length,
    jamSwitched: !!document.querySelector('.jamNowCard.switched'),
    jamCardBox: box('.jamNowCard'), vEventBox: box('.vEvent'), meetShareBox: box('.meetShare'),
    overlaps, clipped,
    errs: (window.__errs || []).slice(0, 3)
  };
}"""


def check_home_layout(browser, base, live, tag, w, h, dark=False):
    ctx, logs = make_ctx(browser, width=w, height=h, live=live, dark=dark)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page.wait_for_timeout(1800)
    close_overlays(page)
    page.wait_for_timeout(300)
    m = page.evaluate(HOME_JS)
    pfx = f"[{tag} {w}×{h}{' 밤' if dark else ''}]"
    ok(pfx + " ① 거점 레일 위 「좌우로 넘겨 보세요」 없음 · 레일 aria-label 유지",
       (not m["viewHasHint"]) and bool(m["railLabel"]) and "거점 선택" in (m["railLabel"] or ""), m["railLabel"])
    ok(pfx + " ② 히어로 사진 위 중복 상태 배지 0 · ☆ 있음 · 제목 '올림픽공원' · 시설 줄(KSPO DOME…) 그대로",
       m["homeLvlBadge"] == 0 and m["heroFav"] >= 1 and m["h1"] == "올림픽공원"
       and "KSPO DOME" in (m["sub"] or "") and "올림픽홀" in (m["sub"] or ""), {"h1": m["h1"], "sub": m["sub"]})
    vm = m["vMeta"] or ""
    if live:
        vm_ok = (vm.startswith("10분 600원 · ") and "현재 주차 " in vm and "빈자리 약 " in vm
                 and re.search(r"\d\d:\d\d 기준", vm) is not None and "면" not in vm
                 and m["vFee"] == "10분 600원" and m["vMetaStrong"] == 1
                 and (m["vMetaStrongTxt"] or "").startswith("빈자리 약 "))
    else:
        vm_ok = (vm.startswith("10분 600원 · ") and "현재 주차 812 / 2,200대 (37%)" in vm and "빈자리 약 1,388대" in vm
                 and re.search(r"\d\d:\d\d 기준", vm) is not None and "면" not in vm and "예측" not in vm
                 and m["vFee"] == "10분 600원" and m["vMetaStrong"] == 1
                 and (m["vMetaStrongTxt"] or "").startswith("빈자리 약 "))
    ok(pfx + " ③ 신호등 meta 줄 — 「10분 600원」 + 현재 주차/빈자리(실시간) + 기준 시각 · 한글 단위 「면」 0",
       vm_ok, vm)
    ok(pfx + " ③ 요금 접두는 눌러 강조(굵게) · meta 줄 안 잘림",
       (m["vMetaBox"] or {}).get("h", 0) <= 32 and not [c for c in m["clipped"] if c[0] == ".vMeta"], m["vMetaBox"])
    ok(pfx + " ④ 내비 카드 — 오른쪽 「동2문 입구」 · 설명 「혼잡 분산 기준 입구 연결」 1줄",
       m["qnKick"] == "내비 바로 연결" and m["qnTo"] == "동2문 입구" and m["qnWhy"] == "혼잡 분산 기준 입구 연결"
       and (m["qnWhyBox"] or {}).get("h", 99) <= 16 and "목적지" not in (m["qnTo"] or ""),
       {"qnTo": m["qnTo"], "qnWhy": m["qnWhy"]})
    ok(pfx + " ⑤ 우회 카드 — 상단 「막힘 제보·익명」 줄 0 · 버튼 「우회 입구 · 주차장 찾기 ›」 1줄",
       m["jamTop"] == 0 and m["jamBig"] == "우회 입구 · 주차장 찾기 ›"
       and (m["jamBigOverflow"] or 0) <= 1 and m["jamBigScrollH"] <= m["jamBigClientH"] + 1
       and (m["jamBigBox"] or {}).get("h", 0) >= 48,
       {"jamBig": m["jamBig"], "box": m["jamBigBox"], "overflow": m["jamBigOverflow"]})
    ok(pfx + " ⑤ 기준 줄 — 「기준: 동2문 · P2 · 익명 분산 집계」 한 줄 · 옛 「기본 추천」 0 · 원래 추천 버튼 없음(기본 상태)",
       m["jamMeta"] == "기준: 동2문 · P2 · 익명 분산 집계" and (m["jamMetaBox"] or {}).get("h", 99) <= 16
       and m["jamReset"] == 0 and not m["jamSwitched"],
       {"jamMeta": m["jamMeta"], "h": (m["jamMetaBox"] or {}).get("h")})
    ok(pfx + " 겹침 0 (신호등→내비→우회→행사→공유→CTA) · 가로 넘침 0 · 핵심 줄 잘림 0 · 콘솔/예외 0",
       not m["overlaps"] and m["docSw"] <= m["docCw"] and (m["appSw"] or 0) <= (m["appCw"] or 0)
       and (m["viewSw"] or 0) <= (m["viewCw"] or 0) and not m["clipped"]
       and not logs["console"] and not logs["pageerror"] and not m["errs"],
       {"overlaps": m["overlaps"], "clipped": m["clipped"], "errs": m["errs"], "console": logs["console"][:2]})
    ok(pfx + " 첫 화면(스크롤 0) — 우회 버튼·기준 줄이 탭바 위로 들어옴",
       (m["jamMetaBox"] or {}).get("b", 0) <= m["viewBottom"] and (m["jamBigBox"] or {}).get("b", 0) <= m["viewBottom"],
       {"jamMetaB": (m["jamMetaBox"] or {}).get("b"), "viewBottom": m["viewBottom"]})
    if w >= 390:
        ok(pfx + " 390×844 첫 화면 — 우회 카드 통째로 + 행사 카드 첫 줄까지 보임(탭바 위)",
           (m["jamCardBox"] or {}).get("b", 0) <= m["viewBottom"]
           and (m["vEventBox"] or {}).get("t", 9999) < m["viewBottom"],
           {"jamCardB": (m["jamCardBox"] or {}).get("b"), "eventT": (m["vEventBox"] or {}).get("t"), "vb": m["viewBottom"]})
    p = os.path.join(DOWN, ("live_" if live else "local_") + f"{w}x{h}{'_dark' if dark else ''}_home.png")
    page.screenshot(path=p)
    # 스크롤 아래 − 행사·공유 카드 간격 확인용 캡처
    page.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = 560; }")
    page.wait_for_timeout(350)
    s2 = page.evaluate("""() => { const q=(s)=>document.querySelector(s); const b=(s)=>{const e=q(s); if(!e) return null; const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom)};};
      return { ev: b('.vEvent'), sh: b('.meetShare'), cta: b('.heroCta'), tb: (()=>{const t=q('#tabbar'); return t?Math.round(t.getBoundingClientRect().top):innerHeight;})() }; }""")
    ok(pfx + " 아래로 스크롤 — 행사·공유 카드가 겹침 없이 차례로 (행사 아래에 공유)",
       s2["ev"] and s2["sh"] and s2["sh"]["t"] >= s2["ev"]["b"] - 1 and s2["sh"]["b"] <= s2["cta"]["t"] + 1, s2)
    page.screenshot(path=p.replace("_home.png", "_home_scrolled.png"))
    ctx.close()
    return m


def check_venues(browser, base, live):
    ctx, logs = make_ctx(browser, width=390, height=844, live=live)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page.wait_for_timeout(1500)
    close_overlays(page)
    if not live:
        seen = {}
        for vid, fee in FEES.items():
            page.evaluate("(vid) => { const b = document.querySelector('.venue[data-id=\"' + vid + '\"]'); if (b) b.click(); }", vid)
            page.wait_for_timeout(650)
            d = page.evaluate("""() => { const q=(s)=>document.querySelector(s); const c=(s)=>{const e=q(s); return e?(e.innerText||'').replace(/\\s+/g,' ').trim():null;};
              return { venId: state.venId, vMeta: c('.vMeta'), vFee: c('.vMeta .vFee'), jamMeta: c('.jamMeta'), qnTo: c('.qnTo'), qnWhy: c('.qnWhy'),
                sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                jamMetaH: q('.jamMeta') ? Math.round(q('.jamMeta').getBoundingClientRect().height) : null }; }""")
            seen[vid] = d
            livev = vid == "olpark"
            good = (d["venId"] == vid and (d["vMeta"] or "").startswith(fee + " · ")
                    and "빈자리 약 " in (d["vMeta"] or "") and "현재 주차" in (d["vMeta"] or "")
                    and (d["jamMeta"] or "").startswith("기준: ") and (d["jamMeta"] or "").endswith("· 익명 분산 집계")
                    and "혼잡 분산 기준 입구 연결" == d["qnWhy"] and d["sw"] <= d["cw"]
                    and (d["jamMetaH"] or 99) <= 16)
            if livev:
                good = good and "(예측)" not in (d["vMeta"] or "") and "기준" in (d["vMeta"] or "")
            else:
                good = good and "(예측)" in (d["vMeta"] or "") and "현재 주차 약 " in (d["vMeta"] or "")
            ok(f"[거점 {vid}] 요금 「{fee}」 동적 표시 · {'실시간(기준)' if livev else '실측 없음 → (예측)'} · 기준 줄「{d['jamMeta']}」· 한 줄",
               good, d)
        ok("[거점 8곳] 요금이 거점마다 다름(올림픽공원 값 하드코딩 0)",
           len({v["vFee"] for v in seen.values()}) == 8 and all(v["vFee"] == FEES[k] for k, v in seen.items()),
           {k: v["vFee"] for k, v in seen.items()})
        page.evaluate("() => { const b = document.querySelector('.venue[data-id=\"olpark\"]'); if (b) b.click(); }")
        page.wait_for_timeout(600)
    else:
        d = page.evaluate("""() => { const q=(s)=>document.querySelector(s); const c=(s)=>{const e=q(s); return e?(e.innerText||'').replace(/\\s+/g,' ').trim():null;};
          return { vMeta: c('.vMeta'), vFee: c('.vMeta .vFee'), jamMeta: c('.jamMeta'), qnWhy: c('.qnWhy') }; }""")
        ok("[LIVE] 실배포 홈 — vMeta 요금 접두 「10분 600원」 · 빈자리 약 · 기준 · 기준 줄 · 혼잡 분산 기준 입구 연결",
           (d["vMeta"] or "").startswith("10분 600원 · ") and "빈자리 약 " in (d["vMeta"] or "")
           and d["vFee"] == "10분 600원" and (d["jamMeta"] or "") == "기준: 동2문 · P2 · 익명 분산 집계"
           and d["qnWhy"] == "혼잡 분산 기준 입구 연결" and not logs["pageerror"], d)
    ctx.close()


def check_detour(browser, base):
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page.wait_for_timeout(1500)
    close_overlays(page)
    page.evaluate("() => { const b = document.querySelector('.jamBig'); if (b) b.click(); }")
    page.wait_for_timeout(900)
    modal = page.evaluate("""() => { const m = document.querySelector('#modalWrap'); return { open: !!(m && !m.hidden), t: m ? m.innerText.slice(0, 200) : '' }; }""")
    ok("[우회] 버튼 클릭 → 우회 전환 시트 열림(「방향을 바꿨어요」)", modal["open"] and "방향을 바꿨어요" in modal["t"], modal["t"][:80])
    page.evaluate("() => { const x = document.querySelector('#modalWrap [data-mclose]'); if (x) x.click(); }")
    page.wait_for_timeout(500)
    d = page.evaluate("""() => { const q=(s)=>document.querySelector(s); const c=(s)=>{const e=q(s); return e?(e.innerText||'').replace(/\\s+/g,' ').trim():null;};
      const r=(s)=>{const e=q(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top), b:Math.round(b.bottom), h:Math.round(b.height), sw:e.scrollWidth, cw:e.clientWidth};};
      return { switched: !!q('.jamNowCard.switched'), jamMeta: c('.jamMeta'), jamCur: c('.jamCur'), jamBase: c('.jamBase'),
        reset: !!q('.jamReset'), jamBig: c('.jamBig'), cur: r('.jamCur'), meta: r('.jamMeta'), card: r('.jamNowCard'),
        qnTo: c('.qnTo'), vb: Math.round(q('#view').getBoundingClientRect().bottom),
        sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }; }""")
    ok("[우회] 전환 뒤 홈 카드 — switched · 「지금 안내: … · 익명 분산 집계」 1줄 · 「원래 추천으로」 노출 · 버튼 라벨 그대로",
       d["switched"] and (d["jamCur"] or "").startswith("지금 안내: ") and (d["jamCur"] or "").endswith("· 익명 분산 집계")
       and (d["jamMeta"] or "").startswith("지금 안내: ") and "익명 분산 집계" in (d["jamMeta"] or "")
       and d["reset"] and d["jamBig"] == "우회 입구 · 주차장 찾기 ›"
       and (d["cur"] or {}).get("h", 99) <= 16 and d["sw"] <= d["cw"] and (d["cur"] or {}).get("sw", 0) <= (d["cur"] or {}).get("cw", 0) + 1,
       {"jamCur": d["jamCur"], "jamMeta": d["jamMeta"], "cur": d["cur"], "qnTo": d["qnTo"], "reset": d["reset"], "switched": d["switched"]})
    ok("[우회] 전환 뒤에도 내비 카드 제목은 「우회 전환 · …」 (목적지 접두 없음)",
       (d["qnTo"] or "").startswith("우회 전환 · ") and "목적지" not in (d["qnTo"] or ""), d["qnTo"])
    page.screenshot(path=os.path.join(DOWN, "local_390x844_detour.png"))
    page.evaluate("() => { const b = document.querySelector('.jamReset'); if (b) b.click(); }")
    page.wait_for_timeout(700)
    close_overlays(page)
    page.wait_for_timeout(300)
    back = page.evaluate("""() => { const q=(s)=>document.querySelector(s); const c=(s)=>{const e=q(s); return e?(e.innerText||'').replace(/\\s+/g,' ').trim():null;};
      return { jamMeta: c('.jamMeta'), reset: !!q('.jamReset'), switched: !!q('.jamNowCard.switched'), qnTo: c('.qnTo') }; }""")
    ok("[우회] 「원래 추천으로」 → 「기준: 동2문 · P2 · 익명 분산 집계」 복귀 · 원래 추천 버튼 사라짐",
       back["jamMeta"] == "기준: 동2문 · P2 · 익명 분산 집계" and not back["reset"] and not back["switched"]
       and back["qnTo"] == "동2문 입구", back)
    ctx.close()


def check_navguide_and_returncue(browser, base):
    ctx, logs = make_ctx(browser, width=390, height=844)
    page = ctx.new_page()
    wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page.wait_for_timeout(1500)
    close_overlays(page)
    page.evaluate("() => { window.__navTestNoJump = true; const a = document.querySelector('.quickNav .navBtn'); if (a) a.click(); }")
    page.wait_for_timeout(600)
    ng = page.evaluate("""() => { const m = document.querySelector('#modalWrap'); return m && !m.hidden ? m.innerText.replace(/\\s+/g, ' ') : ''; }""")
    ok("[안내 시트] 「우회 입구 · 주차장 찾기」를 눌러 주세요 · 옛 「[다른 입출구 · 우회 주차장 바로 찾기]」 0건",
       "도착 전, 이것만 기억해 주세요" in ng and "[우회 입구 · 주차장 찾기]를 눌러 주세요" in ng
       and "다른 입출구 · 우회 주차장 바로 찾기" not in ng, ng[:160])
    page.evaluate("() => { const x = document.querySelector('#modalWrap [data-mclose]'); if (x) x.click(); }")
    page.wait_for_timeout(300)
    ctx.close()

    # 내비 복귀 배너 — 오늘·방금 내비 간 기록을 심고 새로 열기
    ctx2, logs2 = make_ctx(browser, width=390, height=844)
    page2 = ctx2.new_page()
    wire(page2, logs2)
    page2.goto(base, wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page2.wait_for_timeout(1200)
    close_overlays(page2)
    page2.evaluate("""() => { const d = new Date(); const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
      localStorage.setItem('juchagak.navaway.v1', JSON.stringify({ venueId: 'olpark', venueName: '올림픽공원', entry: '동2문 입구 · P2 주차장', at: Date.now(), date: iso })); }""")
    page2.reload(wait_until="domcontentloaded")
    page2.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=15000)
    page2.wait_for_timeout(1500)
    rc = page2.evaluate("""() => { const b = document.querySelector('#returnCue'); if (!b) return null;
      const btn = b.querySelector('.jamBig'); const r = btn ? btn.getBoundingClientRect() : null;
      return { hidden: b.hidden, text: (b.innerText || '').replace(/\\s+/g, ' ').trim(),
        btn: btn ? btn.innerText.replace(/\\s+/g, ' ').trim() : null,
        btnOverflow: btn ? btn.scrollWidth - btn.clientWidth : null, btnH: r ? Math.round(r.height) : null }; }""")
    ok("[복귀 배너] 「내비에서 돌아오셨나요?」 + 버튼 「우회 입구 · 주차장 찾기 ›」 1줄 · 옛 라벨 0",
       rc and not rc["hidden"] and "내비에서 돌아오셨나요?" in rc["text"] and rc["btn"] == "우회 입구 · 주차장 찾기 ›"
       and (rc["btnOverflow"] or 0) <= 1 and "지금 막히나요" not in rc["text"] and not logs2["pageerror"], rc)
    page2.screenshot(path=os.path.join(DOWN, "local_390x844_returncue.png"))
    ctx2.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default=LIVE_URL_DEFAULT)
    a = ap.parse_args()
    os.makedirs(DOWN, exist_ok=True)
    if not a.live:
        static_checks()
    httpd = None if a.live else serve(ROOT)
    base = a.url if a.live else f"http://127.0.0.1:{PORT}/"
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)
        check_home_layout(browser, base, a.live, "LIVE" if a.live else "로컬", 390, 844)
        check_home_layout(browser, base, a.live, "LIVE" if a.live else "로컬", 360, 780)
        if not a.live:
            check_home_layout(browser, base, a.live, "로컬", 390, 844, dark=True)
            check_detour(browser, base)
            check_venues(browser, base, a.live)
            check_navguide_and_returncue(browser, base)
        else:
            check_venues(browser, base, a.live)
        browser.close()
    if httpd:
        httpd.shutdown()
    json.dump({"results": results}, open(os.path.join(DOWN, "report_live.json" if a.live else "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== {'LIVE' if a.live else 'LOCAL'}: {len(results) - len(fail)}/{len(results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
