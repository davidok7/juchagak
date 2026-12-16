#!/usr/bin/env python3
"""주차각 v6.6.0 검증 — 390×844 모바일 에뮬레이션(Playwright/Chromium)

확인 항목
  · OG 이미지 교체·메타 제목/이미지 ?v=660·옛 문구 전수 제거
  · 내비 버튼 직전 안내 시트(문구·확인 버튼·오늘 그만 보기·'지도로 보기' 제외)
  · 내비 복귀 배너 + 홈·상세 큰 버튼
  · 익명 정체 제보·우회 분산(거점·입출구 키만) + 카운터 mock + localStorage 폴백
  · 우회 전환 결과(가장 덜 혼잡한 다른 입출구/우회) + 원탭 내비 + 공유
  · 일행 공유하기 기본/우회 문구·푸터·거점 링크·텔레그램 폴백·navigator.share 경로
  · 개인정보처리방침 익명 집계 문구, 딥링크 #/venue/<id>, 8거점 후보 존재
스크린샷: downloads/juchagak_v66_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v66_verify")
PORT = 8147
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
OLD = ["가기 " + "전에 " + "1분", "공연" + "장 주차, " + "가기 " + "전에 " + "1분", "한 화면" + "에서, 만차면 우회 주차장까지 원탭"]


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
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:500]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    # ---- 정적 파일 검사(옛 문구 전수 제거·버전·OG) ----
    text_hits = []
    skip_dirs = {".git", "__pycache__", ".cache", "node_modules"}
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in skip_dirs]
        for fn in fns:
            if fn.endswith((".png", ".jpg", ".pyc", ".zip", ".sqlite")):
                continue
            p = os.path.join(dp, fn)
            try:
                s = open(p, "r", encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for phrase in OLD:
                if phrase in s:
                    text_hits.append((os.path.relpath(p, ROOT), phrase))
    ok("옛 좁은 1분 슬로건 문구 전수 제거", not text_hits, text_hits[:4])
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    ok("title 새 공식 슬로건", "<title>주차각 — 공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷</title>" in idx)
    ok("og:title/twitter:title 새 공식 슬로건",
       'property="og:title" content="주차각 — 공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷"' in idx
       and 'name="twitter:title" content="주차각 — 공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷"' in idx)
    ok("og:image/twitter:image ?v=660",
       "assets/og-juchagak.png?v=660" in idx and idx.count("assets/og-juchagak.png?v=660") >= 2)
    ok("index 버전 v6.6.0 반영", "app.js?v=6.6.0" in idx and "style.css?v=6.6.0" in idx and "sw.js?v=6.6.0" in idx)
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    appjs = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    ok("app.js/sw.js/manifest v6.6.0",
       "const VERSION = 'v6.6.0'" in appjs and "juchagak-6.6.0" in sw and man.get("version") == "6.6.0")
    try:
        from PIL import Image
        og_path = os.path.join(ROOT, "assets", "og-juchagak.png")
        im = Image.open(og_path)
        ok("새 og-juchagak.png 1200×630", im.size == (1200, 630), im.size)
        import shutil
        shutil.copy2(og_path, os.path.join(OUT, tag + "og-juchagak-v66.png"))
    except Exception as e:  # noqa: BLE001
        ok("새 og-juchagak.png 1200×630", False, str(e))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA,
            locale="ko-KR", timezone_id="Asia/Seoul", accept_downloads=True)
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
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2300)

        def shot(name, full=False):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path, full_page=full)
            return path

        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(300)

        # 1) 홈 — 큰 버튼·공유 버튼·레이아웃
        jam = page.locator(".jamNowCard").first
        ok("홈 큰 버튼 문구", jam.locator(".jamBig").inner_text().strip()
           == "지금 막히나요? 다른 입출구 · 우회 주차장 바로 찾기", jam.locator(".jamBig").inner_text())
        ok("홈 '일행에게 공유하기' 버튼", jam.locator(".jamShare").count() == 1
           and jam.locator(".jamShare").inner_text().strip() == "일행에게 공유하기")
        jb = jam.locator(".jamBig").bounding_box()
        ok("홈 큰 버튼 높이 ≥ 54px·화면 안", jb and jb["height"] >= 54 and jb["x"] >= 0 and jb["x"] + jb["width"] <= 390.5, jb)
        ov = page.evaluate("() => ({doc: document.documentElement.scrollWidth, win: window.innerWidth})")
        ok("390px 가로 넘침 없음", ov["doc"] <= ov["win"] + 1, ov)
        home_txt = page.locator("#view").inner_text()
        bad_terms = ["사전" + "신청", "사전" + "예약", "당일 " + "푸시", "즉시 " + "푸시"]
        ok("기본 알림과 겹치는 예약·푸시 안내 제거",
           not any(w in home_txt for w in bad_terms),
           [w for w in bad_terms if w in home_txt])
        paid = page.evaluate("() => [...document.querySelectorAll('.paidList b')].map(x => x.innerText)")
        ok("유료·추후 확장은 사업자 등록 후 두 항목만",
           paid == ["실시간 빈자리 변동 알림", "제휴 주차 할인권"], paid)
        prem = page.evaluate("() => [...document.querySelectorAll('.premList b')].map(x => x.innerText)")
        ok("확장 안내 카드도 두 항목·예약 없음",
           prem == ["실시간 빈자리 변동 알림", "제휴 주차 할인권"]
           and "사업자 등록 후" in page.locator(".premium").inner_text(), prem)
        shot("01_home")

        # 2) 상세 — 내비 전 안내 시트
        page.click('button:has-text("상세 동선·요금 보기")')
        page.wait_for_timeout(900)
        ok("상세 화면에도 큰 버튼", page.locator(".jamNowCard .jamBig").count() == 1)
        shot("03_venue_jam")
        nav = page.locator("#view a.navBtn").first
        nav.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        nav.click()
        page.wait_for_timeout(500)
        ng = page.locator("#modalWrap .navGuideModal")
        ok("내비 클릭 직전 안내 시트 열림", ng.count() == 1)
        body_txt = page.locator("#modalWrap .ngBody").inner_text() if page.locator("#modalWrap .ngBody").count() else ""
        ok("안내 문구 핵심(입구·입출구 표기)", "도착 전이나 도착해서 입구가 막히면 주차각을 다시 열어" in body_txt
           and "[다른 입출구 · 우회 주차장 바로 찾기]" in body_txt
           and "가장 덜 혼잡한 곳으로 바로 안내해 드려요." in body_txt and "출구" not in body_txt.replace("입출구", ""), body_txt[:180])
        ok("확인·내비 열기 버튼", page.locator('#modalWrap [data-mact="nav-go"]').inner_text().strip() == "확인 · 내비 열기")
        ok("'오늘 그만 보기' 체크박스", page.locator("#ngSkipToday").count() == 1
           and page.locator("#modalWrap .ngSkip").inner_text().strip() == "오늘 그만 보기")
        shot("02_nav_guide")
        # 확인 → 내비 실행 기록 + 오늘 건너뛰기 저장
        page.evaluate("window.__navTestNoJump = true")
        page.check("#ngSkipToday")
        page.click('[data-mact="nav-go"]')
        page.wait_for_timeout(400)
        ok("확인 시 모달 닫고 내비 실행", page.locator("#modalWrap").count() == 0
           and page.evaluate("window.__navLaunched && window.__navLaunched.length") == 1,
           page.evaluate("window.__navLaunched"))
        skip_val = page.evaluate("localStorage.getItem('juchagak.navguide.skip.v1')")
        ok("오늘 그만 보기 저장", skip_val and "2026-12-17" in skip_val, skip_val)
        nav2 = page.locator("#view a.navBtn").nth(1)
        nav2.scroll_into_view_if_needed()
        nav2.click()
        page.wait_for_timeout(300)
        ok("같은 날 다음 내비 버튼은 안내 없이 바로 실행",
           page.locator(".navGuideModal").count() == 0
           and page.evaluate("window.__navLaunched.length") == 2)

        # 3) 지도로 보기는 안내 시트 제외
        page.evaluate("() => { go('home'); }")
        page.wait_for_timeout(600)
        page.click(".mapPreview")
        page.wait_for_timeout(600)
        ok("'지도로 보기'는 내비 안내 시트 대상 아님",
           page.evaluate("state.route") == "map" and page.locator(".navGuideModal").count() == 0)
        page.evaluate("() => { go('navstacktest'); }") if False else None
        page.evaluate("() => { go('home'); }")
        page.wait_for_timeout(700)

        # 4) 내비 복귀 배너
        page.evaluate("() => { state.justReturned = true; updateReturnCue(); }")
        page.wait_for_timeout(300)
        cue = page.locator("#returnCue")
        ok("돌아왔을 때 고정 복귀 배너 표시", cue.count() == 1 and cue.get_attribute("hidden") is None
           and "지금 막히나요? 다른 입출구 · 우회 주차장 바로 찾기" in cue.inner_text(), cue.inner_text()[:120])
        cb = page.locator("#returnCue .rcCard").bounding_box()
        ok("복귀 배너가 화면 안(탭바 위)", cb and cb["x"] >= 0 and cb["x"] + cb["width"] <= 390.5 and cb["y"] + cb["height"] < 844, cb)
        shot("04_return_cue")

        # 5) 익명 카운트 초기화 후 우회 전환
        page.evaluate("""() => {
          ['juchagak.detour.v1','juchagak.blocked.v1','juchagak.anon.v1'].forEach(k => localStorage.removeItem(k));
          state.detours = {}; state.blocked = {}; state.anon = {remote:{}, pending:{}};
          state.justReturned = false; localStorage.removeItem('juchagak.navaway.v1');
          clearTimeout(anonRefreshT);
          render(null);
        }""")
        page.wait_for_timeout(400)
        base_pair = page.evaluate("() => baseEntryPlan(venue()).pair")
        page.locator(".jamBig").first.click()
        page.wait_for_timeout(700)
        dt = page.locator("#modalWrap .detourModal")
        ok("막힘 버튼 → 우회 전환 결과 시트", dt.count() == 1)
        new_pair = page.locator("#modalWrap .dtTo b").inner_text().strip() if dt.count() else ""
        ok("현재 입구·주차장이 아닌 다른 곳으로 전환", bool(new_pair) and new_pair != base_pair,
           f"{base_pair} -> {new_pair}")
        ok("가장 덜 혼잡한 다른 입출구·우회 안내", "남3문" in new_pair or "우회" in page.locator("#modalWrap .dtTo").inner_text(), new_pair)
        ok("익명 카운트 키 3종 증가", all(k in counters for k in
           [f"jam-olpark-{page.evaluate('baseEntryPlan(venue()).key')}", "move-olpark"]) and
           any(k.startswith("to-olpark-") for k in counters), counters)
        badge_txt = page.locator("#modalWrap .detourCount").inner_text() if page.locator("#modalWrap .detourCount").count() else ""
        ok("동적 배지 '방금 N명이 다른 입출구·우회로 이동했어요'", "방금 1명이 다른 입출구·우회로 이동했어요" in badge_txt, badge_txt)
        ok("원탭 내비 3종이 결과 시트에 있음", page.locator("#modalWrap a.navBtn").count() == 3)
        shot("05_detour_modal")

        # 6) 우회 전환 공유하기
        page.click('[data-mact="detour-share"]')
        page.wait_for_timeout(500)
        sm = page.locator("#modalWrap .shareModal")
        ok("우회 전환 공유 시트(PC 폴백)", sm.count() == 1)
        detour_txt = page.locator("#sharePreview").input_value() if page.locator("#sharePreview").count() else ""
        ok("우회 공유 첫 줄", detour_txt.startswith("🔄 입구가 막혀서 일행이 ") and "으로 방향을 바꿨어요!" in detour_txt.split("\n")[0], detour_txt[:80])
        ok("우회 공유 푸터 3줄", all(x in detour_txt for x in [
            "도착할 때 막히면 짜증 나니까 —",
            "공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷 「주차각」",
            "📲 주차각 앱 다운받기: https://davidok7.github.io/juchagak/"]))
        ok("우회 공유 중간 정보(추천·우회·혼잡 시간·거점 링크)",
           "막힐 때 우회:" in detour_txt and "혼잡 시간대:" in detour_txt
           and "https://davidok7.github.io/juchagak/#/venue/olpark" in detour_txt, detour_txt[:400])
        tme = page.locator("#modalWrap a.shLink").first.get_attribute("href") if page.locator("#modalWrap a.shLink").count() else ""
        ok("텔레그램 공유 링크 폴백", tme.startswith("https://t.me/share/url?url="), tme[:80])
        shot("06_share_detour")
        page.locator("#modalWrap .modalBox [data-mclose]").click()
        page.wait_for_timeout(300)

        # 7) 상세 화면 기본 공유하기 (navigator.share 경로)
        page.evaluate("() => { go('venue'); }")
        page.wait_for_timeout(800)
        page.evaluate("""() => {
          window.__shared = null;
          navigator.share = (payload) => { window.__shared = payload; return Promise.resolve(); };
        }""")
        page.locator(".jamShare").first.click()
        page.wait_for_timeout(400)
        shared = page.evaluate("window.__shared && window.__shared.text")
        ok("거점 화면 '일행에게 공유하기' → navigator.share 호출",
           bool(shared) and page.locator("#modalWrap").count() == 0, str(shared)[:80])
        ok("기본 공유 첫 줄", bool(shared) and shared.startswith("👋 일행이 오늘 올림픽공원 주차를 ") and "으로 정했어요!" in shared.split("\n")[0],
           str(shared)[:100])
        ok("기본 공유 푸터·링크", bool(shared) and "도착할 때 막히면 짜증 나니까 —" in shared
           and "https://davidok7.github.io/juchagak/#/venue/olpark" in shared
           and "📲 주차각 앱 다운받기: https://davidok7.github.io/juchagak/" in shared)
        shot("08_venue_detail")
        # 기본 공유 PC 폴백도 문구 확인
        page.evaluate("() => { delete navigator.share; }")
        page.locator(".jamShare").first.click()
        page.wait_for_timeout(400)
        def_txt = page.locator("#sharePreview").input_value() if page.locator("#sharePreview").count() else ""
        ok("기본 공유 폴백 문구", def_txt.startswith("👋 일행이 오늘 올림픽공원 주차를 ") and "추천 입구·주차장:" in def_txt,
           def_txt[:200])
        shot("07_share_default")
        page.locator("#modalWrap .modalBox [data-mclose]").click()
        page.wait_for_timeout(200)

        # 8) 8거점 후보 존재
        cand = page.evaluate("""() => VENUES.map(v => {
          const b = baseEntryPlan(v).pair; const c = pickDetourCandidate(v);
          return {id:v.id, ok:!!c && c.pair !== b, base:b, pair:c ? c.pair : null, n:detourCandidates(v).length};
        })""")
        ok("8거점 모두 다른 입출구·우회 후보 존재", all(c["ok"] for c in cand), cand)

        # 9) 개인정보처리방침 (독립 페이지 + 앱 내)
        page.goto(base + "privacy.html", wait_until="load")
        page.wait_for_timeout(700)
        ptxt = page.locator("#legalBody").inner_text()
        ok("privacy.html 익명 집계 안내 1줄", "개인 식별 정보 없이 거점·입출구 버튼 클릭(막힘 제보·우회 이동) 통계만 익명 집계" in ptxt)
        ok("privacy.html Abacus 고지", "Abacus" in ptxt)
        shot("09_privacy")
        page.goto(base + "index.html?anon=1#/venue/coex", wait_until="load")
        page.wait_for_timeout(1500)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(200)
        dl = page.evaluate("() => ({route:state.route, ven:state.venId, h1: document.querySelector('.heroTitle h1')?.innerText || ''})")
        ok("공유 딥링크 #/venue/<id>가 해당 거점을 바로 엶", dl["route"] == "venue" and dl["ven"] == "coex" and "코엑스" in dl["h1"], dl)
        shot("10_deeplink")
        page.evaluate("() => { go('home'); }")
        page.wait_for_timeout(700)
        page.click("#infoBtn")
        page.wait_for_timeout(500)
        page.click('#sheetBody [data-act="legal"][data-doc="privacy"]')
        page.wait_for_timeout(500)
        sheet_txt = page.locator("#sheetBody .legal").inner_text() if page.locator("#sheetBody .legal").count() else ""
        ok("앱 내 개인정보처리방침에도 익명 집계 안내", "개인 식별 정보 없이 거점·입출구 버튼 클릭(막힘 제보·우회 이동) 통계만 익명 집계" in sheet_txt,
           sheet_txt[:120])
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

        # 10) 로컬 폴백 — 카운터 서버 실패해도 기능 유지
        ctx2 = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx2.route("https://abacus.jasoncameron.dev/**", lambda r: r.abort())
        ctx2.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        p2 = ctx2.new_page()
        pe2 = []
        p2.on("pageerror", lambda e: pe2.append(str(e)))
        p2.goto(base + "index.html?anon=1", wait_until="load")
        p2.wait_for_timeout(1800)
        if p2.locator('[data-mact="intro-later"]').count():
            p2.click('[data-mact="intro-later"]')
            p2.wait_for_timeout(200)
        p2.locator(".jamBig").first.click()
        p2.wait_for_timeout(600)
        fb = p2.evaluate("() => ({modal: !!document.querySelector('#modalWrap .detourModal'), anon: JSON.parse(localStorage.getItem('juchagak.anon.v1') || '{}')})")
        ok("카운터 서버 실패 시에도 우회 전환 동작", fb["modal"])
        ok("서버 실패 시 localStorage 폴백 카운트 기록",
           bool(fb["anon"].get("pending", {}).get("move-olpark")), fb["anon"].get("pending"))
        ok("폴백 페이지 pageerror 0건", not pe2, pe2[:3])
        ok("폴백 모달 배지에도 카운트 반영",
           "방금 1명이 다른 입출구·우회로 이동했어요" in p2.locator("#modalWrap .detourCount").inner_text())
        ctx2.close()

        # 오류 집계
        errs = page.evaluate("() => window.__errs || []")
        ok("window.__errs 0건", len(errs) == 0, errs[:5])
        ok("pageerror 0건", len(page_errors) == 0, page_errors[:5])
        local_static = not args.url
        ce = [c for c in console_errors if not (local_static and "Failed to load resource" in c)]
        ok("console error 0건" + (" (로컬 정적 서버 리소스 제외)" if local_static else ""), len(ce) == 0, ce[:5])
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
