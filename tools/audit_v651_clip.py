#!/usr/bin/env python3
"""배포본 지도 핀 라벨·필터 칩 경계 실측 (거점×필터×뷰포트)."""
import json
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(os.path.dirname(ROOT), "downloads", "juchagak_v651_verify")
BASE = "https://davidok7.github.io/juchagak/"
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
JS = open(os.path.join(HERE, "_js_map_clip.js"), encoding="utf-8").read()
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for W, H in ((390, 844), (360, 740)):
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, user_agent=UA,
                            locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(3200)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(400)
        page.click('#tabbar .tab[data-tab="map"]')
        page.wait_for_timeout(3000)
        for vid in ("olpark", "coex", "jamsil", "sac", "yeouido", "gocheok", "seoulgrand"):
            for f in ("all", "alt"):
                page.evaluate("([id, f]) => { state.venId = id; state.mapFilter = f; state.mapFresh = true;"
                              " state.mapPin = null; state.zoom = 1; state.mx = null; state.my = null; render(null); }", [vid, f])
                page.wait_for_timeout(1700)
                res = page.evaluate(JS)
                bad = res["clipped"]
                print(f'{W}x{H} {vid}/{f} 라벨 {res["n"]}개 잘림 {len(bad)}', 
                      json.dumps(bad, ensure_ascii=False) if bad else "")
                if bad:
                    page.screenshot(path=os.path.join(OUT, f"clip_{W}_{vid}_{f}.png"))
        ctx.close()
    b.close()
