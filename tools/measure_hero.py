#!/usr/bin/env python3
"""홈 사진 카드 안의 제목·배지 겹침 확인 (390×844)."""
import http.server
import json
import os
import socketserver
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8174
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")

JS = """() => {
 const box = (s) => { const e = document.querySelector(s); if (!e) return null;
   const r = e.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height)}; };
 const p = box('.heroPhoto'), ti = box('.heroTitle'), h1 = box('.heroTitle h1'), bd = box('.lvlBadge');
 return {photo: p, title: ti, h1: h1, badge: bd,
   titleClipped: ti ? ti.t < p.t : null,
   badgeOverlapTitle: (bd && ti) ? bd.b > ti.t : null};
}"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(("127.0.0.1", PORT), lambda *a, **k: Quiet(*a, directory=ROOT, **k))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                        has_touch=True, user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"value":1}'))
    ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(status=200, content_type="application/json", body='[{"parking_sum":1047}]'))
    ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("()=>{const mw=document.querySelector('#modalWrap'); if(mw&&!mw.hidden){const x=mw.querySelector('[data-mclose]'); if(x)x.click();}}")
    pg.wait_for_timeout(300)
    print(json.dumps(pg.evaluate(JS), ensure_ascii=False, indent=1))
    b.close()
httpd.shutdown()
