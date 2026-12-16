#!/usr/bin/env python3
"""주차각 v6.5.0 검증 — 390×844 모바일 에뮬레이션(Playwright/Chromium)

로컬 폴더를 http 로 띄우고 실제 모바일 뷰포트에서 2단계 기능을 확인합니다.
  · 첫 실행 권한 안내 1회 표시 → '나중에' 로 닫힘
  · 행사 당일 출발 카드(출발지 등록 전/후) · .ics 다운로드
  · 우회·카페 50:50 세그먼트 탭 크기
  · 홈 11시 방향 삼선 아이콘 1개인지(필터 칩은 깔때기)
  · 지도 한 손가락 터치 드래그로 이동(터치 이벤트 주입)
  · 콘솔 오류·window.__errs 0건
스크린샷: downloads/juchagak_v650_verify/
"""
import http.server
import json
import os
import socketserver
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v650_verify")
PORT = 8123
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")


def serve():
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=ROOT, **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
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
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=3,
            is_mobile=True,
            has_touch=True,
            user_agent=UA,
            locale="ko-KR",
            timezone_id="Asia/Seoul",
            accept_downloads=True,
        )
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(base + "index.html", wait_until="load")
        page.wait_for_timeout(2200)

        def shot(name, full=False):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path, full_page=full)
            return path

        def ok(name, cond, extra=""):
            results.append({"check": name, "ok": bool(cond), "note": str(extra)[:300]})

        # 1) 첫 실행 안내
        intro = page.locator("#modalWrap .mdHead h2")
        ok("첫 실행 권한 안내 표시", intro.count() > 0 and "권한" in (intro.first.inner_text() if intro.count() else ""),
           intro.first.inner_text() if intro.count() else "없음")
        shot("01_intro")
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(400)
        ok("안내 닫힘", page.locator("#modalWrap").count() == 0)
        # 다시 열리지 않는지(1회성)
        page.reload(wait_until="load")
        page.wait_for_timeout(1800)
        ok("새로고침 후 안내가 다시 뜨지 않음", page.locator("#modalWrap").count() == 0)

        # 2) 홈: 삼선 중복 제거 · 출발 카드 · 무료/유료 구획
        banner_btn = page.locator("header .menu")
        fb = page.locator(".fbBtn")
        ok("앱바 삼선 아이콘 1개", banner_btn.count() == 1)
        d = page.locator(".fbBtn svg path").first.get_attribute("d") if fb.count() else ""
        ok("필터 칩은 깔때기(삼선 아님)", d is not None and "M4 7h16" not in (d or ""), d)
        ok("홈에 행사 당일 출발 카드", page.locator(".depart").count() >= 1)
        ok("무료/유료 구획 카드", page.locator(".tiers").count() >= 1)
        ok("'행사 당일' 문구 사용", "행사 당일" in page.content())
        ok("'공연 당일 빈자리' 문구 제거", "공연 당일 빈자리" not in page.content())
        shot("02_home", full=True)

        # 3) 출발지 등록 → 출발 시각 계산
        page.click(".depart .dHome")
        page.wait_for_timeout(500)
        ok("출발지 등록 모달", page.locator(".homeGrid .homePin").count() >= 10)
        shot("03_home_setup")
        page.locator('.homePin[data-p="sinsa"]').first.click()
        page.wait_for_timeout(600)
        grid = page.locator(".depart .dGrid b")
        ok("출발지 등록 후 출발 시각 계산", grid.count() == 3, [grid.nth(i).inner_text() for i in range(grid.count())])
        shot("04_home_depart")

        # 4) .ics 다운로드
        ics_ok = False
        try:
            with page.expect_download(timeout=6000) as dl:
                page.locator('.depart [data-act="ics"]').first.click()
            dfile = dl.value
            path = dfile.path()
            txt = open(path, encoding="utf-8").read() if path else ""
            ics_ok = "BEGIN:VCALENDAR" in txt and "DTSTART;TZID=Asia/Seoul" in txt and "TRIGGER:PT0M" in txt
            results.append({"check": "ics 내용", "ok": ics_ok, "note": txt[:220].replace("\r\n", " | ")})
            dfile.save_as(os.path.join(OUT, tag + "juchagak_depart_alarm.ics"))
        except Exception as e:  # noqa: BLE001
            results.append({"check": "ics 다운로드", "ok": False, "note": f"{type(e).__name__}: {e}"[:200]})

        # 5) 상세 화면 · 행사 줄 알림 버튼 (행사가 있는 날짜로 옮겨서 확인)
        ev_date = page.evaluate("() => { const b=[...document.querySelectorAll('#dateRail .date.ev')]; return b.length ? b[b.length-1].dataset.d : ''; }")
        if ev_date:
            page.locator('#dateRail .date[data-d="%s"]' % ev_date).first.click()
            page.wait_for_timeout(700)
        page.click('button:has-text("상세 동선·요금 보기")')
        page.wait_for_timeout(1100)
        ok("상세에 행사 줄 알림 버튼", page.locator(".ev .evAl").count() >= 1, ev_date)
        shot("05_venue", full=True)

        # 6) 우회·카페 세그먼트 탭
        page.click('#tabbar .tab[data-tab="alts"]')
        page.wait_for_timeout(800)
        seg = page.locator(".segT")
        sizes = []
        for i in range(seg.count()):
            bb = seg.nth(i).bounding_box()
            sizes.append(bb)
        ok("세그먼트 탭 2개", seg.count() == 2, sizes)
        if len(sizes) == 2 and sizes[0] and sizes[1]:
            w_ok = abs(sizes[0]["width"] - sizes[1]["width"]) < 4 and sizes[0]["width"] + sizes[1]["width"] > 330
            h_ok = min(sizes[0]["height"], sizes[1]["height"]) >= 44
            ok("탭이 가로 50:50 · 높이 44px 이상", w_ok and h_ok, f"{sizes[0]['width']:.0f}×{sizes[0]['height']:.0f} / {sizes[1]['width']:.0f}×{sizes[1]['height']:.0f}")
        shot("06_alts")

        # 7) 자동 갱신 행사 일정(2027-01 공백 제거) — 예술의전당·올림픽공원
        live = page.evaluate("() => ({ at: state.eventsLiveAt, src: state.eventsLiveSrc, n: state.eventsLive ? Object.keys(state.eventsLive).length : 0 })")
        jan = page.evaluate("() => { const v = VENUES.find(x=>x.id==='sac'); return allEvents(v).filter(e=>e.date>='2027-01-01').length; }")
        ok("자동 갱신 일정(events_live.json) 로드", live["n"] >= 6, live)
        ok("2027-01 이후 일정 채워짐(예술의전당)", jan > 0, f"{jan}건")

        # 8) 지도 — 한 손가락 터치 드래그
        page.click('#tabbar .tab[data-tab="map"]')
        page.wait_for_timeout(2600)
        stage = page.locator("#mapStage")
        box = stage.bounding_box()
        vb0 = page.evaluate("() => { const s=document.querySelector('#mapStage > svg'); return s && s.getAttribute('viewBox'); }")
        mode = page.evaluate("() => { const k=document.querySelector('#mapStage .kmap'); return k ? (k.dataset.live==='1' ? 'kakao' : 'kakao-loading') : 'svg'; }")
        def pg_center():
            return page.evaluate("() => { try { const d = KM.debug(); return JSON.stringify(d[0].center); } catch (e) { return ''; } }")
        def touch_drag(dx, dy, steps=10):
            cdp = ctx.new_cdp_session(page)
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": cx, "y": cy}]})
            for i in range(1, steps + 1):
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                                      "touchPoints": [{"x": cx + dx * i / steps, "y": cy + dy * i / steps}]})
                time.sleep(0.02)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.wait_for_timeout(400)
            return page.evaluate("() => document.querySelector('#mapStage > svg') && document.querySelector('#mapStage > svg').getAttribute('viewBox')")
        if vb0:
            page.locator('[data-act="zoom"][data-z="in"]').click()
            page.wait_for_timeout(500)
            vbs = [page.evaluate("() => document.querySelector('#mapStage > svg').getAttribute('viewBox')")]
            vbs.append(touch_drag(-90, -60))
            vbs.append(touch_drag(120, 90))
            vbs.append(touch_drag(0, 120))
            moved = len(set(vbs)) - 1
            ok("터치 한 손가락 드래그로 지도 이동(SVG 폴백)", moved >= 1, vbs)
            shot("07_map_after_drag")
        else:
            # 카카오맵: KM.debug() 의 center 가 바뀌는지로 끌기를 확인합니다
            def kc():
                return pg_center()
            before = kc()
            touch_drag(-110, -70)
            after1 = kc()
            touch_drag(140, 100)
            after2 = kc()
            ok("터치 한 손가락 드래그로 지도 이동(카카오맵)", len({before, after1, after2}) >= 2, [before, after1, after2])
            shot("07_map_after_drag")
        ok("지도 모드 기록", True, mode)
        shot("07_map")

        # 9) 팝업 슬롯 기본 꺼짐 → 설정만 켜면 뜨는지(가로채기로 enabled:true 주입)
        ok("팝업 기본 꺼짐(enabled=false)", page.locator(".modalBox.promo").count() == 0)
        page.route("**/data/promo_config.json*", lambda route: route.fulfill(
            status=200, content_type="application/json",
            body=json.dumps({"enabled": True, "kind": "promo", "sponsor": "테스트 스폰서", "title": "주차각 제휴 테스트",
                             "body": "설정 JSON 한 줄만 true 로 바꾸면 이 팝업이 뜽니다.",
                             "cta_label": "자세히 보기", "cta_url": "https://davidok7.github.io/juchagak/", "per_day": 1})))
        page.evaluate("() => { try { localStorage.removeItem('juchagak.promo.v1'); } catch(e){} }")
        page.reload(wait_until="load")
        page.wait_for_timeout(3600)
        ok("설정을 켜면 팝업 표시", page.locator(".modalBox.promo").count() == 1,
           page.locator(".promoTitle").first.inner_text() if page.locator(".promoTitle").count() else "없음")
        shot("08_promo_on")
        if page.locator('[data-mact="promo-hide"]').count():
            page.click('[data-mact="promo-hide"]')
            page.wait_for_timeout(500)
            page.reload(wait_until="load")
            page.wait_for_timeout(3600)
            ok("'오늘 하루 보지 않기' 후 안 뜼", page.locator(".modalBox.promo").count() == 0)

        errs = page.evaluate("() => window.__errs || []")
        ok("window.__errs 0건", len(errs) == 0, errs[:5])
        ok("pageerror 0건", len(page_errors) == 0, page_errors[:5])
        local_static = not args.url
        ce = [c for c in console_errors if not (local_static and "Failed to load resource" in c)]
        ok("console error 0건" + (" (로컬 정적 서버의 api/ 404 제외)" if local_static else ""),
           len(ce) == 0, ce[:6])

        browser.close()
    if srv:
        srv.shutdown()
    passed = sum(1 for r in results if r["ok"])
    for r in results:
        print(("PASS " if r["ok"] else "FAIL ") + r["check"] + (("  — " + r["note"]) if r["note"] else ""))
    print(f"\n{passed}/{len(results)} 통과 · 오류기록 {len(page_errors) + len(console_errors)}건")
    with open(os.path.join(OUT, "verify_report.json"), "w", encoding="utf-8") as f:
        json.dump({"url": base, "results": results, "console_errors": console_errors,
                   "page_errors": page_errors, "passed": passed, "total": len(results)},
                  f, ensure_ascii=False, indent=1)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
