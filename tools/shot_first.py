#!/usr/bin/env python3
"""주차각 첫 화면(390×844) 스크린샷·레이아웃 측정 — 로컬 http 로 띄워 찍습니다.

usage: python3 tools/shot_first.py [--tag t] [--url http://...]
"""
import argparse
import http.server
import json
import os
import socketserver
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_first_screen")
PORT = 8171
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


MEASURE = """() => {
  const q = (s) => document.querySelector(s);
  const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect();
    return {top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)}; };
  return {
    vh: innerHeight,
    header: box('#topbar') || box('header'),
    hero: box('.heroCard'),
    light: box('.verdict2 .light'),
    jam: box('.jamNowCard'),
    jamBtn: box('.jamBig'),
    band: box('.jamMeta'),
    nav: box('.navQuick'),
    navRow: box('.nav3'),
    note: box('.liveNote'),
    cta: box('.heroCta'),
    scrollTop: q('#view') ? q('#view').scrollTop : null,
    viewH: q('#view') ? q('#view').clientHeight : null
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--venue", default="")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, user_agent=UA,
                            locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body='{"value": 1}'))
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console " + m.type + ": " + m.text) if m.type == "error" else None)
        page.goto(base + (args.venue and ("#/venue/" + args.venue) or ""), wait_until="load")
        page.wait_for_timeout(2200)
        page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
          if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, f"{tag}first_390.png"))
        m = page.evaluate(MEASURE)
        print(json.dumps(m, ensure_ascii=False, indent=1))
        page.screenshot(path=os.path.join(OUT, f"{tag}first_top_crop.png"),
                        clip={"x": 0, "y": 0, "width": 390, "height": 844})
        b.close()
    if srv:
        srv.shutdown()
    if errs:
        print("ERRORS:", errs[:5])


if __name__ == "__main__":
    main()
