#!/usr/bin/env python3
"""배포본(v6.5.1) 카카오 지도 핀·이름표 경계 실측."""
import json
import os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v651_verify")
BASE = "https://davidok7.github.io/juchagak/"
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
os.makedirs(OUT, exist_ok=True)

JS = """() => {
  const st = document.querySelector('#mapStage').getBoundingClientRect();
  const bad = [];
  let n = 0;
  document.querySelectorAll('#mapStage .mp').forEach(g => {
    const t = g.querySelector('.t, .pill, b, em');
    const rg = g.getBoundingClientRect();
    if (!rg.width && !rg.height) return;
    n++;
    const parts = [g].concat(t ? [t] : []);
    parts.forEach(p => {
      const r = p.getBoundingClientRect();
      if (!r.width) return;
      if (r.right > st.right + 0.5 || r.left < st.left - 0.5) {
        bad.push({cls: g.className, txt: (p.textContent || '').trim().slice(0, 12),
                  l: Math.round(r.left), r: Math.round(r.right)});
      }
    });
  });
  return {stage: [Math.round(st.left), Math.round(st.right)], n, bad};
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, user_agent=UA,
                        locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.goto(BASE, wait_until="load")
    page.wait_for_timeout(3000)
    if page.locator('[data-mact="intro-later"]').count():
        page.click('[data-mact="intro-later"]')
        page.wait_for_timeout(400)
    page.click('#tabbar .tab[data-tab="map"]')
    page.wait_for_timeout(3200)
    mode = page.evaluate("() => { const k=document.querySelector('#mapStage .kmap'); return k ? (k.dataset.live==='1' ? 'kakao' : 'kakao-loading') : 'svg'; }")
    print("MODE", mode)
    allok = True
    for vid in ("olpark", "jamsil", "coex", "sac", "yeouido", "gocheok", "seoulgrand"):
        for f in ("all", "alt"):
            page.evaluate("([id, f]) => { state.venId = id; state.mapFilter = f; state.mapFresh = true;"
                          " state.mapPin = null; state.zoom = 1; state.mx = null; state.my = null; render(null); }", [vid, f])
            page.wait_for_timeout(2100)
            res = page.evaluate(JS)
            allok = allok and not res["bad"]
            print(f"{vid}/{f} 칩 {res['n']}개 잘림 {len(res['bad'])}", json.dumps(res["bad"], ensure_ascii=False) if res["bad"] else "")
            if vid == "jamsil" and f == "all":
                page.screenshot(path=os.path.join(OUT, "live_10_jamsil_all.png"))
    print("ALL_INSIDE", allok)
    b.close()
