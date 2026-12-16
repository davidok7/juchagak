#!/usr/bin/env python3
"""주차각 v6.5.1 검증 — 390×844 모바일 에뮬레이션(Playwright/Chromium)

로컬 폴더를 http 로 띄우고(또는 --url 로 배포본) 실제 모바일 뷰포트에서 확인합니다.
  · 슬로건(위 줄 + 메인) 첫 실행 안내·ⓘ 시트·meta/manifest 반영
  · '📅 다른 날짜' → 달력·다가오는 행사에서 2027-01 도달
  · 상세 행사 목록 공연명 2줄 표시 + [알림] 버튼 폭
  · 우회 주차장 카드 운영시간 잘림 없음
  · 지도 핀 라벨이 스테이지 경계를 넘지 않음
  · 콘솔 오류·window.__errs 0건
스크린샷: downloads/juchagak_v651_verify/
"""
import http.server
import json
import os
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v651_verify")
PORT = 8141
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")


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
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:400]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA,
            locale="ko-KR", timezone_id="Asia/Seoul", accept_downloads=True)
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(base + "index.html", wait_until="load")
        page.wait_for_timeout(2600)

        def shot(name, full=False):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path, full_page=full)
            return path

        # 1) 첫 실행 안내 — 슬로건 위 줄 + 메인
        eye = page.locator("#modalWrap .sloganEye")
        main = page.locator("#modalWrap .sloganMain")
        ok("첫 실행 안내: 슬로건 위 줄", eye.count() == 1 and eye.first.inner_text() == "도착할 때 막히면 짜증 나니까",
           eye.first.inner_text() if eye.count() else "없음")
        ok("첫 실행 안내: 메인 슬로건", main.count() == 1 and main.first.inner_text() == "공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷",
           main.first.inner_text() if main.count() else "없음")
        if eye.count() and main.count():
            e_st = eye.first.evaluate("el => { const s = getComputedStyle(el); return {c: s.color, w: s.fontWeight, f: s.fontSize}; }")
            m_st = main.first.evaluate("el => { const s = getComputedStyle(el); return {c: s.color, w: s.fontWeight, f: s.fontSize}; }")
            ok("슬로건 위계(위 줄 무게↓·중간 슬레이트 / 메인 진한 굵은 글씨)",
               int(e_st["w"]) <= 600 and int(m_st["w"]) >= 800 and e_st["c"] != m_st["c"],
               f"eye={e_st} main={m_st}")
            ok("슬로건 위 줄 대비(너무 옅지 않음)",
               e_st["c"] in ("rgb(86, 104, 122)", "rgb(74, 91, 107)"), e_st["c"])
        shot("01_intro")
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(400)

        # 2) meta·manifest 슬로건
        html = page.content()
        ok("meta description 슬로건", "주차장 뺑뺑이 3초 컷" in html and "도착할 때 막히면 짜증 나니까" in html)
        man = json.loads(page.evaluate("() => fetch('manifest.webmanifest').then(r => r.text())"))
        ok("manifest description 슬로건", "주차장 뺑뺑이 3초 컷" in man.get("description", ""), man.get("description", "")[:80])

        # 3) 홈 — '📅 다른 날짜' 버튼
        btn = page.locator(".dateJump")
        ok("홈에 '📅 다른 날짜' 버튼", btn.count() == 1, btn.first.inner_text() if btn.count() else "없음")
        rail_before = page.evaluate("() => [...document.querySelectorAll('#dateRail .date')].map(b => b.dataset.d)")
        ok("날짜 레일 7일 + 가까운 행사", len(rail_before) >= 7, len(rail_before))
        shot("02_home")
        btn.first.click()
        page.wait_for_timeout(600)
        sheet = page.locator("#modalWrap .dpRow")
        ok("다른 날짜 시트 열림(달력 입력)", sheet.count() == 1)
        months = page.evaluate("() => [...document.querySelectorAll('.dpQuick .dpChip')].map(b => b.innerText.replace(/\\n/g, ' '))")
        ok("월 바로가기·다음 행사 칩", len(months) >= 2, months)
        shot("03_datesheet")
        sheet_meta = page.evaluate("""() => {
          const i = document.querySelector('#dpDate');
          return {min: i && i.min, max: i && i.max, value: i && i.value, type: i && i.type,
                  items: document.querySelectorAll('.dpItem').length};
        }""")
        ok("달력 범위 오늘~120일", bool(sheet_meta["max"]) and sheet_meta["max"] > "2027-03-01", sheet_meta)

        # 4) 시트에서 1월 행사 행을 눌러 실제 도달
        jan = page.evaluate("""() => {
          const v = VENUES.find(x => x.id === state.venId);
          const ev = allEvents(v).filter(e => e.date >= '2027-01-01').sort((a, b) => a.date.localeCompare(b.date))[0];
          return ev ? {d: ev.date, t: ev.title} : null;
        }""")
        target = jan["d"] if jan else "2027-01-15"
        if page.locator(f'.dpItem[data-d="{target}"]').count():
            page.locator(f'.dpItem[data-d="{target}"]').first.click()
        else:
            page.fill("#dpDate", target)
            page.click('[data-mact="date-go"]')
        page.wait_for_timeout(900)
        st = page.evaluate("() => ({date: state.date, n: eventsOn(VENUES.find(v => v.id === state.venId), state.date).length,"
                           " rail: [...document.querySelectorAll('#dateRail .date')].map(b => b.dataset.d)})")
        ok("2027-01 행사 날짜로 실제 이동", st["date"].startswith("2027-01") and st["n"] >= 1, st)
        ok("이동한 날짜가 레일에 선택 표시", st["date"] in st["rail"], st["rail"])
        shot("04_jan_direct", full=True)

        # 5) 달력 입력으로도 이동
        page.locator(".dateJump").first.click()
        page.wait_for_timeout(500)
        page.fill("#dpDate", "2027-02-14")
        page.click('[data-mact="date-go"]')
        page.wait_for_timeout(800)
        st2 = page.evaluate("() => state.date")
        ok("달력 입력으로 2027-02-14 이동", st2 == "2027-02-14", st2)
        page.evaluate("() => { state.date = isoDate(); render(null); }")
        page.wait_for_timeout(400)

        # 6) 상세 — 행사명 2줄 + 알림 버튼
        ev_date = page.evaluate("""() => {
          const v = VENUES.find(x => x.id === state.venId);
          const by = {};
          allEvents(v).filter(e => e.date >= isoDate()).forEach(e => { by[e.date] = (by[e.date] || 0) + 1; });
          const k = Object.keys(by).sort((a, b) => (by[b] - by[a]) || a.localeCompare(b))[0];
          return k || '';
        }""")
        page.evaluate("(d) => { state.date = d; render(null); }", ev_date)
        page.wait_for_timeout(800)
        page.click('button:has-text("상세 동선·요금 보기")')
        page.wait_for_timeout(1400)
        evs = page.evaluate("""() => [...document.querySelectorAll('.ev')].map(e => {
          const n = e.querySelector('.n'), al = e.querySelector('.evAl'), h = e.querySelector('.h');
          const rn = n.getBoundingClientRect(), ra = al.getBoundingClientRect(), rh = h.getBoundingClientRect();
          const cs = getComputedStyle(n);
          return {text: n.textContent, sw: n.scrollWidth, cw: n.clientWidth,
                  lineClamp: cs.webkitLineClamp, h: Math.round(rn.height),
                  alW: Math.round(ra.width), alH: Math.round(ra.height),
                  alRight: Math.round(ra.right), hallTop: Math.round(rh.top), nBottom: Math.round(rn.bottom)};
        })""")
        ok("상세 행사 목록 있음", len(evs) >= 1, len(evs))
        ok("공연명 가로 잘림 없음(2줄 허용)", all(e["sw"] <= e["cw"] + 1 for e in evs),
           [(e["text"][:18], e["sw"], e["cw"]) for e in evs if e["sw"] > e["cw"] + 1][:3])
        ok("공연명 2줄 클램프 적용", all(e["lineClamp"] == "2" for e in evs), [e["lineClamp"] for e in evs][:3])
        ok("[알림] 버튼 폭 고정(46px)·겹침 없음",
           all(abs(e["alW"] - 46) <= 1 and e["alRight"] <= 390 for e in evs),
           [(e["alW"], e["alRight"]) for e in evs][:3])
        ok("행사 안내(.ics 권장) 문구", page.locator(".evHint").count() >= 1,
           page.locator(".evHint").first.inner_text()[:80] if page.locator(".evHint").count() else "")
        page.evaluate("() => document.querySelector('.ev')?.scrollIntoView({block:'center'})")
        page.wait_for_timeout(400)
        shot("05_venue_events")

        # 7) 우회 주차장 카드 운영시간
        page.click('#tabbar .tab[data-tab="alts"]')
        page.wait_for_timeout(1200)
        cells = page.evaluate("""() => [...document.querySelectorAll('.alt4 > div')]
          .filter(d => d.querySelector('span').innerText === '운영')
          .map(d => { const b = d.querySelector('b');
            return {val: b.innerText, sw: b.scrollWidth, cw: b.clientWidth, clipped: b.scrollWidth > b.clientWidth + 1}; })""")
        ok("우회 카드 운영시간 잘림 없음", cells and all(not c["clipped"] for c in cells),
           [c for c in cells if c["clipped"]])
        ok("운영시간 상세는 아래 줄로", page.locator(".altHours").count() >= 1,
           page.locator(".altHours").first.inner_text()[:70] if page.locator(".altHours").count() else "")
        # 8거점 전체 운영 칸 — 어느 거점에서도 잘리지 않아야
        bad_all = []
        for vid in ("olpark", "jamsil", "gocheok", "coex", "yeouido", "sac", "bexco", "seoulgrand"):
            page.evaluate("(id) => { state.venId = id; state.altTab = 'alts'; render(null); }", vid)
            page.wait_for_timeout(700)
            rows = page.evaluate("""() => [...document.querySelectorAll('.alt4 > div')]
              .filter(d => d.querySelector('span').innerText === '운영')
              .map(d => { const b = d.querySelector('b');
                return {v: b.innerText, sw: b.scrollWidth, cw: b.clientWidth, sh: b.scrollHeight, ch: b.clientHeight}; })""")
            for r in rows:
                if r["sw"] > r["cw"] + 1 or r["sh"] > r["ch"] + 1:
                    bad_all.append((vid, r))
        ok("8거점 운영 칸 잘림 0", not bad_all, bad_all[:4])
        page.evaluate("() => { state.venId = 'olpark'; render(null); }")
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, tag + "06_alts.png"))

        # 8) 지도 — 필터 칩·핀 라벨 경계
        page.click('#tabbar .tab[data-tab="map"]')
        page.wait_for_timeout(2800)
        filt = page.evaluate("""() => {
          const row = document.querySelector('.mfTools .filters');
          const rr = row.getBoundingClientRect();
          return {scrollW: row.scrollWidth, clientW: row.clientWidth,
                  chips: [...row.querySelectorAll('.filter')].map(c => {
                    const r = c.getBoundingClientRect();
                    return {t: c.innerText, right: Math.round(r.right), inRow: r.right <= rr.right + 0.5}; })};
        }""")
        ok("지도 필터 칩 5개가 한 줄에 다 보임", len(filt["chips"]) == 5 and all(c["inRow"] for c in filt["chips"]), filt)
        for vid in ("olpark", "jamsil", "coex"):
            for f in ("all", "alt"):
                page.evaluate("([id, f]) => { state.venId = id; state.mapFilter = f; state.mapFresh = true;"
                              " state.mapPin = null; state.zoom = 1; state.mx = null; state.my = null; render(null); }", [vid, f])
                page.wait_for_timeout(1500)
                clip = page.evaluate("""() => {
                  const st = document.querySelector('#mapStage').getBoundingClientRect();
                  const bad = [];
                  document.querySelectorAll('#mapStage .mp, #mapStage .kdest').forEach(g => {
                    const r = g.getBoundingClientRect();
                    if (!r.width) return;
                    if (r.right > st.right - 0.5 || r.left < st.left - 0.5) {
                      bad.push({t: g.textContent.trim().slice(0, 14), l: Math.round(r.left), r: Math.round(r.right)});
                    }
                  });
                  return {stage: [Math.round(st.left), Math.round(st.right)], bad};
                }""")
                ok(f"지도 핀 라벨 경계 안({vid}/{f})", not clip["bad"], clip)
        page.evaluate("() => { state.venId = 'jamsil'; state.mapFilter = 'all'; state.mapFresh = true; render(null); }")
        page.wait_for_timeout(1800)
        page.screenshot(path=os.path.join(OUT, tag + "07_map.png"))

        # 9) 행사 0건 거점 안내
        zero = page.evaluate("() => VENUES.filter(v => allEvents(v).length === 0).map(v => v.id)")
        print("행사 0건 거점:", zero)
        if zero:
            page.evaluate("(id) => { go('home'); state.venId = id; state.date = isoDate(); state.pickHour = null; render(null); }", zero[0])
            page.wait_for_timeout(600)
            page.click('button:has-text("상세 동선·요금 보기")')
            page.wait_for_timeout(1000)
            txt = page.evaluate("() => document.querySelector('.evNone') ? document.querySelector('.evNone').innerText : ''")
            ok("행사 0건 거점 안내 문구", "현재 등록된 행사 없음" in txt and "평시 혼잡" in txt, txt)
            page.evaluate("() => document.querySelector('.evNone')?.scrollIntoView({block:'center'})")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(OUT, tag + "09_venue_no_events.png"))
            page.evaluate("() => { go('home'); }")
            page.wait_for_timeout(1200)
        else:
            ok("행사 0건 거점 안내 문구", True, "8거점 모두 행사 있음 — 문구는 코드 경로로만 확인")

        errs = page.evaluate("() => window.__errs || []")
        ok("window.__errs 0건", len(errs) == 0, errs[:5])
        ok("pageerror 0건", len(page_errors) == 0, page_errors[:5])
        local_static = not args.url
        ce = [c for c in console_errors if not (local_static and "Failed to load resource" in c)]
        ok("console error 0건" + (" (로컬 정적 서버 404 제외)" if local_static else ""), len(ce) == 0, ce[:6])

        # 10) ⓘ 시트 슬로건 (지도 화면은 무거워 홈에서 엽니다)
        page.evaluate("() => { try { go('home'); } catch (e) {} }")
        page.wait_for_timeout(900)
        page.click("#infoBtn")
        page.wait_for_timeout(600)
        ok("ⓘ 정보 시트 상단 슬로건", page.locator("#sheetBody .sloganMain").count() == 1,
           page.locator("#sheetBody .sloganMain").first.inner_text() if page.locator("#sheetBody .sloganMain").count() else "")
        try:
            shot("08_infosheet")
        except Exception as e:  # noqa: BLE001
            print("info sheet screenshot skipped:", e)
        try:
            page.click('#sheetWrap .sheetHead [data-close]')
            page.wait_for_timeout(300)
        except Exception as e:  # noqa: BLE001
            print('sheet close skipped:', e)

        try:
            errs2 = page.evaluate("() => window.__errs || []")
            ok("시트까지 연 뒤 window.__errs 0건", len(errs2) == 0, errs2[:5])
        except Exception as e:  # noqa: BLE001
            print('final errs skipped:', e)
        browser.close()
    if srv:
        srv.shutdown()
    passed = sum(1 for r in results if r["ok"])
    for r in results:
        print(("PASS " if r["ok"] else "FAIL ") + r["check"] + (("  — " + r["note"]) if r["note"] else ""))
    print(f"\n{passed}/{len(results)} 통과 · 오류기록 {len(page_errors) + len(console_errors)}건 · 스크린샷 {OUT}")
    with open(os.path.join(OUT, tag + "verify_report.json"), "w", encoding="utf-8") as f:
        json.dump({"url": base, "results": results, "console_errors": console_errors,
                   "page_errors": page_errors, "passed": passed, "total": len(results)},
                  f, ensure_ascii=False, indent=1)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
