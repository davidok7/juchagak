#!/usr/bin/env python3
"""주차각 v6.6.1 검증 — 390×844 모바일 에뮬레이션(Playwright/Chromium)

확인 항목 (v6.6.0 검수 P0/P1 7건 + 첫 화면 우회 CTA + 사용자 지시 UI 정리)
  · 홈: 현재(실시간) vs 오늘 피크 분리, '현재 주차 N / M면 (P%) · 잔여 약 R면' 표기, (예측) 표기
  · 익명 배지 정직화 — '방금 N명' 제거, '입출구 분산 안내가 적용된 대체 주차장입니다'
  · '가장 덜 혼잡한 곳' → '덜 붐비는 후보 주차장 우선으로 안내해 드려요'
  · 공유 미리보기 max-height 260·overflow-y auto (height 고정 210 해제)
  · 공유 시트 자동 클립보드 덮어쓰기 제거 — [본문 복사] 클릭 시에만 + 토스트
  · 공유 첫 줄·우회 본문 이모지 구분(📍 원래 추천 / ↪️ 막힐 때 우회)·폴백 버튼/안내 문구
  · 복귀 배너 🚘, 내비 안내 간결화, 우회 모달 '방금 쓴 앱' 배지, 홈 하단 약관 링크
  · 첫 화면(390×844, 탭바 위 779px)에 [지금 막히나요? …] 버튼 스크롤 없이 노출
  · 사업자 등록 후/유료·확장/광고·제휴 문의/개발자 내부 문구 제거 + '앞으로 추가될 기능(준비 중)'
스크린샷: downloads/juchagak_v661_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v661_verify")
PORT = 8151
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

USER_FILES = ["app.js", "style.css", "index.html", "data.js", "legal.js", "privacy.html",
              "terms.html", "sw.js", "manifest.webmanifest", "map.js", "kakaomap.js", "fee.js",
              "mapdata.js", "mapdata_geo.js"]
OLD_COPY = [
    "가장 덜 혼잡", "방금 1명", "방금 N명", "일행이 오늘", "까지 도착하면 한산해요",
    "사업자 등록 후", "유료·제휴", "추후 확장", "추후 사업자", "광고 · 제휴", "쿠폰 · 광고 입점",
    "8088", "Cloud Run", "노트북 PC 러너", "Connection refused", "공유 내용을 복사했어요",
    "현재 유료 결제", "결제·회원가입·예약"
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
    ok("v6.6.1 옛 문구·내부 문구 전수 제거", not hits, hits)
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    appjs = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    ok("index.html 캐시 ?v=6.6.1", "app.js?v=6.6.1" in idx and "style.css?v=6.6.1" in idx
       and "sw.js?v=6.6.1" in idx and "manifest.webmanifest?v=6.6.1" in idx and "?v=660" not in idx)
    ok("og:image ?v=661", idx.count("assets/og-juchagak.png?v=661") >= 2)
    ok("app.js/sw.js/manifest v6.6.1",
       "const VERSION = 'v6.6.1'" in appjs and "juchagak-6.6.1" in sw and man.get("version") == "6.6.1")
    ok("사업자/유료 확장·입점 문의 블록 제거", not any(x in appjs for x in ["contactBlock", "partnerBlock", "premiumBlock", "tiersHTML", "FREE_ITEMS", "PAID_ITEMS"]))
    ok("'앞으로 추가될 기능 (준비 중)' 블록 존재",
       "function soonBlock" in appjs and "앞으로 추가될 기능" in appjs and "실시간 빈자리 변동 알림" in appjs)
    ok("약관에서 사업자 등록/유료 확장 문구 제거",
       "사업자 등록 후" not in open(os.path.join(ROOT, "legal.js"), encoding="utf-8").read()
       and "유료 결제" not in open(os.path.join(ROOT, "legal.js"), encoding="utf-8").read())

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA,
            locale="ko-KR", timezone_id="Asia/Seoul", accept_downloads=True)
        ctx.add_init_script("""
          window.__copied = [];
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

        ctx.route("https://abacus.jasoncameron.dev/**", handle_abacus)
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8",
            body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(300)

        def shot(name):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path)
            return path

        # 실시간 주차대수 1,047대 / 2,200면 (06:53 기준) 상태를 고정해 검증
        page.evaluate("""() => {
          state.live.parking = 1047;
          state.live.at = new Date(2026, 11, 17, 6, 53, 7);
          render(null);
        }""")
        page.wait_for_timeout(400)
        st = page.evaluate("""() => {
          const q = (s) => document.querySelector(s);
          const rect = (s) => { const e = q(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), w: Math.round(b.width)}; };
          return {
            view: rect('#view'), tabbar: rect('.tabbar'), jamBig: rect('.jamNowCard .jamBig'),
            jamCard: rect('.jamNowCard'), heroPhoto: rect('.heroPhoto'), heroCard: rect('.heroCard'),
            bread4: rect('.bread4'), bcs: document.querySelectorAll('.bread4 .bc').length,
            vWord: q('.verdict2 .vWord') ? q('.verdict2 .vWord').innerText : '',
            vBasis: q('.verdict2 .vBasis') ? q('.verdict2 .vBasis').innerText : '',
            vLine: q('.verdict2 .vLine') ? q('.verdict2 .vLine').innerText : '',
            vMeta: q('.verdict2 .vMeta') ? q('.verdict2 .vMeta').innerText : '',
            tone: q('.heroCard') ? q('.heroCard').dataset.tone : '',
            lvlBadge: q('.heroCard .lvlBadge') ? q('.heroCard .lvlBadge').innerText : '',
            jamBadge: q('.jamNowCard .jamBadge') ? q('.jamNowCard .jamBadge').innerText : '',
            jamInsideHero: !!q('.heroCard .jamNowCard'),
            soon: q('.soon') ? q('.soon').innerText : '',
            homeFoot: q('.homeFoot') ? q('.homeFoot').innerText : '',
            removedBlocks: document.querySelectorAll('.biz,.partner,.premium,.tiers').length,
            docW: document.documentElement.scrollWidth, winW: window.innerWidth
          };
        }""")
        print("HOME_STATE", json.dumps(st, ensure_ascii=False), flush=True)
        ok("첫 화면 우회 CTA — 390×844·탭바 위에 스크롤 없이 보임",
           st["jamBig"] and st["jamBig"]["top"] >= 0 and st["jamBig"]["bottom"] <= st["view"]["bottom"] + 0.5
           and st["jamBig"]["bottom"] <= 779.5, {"jamBig": st["jamBig"], "view": st["view"], "tabbar": st["tabbar"]})
        ok("홈 큰 버튼 문구", page.locator(".jamNowCard .jamBig").first.inner_text().strip()
           == "지금 막히나요? 다른 입출구 · 우회 주차장 바로 찾기")
        ok("사진 높이·4요소 유지", st["heroPhoto"] and 120 <= st["heroPhoto"]["h"] <= 160
           and st["bcs"] == 4 and st["bread4"] and st["bread4"]["h"] > 100, {"photo": st["heroPhoto"], "bread4": st["bread4"], "bcs": st["bcs"]})
        ok("가로 넘침 없음", st["docW"] <= st["winW"] + 1, [st["docW"], st["winW"]])
        ok("홈: 현재 실시간 기준 상태 표기", st["vWord"].startswith("현재 ") and st["vBasis"] == "지금 실시간 기준"
           and ("한산" in st["vWord"] or "보통" in st["vWord"] or "혼잡" in st["vWord"] or "만차" in st["vWord"]), st["vWord"] + " / " + st["vBasis"])
        ok("홈: 48% 현재 상태는 초록(ok) 톤", st["tone"] == "ok", st["tone"])
        ok("홈: 주차 대수/전체 면수/잔여 면수 명확 표기",
           "현재 주차 1,047 / 2,200면 (48%) · 잔여 약 1,153면 · 06:53 기준" in st["vMeta"], st["vMeta"])
        ok("홈: 오늘 피크 예측 분리 + 권고형",
           st["vLine"].startswith("오늘 피크 ") and "예상(" in st["vLine"] and ("이전 도착 권장" in st["vLine"] or "지금이 가장 붐벼요" in st["vLine"])
           and "까지 도착하면" not in st["vLine"], st["vLine"])
        ok("사진 배지 '현재 …' 상태 표기", st["lvlBadge"].startswith("현재 "), st["lvlBadge"])
        ok("익명 배지 — '방금 N명' 아님", "방금" not in st["jamBadge"] and st["jamBadge"] == "익명 제보 · 분산 클릭만 집계해요", st["jamBadge"])
        ok("홈 우회 카드가 히어로 카드 안(접힘선 위)", st["jamInsideHero"], st["jamInsideHero"])
        ok("홈 하단 약관 링크 1줄", "이용약관" in st["homeFoot"] and "개인정보처리방침" in st["homeFoot"], st["homeFoot"])
        ok("'앞으로 추가될 기능 (준비 중)' 가볍게 표기",
           "앞으로 추가될 기능" in st["soon"] and "준비 중" in st["soon"]
           and "실시간 빈자리 변동 알림" in st["soon"] and "제휴 주차 할인" in st["soon"], st["soon"])
        ok("사업자/제휴/유료 블록 없음", st["removedBlocks"] == 0, st["removedBlocks"])
        shot("01_home")

        # ---------------------------------------------------- 내비 직전 안내 시트
        page.click('button:has-text("상세 동선·요금 보기")')
        page.wait_for_timeout(800)
        ok("상세 화면에도 큰 버튼", page.locator(".jamNowCard .jamBig").count() == 1)
        shot("03_venue")
        nav = page.locator("#view a.navBtn").first
        nav.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        nav.click()
        page.wait_for_timeout(400)
        ok("내비 직전 안내 시트 열림", page.locator("#modalWrap .navGuideModal").count() == 1)
        body_txt = page.locator("#modalWrap .ngBody").inner_text() if page.locator("#modalWrap .ngBody").count() else ""
        ok("안내 시트 정직 카피 — 덜 붐비는 후보 주차장 우선",
           "덜 붐비는 후보 주차장 우선으로 안내해 드려요" in body_txt and "가장 덜 혼잡" not in body_txt
           and "[다른 입출구 · 우회 주차장 바로 찾기]" in body_txt, body_txt[:200])
        shot("02_nav_guide")
        page.evaluate("window.__navTestNoJump = true")
        page.click('[data-mact="nav-go"]')
        page.wait_for_timeout(300)
        launched = page.evaluate("window.__navLaunched || []")
        ok("확인 시 내비 실행 + 사용 앱 기록", len(launched) == 1 and launched[0].get("app") == "tmap", launched)

        # ---------------------------------------------------- 복귀 배너
        page.evaluate("() => { state.justReturned = true; updateReturnCue(); }")
        page.wait_for_timeout(250)
        cue = page.locator("#returnCue")
        cue_txt = cue.inner_text() if cue.count() else ""
        ok("복귀 배너 🚘 (🧭 제거)", "🚘" in cue_txt and "🧭" not in cue_txt and "지금 막히나요?" in cue_txt, cue_txt[:100])
        shot("10_return_cue")
        page.evaluate("() => { clearNavAway(); }")
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 홈으로 → 우회 전환
        page.evaluate("() => { go('home'); }")
        page.wait_for_timeout(700)
        page.evaluate("""() => {
          ['juchagak.detour.v1','juchagak.blocked.v1','juchagak.anon.v1'].forEach(k => localStorage.removeItem(k));
          state.detours = {}; state.blocked = {}; state.anon = {remote:{}, pending:{}};
          state.justReturned = false; localStorage.removeItem('juchagak.navaway.v1');
          clearTimeout(anonRefreshT);
          state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7);
          render(null);
        }""")
        page.wait_for_timeout(400)
        # 우회 전환 전 홈 버튼 다시 접힘선 위인지
        jb_before = page.locator(".jamNowCard .jamBig").first.bounding_box()
        base_pair = page.evaluate("() => baseEntryPlan(venue()).pair")
        page.locator(".jamNowCard .jamBig").first.click()
        page.wait_for_timeout(700)
        dt = page.locator("#modalWrap .detourModal")
        ok("막힘 버튼 → 우회 전환 결과 시트", dt.count() == 1)
        new_pair = page.locator("#modalWrap .dtTo b").inner_text().strip() if dt.count() else ""
        ok("현재 입구·주차장이 아닌 다른 곳으로 전환", bool(new_pair) and new_pair != base_pair, f"{base_pair} -> {new_pair}")
        badge_txt = page.locator("#modalWrap .detourCount").inner_text() if page.locator("#modalWrap .detourCount").count() else ""
        ok("익명 배지 정직화 — '입출구 분산 안내가 적용된 대체 주차장입니다'",
           "입출구 분산 안내가 적용된 대체 주차장입니다" in badge_txt and "방금" not in badge_txt, badge_txt)
        ok("익명 카운트 키 3종 증가", all(k in counters for k in
           [f"jam-olpark-{page.evaluate('baseEntryPlan(venue()).key')}", "move-olpark"]) and
           any(k.startswith("to-olpark-") for k in counters), list(counters))
        ok("원탭 내비 3종이 결과 시트에 있음", page.locator("#modalWrap a.navBtn").count() == 3)
        nav_info = page.evaluate("""() => [...document.querySelectorAll('#modalWrap a.navBtn')].map(a => ({
            app: a.dataset.navApp, last: a.querySelector('.navLast') ? a.querySelector('.navLast').innerText : '' }))""")
        ok("직전에 쓴 앱에만 '방금 쓴 앱' 배지",
           [x for x in nav_info if x["app"] == "tmap"][0]["last"] == "방금 쓴 앱"
           and all(x["last"] == "" for x in nav_info if x["app"] != "tmap"), nav_info)
        shot("05_detour_modal")
        hd = page.evaluate("""() => { const b = document.querySelector('.heroCard .jamNowCard .jamBig').getBoundingClientRect();
            const bd = document.querySelector('.heroCard .jamNowCard .jamBadge');
            return { top: Math.round(b.top), bottom: Math.round(b.bottom), badge: bd ? bd.innerText : '' }; }""")
        ok("우회 전환 후 홈 카드에서도 CTA 접힘선 위 + 정직 배지",
           hd["bottom"] <= 779.5 and "입출구 분산 안내가 적용된 대체 주차장입니다" in hd["badge"]
           and "방금" not in hd["badge"], hd)

        # ---------------------------------------------------- 우회 전환 공유하기 (폴백)
        page.click('[data-mact="detour-share"]')
        page.wait_for_timeout(500)
        sm = page.locator("#modalWrap .shareModal")
        ok("우회 전환 공유 시트(PC 폴백)", sm.count() == 1)
        copied0 = page.evaluate("window.__copied.length")
        ok("공유 시트를 여는 순간 클립보드를 덮어쓰지 않음", copied0 == 0, copied0)
        detour_txt = page.locator("#sharePreview").input_value() if page.locator("#sharePreview").count() else ""
        first_line = detour_txt.split("\n")[0] if detour_txt else ""
        ok("우회 공유 첫 줄 자연화", first_line.startswith("🔄 입구가 막혀서 ") and first_line.endswith("으로 방향을 바꿨어요!")
           and "일행이" not in first_line, first_line)
        ok("우회 본문 이모지 구분 — 📍 원래 추천 / ↪️ 막힐 때 우회",
           "📍 원래 추천:" in detour_txt and "↪️ 막힐 때 우회:" in detour_txt
           and "🔄 막힐 때 우회" not in detour_txt and "↩️ 원래 추천" not in detour_txt)
        ok("우회 공유 푸터 3줄", all(x in detour_txt for x in [
            "도착할 때 막히면 짜증 나니까 —",
            "공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷 「주차각」",
            "📲 주차각 앱 다운받기: https://davidok7.github.io/juchagak/"]) )
        btn_txts = page.evaluate("() => [...document.querySelectorAll('#modalWrap .shAct .cta')].map(x => x.innerText.trim())")
        ok("폴백 버튼 구성", btn_txts[:4] == ["본문 복사", "시스템 공유 다시 시도", "텔레그램으로 공유", "문자로 공유"], btn_txts)
        guide_txt = page.locator("#modalWrap .shGuide").inner_text() if page.locator("#modalWrap .shGuide").count() else ""
        ok("폴백 안내 문구", "카카오톡은 본문 복사 후 채팅방에 붙여넣기 해 주세요." in guide_txt, guide_txt)
        prev_css = page.evaluate("""() => { const t = document.querySelector('#sharePreview'); const c = getComputedStyle(t);
            t.scrollTop = t.scrollHeight;
            return { maxH: c.maxHeight, overY: c.overflowY, clientH: t.clientHeight, scrollH: t.scrollHeight, styleH: t.style.height, reachedBottom: t.scrollTop + t.clientHeight >= t.scrollHeight - 2 }; }""")
        ok("공유 미리보기 잘림 해제(max-height 260·overflow-y auto·내용 스크롤 가능)",
           prev_css["maxH"] == "260px" and prev_css["overY"] == "auto" and prev_css["clientH"] <= 260
           and prev_css["clientH"] != 210 and prev_css["reachedBottom"], prev_css)
        page.evaluate("() => { const t = document.querySelector('#sharePreview'); t.scrollTop = 0; }")
        shot("06_share_detour")

        # 본문 복사 클릭 시에만 복사 + 토스트
        page.click('[data-mact="share-copy"]')
        page.wait_for_timeout(350)
        copied = page.evaluate("window.__copied")
        toast_txt = page.locator(".toast").inner_text() if page.locator(".toast").count() else ""
        ok("[본문 복사] 클릭 시에만 클립보드 복사", len(copied) == 1 and detour_txt in copied[0], len(copied))
        ok("복사 완료 토스트", toast_txt == "복사 완료! 카톡·문자에 붙여넣기 하세요", toast_txt)
        shot("06b_share_copied")
        # 시스템 공유 다시 시도
        page.evaluate("() => { window.__shared = null; navigator.share = (p) => { window.__shared = p; return Promise.resolve(); }; }")
        page.click('[data-mact="share-retry"]')
        page.wait_for_timeout(400)
        shared_retry = page.evaluate("window.__shared && window.__shared.text")
        ok("시스템 공유 다시 시도 → navigator.share 호출", bool(shared_retry) and shared_retry == detour_txt,
           str(shared_retry)[:60])
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 기본 공유 (폴백)
        page.evaluate("() => { delete navigator.share; clearActiveDetour(venue()); clearBlocked(venue()); state.shareInfo = null; render(null); }")
        page.wait_for_timeout(400)
        page.locator(".jamShare").first.click()
        page.wait_for_timeout(400)
        def_txt = page.locator("#sharePreview").input_value() if page.locator("#sharePreview").count() else ""
        def_first = def_txt.split("\n")[0] if def_txt else ""
        ok("기본 공유 첫 줄 자연화", def_first.startswith("👋 오늘 올림픽공원 주차는 ") and def_first.endswith("으로 정했어요!"), def_first)
        ok("기본 공유 본문 ↪️ 막힐 때 우회", "↪️ 막힐 때 우회:" in def_txt and "🔄 막힐 때 우회" not in def_txt)
        copied_before_open = page.evaluate("window.__copied.length")
        ok("기본 공유 시트도 자동 복사 없음", copied_before_open == 1, copied_before_open)
        shot("07_share_default")
        page.locator("#modalWrap .modalBox [data-mclose]").first.click()
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 정보 시트 — 내부/개발자 문구 제거
        page.click("#infoBtn")
        page.wait_for_timeout(500)
        sheet_txt = page.locator("#sheetBody").inner_text() if page.locator("#sheetBody").count() else ""
        bad_dev = [w for w in ["8088", "Cloud Run", "노트북 PC", "미니앱 백엔드", "Connection refused", "사업자 등록",
                               "유료·제휴", "광고 · 제휴", "추후", "베타"] if w in sheet_txt]
        ok("정보 시트 — 내부/개발자 문구 제거", not bad_dev, bad_dev)
        ok("정보 시트 — 데이터 연동 현황 섹션", "데이터 연동 현황" in sheet_txt and "서울 실시간 주차대수" in sheet_txt)
        shot("09_info_sheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 비실시간 거점은 (예측) 표기
        page.evaluate("() => { state.venId = 'jamsil'; state.date = isoDate(); render(null); }")
        page.wait_for_timeout(500)
        js = page.evaluate("""() => { const q = (s) => document.querySelector(s);
            return { word: q('.verdict2 .vWord') ? q('.verdict2 .vWord').innerText : '',
                     basis: q('.verdict2 .vBasis') ? q('.verdict2 .vBasis').innerText : '',
                     line: q('.verdict2 .vLine') ? q('.verdict2 .vLine').innerText : '',
                     meta: q('.verdict2 .vMeta') ? q('.verdict2 .vMeta').innerText : '' }; }""")
        ok("실시간 미연결 거점 — (예측) 표기 + 현재 예측 기준",
           js["basis"] == "지금 예측 기준" and js["word"].startswith("현재 ") and "(예측)" in js["meta"]
           and "현재 주차 약 " in js["meta"] and "/ " in js["meta"], js)
        shot("11_jamsil_pred")
        page.evaluate("() => { const t = document.getElementById('tabbar'); }")
        # 미래 날짜는 도착 기준 유지
        page.evaluate("() => { state.date = isoDate(new Date(Date.now() + 864e5)); render(null); }")
        page.wait_for_timeout(400)
        fut = page.evaluate("""() => ({ word: document.querySelector('.verdict2 .vWord')?.innerText || '',
            basis: document.querySelector('.verdict2 .vBasis')?.innerText || '',
            line: document.querySelector('.verdict2 .vLine')?.innerText || '' })""")
        ok("다른 날짜 — 도착 기준 + 권고형",
           fut["basis"] == "도착 기준" and not fut["word"].startswith("현재 ")
           and "까지 도착하면" not in fut["line"] and "지금" not in fut["line"]
           and ("도착 권장" in fut["line"] or "여유" in fut["word"]), fut)
        page.evaluate("() => { state.venId = 'olpark'; state.date = isoDate(); render(null); }")
        page.wait_for_timeout(400)

        # ---------------------------------------------------- 홈 하단 약관 링크 → 약관 시트
        page.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = v.scrollHeight; }")
        page.wait_for_timeout(250)
        shot("08_home_footer")
        page.click('.homeFoot button[data-act="legal"][data-doc="terms"]')
        page.wait_for_timeout(400)
        s_terms = page.locator("#sheetBody .legal").inner_text() if page.locator("#sheetBody .legal").count() else ""
        ok("홈 하단 '이용약관' 링크 → 약관 시트", "이용약관" in s_terms and "사업자 등록" not in s_terms and "유료" not in s_terms, s_terms[:80])
        page.click('#sheetWrap .sheetHead [data-close]')
        page.wait_for_timeout(200)

        # ---------------------------------------------------- 개인정보처리방침 페이지
        page.goto(base + "privacy.html", wait_until="load")
        page.wait_for_timeout(600)
        ptxt = page.locator("#legalBody").inner_text()
        ok("privacy.html 익명 집계 안내 1줄", "개인 식별 정보 없이 거점·입출구 버튼 클릭(막힘 제보·우회 이동) 통계만 익명 집계" in ptxt)
        ok("privacy.html Abacus 고지", "Abacus" in ptxt)
        shot("12_privacy")
        page.goto(base + "terms.html", wait_until="load")
        page.wait_for_timeout(500)
        ttxt = page.locator("#legalBody").inner_text()
        ok("terms.html 사업자 등록·유료 확장 문구 없음", "사업자 등록" not in ttxt and "유료" not in ttxt and "제휴 주차 할인권" not in ttxt)

        # ---------------------------------------------------- 딥링크
        page.goto(base + "index.html?anon=1#/venue/coex", wait_until="load")
        page.wait_for_timeout(1500)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(200)
        dl = page.evaluate("() => ({route: state.route, ven: state.venId, h1: document.querySelector('.heroTitle h1')?.innerText || ''})")
        ok("공유 딥링크 #/venue/<id>가 해당 거점을 바로 엶", dl["route"] == "venue" and dl["ven"] == "coex" and "코엑스" in dl["h1"], dl)
        shot("13_deeplink")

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
