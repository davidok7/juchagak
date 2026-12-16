#!/usr/bin/env python3
"""주차각 v6.6.2 검증 — 390×844 모바일 에뮬레이션(Playwright/Chromium)

확인 항목 (v6.6.2 마무리)
  · '면'→'대'/'빈자리' 통일 + `빈자리 약 N대` 굵은 강조 (실시간·예측 동일)
  · 홈 첫 화면(390×844) 하단 탭바 위(≤774px)에 우회 버튼 + 기본 추천 + 공유 줄 + 안내까지 온전히,
    다음 버튼(heroCta)은 탭바 아래로 완전히 숨김 — 8개 거점 전수 확인
  · 헤더 `방금 확인 HH:MM` = 본문 `HH:MM 기준` 시각 일치
  · 정보 시트 디버그 문구 순화(날씨 정보 불러오는 중 / 예정된 공연·전시 N건 / 연동 준비 중)
  · `개인정보 없이 분산 안내만 집계해요`
  · 공유 미리보기 max-height 290 · 줄간격 1.45 → 끝줄(`주차각 앱 다운받기`) 스크롤 없이 전부 보임
  · 복귀 배너 슬림(≤110px) + 1회성 안내 문구 + 닫으면 그 세션·건에서 다시 안 뜸
  · 실시간 미연결 거점: '실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다' 한 줄
  · 개인정보처리방침: Abacus 해외 전송·개인식별정보·위치정보 미저장 문장 확인
스크린샷: downloads/juchagak_v662_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v662_verify")
PORT = 8152
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

USER_FILES = ["app.js", "style.css", "index.html", "data.js", "legal.js", "privacy.html",
              "terms.html", "sw.js", "manifest.webmanifest", "map.js", "kakaomap.js", "fee.js",
              "mapdata.js", "mapdata_geo.js"]
OLD_COPY = [
    "잔여 약", "면 (", "익명 제보 · 분산 클릭만 집계해요", "연결 대기", "KOPIS 공연 0건",
    "주변 공영주차장 0곳", "관광공사 축제 0건", "연결 실패 —", "실시간 ${pad(at.getHours())"
]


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
    ap.add_argument("--url", default="", help="검증할 주소 (비우면 로컬 폴더를 http 로 띄움)")
    ap.add_argument("--tag", default="", help="스크린샷 파일 접두어")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    results = []
    console_errors = []
    console_logs = []
    page_errors = []

    def ok(name, cond, extra=""):
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:600]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    # ---------------------------------------------------------------- 정적 검사
    def _nocmt(t):
        return re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    blob = "\n".join(_nocmt(open(os.path.join(ROOT, f), encoding="utf-8").read()) for f in USER_FILES if os.path.exists(os.path.join(ROOT, f)))
    hits = [w for w in OLD_COPY if w in blob]
    ok("v6.6.2 옛 문구·디버그 문구 전수 제거", not hits, hits)
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    appjs = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    legal = open(os.path.join(ROOT, "legal.js"), encoding="utf-8").read()
    priv = open(os.path.join(ROOT, "privacy.html"), encoding="utf-8").read()
    terms = open(os.path.join(ROOT, "terms.html"), encoding="utf-8").read()
    ok("index.html 캐시 ?v=6.6.2", "app.js?v=6.6.2" in idx and "style.css?v=6.6.2" in idx
       and "sw.js?v=6.6.2" in idx and "manifest.webmanifest?v=6.6.2" in idx and "?v=6.6.1" not in idx)
    ok("og:image ?v=662", idx.count("assets/og-juchagak.png?v=662") >= 2 and "?v=661" not in idx)
    ok("app.js/sw.js/manifest v6.6.2",
       "const VERSION = 'v6.6.2'" in appjs and "juchagak-6.6.2" in sw and man.get("version") == "6.6.2")
    ok("privacy/terms legal.js?v=6.6.2", "legal.js?v=6.6.2" in priv and "legal.js?v=6.6.2" in terms)
    ok("'대' 표기 + <strong>빈자리 약 N대</strong> 코드",
       "빈자리 약 ${remain.toLocaleString()}대</strong>" in appjs and "잔여 약" not in appjs
       and "${cap.toLocaleString()}대 (" in appjs and "면 (" not in appjs)
    ok("헤더 '방금 확인' 문구 코드", "방금 확인 ${pad(at.getHours())}" in appjs)
    ok("ANON_IDLE_TEXT 순화 코드", "const ANON_IDLE_TEXT = '개인정보 없이 분산 안내만 집계해요'" in appjs)
    ok("실시간 미연결 한 줄 코드", "실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다" in appjs)
    ok("복귀 배너 1회성 코드", "RC_DISMISS_KEY" in appjs and "1회성 안내 · 닫으면 다시 안 떠요" in appjs
       and "sessionStorage.setItem(RC_DISMISS_KEY" in appjs)
    ok("legality — Abacus 해외 전송·개인식별정보·위치정보 미저장 문장",
       "익명 이용 통계 집계를 위해 해외 외부 서비스(Abacus, abacus.jasoncameron.dev)로 단순 클릭 횟수가 전송될 수 있으며" in legal
       and "개인식별정보·위치정보는 수집·저장하지 않습니다" in legal)

    counters = {}

    def handle_abacus(route):
        parts = route.request.url.split("/")
        action = parts[3] if len(parts) > 3 else ""
        key = parts[5] if len(parts) > 5 else ""
        if action == "hit":
            counters[key] = counters.get(key, 0) + 1
            val = counters[key]
        else:
            val = counters.get(key, 0)
        route.fulfill(status=200, content_type="application/json; charset=utf-8",
                      body=json.dumps({"value": val}))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])

        def mk_ctx():
            c = browser.new_context(
                viewport={"width": 390, "height": 844}, device_scale_factor=3,
                is_mobile=True, has_touch=True, user_agent=UA,
                locale="ko-KR", timezone_id="Asia/Seoul", accept_downloads=True)
            c.add_init_script("""
              window.__copied = [];
              window.__closeCalled = 0;
              try { window.close = function () { window.__closeCalled = (window.__closeCalled || 0) + 1; console.log('__TEST_WINDOW_CLOSE_CALLED__'); }; } catch (e) {}
              try {
                Object.defineProperty(navigator, 'clipboard', {
                  configurable: true,
                  value: { writeText: (t) => { window.__copied.push(String(t)); return Promise.resolve(); } }
                });
              } catch (e) {}
              const _ec = document.execCommand ? document.execCommand.bind(document) : null;
              document.execCommand = function (cmd) {
                if (String(cmd).toLowerCase() === 'copy') {
                  const a = document.activeElement;
                  window.__copied.push('exec:' + (a && a.value ? a.value : ''));
                  return true;
                }
                return _ec ? _ec(cmd) : false;
              };
            """)
            c.route("https://abacus.jasoncameron.dev/**", handle_abacus)
            c.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
                status=200, content_type="application/json; charset=utf-8",
                body=json.dumps([{"parking_sum": 1047}])))
            c.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
            pg = c.new_page()
            pg.on("console", lambda m: (console_logs.append(m.text), console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None))
            pg.on("pageerror", lambda e: page_errors.append(str(e)))
            return c, pg

        ctx, page = mk_ctx()
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(300)

        def shot(name):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path)
            return path

        # 실시간 주차대수 1,047대 / 2,200대 (06:53 기준) 상태를 고정해 검증
        page.evaluate("""() => {
          state.live.parking = 1047;
          state.live.at = new Date(2026, 11, 17, 6, 53, 7);
          render(null);
          document.querySelector('#view').scrollTop = 0;
        }""")
        page.wait_for_timeout(400)
        st = page.evaluate("""() => {
          const q = (s) => document.querySelector(s);
          const rect = (s) => { const e = q(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: Math.round(b.top*10)/10, bottom: Math.round(b.bottom*10)/10, h: Math.round(b.height*10)/10, w: Math.round(b.width*10)/10}; };
          return {
            tabbar: rect('.tabbar'), view: rect('#view'), jamCard: rect('.heroCard .jamNowCard'),
            jamBig: rect('.heroCard .jamNowCard .jamBig'), jamMeta: rect('.heroCard .jamMeta'),
            jamHint: rect('.heroCard .jamHint'), heroCta: rect('.heroCta'), heroPhoto: rect('.heroPhoto'),
            bread4: rect('.bread4'), bcs: document.querySelectorAll('.bread4 .bc').length,
            vFallbackHome: document.querySelectorAll('.heroCard .vFallback').length,
            vWord: q('.verdict2 .vWord') ? q('.verdict2 .vWord').innerText : '',
            vBasis: q('.verdict2 .vBasis') ? q('.verdict2 .vBasis').innerText : '',
            vLine: q('.verdict2 .vLine') ? q('.verdict2 .vLine').innerText : '',
            vMeta: q('.verdict2 .vMeta') ? q('.verdict2 .vMeta').innerText : '',
            vMetaHTML: q('.verdict2 .vMeta') ? q('.verdict2 .vMeta').innerHTML : '',
            strongCount: document.querySelectorAll('.verdict2 .vMeta strong').length,
            strongText: q('.verdict2 .vMeta strong') ? q('.verdict2 .vMeta strong').innerText : '',
            tone: q('.heroCard') ? q('.heroCard').dataset.tone : '',
            liveChip: q('#liveTxt') ? q('#liveTxt').innerText : '',
            liveChipCls: q('#liveChip') ? q('#liveChip').className : '',
            jamBadge: q('.heroCard .jamBadge') ? q('.heroCard .jamBadge').innerText : '',
            jamMetaText: q('.heroCard .jamMeta') ? q('.heroCard .jamMeta').innerText : '',
            jamHintText: q('.heroCard .jamHint') ? q('.heroCard .jamHint').innerText : '',
            docW: document.documentElement.scrollWidth, winW: window.innerWidth
          };
        }""")
        print("HOME_STATE", json.dumps(st, ensure_ascii=False), flush=True)

        ok("탭바 상단 779px · 가로 넘침 없음", abs(st["tabbar"]["top"] - 779) <= 1 and st["docW"] <= st["winW"] + 1,
           {"tabbar": st["tabbar"], "docW": st["docW"]})
        ok("첫 화면: 우회 버튼 + 기본 추천 + 공유 줄 + 안내까지 탭바 위(≤774)에 온전히",
           st["jamMeta"] and st["jamMeta"]["bottom"] <= 774
           and st["jamHint"] and st["jamHint"]["bottom"] <= 774
           and st["jamCard"] and st["jamCard"]["bottom"] <= 774
           and st["jamBig"]["bottom"] <= 774,
           {"jamMeta": st["jamMeta"], "jamHint": st["jamHint"], "jamCard": st["jamCard"]})
        ok("첫 화면: 다음 버튼(heroCta)은 탭바 위로 반쯤 새지 않고 완전히 아래로 숨김",
           st["heroCta"] and st["heroCta"]["top"] >= st["tabbar"]["top"] - 0.5,
           {"heroCta": st["heroCta"], "tabbarTop": st["tabbar"]["top"]})
        ok("히어로 사진 높이 124px · 4요소 유지", st["heroPhoto"] and abs(st["heroPhoto"]["h"] - 124) <= 1
           and st["bcs"] == 4 and st["bread4"]["h"] > 100, {"photo": st["heroPhoto"], "bread4": st["bread4"]})
        ok("'면'→'대' 통일: 현재 주차 1,047 / 2,200대 (48%) · 빈자리 약 1,153대 · 06:53 기준",
           st["vMeta"] == "현재 주차 1,047 / 2,200대 (48%) · 빈자리 약 1,153대 · 06:53 기준"
           and "면" not in st["vMeta"], st["vMeta"])
        ok("`빈자리 약 1,153대` 굵은 강조(<strong>)", st["strongCount"] == 1 and st["strongText"] == "빈자리 약 1,153대",
           {"strongCount": st["strongCount"], "strongText": st["strongText"]})
        ok("헤더 '방금 확인 06:53' = 본문 '06:53 기준' 시각 일치",
           st["liveChip"] == "방금 확인 06:53" and "06:53 기준" in st["vMeta"]
           and "실시간 " not in st["liveChip"] and "on" in st["liveChipCls"], st["liveChip"])
        ok("익명 배지 순화 — '개인정보 없이 분산 안내만 집계해요'",
           st["jamBadge"] == "개인정보 없이 분산 안내만 집계해요", st["jamBadge"])
        ok("홈: 현재 실시간 기준 + 오늘 피크 분리 유지",
           st["vWord"].startswith("현재 ") and st["vBasis"] == "지금 실시간 기준" and st["tone"] == "ok"
           and st["vLine"].startswith("오늘 피크 "), {"vWord": st["vWord"], "vBasis": st["vBasis"], "line": st["vLine"]})
        ok("실시간 거점(올림픽공원)에는 미제공 안내 한 줄 없음", st["vFallbackHome"] == 0, st["vFallbackHome"])
        shot("01_home")

        # ---------------------------------------------------- 8개 거점 전수 첫 화면 확인
        venue_layouts = []
        for vid in ["olpark", "jamsil", "gocheok", "coex", "yeouido", "sac", "bexco", "seoulgrand"]:
            page.evaluate("""(vid) => { state.venId = vid; state.date = isoDate(); state.live.parking = 1047;
                state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null);
                document.querySelector('#view').scrollTop = 0; }""", vid)
            page.wait_for_timeout(200)
            m = page.evaluate("""() => {
                const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top:+b.top.toFixed(1), bottom:+b.bottom.toFixed(1)}; };
                const q = (s) => document.querySelector(s);
                return { vid: state.venId, live: !!statusNow(venue(), state.date).live,
                  jamCard: r('.heroCard .jamNowCard'), jamMeta: r('.heroCard .jamMeta'), jamHint: r('.heroCard .jamHint'),
                  heroCta: r('.heroCta'), tbar: r('.tabbar'),
                  vFallback: q('.heroCard .vFallback') ? q('.heroCard .vFallback').innerText : '',
                  vMeta: q('.verdict2 .vMeta') ? q('.verdict2 .vMeta').innerText : '',
                  strong: q('.verdict2 .vMeta strong') ? q('.verdict2 .vMeta strong').innerText : '' };
            }""")
            venue_layouts.append(m)
        print("VENUE_LAYOUTS", json.dumps([{k: v for k, v in x.items() if k in ('vid', 'live', 'jamCard', 'jamMeta', 'jamHint', 'heroCta', 'vFallback', 'vMeta')} for x in venue_layouts], ensure_ascii=False), flush=True)
        ok("8개 거점 모두: 우회 버튼·추천·공유 줄·안내가 탭바 위(≤774)에 온전히",
           all(x["jamCard"] and x["jamCard"]["bottom"] <= 774 and x["jamHint"] and x["jamHint"]["bottom"] <= 774 for x in venue_layouts),
           {x["vid"]: x["jamCard"]["bottom"] if x["jamCard"] else None for x in venue_layouts})
        ok("8개 거점 모두: 다음 버튼(heroCta) 탭바 아래로 숨김",
           all(x["heroCta"] and x["heroCta"]["top"] >= 779 - 0.5 for x in venue_layouts),
           {x["vid"]: x["heroCta"]["top"] if x["heroCta"] else None for x in venue_layouts})
        nonlive = [x for x in venue_layouts if not x["live"]]
        ok("실시간 미연결 거점: '실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다' 한 줄",
           len(nonlive) == 7 and all(x["vFallback"] == "실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다" for x in nonlive),
           [(x["vid"], x["vFallback"]) for x in nonlive[:2]])
        ok("예측 거점도 '대' + 강조: 현재 주차 약 N / M대 (P%) · 빈자리 약 R대 (예측)",
           all(("현재 주차 약 " in x["vMeta"] and "/ " in x["vMeta"] and "대 (" in x["vMeta"]
                and "빈자리 약 " in x["vMeta"] and "(예측)" in x["vMeta"] and "면" not in x["vMeta"]
                and x["strong"].startswith("빈자리 약 ")) for x in nonlive),
           nonlive[0]["vMeta"] if nonlive else "")
        page.evaluate("""() => { state.venId = 'jamsil'; state.date = isoDate(); state.live.parking = 1047;
            state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null);
            document.querySelector('#view').scrollTop = 0; }""")
        page.wait_for_timeout(300)
        shot("02_home_jamsil_pred")

        # 거점 8곳 연속 렌더 뒤 렌더러 누적으로 스크린샷이 죽지 않도록 브라우저를 새로 띄워 이어서 검증
        page.close(); ctx.close(); browser.close()
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        ctx, page = mk_ctx()
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(300)
        page.evaluate("""() => { state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null); }""")
        page.wait_for_timeout(400)

        # ---------------------------------------------------- 정보 시트 — 디버그 문구 순화
        page.click("#infoBtn")
        page.wait_for_timeout(500)
        sheet_txt = page.locator("#sheetBody").inner_text() if page.locator("#sheetBody").count() else ""
        bad_dev = [w for w in ["연결 대기", "연결 실패", "0곳", "0건", "0개", "KOPIS 공연 0", "관광공사 축제 0",
                               "8088", "Cloud Run", "노트북 PC"] if w in sheet_txt]
        ok("정보 시트 — 디버그 0건/대기 문구 없음", not bad_dev, bad_dev)
        ok("정보 시트 — 기상청 단기예보 '날씨 정보 불러오는 중'",
           "기상청 단기예보\n날씨 정보 불러오는 중" in sheet_txt, sheet_txt[sheet_txt.find("기상청 단기예보"):][:60])
        ok("정보 시트 — 공공 API 데이터 자연어 요약('예정된 공연·전시 N건 · 축제 N건' 또는 '연동 정보 준비 중')",
           ("예정된 공연·전시" in sheet_txt and "축제" in sheet_txt) or "연동 정보 준비 중" in sheet_txt,
           sheet_txt[sheet_txt.find("공공 API 데이터"):][:120])
        ok("정보 시트 — 데이터 연동 현황에 '연동 준비 중' 표기('연결 대기' 아님)",
           "연동 준비 중" in sheet_txt and "연결 대기" not in sheet_txt)
        ok("정보 시트 — 버전 v6.6.2 표기", "주차각 v6.6.2" in sheet_txt, sheet_txt[-80:])
        shot("03_info_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 공유 미리보기 — 끝줄까지 스크롤 없이
        page.evaluate("""() => { state.venId = 'olpark'; state.date = isoDate(); state.live.parking = 1047;
            state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null); delete navigator.share; }""")
        page.wait_for_timeout(300)
        page.locator(".jamShare").first.click()
        page.wait_for_timeout(500)
        sp = page.evaluate("""() => {
            const t = document.querySelector('#sharePreview'); if (!t) return null;
            const c = getComputedStyle(t); const b = t.getBoundingClientRect();
            const box = document.querySelector('#modalWrap .modalBox').getBoundingClientRect();
            const act = document.querySelector('#modalWrap .shAct').getBoundingClientRect();
            return { clientH: t.clientHeight, scrollH: t.scrollHeight, maxH: c.maxHeight, lh: c.lineHeight,
              pad: c.padding, top0: t.scrollTop, noScroll: t.clientHeight >= t.scrollHeight - 1,
              text: t.value, previewBottom: b.bottom, boxTop: box.top, actBottom: act.bottom, vh: innerHeight };
        }""")
        ok("공유 미리보기 max-height 290 · 줄간격 1.45", sp and sp["maxH"] == "290px" and sp["lh"] == "17.4px", sp and {k: sp[k] for k in ("maxH", "lh", "pad")})
        ok("공유 미리보기 끝줄까지 스크롤 없이 전부 보임(100%)",
           sp and sp["noScroll"] and sp["clientH"] <= 290 and sp["scrollH"] <= 290
           and sp["text"].rstrip().endswith("📲 주차각 앱 다운받기: https://davidok7.github.io/juchagak/"),
           sp and {k: sp[k] for k in ("clientH", "scrollH", "maxH", "noScroll")})
        ok("공유 미리보기·버튼이 390×844 모달 안에 들어감",
           sp and sp["boxTop"] >= 0 and sp["previewBottom"] <= sp["vh"] and sp["actBottom"] <= sp["vh"],
           sp and {k: sp[k] for k in ("boxTop", "previewBottom", "actBottom", "vh")})
        shot("04_share_default")
        # 본문 복사 클릭 시에만 복사 (기존 동작 회귀)
        copied0 = page.evaluate("window.__copied.length")
        page.click('[data-mact="share-copy"]')
        page.wait_for_timeout(300)
        copied1 = page.evaluate("window.__copied.length")
        ok("공유 시트 열 때 자동 복사 없음 · [본문 복사] 클릭 시에만 복사", copied0 == 0 and copied1 == 1, [copied0, copied1])
        page.evaluate("() => { modalClose(); }")
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 복귀 배너 — 슬림 + 1회성
        page.evaluate("""() => {
            safeJsonSet(NAV_AWAY_KEY, { venueId: venue().id, venueName: venue().name,
              entry: activeEntryPlan(venue()).pair, at: Date.now(), date: isoDate() });
            state.navAway = currentNavAway(); state.justReturned = true; updateReturnCue();
        }""")
        page.wait_for_timeout(300)
        rc = page.evaluate("""() => {
            const e = document.querySelector('#returnCue .rcCard'); if (!e) return null;
            const b = e.getBoundingClientRect();
            return { top: +b.top.toFixed(1), bottom: +b.bottom.toFixed(1), h: +b.height.toFixed(1),
              text: e.innerText, xlabel: document.querySelector('.rcX')?.getAttribute('aria-label') || '',
              btnH: document.querySelector('#returnCue .jamBig').getBoundingClientRect().height };
        }""")
        ok("복귀 배너 슬림 — 높이 ≤ 110px (v6.6.1 134.9px 대비)", rc and rc["h"] <= 110,
           rc and {"h": rc["h"], "btnH": rc["btnH"]})
        ok("복귀 배너 1회성 안내 문구 + 닫기 라벨",
           rc and "1회성 안내 · 닫으면 다시 안 떠요" in rc["text"] and "다시 띄우지 않아요" in rc["xlabel"]
           and "🚘" in rc["text"] and "지금 막히나요?" in rc["text"], rc and rc["text"][:120])
        shot("05_return_cue")
        page.click("#returnCue .rcX")
        page.wait_for_timeout(300)
        after = page.evaluate("""() => ({ hidden: document.querySelector('#returnCue').hidden,
            navaway: localStorage.getItem('juchagak.navaway.v1'),
            dismissed: sessionStorage.getItem('juchagak.returncue.dismissed.v1'),
            justReturned: state.justReturned })""")
        ok("복귀 배너 × 닫기 → 즉시 숨김 + 세션 1회성 기록", after["hidden"] and after["navaway"] is None
           and after["dismissed"] and not after["justReturned"], after)
        page.evaluate("""() => {
            const d = JSON.parse(sessionStorage.getItem('juchagak.returncue.dismissed.v1'));
            safeJsonSet(NAV_AWAY_KEY, { venueId: venue().id, venueName: venue().name, entry: 'x', at: d.at, date: isoDate() });
            state.navAway = currentNavAway(); state.justReturned = true; updateReturnCue();
        }""")
        page.wait_for_timeout(200)
        ok("닫은 같은 내비 건은 세션에서 다시 안 뜸", page.evaluate("() => document.querySelector('#returnCue').hidden") is True)
        page.evaluate("""() => {
            safeJsonSet(NAV_AWAY_KEY, { venueId: venue().id, venueName: venue().name, entry: 'x', at: Date.now() + 5, date: isoDate() });
            state.navAway = currentNavAway(); state.justReturned = true; updateReturnCue();
        }""")
        page.wait_for_timeout(200)
        ok("새 내비 건은 다시 안내(1회성 기록은 건 단위)",
           page.evaluate("() => document.querySelector('#returnCue').hidden") is False)
        page.evaluate("() => { clearNavAway(); }")
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 우회 전환 회귀(카드 레이아웃 유지)
        page.evaluate("""() => {
          ['juchagak.detour.v1','juchagak.blocked.v1','juchagak.anon.v1'].forEach(k => localStorage.removeItem(k));
          state.detours = {}; state.blocked = {}; state.anon = { remote: {}, pending: {} };
          state.venId = 'olpark'; state.date = isoDate();
          state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null);
          document.querySelector('#view').scrollTop = 0;
        }""")
        page.wait_for_timeout(300)
        base_pair = page.evaluate("() => baseEntryPlan(venue()).pair")
        page.locator(".heroCard .jamNowCard .jamBig").first.click()
        page.wait_for_timeout(700)
        dt = page.locator("#modalWrap .detourModal")
        ok("막힘 버튼 → 우회 전환 결과 시트", dt.count() == 1)
        new_pair = page.locator("#modalWrap .dtTo b").inner_text().strip() if dt.count() else ""
        ok("우회 전환: 다른 입구·주차장으로 전환 + 분산 배지", bool(new_pair) and new_pair != base_pair
           and "입출구 분산 안내가 적용된 대체 주차장입니다" in page.locator("#modalWrap .detourCount").inner_text(),
           f"{base_pair} -> {new_pair}")
        shot("06_detour_modal")
        page.evaluate("() => { modalClose(); }")
        page.wait_for_timeout(200)
        after_detour = page.evaluate("""() => {
            const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top:+b.top.toFixed(1), bottom:+b.bottom.toFixed(1)}; };
            return { jamCard: r('.heroCard .jamNowCard'), jamMeta: r('.heroCard .jamMeta'), jamHint: r('.heroCard .jamHint'),
              heroCta: r('.heroCta'),
              metaText: document.querySelector('.heroCard .jamMeta')?.innerText || '' };
        }""")
        ok("우회 전환 후에도 카드가 탭바 위에 온전히(잘림 없음) + 추천·공유 줄 ≤774 + 다음 버튼 숨김",
           after_detour["jamCard"] and after_detour["jamCard"]["bottom"] <= 779
           and after_detour["jamMeta"] and after_detour["jamMeta"]["bottom"] <= 774
           and after_detour["jamHint"] and after_detour["jamHint"]["bottom"] <= 774
           and after_detour["heroCta"] and after_detour["heroCta"]["top"] >= 779 - 0.5, after_detour)
        shot("07_home_detour_switched")
        page.evaluate("""() => { clearActiveDetour(venue()); clearBlocked(venue()); render(null); }""")
        page.wait_for_timeout(250)

        # ---------------------------------------------------- 상세 페이지: 실시간/예측
        page.evaluate("() => { go('venue'); }")
        page.wait_for_timeout(600)
        vd = page.evaluate("""() => ({ fb: document.querySelectorAll('#view .vFallback').length,
            meta: document.querySelector('#view .vMeta')?.innerText || '',
            strong: document.querySelector('#view .vMeta strong')?.innerText || '' })""")
        ok("상세(실시간 거점): '대' 표기 + 강조, 미제공 문구 없음",
           vd["meta"] == "현재 주차 1,047 / 2,200대 (48%) · 빈자리 약 1,153대 · 06:53 기준" and vd["strong"] == "빈자리 약 1,153대"
           and vd["fb"] == 0, vd)
        shot("08_venue_olpark")
        page.evaluate("() => { state.venId = 'jamsil'; state.live.parking = null; state.live.at = null; render(null); }")
        page.wait_for_timeout(400)
        vj = page.evaluate("""() => ({ fb: document.querySelector('#view .vFallback')?.innerText || '',
            meta: document.querySelector('#view .vMeta')?.innerText || '',
            strong: document.querySelector('#view .vMeta strong')?.innerText || '' })""")
        ok("상세(예측 거점): 미제공 맥락 한 줄 + (예측) 강조 표기",
           vj["fb"] == "실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다"
           and vj["meta"].startswith("현재 주차 약 ") and vj["meta"].endswith("(예측)")
           and vj["strong"].startswith("빈자리 약 ") and "면" not in vj["meta"], vj)
        shot("09_venue_jamsil_pred")
        page.evaluate("() => { state.venId = 'olpark'; state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7); go('home'); }")
        page.wait_for_timeout(500)

        # ---------------------------------------------------- 안드로이드 뒤로가기 (해시 라우트·오버레이·홈 가드)
        page.close(); ctx.close(); browser.close()
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        ctx, page = mk_ctx()
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(400)
        page.evaluate("""() => { state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null); }""")
        page.wait_for_timeout(300)

        # ① 상세 → 폰 뒤로가기 → 홈
        page.click('button:has-text("상세 동선·요금 보기")')
        page.wait_for_timeout(700)
        ok("상세 화면 진입(라우트 venue)", page.evaluate("() => state.route") == "venue"
           and page.evaluate("() => location.hash") == "#/venue")
        page.go_back()
        page.wait_for_timeout(800)
        back_home = page.evaluate("""() => ({ route: state.route, hash: location.hash, hist: history.state && history.state.hg,
            exitModal: document.querySelectorAll('#modalWrap .exitModal').length,
            modalWrap: document.querySelectorAll('#modalWrap').length })""")
        ok("① 상세 → 뒤로가기 → 홈으로 정상 복귀(종료 확인 안 뜸)",
           back_home["route"] == "home" and back_home["hash"] == "#/home" and back_home["exitModal"] == 0,
           back_home)
        shot("11_back_home")

        # ② 시트/모달/드로어 열린 상태에서 뒤로가기 → 그것만 닫히고 현재 화면 유지
        page.click("#infoBtn")
        page.wait_for_timeout(500)
        ok("ⓘ 정보 시트 열림(오버레이 히스토리 push)", page.evaluate("() => !document.querySelector('#sheetWrap').hidden")
           and page.evaluate("() => history.state && history.state.hg") == "overlay")
        page.go_back()
        page.wait_for_timeout(500)
        st_sheet = page.evaluate("""() => ({ hidden: document.querySelector('#sheetWrap').hidden, route: state.route,
            hash: location.hash, modalWrap: document.querySelectorAll('#modalWrap').length,
            exitModal: document.querySelectorAll('#modalWrap .exitModal').length,
            hist: history.state && history.state.hg, stack: overlayStack.length })""")
        ok("② 정보 시트 열린 상태 뒤로가기 → 시트만 닫히고 홈 화면 유지(앱 밖으로 안 나감)",
           st_sheet["hidden"] is True and st_sheet["route"] == "home" and st_sheet["hash"] == "#/home"
           and st_sheet["exitModal"] == 0 and st_sheet["stack"] == 0, st_sheet)

        page.evaluate("() => { delete navigator.share; }")
        page.locator(".jamShare").first.click()
        page.wait_for_timeout(500)
        ok("공유 모달 열림", page.locator("#modalWrap .shareModal").count() == 1
           and page.evaluate("() => history.state && history.state.hg") == "overlay")
        page.go_back()
        page.wait_for_timeout(500)
        st_modal = page.evaluate("""() => ({ modalWrap: document.querySelectorAll('#modalWrap').length, route: state.route,
            hash: location.hash, stack: overlayStack.length })""")
        ok("② 공유 모달 열린 상태 뒤로가기 → 모달만 닫히고 홈 유지", st_modal["modalWrap"] == 0
           and st_modal["route"] == "home" and st_modal["hash"] == "#/home" and st_modal["stack"] == 0, st_modal)

        page.click("#menuBtn")
        page.wait_for_timeout(400)
        ok("☰ 드로어 열림", page.evaluate("() => !document.querySelector('#drawer').hidden")
           and page.evaluate("() => history.state && history.state.hg") == "overlay")
        page.go_back()
        page.wait_for_timeout(500)
        st_drawer = page.evaluate("""() => ({ hidden: document.querySelector('#drawer').hidden, route: state.route,
            hash: location.hash, stack: overlayStack.length })""")
        ok("② 드로어 열린 상태 뒤로가기 → 드로어만 닫히고 홈 유지", st_drawer["hidden"] is True
           and st_drawer["route"] == "home" and st_drawer["hash"] == "#/home" and st_drawer["stack"] == 0, st_drawer)

        # UI 닫기 버튼 경로 — 히스토리 꼬임 없는지: 정보 시트를 [닫기]로 닫은 뒤 뒤로가기 가드가 정상 동작
        page.click("#infoBtn"); page.wait_for_timeout(400)
        page.click('#sheetWrap .sheetHead [data-close]'); page.wait_for_timeout(500)
        ui_close = page.evaluate("() => ({ hidden: document.querySelector('#sheetWrap').hidden, stack: overlayStack.length, hist: history.state && history.state.hg })")
        ok("UI [닫기]로 시트 닫기 → 오버레이 스택 0 · 가드 항목 복귀", ui_close["hidden"] is True
           and ui_close["stack"] == 0 and ui_close["hist"] == "guard", ui_close)

        # ③ 홈 기본 화면에서 뒤로가기 → '앱을 닫을까요?' 확인 시트
        page.go_back()
        page.wait_for_timeout(600)
        ex = page.evaluate("""() => { const w = document.querySelector('#modalWrap .exitModal');
            return { exists: !!w, title: w ? (w.querySelector('h2')?.innerText || '') : '',
              buttons: w ? [...w.querySelectorAll('button')].map(b => b.innerText.trim()) : [],
              route: state.route, hash: location.hash,
              hist: history.state && history.state.hg, stack: overlayStack.length }; }""")
        ok("③ 홈에서 뒤로가기 → '앱을 닫을까요?' 확인 시트(네, 닫아 주세요 / 아니요, 계속 보기)",
           ex["exists"] and ex["title"] == "앱을 닫을까요?"
           and ex["buttons"] == ["네, 닫아 주세요", "아니요, 계속 보기"]
           and ex["route"] == "home" and ex["hash"] == "#/home", ex)
        shot("12_exit_confirm")

        page.click('[data-mact="exit-no"]')
        page.wait_for_timeout(500)
        after_no = page.evaluate("""() => ({ exitModal: document.querySelectorAll('#modalWrap .exitModal').length,
            route: state.route, hash: location.hash, hist: history.state && history.state.hg, stack: overlayStack.length })""")
        ok("'아니요, 계속 보기' → 시트 닫히고 홈 유지 + 가드 히스토리 재유지",
           after_no["exitModal"] == 0 and after_no["route"] == "home" and after_no["hash"] == "#/home"
           and after_no["hist"] == "guard" and after_no["stack"] == 0, after_no)

        page.go_back()
        page.wait_for_timeout(500)
        ok("가드 유지 확인 — 다시 뒤로가기 → 확인 시트가 또 뜸",
           page.locator("#modalWrap .exitModal").count() == 1)

        # ④ '네, 닫아 주세요' — window.close() 시도 → 막히면 히스토리로 이전 페이지 이탈
        page.click('[data-mact="exit-yes"]')
        page.wait_for_timeout(1400)
        close_logged = any("__TEST_WINDOW_CLOSE_CALLED__" in m for m in console_logs)
        ok("'네, 닫아 주세요' → window.close() 시도", close_logged, [m for m in console_logs if "WINDOW_CLOSE" in m][:3])
        left_url = page.url
        ok("window.close()가 막힌 일반 탭: 가드·홈 히스토리를 지나 이전 페이지로 자연스럽게 이탈",
           not left_url.startswith(base.rstrip("/")), left_url)

        # 이전 페이지가 없는 경우(새 탭) — history.back 이 불가능해도 홈 가드 재장전 + 탭 닫기 안내
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(400)
        page.evaluate("""() => { state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7); render(null); }""")
        page.wait_for_timeout(300)
        page.go_back()
        page.wait_for_timeout(500)
        ok("재진입 후 홈 가드 동작 — 뒤로가기 → 확인 시트", page.locator("#modalWrap .exitModal").count() == 1)
        page.evaluate("() => { history.back = function () {}; }")  # 이전 페이지가 없는 새 탭 상황 재현
        page.click('[data-mact="exit-yes"]')
        page.wait_for_timeout(1300)
        nohist = page.evaluate("""() => ({ route: state.route, hash: location.hash,
            hist: history.state && history.state.hg,
            toast: document.querySelector('.toast') ? document.querySelector('.toast').innerText : '' })""")
        ok("이전 페이지가 없을 때: 홈 가드 재장전 + '탭 닫기' 안내",
           "닫기(×) 버튼" in nohist["toast"] and nohist["route"] == "home" and nohist["hist"] == "guard", nohist)

        # ---------------------------------------------------- 개인정보처리방침 문장 확인
        page.goto(base + "privacy.html", wait_until="load")
        page.wait_for_timeout(600)
        ptxt = page.locator("#legalBody").inner_text()
        ok("privacy.html — Abacus 해외 전송·개인식별정보·위치정보 미저장 한 줄",
           "익명 이용 통계 집계를 위해 해외 외부 서비스(Abacus, abacus.jasoncameron.dev)로 단순 클릭 횟수가 전송될 수 있으며" in ptxt
           and "개인식별정보·위치정보는 수집·저장하지 않습니다" in ptxt, ptxt[ptxt.find("⑤ 익명"):][:220])
        shot("10_privacy")
        page.goto(base + "terms.html", wait_until="load")
        page.wait_for_timeout(400)
        ttxt = page.locator("#legalBody").inner_text()
        ok("terms.html — 사업자 등록·유료 확장 문구 없음", "사업자 등록" not in ttxt and "유료" not in ttxt
           and "제휴 주차 할인권" not in ttxt)

        # ---------------------------------------------------- 오류 집계
        errs = page.evaluate("() => window.__errs || []")
        ok("window.__errs 0건", len(errs) == 0, errs[:5])
        ok("pageerror 0건", len(page_errors) == 0, page_errors[:5])
        local_static = not args.url
        ce = [c for c in console_errors if not (local_static and ("Failed to load resource" in c or "net::ERR" in c or "SSL" in c or "CORS" in c))]
        ok("console error 0건" + (" (로컬 정적 서버 외부 리소스 제외)" if local_static else ""), len(ce) == 0, ce[:6])
        browser.close()
    if srv:
        srv.shutdown()
    passed = sum(1 for r in results if r["ok"])
    print(f"\n{passed}/{len(results)} 통과 · 스크린샷 {OUT}")
    with open(os.path.join(OUT, tag + "verify_report.json"), "w", encoding="utf-8") as f:
        json.dump({"url": base, "results": results, "console_errors": console_errors,
                   "page_errors": page_errors, "passed": passed, "total": len(results)},
                  f, ensure_ascii=False, indent=1)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
