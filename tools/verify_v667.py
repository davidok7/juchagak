#!/usr/bin/env python3
"""주차각 v6.6.7 검증 — 버전 표기 6.6.7 일괄 반영 + v6.6.6 기능 무회귀 (390×844 모바일 에뮬레이션)

확인 항목
  · 문구가 '출원'으로만 표기되고 '등록'·® 표기가 없는지 (등록 전이므로)
  · 홈 하단 푸터(약관 링크 바로 아래)에 작은 회색 한 줄로 보이고, 가로 넘침이 없는지
  · ⓘ 정보 시트 맨 아래에도 같은 줄이 보이는지
  · 이용약관·개인정보처리방침 페이지 푸터에도 같은 줄이 보이는지
  · 첫 화면(390×844)이 그대로인지 — 푸터는 스크롤 맨 끝, 지도 미리보기를 가리지 않음
  · 버전·캐시가 6.6.7 로 일괄 반영되고 6.6.6 잔재가 없는지
  · 화면(ⓘ 시트)에 `주차각 v6.6.7` 로 표시되는지, 콘솔 오류 없음
스크린샷: downloads/juchagak_v667_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v667_verify")
PORT = 8157
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

LINE = "특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799"
USER_FILES = ["app.js", "style.css", "index.html", "data.js", "legal.js", "privacy.html",
              "terms.html", "sw.js", "manifest.webmanifest", "map.js", "kakaomap.js", "fee.js",
              "mapdata.js", "mapdata_geo.js"]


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
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, idx, sw = read("app.js"), read("index.html"), read("sw.js")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
    css, terms, privacy = read("style.css"), read("terms.html"), read("privacy.html")

    ok("app.js 에 출원 문구 1곳 정의(IP_LINE)", appjs.count(LINE) == 1 and "const IP_LINE" in appjs,
       f"count={appjs.count(LINE)}")
    ok("홈 푸터·정보 시트가 IP_LINE 을 씀",
       'footNote ipNote">${IP_LINE}' in appjs and 'ipNote" style="margin-top:6px;color:var(--ink3);font-size:11px">${IP_LINE}' in appjs)
    ok("이용약관·개인정보처리방침 푸터에 같은 문구", LINE in terms and LINE in privacy)

    blob = "\n".join(re.sub(r"/\*.*?\*/", "", read(f), flags=re.S) for f in USER_FILES if read(f))
    ok("'등록'·® 표기 없음",
       "특허 등록" not in blob and "상표 등록" not in blob and "®" not in blob and "™" not in blob,
       [w for w in ("특허 등록", "상표 등록", "®", "™") if w in blob])
    ok("등록번호 형식(제10-…호/제40-…호) 없음", "제10-2026" not in blob and "제40-2026" not in blob)
    ok("숫자 자리수 맞춤 .ipNote 규칙", ".ipNote{" in css and "tabular-nums" in css)

    ok("버전·캐시 v6.6.7",
       "const VERSION = 'v6.6.7'" in appjs and "juchagak-6.6.7" in sw and man.get("version") == "6.6.7"
       and "app.js?v=6.6.7" in idx and "style.css?v=6.6.7" in idx and "sw.js?v=6.6.7" in idx)
    ok("6.6.6 잔재 없음(사용자 노출 파일)",
       all("6.6.6" not in read(f) for f in USER_FILES), [f for f in USER_FILES if "6.6.6" in read(f)])
    ok("약관·방침 legal.js 캐시 토큰 6.6.7",
       "legal.js?v=6.6.7" in terms and "legal.js?v=6.6.7" in privacy
       and "?v=6.6.6" not in terms and "?v=6.6.6" not in privacy)
    ok("og:image ?v=667", idx.count("assets/og-juchagak.png?v=667") >= 2 and "?v=666" not in idx)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA,
            locale="ko-KR", timezone_id="Asia/Seoul")

        ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8", body='{"value": 1}'))
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8",
            body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))

        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("response", lambda r: console_errors.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)

        page.goto(base, wait_until="load")
        page.wait_for_timeout(1800)

        # 처음 뜨는 권한 안내 모달을 닫아 두고 화면을 본다
        def close_modals():
            page.evaluate("""() => {
              const mw = document.querySelector('#modalWrap');
              if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); }
            }""")
            page.wait_for_timeout(350)

        close_modals()

        # 첫 화면 — 그대로여야 함(푸터는 스크롤 아래)
        first = page.evaluate("""() => {
          const foot = document.querySelector('.homeFoot');
          const ip = document.querySelector('#view .ipNote');
          const r = ip ? ip.getBoundingClientRect() : null;
          return {
            scrollTop: document.querySelector('#view').scrollTop || 0,
            ipTop: r ? Math.round(r.top) : null,
            inViewport: r ? (r.top < innerHeight && r.bottom > 0) : null,
            text: ip ? ip.textContent.trim() : null
          };
        }""")
        ok("첫 화면에 출원 줄이 끼어들지 않음(스크롤 아래)",
           first["text"] == LINE and first["inViewport"] is False,
           first)
        page.screenshot(path=os.path.join(OUT, f"{tag}01_first_screen.png"))

        # 홈 맨 아래로 스크롤 → 푸터 확인
        page.evaluate("""() => { const v = document.querySelector('#view'); v.scrollTop = v.scrollHeight; }""")
        page.wait_for_timeout(700)
        foot = page.evaluate("""() => {
          const ip = document.querySelector('#view .ipNote');
          if (!ip) return null;
          const cs = getComputedStyle(ip);
          const r = ip.getBoundingClientRect();
          const below = document.querySelector('.homeFoot').getBoundingClientRect();
          return {
            text: ip.textContent.trim(),
            fontSize: cs.fontSize, color: cs.color, align: cs.textAlign,
            fontVariant: cs.fontVariantNumeric,
            w: Math.round(r.width), top: Math.round(r.top),
            underLinks: r.top >= below.top,
            docOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            wrapped: Math.round(r.height)
          };
        }""")
        ok("홈 푸터에 출원 줄 표시(약관 링크 아래)", foot and foot["text"] == LINE and foot["underLinks"], foot)
        ok("작고 깔끔한 회색 텍스트", foot and foot["fontSize"] in ("10.5px", "11px")
           and foot["align"] == "center" and foot["color"].startswith("rgb"), foot)
        ok("출원번호 줄 가로 넘침 없음", foot and foot["docOverflow"] <= 0 and foot["w"] <= 380, foot)
        page.screenshot(path=os.path.join(OUT, f"{tag}02_home_footer.png"))
        page.screenshot(path=os.path.join(OUT, f"{tag}02_home_footer_crop.png"),
                        clip={"x": 0, "y": 500, "width": 390, "height": 344})

        # ⓘ 정보 시트 (처음 뜨는 안내 모달이 있으면 먼저 닫음)
        page.evaluate("""() => {
          const v = document.querySelector('#view'); v.scrollTop = 0;
          const mw = document.querySelector('#modalWrap');
          if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); }
        }""")
        page.wait_for_timeout(400)
        page.click("#infoBtn")
        page.wait_for_timeout(900)
        page.evaluate("""() => { const b = document.querySelector('#sheetBody'); b.scrollTop = b.scrollHeight; }""")
        page.wait_for_timeout(600)
        sheet = page.evaluate("""() => {
          const b = document.querySelector('#sheetBody');
          if (!b) return null;
          const ip = b.querySelector('.ipNote');
          if (!ip) return { found: false };
          const cs = getComputedStyle(ip);
          const r = ip.getBoundingClientRect();
          const ver = Array.from(b.querySelectorAll('p')).find((p) => p.textContent.includes('데이터 기준'));
          return {
            found: true, text: ip.textContent.trim(),
            fontSize: cs.fontSize, color: cs.color,
            afterVersion: ver ? (ip.getBoundingClientRect().top >= ver.getBoundingClientRect().top) : null,
            inView: r.top >= 0 && r.bottom <= innerHeight,
            wrapped: Math.round(r.height)
          };
        }""")
        ok("ⓘ 정보 시트 맨 아래에 출원 줄", sheet and sheet["found"] and sheet["text"] == LINE
           and sheet["afterVersion"] and sheet["inView"], sheet)
        ok("정보 시트 문구 톤(11px·회색)", sheet and sheet["fontSize"] == "11px" and sheet["color"].startswith("rgb"), sheet)
        vers = page.evaluate("""() => {
          const b = document.querySelector('#sheetBody');
          const p = Array.from(b.querySelectorAll('p')).find((x) => x.textContent.includes('데이터 기준'));
          return p ? p.textContent.trim() : null;
        }""")
        ok("ⓘ 시트 버전 표기가 v6.6.7", vers and "주차각 v6.6.7" in vers, vers)
        page.screenshot(path=os.path.join(OUT, f"{tag}03_info_sheet.png"))
        page.evaluate("""() => document.querySelector('#sheetWrap').querySelector('[data-close]').click()""")
        page.wait_for_timeout(400)

        # 약관·방침 페이지
        for name, sel in (("terms.html", "이용약관"), ("privacy.html", "개인정보처리방침")):
            page.goto(base + name, wait_until="load")
            page.wait_for_timeout(800)
            got = page.evaluate("""() => {
              const ft = document.querySelector('footer.ft');
              const t = ft ? ft.innerText : '';
              const ps = ft ? Array.from(ft.querySelectorAll('p')) : [];
              const last = ps.length ? ps[ps.length - 1] : null;
              return { has: t.includes('특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799'),
                       isLast: last ? last.textContent.includes('특허 출원') : false,
                       size: last ? getComputedStyle(last).fontSize : null,
                       overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth };
            }""")
            ok(f"{name} 푸터에 출원 줄(마지막 줄)", got["has"] and got["isLast"] and got["overflow"] <= 0, got)
            page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(400)
            page.screenshot(path=os.path.join(OUT, f"{tag}04_{name.replace('.html','')}.png"), full_page=False)

        leftover = [e for e in console_errors if '/api/' not in e and 'Failed to load resource' not in e]
        ok("콘솔 오류 없음(정적 호스팅에서 /api/* 백엔드 404는 원래 동작)", not leftover, leftover[:5])
        ok("/api/* 404는 백엔드엔드 전용 경로(promo·anon)",
           all(('/api/promo' in e or '/api/anon' in e or 'Failed to load resource' in e) for e in console_errors),
           console_errors[:4])
        ok("페이지 예외 없음", not page_errors, page_errors[:5])
        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.7", "total": len(results), "pass": len(results) - len(fail),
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
