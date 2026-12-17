#!/usr/bin/env python3
"""주차각 첫 화면 레이아웃 계측 — 390×844 에서 어디까지 보이는지 수치로 확인.

usage: python3 tools/measure_home.py [--w 390 --h 844 --scroll]
"""
import argparse
import http.server
import json
import os
import socketserver
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8173
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

JS = """() => {
 const q = (s) => document.querySelector(s);
 const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect();
   return {top: Math.round(r.top), bot: Math.round(r.bottom), h: Math.round(r.height)}; };
 const tb = q('#tabbar');
 const tabTop = tb ? Math.round(tb.getBoundingClientRect().top) : innerHeight;
 const jam = box('.jamNowCard');
 return {
   vh: innerHeight, tabTop: tabTop,
   filterBar: box('.filterBar'), pick: box('.pick'), when: box('.when'),
   hero: box('.heroCard'), photo: box('.heroPhoto'), verdict: box('.verdict2'),
   fallback: box('.vFallback'), quickNav: box('.quickNav'), navRow: box('.nav3.home'),
   jam: jam, jamBtn: box('.jamBig'), jamMeta: box('.jamMeta'),
   whyLines: (() => { const e = q('.qnWhy'); if (!e) return null; const cs = getComputedStyle(e);
     return Math.round(e.getBoundingClientRect().height / parseFloat(cs.lineHeight)); })(),
   jamFits: jam ? jam.bot <= tabTop : false,
   jamBtnFits: (() => { const b = q('.jamBig'); return b ? Math.round(b.getBoundingClientRect().bottom) <= tabTop : false; })(),
   overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
   errs: (window.__errs || []).slice(0, 4)
 };
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=390)
    ap.add_argument("--h", type=int, default=844)
    ap.add_argument("--venue", default="")
    ap.add_argument("--url", default="")
    args = ap.parse_args()
    srv = None
    if not args.url:
        socketserver.TCPServer.allow_reuse_address = True
        httpd = socketserver.TCPServer(("127.0.0.1", PORT), lambda *a, **k: Quiet(*a, directory=ROOT, **k))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        srv = httpd
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = b.new_context(viewport={"width": args.w, "height": args.h}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, user_agent=UA,
                            locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body='{"value": 1}'))
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        pg = ctx.new_page()
        pg.goto(base + (("#/venue/" + args.venue) if args.venue else ""), wait_until="load")
        pg.wait_for_timeout(2000)
        pg.evaluate("""() => { const mw = document.querySelector('#modalWrap');
          if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
        pg.wait_for_timeout(400)
        print(json.dumps(pg.evaluate(JS), ensure_ascii=False, indent=1))
        b.close()
    if srv:
        srv.shutdown()


if __name__ == "__main__":
    main()
