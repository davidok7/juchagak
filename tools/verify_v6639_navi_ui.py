#!/usr/bin/env python3
"""주차각 v6.6.39 검증 — 홈 「내비 바로 연결」 3단 입체 위계(바탕 → 패널 → 버튼) (2027-01-02)

사용자 지적(스크린샷): 홈 「내비 바로 연결」 패널과 티맵·네이버지도·카카오내비 3버튼이
모두 같은 어두운 톤 + 얇은 1px 테두리뿐이라 납작하고 눌러지는 버튼으로 읽히지 않음.

확인 항목
  · 정적: 버전·캐시 6.6.39 일괄(index·sw·manifest·app·legal·privacy·terms) · node --check
          · v6.6.39 CSS 블록 — 낮: 패널 #E7F1F5→#DFEBF0 · 버튼 #fff + 그림자 / 밤: 패널 #223546→#1C2E3D · 버튼 #34495A
            + 윗면 하이라이트·아래 그림자·누름 scale(.98) · 브랜드 배지(밤 티맵 #F62B42·얇은 윤곽 링)
          · 무변경 — 우회 버튼(.jamBig 그라데이션·높이·문구) · 홈 문구(내비 바로 연결·혼잡 분산 기준 입구 연결) · GA4
  · 로컬 브라우저(390×844, 낮·밤 각각):
      [밤] 3단 명도 실측(스크린샷 픽셀→그레이스케일) — 카드 < 패널 < 버튼, 단차 각 ≥ 8 (0~255)
      [밤] 버튼 배경 #34495A · 글자 #F2F7FB · 대비 ≥ 7:1 · 패널 그라데이션 · 패널 그림자
      [낮] 패널이 흰 카드보다 어둡고(트레이) 버튼은 흰색으로 떠오름 — 카드 > 패널, 버튼 > 패널, 단차 ≥ 8
      [공통] 누름 피드백(:active) — transform scale ≈ 0.98 · 배경 어두워짐 · 누르면 원복
      [공통] 브랜드 배지 3종(티맵·네이버·카카오) 색·식별 · 기본(pref) 표시 유지
      [공통] 기능·레이아웃 무손상 — 홈 문구·버튼 3개·높이(패널 93±1·버튼 40) · 우회 버튼 무변경 · 첫 화면(스크롤 0) · 콘솔 0
      [캡처] after_dark/light_full.png · _navi.png · _grayscale.png → downloads/juchagak_v6639_navi_ui/
  · [--live] 실배포: v6.6.39 · app.js?v=6.6.39 · 실측 3단 명도 · 캡처 live_dark/light_*.png(+grayscale)

실행: python3 tools/verify_v6639_navi_ui.py
      python3 tools/verify_v6639_navi_ui.py --live --url https://davidok7.github.io/juchagak/
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_v6631_patch as P  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

WS = P.WS
DOWN = os.path.join(WS, "downloads", "juchagak_v6639_navi_ui")
os.makedirs(DOWN, exist_ok=True)
LIVE_URL_DEFAULT = "https://davidok7.github.io/juchagak/"

# --- 화면 계측: quickNav 패널·버튼·주변 영역의 CSS 박스와 계산된 색 ---
MEASURE_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const R = (e) => { const r = e.getBoundingClientRect(); return { l: +r.left.toFixed(2), t: +r.top.toFixed(2), r: +r.right.toFixed(2), b: +r.bottom.toFixed(2), w: +r.width.toFixed(2), h: +r.height.toFixed(2) }; };
  const cs = (e) => getComputedStyle(e);
  const qn = q('#app.home .quickNav'), btn = q('#app.home .quickNav .nav3.home .navBtn'),
        hero = q('#app.home .heroCard'), why = q('#app.home .quickNav .qnWhy'), nav3 = q('#app.home .quickNav .nav3.home'),
        jb = q('#app.home .quickNav') ? q('.jamBig') : null, jc = q('.jamNowCard'), vw = q('#view');
  const out = { ver: typeof VERSION !== 'undefined' ? VERSION : null, theme: document.documentElement.getAttribute('data-theme'),
    route: typeof state !== 'undefined' ? state.route : null, innerH: innerHeight };
  if (!qn || !btn) return out;
  const c = cs(qn), b = cs(btn), h = hero ? cs(hero) : null;
  out.qn = { box: R(qn), bgColor: c.backgroundColor, bgImage: c.backgroundImage, border: c.borderTopWidth + ' ' + c.borderTopColor, shadow: c.boxShadow, radius: c.borderRadius };
  out.btn = { box: R(btn), bg: b.backgroundColor, color: b.color, border: b.borderTopColor, shadow: b.boxShadow, radius: b.borderRadius };
  out.hero = hero ? { box: R(hero), bg: h.backgroundColor } : null;
  out.nav3 = { box: R(nav3) };
  out.why = { box: R(why) };
  out.jam = {};
  if (jb) { const j = cs(jb); out.jam = { text: jb.innerText.replace(/\s+/g, ' ').trim(), bg: j.backgroundImage || j.backgroundColor, h: +jb.getBoundingClientRect().height.toFixed(1), box: R(jb) }; }
  if (jc) out.jamCard = { box: R(jc), bg: cs(jc).backgroundColor };
  out.tabTop = q('#tabbar') ? +q('#tabbar').getBoundingClientRect().top.toFixed(1) : null;
  out.viewBottom = vw ? +vw.getBoundingClientRect().bottom.toFixed(1) : innerHeight;
  out.docSw = document.documentElement.scrollWidth; out.docCw = document.documentElement.clientWidth;
  out.appSw = q('#app').scrollWidth; out.appCw = q('#app').clientWidth;
  out.btns = Array.from(document.querySelectorAll('#app.home .quickNav .nav3.home .navBtn')).map((a) => ({
    app: a.dataset.navApp, txt: a.innerText.replace(/\s+/g, ' ').trim(), bg: cs(a).backgroundColor, color: cs(a).color,
    border: cs(a).borderTopColor, pref: a.classList.contains('pref'), box: R(a),
    ico: (() => { const i = a.querySelector('.ico'); if (!i) return null; const ic = cs(i); return { bg: ic.backgroundColor, color: ic.color, shadow: ic.boxShadow }; })()
  }));
  out.kick = q('.qnKick') ? q('.qnKick').innerText.trim() : null;
  out.kickColor = q('.qnKick') ? cs(q('.qnKick')).color : null;
  out.whyTxt = why ? why.innerText.trim() : null;
  out.qnTo = q('.qnTo') ? q('.qnTo').innerText.trim() : null;
  // 첫 화면 겹침 검사(기존 순서)
  const seq = ['.verdict2', '.quickNav', '.jamNowCard', '.vEvent'];
  const overlaps = []; let prev = null, prevS = null;
  for (const s of seq) { const e = q(s); if (!e) continue; const bb = R(e); if (prev && bb.t < prev.b - 1) overlaps.push([prevS, s, +(prev.b - bb.t).toFixed(1)]); prev = bb; prevS = s; }
  out.overlaps = overlaps;
  return out;
}"""

ACTIVE_JS = r"""() => {
  const a = document.querySelector('#app.home .quickNav .nav3.home .navBtn');
  const cs = getComputedStyle(a);
  const m = cs.transform;
  let scale = 1; if (m && m !== 'none') { const v = m.slice(7, -1).split(',').map(Number); scale = Math.sqrt(v[0] * v[0] + v[1] * v[1]); }
  return { scale: +scale.toFixed(3), bg: cs.backgroundColor };
}"""


def _lum(hexc):
    v = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def _lstar(y):
    return 116 * (y ** (1 / 3)) - 16 if y > 0.008856 else 903.3 * y


def static_checks():
    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    idx, appjs, sw, man = read("index.html"), read("app.js"), read("sw.js"), read("manifest.webmanifest")
    css, pr, tr = read("style.css"), read("privacy.html"), read("terms.html")
    an = read("analytics.js")
    P.ok("정적: 버전·캐시 6.6.39 일괄 — index(style·legal·analytics·app·sw·manifest.webmanifest) · sw VERSION · manifest.version · app VERSION/PRODID",
         all(s in idx for s in ("style.css?v=6.6.39", "legal.js?v=6.6.39", "analytics.js?v=6.6.39", "app.js?v=6.6.39",
                                "sw.js?v=6.6.39", "manifest.webmanifest?v=6.6.39"))
         and "const VERSION = 'juchagak-6.6.39';" in sw and '"version": "6.6.39"' in man
         and "const VERSION = 'v6.6.39';" in appjs and "PRODID:-//juchagak//v6.6.39//KO" in appjs)
    P.ok("정적: privacy.html·terms.html legal.js?v=6.6.39 · GA4(analytics.js G-CG581YNZ52) 무손상",
         "legal.js?v=6.6.39" in pr and "legal.js?v=6.6.39" in tr
         and "var GA4_MEASUREMENT_ID = 'G-CG581YNZ52';" in an
         and idx.find("analytics.js?v=6.6.39") < idx.find("app.js?v=6.6.39"))
    k = css.find("v6.6.39 — 홈 「내비 바로 연결」 3단 입체 위계")
    blk = css[css.rfind("/*", 0, k):] if k > 0 else ""
    import re as _re
    blk_code = _re.sub(r"/\*.*?\*/", "", blk, flags=_re.S)   # 주석 제외한 실제 규칙만
    P.ok("정적: style.css v6.6.39 블록 — 밤 패널 #223546→#1C2E3D(테두리 rgba(95,227,212,.18)) · 버튼 #34495A·글자 #F2F7FB·윗면 하이라이트/아래 그림자",
         k > 0 and "background:linear-gradient(180deg,#223546 0%,#1C2E3D 100%)" in blk
         and "border:1px solid rgba(95,227,212,.18)" in blk
         and "background:#34495A; color:#F2F7FB; border:1px solid rgba(255,255,255,.10)" in blk
         and "inset 0 1px 0 rgba(255,255,255,.16)" in blk and "0 2px 5px rgba(0,0,0,.34)" in blk)
    P.ok("정적: v6.6.39 — 낮 패널 #E7F1F5→#DFEBF0 · 흰 버튼 + 그림자 · 밤·낮 누름 :active scale(.98) + 배경 어두워짐",
         "background:linear-gradient(180deg,#E7F1F5 0%,#DFEBF0 100%)" in blk
         and "border:1px solid #CFE1E8" in blk and "background:#fff; color:#0D1B2A; border:1px solid #C9DBE3" in blk
         and "background:#2A3C4C; transform:scale(.98)" in blk and "background:#F1F7FA; transform:scale(.98)" in blk)
    P.ok("정적: v6.6.39 — 브랜드 배지(밤 티맵 #F62B42 밝게 · 셋 다 얇은 윤곽 링) · 기본(pref) 하이라이트 유지",
         ".navBtn .ico.tmap{background:#F62B42}" in blk and ".navBtn .ico{box-shadow:inset 0 0 0 1px rgba(255,255,255,.20)}" in blk
         and ".nav3.home .navBtn.pref{" in blk)
    P.ok("정적: 우회 버튼(.jamBig) 무변경 — 그라데이션·높이·문구 그대로 · v6.6.39 블록이 jamBig 을 건드리지 않음",
         "background:linear-gradient(135deg,#25DCCB 0%,#0FB5A6 100%); color:#05262B;" in css
         and "#app.home .jamBig{min-height:52px; padding:8px 12px}" in css
         and "우회 입구 · 주차장 찾기 <span class=\"jnGo\" aria-hidden=\"true\">›</span>" in appjs
         and "jamBig" not in blk_code and "jamNowCard" not in blk_code)
    P.ok("정적: 홈 문구·구조 무변경 — 「내비 바로 연결」·「혼잡 분산 기준 입구 연결」·nav3 home 마크업 그대로 · pickle 0건",
         "내비 바로 연결" in appjs and "혼잡 분산 기준 입구 연결" in appjs
         and '<div class="nav3${o.mini ? \' mini\' : \'\'}${o.home ? \' home\' : \'\'}">' in appjs
         and "pickle" not in (idx + appjs + css + an + sw).lower())
    node = P.shutil_which("node")
    if node:
        for f in ("app.js", "map.js"):
            r = subprocess.run([node, "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
            P.ok("정적: JS 문법(node --check) " + f, r.returncode == 0, r.stderr.strip()[:200])
    # ---- v6.6.39 (2) 우회 모달 → 지도에서 보기 + 모달 내비 버튼 3단 위계
    mj = read("map.js")
    P.ok("정적: 우회 모달 — 대체 카드 button.dtTo.dtToBtn[data-mact=detour-map][data-pin] + '지도에서 보기›' 큐 · 기본은 div.dtTo 폴백",
         '<button class="dtTo dtToBtn" type="button" data-mact="detour-map" data-pin="${escH(mapPin)}">${dtInner}</button>' in appjs
         and ': `<div class="dtTo">${dtInner}</div>`;' in appjs
         and '<span class="dtGo">지도에서 보기<i aria-hidden="true">›</i></span>' in appjs
         and "if (k === 'detour-map') { openCandOnMap(a.dataset.pin || ''); return; }" in appjs)
    P.ok("정적: candMapPin — alt(같은 자리 공식 주차장 핀 80m 규칙)/gateId/gateLabel/lotId 순 · openCandOnMap — state.mapPin·mapCardOpen·mapFilter=all·mapFocus→go('map') · mapPinView 배선",
         "function candMapPin(v, cand)" in appjs and "return near ? near.id : 'alt' + cand.altIndex;" in appjs
         and "function openCandOnMap(pin)" in appjs and "state.mapFocus = pin;" in appjs
         and "state.mapPin = pin;" in appjs and "state.mapFilter = 'all';" in appjs
         and "function focusMapOnPin(v, pin)" in appjs
         and "function mapPinView(v, pinId, H, aspect, safe)" in mj
         and "focusPin0" in appjs and "mapPinView(mven(v), focusPin0" in appjs and "focusV || altView || mapDefaultView" in appjs
         and "if (st && focusPin0 && state.mapPin) KM.centerPin(st, state.mapPin);" in appjs
         and "KM.centerPin(st, pin);" in appjs and "centerPin: centerPin," in read("kakaomap.js")
         and "function centerPin(el, pinId, opt)" in read("kakaomap.js"))
    P.ok("정적: 모달 내비 3버튼을 홈과 같은 패널(.dtNav)로 감쌈 — 모달 바탕 → 패널 → 버튼 · CSS .dtNav 밤 #223546→#1C2E3D / 낮 #E7F1F5→#DFEBF0 · 버튼 #34495A/#fff · .dtToBtn 누름 · .dtGo",
         '<div class="dtNav">${navButtons(cand.name, cand.lat, cand.lng, { mini: true, lastBadge: true })}</div>' in appjs
         and "[data-theme=\"dark\"] #modalWrap .dtNav{" in blk and "#modalWrap .dtNav .navBtn{" in blk
         and "[data-theme=\"dark\"] #modalWrap .dtNav .navBtn{" in blk
         and ".dtToBtn:active{transform:scale(.985)}" in blk and ".dtTo .dtGo{" in blk
         and "[data-theme=\"dark\"] #modalWrap .dtTo{" in blk and "background:linear-gradient(180deg,#1E3A3F 0%,#193133 100%)" in blk)
    P.ok("정적: 주차지도 고른 핀 강조(.map .mp.mpS.on — 진한 민트 칩·흰 글씨, 카카오 .kpn.on 과 같은 결) · map.js?v=6.6.39 캐시 갱신",
         ".map .mp.mpS.on .bb{fill:#0B8C82; stroke:#0B8C82}" in blk and ".map .mp.mpS.on text{fill:#FFFFFF}" in blk
         and 'map.js?v=6.6.39' in idx and 'kakaomap.js?v=6.6.39' in idx)


def sample_gray(img, box_css, dsf=2, name=""):
    """CSS 박스(문자열 rect) 안 픽셀들의 그레이스케일 중앙값(0~255)"""
    import numpy as np
    x0, y0 = int(round(box_css["l"] * dsf)), int(round(box_css["t"] * dsf))
    x1, y1 = int(round(box_css["r"] * dsf)), int(round(box_css["b"] * dsf))
    a = np.asarray(img.crop((x0, y0, max(x0 + 1, x1), max(y0 + 1, y1))).convert("L")).astype(float)
    return round(float(np.median(a)), 1)


def run_theme(browser, base, live, theme, results_prefix=""):
    from PIL import Image
    import numpy as np
    ctx, logs = P.make_ctx(browser, live=live)
    page = ctx.new_page()
    P.wire(page, logs)
    page.add_init_script("try { localStorage.setItem('juchagak.theme.v1', JSON.stringify('%s')); } catch (e) {}" % theme)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=20000)
    page.wait_for_timeout(900)
    m = page.evaluate(MEASURE_JS)
    pfx = ("[LIVE %s]" % ("밤" if theme == "dark" else "낮")) if live else ("[%s]" % ("밤" if theme == "dark" else "낮"))
    tag = ("live_" if live else "after_") + theme
    P.ok(pfx + " 홈 부팅·버전 %s · 테마 %s · 내비 버튼 3개(티맵·네이버지도·카카오내비)" % ("v6.6.39", theme),
         m.get("ver") == "v6.6.39" and m.get("theme") == theme and m.get("route") == "home"
         and [b["app"] for b in m.get("btns", [])] == ["tmap", "naver", "kakao"]
         and not logs["console"] and not logs["pageerror"], {"ver": m.get("ver"), "theme": m.get("theme"), "errs": logs["pageerror"][:1]})
    if m.get("ver") != "v6.6.39" or not m.get("qn"):
        ctx.close()
        return None

    # ---------- 스크린샷 + 그레이스케일 ----------
    full = os.path.join(DOWN, tag + "_full.png")
    page.screenshot(path=full)
    qn, btn, hero = m["qn"]["box"], m["btn"]["box"], m["hero"]["box"]
    clip = {"x": 0, "y": max(0, qn["t"] - 60), "width": 390, "height": min(844, qn["h"] + 260)}
    page.screenshot(path=os.path.join(DOWN, tag + "_navi.png"), clip=clip)
    im = Image.open(full)
    gray = im.convert("L")
    gray.save(os.path.join(DOWN, tag + "_grayscale.png"))

    # ---------- 3단 명도 실측(스크린샷 그레이스케일) ----------
    # 바탕(#app 페이지 메시) · 카드(히어로) · 패널(설명줄~버튼 사이 여백 + 버튼 아래 패딩) · 버튼(윗쪽 빈 면)
    page_box = {"l": 2, "t": qn["t"], "r": 9, "b": qn["t"] + 6}
    card_box = {"l": qn["l"] + 24, "t": qn["t"] - 4.2, "r": qn["l"] + 120, "b": qn["t"] - 1.6}
    panel_top = {"l": qn["l"] + 30, "t": m["why"]["box"]["b"] + 1.2, "r": qn["l"] + 120, "b": m["nav3"]["box"]["t"] - 1.2}
    panel_bot = {"l": qn["l"] + 30, "t": m["nav3"]["box"]["b"] + 1.5, "r": qn["l"] + 120, "b": qn["b"] - 1.8}
    btn_top = {"l": btn["l"] + btn["w"] * 0.55, "t": btn["t"] + 3.2, "r": btn["r"] - 12, "b": btn["t"] + 7.0}
    g_page = sample_gray(gray, page_box)
    g_card = sample_gray(gray, card_box)
    g_pan = round((sample_gray(gray, panel_top) + sample_gray(gray, panel_bot)) / 2, 1)
    g_btn = sample_gray(gray, btn_top)
    msg = "%s 3단 명도(그레이스케일 0~255 실측) — 페이지 %.1f · 카드 %.1f · 패널 %.1f · 버튼 %.1f" % (pfx, g_page, g_card, g_pan, g_btn)
    if theme == "dark":
        P.ok(msg + " · 카드<패널<버튼 단차 각 ≥ 8",
             g_pan - g_card >= 8 and g_btn - g_pan >= 8 and g_card >= g_page - 1,
             {"page": g_page, "card": g_card, "panel": g_pan, "btn": g_btn})
    else:
        P.ok(msg + " · 패널<카드(트레이) · 패널<버튼 단차 각 ≥ 8",
             g_card - g_pan >= 8 and g_btn - g_pan >= 8, {"page": g_page, "card": g_card, "panel": g_pan, "btn": g_btn})

    # ---------- 계산된 색·대비 ----------
    bbg, bcolor = m["btn"]["bg"], m["btn"]["color"]
    if theme == "dark":
        P.ok(pfx + " 패널 = 한 톤 밝은 서늘한 면(그라데이션 #223546→#1C2E3D) · 패널 자체 그림자 · 버튼 = 고체 #34495A · 글자 #F2F7FB",
             "34, 53, 70" in m["qn"]["bgImage"] and "28, 46, 61" in m["qn"]["bgImage"]
             and bbg == "rgb(52, 73, 90)" and bcolor == "rgb(242, 247, 251)"
             and "inset" in m["btn"]["shadow"] and "0px 2px 5px" in m["btn"]["shadow"]
             and "inset" in m["qn"]["shadow"] and "0px 8px 18px" in m["qn"]["shadow"]
             and m.get("kickColor") == "rgb(95, 227, 212)",
             {"panelBg": m["qn"]["bgImage"][:80], "btnBg": bbg, "btnShadow": m["btn"]["shadow"][:90], "kick": m.get("kickColor")})
        # 대비비: 글자 vs 버튼 바탕
        yb = _lum("#34495A"); yt = _lum("#F2F7FB")
        cr = round((max(yb, yt) + 0.05) / (min(yb, yt) + 0.05), 2)
        P.ok(pfx + " 버튼 글자 대비 %.2f:1 (≥ 7:1) · 버튼 밝기 L* %.1f vs 패널 L* %.1f" % (cr, _lstar(yb), _lstar(_lum("#20313F"))),
             cr >= 7.0 and _lstar(yb) - _lstar(_lum("#20313F")) >= 6, {"contrast": cr})
        ic = {b["app"]: b["ico"] for b in m["btns"]}
        P.ok(pfx + " 브랜드 배지 — 티맵 밝은 빨강 rgb(246,43,66) · 네이버 초록 rgb(3,199,90) · 카카오 노랑 rgb(254,229,0) · 셋 다 얇은 윤곽 링",
             ic["tmap"]["bg"] == "rgb(246, 43, 66)" and ic["naver"]["bg"] == "rgb(3, 199, 90)" and ic["kakao"]["bg"] == "rgb(254, 229, 0)"
             and all("inset" in (ic[x]["shadow"] or "") for x in ("tmap", "naver", "kakao")), ic)
    else:
        P.ok(pfx + " 낮 — 패널 = 옅은 서늘한 트레이(#E7F1F5→#DFEBF0) · 버튼 = 흰 고체 + 테두리·그림자로 떠오름",
             "231, 241, 245" in m["qn"]["bgImage"] and "223, 235, 240" in m["qn"]["bgImage"]
             and bbg == "rgb(255, 255, 255)" and "0px 3px 7px" in m["btn"]["shadow"] and "inset" in m["btn"]["shadow"]
             and m.get("kickColor") == "rgb(5, 107, 100)",
             {"panelBg": m["qn"]["bgImage"][:70], "btnShadow": m["btn"]["shadow"][:80], "kick": m.get("kickColor")})
        ic = {b["app"]: b["ico"] for b in m["btns"]}
        P.ok(pfx + " 브랜드 배지 — 티맵 빨강 · 네이버 초록 · 카카오 노랑 그대로",
             ic["tmap"]["bg"] == "rgb(229, 24, 47)" and ic["naver"]["bg"] == "rgb(3, 199, 90)" and ic["kakao"]["bg"] == "rgb(254, 229, 0)", ic)

    # ---------- 누름 피드백 (:active → scale .98) ----------
    cx, cy = (btn["l"] + btn["r"]) / 2, (btn["t"] + btn["b"]) / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.wait_for_timeout(260)
    act = page.evaluate(ACTIVE_JS)
    page.mouse.move(4, 4)          # 버튼 밖에서 손을 떼 클릭(내비 안내 시트)이 열리지 않게
    page.mouse.up()
    page.wait_for_timeout(260)
    after_up = page.evaluate(ACTIVE_JS)
    want_bg = "rgb(42, 60, 76)" if theme == "dark" else "rgb(241, 247, 250)"
    P.ok(pfx + " 누름 피드백 — 누르면 scale %.3f(≈0.98)·배경 %s, 손 떼면 scale %.3f·%s 복귀" % (act["scale"], act["bg"], after_up["scale"], after_up["bg"]),
         abs(act["scale"] - 0.98) <= 0.005 and act["bg"] == want_bg and abs(after_up["scale"] - 1.0) <= 0.005 and after_up["bg"] == bbg,
         {"down": act, "up": after_up})

    # ---------- 기능·레이아웃 무손상 ----------
    P.ok(pfx + " 문구·구성 무변경 — 「내비 바로 연결」·「혼잡 분산 기준 입구 연결」·버튼 라벨(티맵/네이버지도/카카오내비) · 패널 높이 %.1f(93±1) · 버튼 높이 %.1f(40)" % (qn["h"], btn["h"]),
         m["kick"] == "내비 바로 연결" and m["whyTxt"] == "혼잡 분산 기준 입구 연결"
         and [b["txt"] for b in m["btns"]] == ["티맵", "네이버지도", "카카오내비"]
         and abs(qn["h"] - 93) <= 1.0 and abs(btn["h"] - 40) <= 0.5 and m["qn"]["radius"] == "16px",
         {"qnH": qn["h"], "btnH": btn["h"], "radius": m["qn"]["radius"]})
    P.ok(pfx + " 우회 버튼 무변경 — 「우회 입구 · 주차장 찾기 ›」 · 민트 그라데이션(37,220,203→15,181,166) · 높이 52±1",
         m["jam"].get("text") == "우회 입구 · 주차장 찾기 ›"
         and "37, 220, 203" in m["jam"].get("bg", "") and "15, 181, 166" in m["jam"].get("bg", "")
         and abs(m["jam"].get("h", 0) - 52) <= 1.0, {"jam": m["jam"].get("text"), "bg": m["jam"].get("bg", "")[:70], "h": m["jam"].get("h")})
    P.ok(pfx + " 첫 화면 유지 — 우회 버튼·기준 줄이 탭바 위(스크롤 0) · 겹침 0 · 가로 넘침 0 · 콘솔/예외 0",
         m["jam"].get("box", {}).get("b", 1e9) <= m["viewBottom"] and not m["overlaps"]
         and m["docSw"] <= m["docCw"] and m["appSw"] <= m["appCw"]
         and not logs["console"] and not logs["pageerror"],
         {"jamB": m["jam"].get("box", {}).get("b"), "viewBottom": m["viewBottom"], "overlaps": m["overlaps"], "console": logs["console"][:2]})
    ctx.close()

    # ---------- 기본(pref) 내비 앱 표시 유지 ----------
    ctx2, logs2 = P.make_ctx(browser, live=live)
    page2 = ctx2.new_page()
    P.wire(page2, logs2)
    page2.add_init_script("try { localStorage.setItem('juchagak.theme.v1', JSON.stringify('%s')); localStorage.setItem('juchagak.navpref.v1', JSON.stringify({app:'tmap', at: Date.now()})); } catch (e) {}" % theme)
    page2.goto(base, wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=20000)
    page2.wait_for_timeout(700)
    p2 = page2.evaluate(MEASURE_JS)
    prefB = [b for b in p2.get("btns", []) if b["pref"]]
    P.ok(pfx + " 기본 내비 앱 표시 유지 — 티맵에 .pref · 민트 테두리(다른 버튼과 구분) · 「기본」 배지",
         len(prefB) == 1 and prefB[0]["app"] == "tmap" and prefB[0]["border"] != p2["btns"][1]["border"]
         and ("95, 227, 212" in prefB[0]["border"] if theme == "dark" else "15, 181, 166" in prefB[0]["border"])
         and not logs2["console"] and not logs2["pageerror"], {"pref": prefB[0]["border"] if prefB else None, "other": p2["btns"][1]["border"]})
    ctx2.close()
    return {"page": g_page, "card": g_card, "panel": g_pan, "btn": g_btn}


DETOUR_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const R = (e) => { const r = e.getBoundingClientRect(); return { l: +r.left.toFixed(2), t: +r.top.toFixed(2), r: +r.right.toFixed(2), b: +r.bottom.toFixed(2), w: +r.width.toFixed(2), h: +r.height.toFixed(2) }; };
  const m = q('#modalWrap'); if (!m) return { open: false };
  const box = m.querySelector('.modalBox'), to = m.querySelector('.dtTo'), btn = m.querySelector('.dtToBtn'), nav = m.querySelector('.dtNav'), nb = nav ? nav.querySelector('.navBtn') : null;
  const from = m.querySelector('.dtFrom');
  const cs = (e) => getComputedStyle(e);
  return { open: true, title: (m.querySelector('.dtTitle') || {}).innerText || '', text: m.innerText.replace(/\s+/g, ' ').trim().slice(0, 400),
    box: R(box), scrollH: box.scrollHeight, clientH: box.clientHeight,
    toTag: to ? to.tagName : null, isBtn: !!btn, mact: btn ? btn.dataset.mact : null, pin: btn ? btn.dataset.pin : null,
    toText: to ? to.innerText.replace(/\s+/g, ' ').trim() : null, cue: (to && to.querySelector('.dtGo')) ? to.querySelector('.dtGo').innerText.replace(/\s+/g, ' ').trim() : null,
    cueColor: (to && to.querySelector('.dtGo')) ? cs(to.querySelector('.dtGo')).color : null, emColor: (to && to.querySelector('em')) ? cs(to.querySelector('em')).color : null,
    toBox: to ? R(to) : null, fromBox: from ? R(from) : null, noteTxt: to && to.querySelector('.dtNote') ? to.querySelector('.dtNote').innerText.trim().slice(0, 40) : null,
    dtNav: nav ? { box: R(nav), bg: cs(nav).backgroundImage, border: cs(nav).borderTopColor, shadow: cs(nav).boxShadow } : null,
    navBtn: nb ? { box: R(nb), bg: cs(nb).backgroundColor, color: cs(nb).color, border: cs(nb).borderTopColor, shadow: cs(nb).boxShadow, n: nav.querySelectorAll('.navBtn').length } : null,
    navBtns: nav ? Array.from(nav.querySelectorAll('.navBtn')).map((a) => ({ app: a.dataset.navApp, txt: a.innerText.replace(/\s+/g, ' ').trim() })) : [],
    ico: (nb && nb.querySelector('.ico')) ? { bg: cs(nb.querySelector('.ico')).backgroundColor, shadow: cs(nb.querySelector('.ico')).boxShadow } : null,
    modalBg: cs(box).backgroundColor };
}"""

MAPSTATE_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const R = (e) => { const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), h: Math.round(r.height) }; };
  const ons = Array.from(document.querySelectorAll('.mapStage .mp.on')).filter((e) => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden' && e.offsetParent !== null; });
  const on = ons[0] || null, card = q('#pinCard'), top = q('.mapTop'), svg = q('#mapStage svg.map');
  return { ver: typeof VERSION !== 'undefined' ? VERSION : null, route: state.route, hash: location.hash, hasModal: !!q('#modalWrap'),
    pin: state.mapPin, filter: state.mapFilter, zoom: +(state.zoom || 0).toFixed(2), z0: +(state.z0 || 0).toFixed(2), mx: state.mx, my: state.my,
    onPin: on ? on.dataset.pin : null, onClass: on ? on.getAttribute('class') : null, onBox: on ? R(on) : null,
    pins: Array.from(document.querySelectorAll('.mp[data-pin]')).map((e) => e.dataset.pin),
    cardOpen: card ? card.classList.contains('open') : null, cardText: card ? card.innerText.replace(/\s+/g, ' ').trim().slice(0, 200) : null,
    cardBox: card ? R(card) : null, topBox: top ? R(top) : null,
    cardNav: card ? card.querySelectorAll('.navBtn').length : 0,
    tabOn: Array.from(document.querySelectorAll('#tabbar .tab.on')).map((e) => e.dataset.tab),
    routeBar: !!q('#routeBar'), filterOn: (() => { const f = q('.mapPage .filter.on'); return f ? f.innerText.trim() : null; })(),
    svgVb: svg ? svg.getAttribute('viewBox') : null, errs: (window.__errs || []).slice(0, 3) };
}"""


def check_detour(browser, base, live, theme):
    """우회 전환 모달: 대체 카드 탭 가능 + 모달 내비 3버튼 3단 위계 + 탭→주차지도 강조 흐름"""
    from PIL import Image
    ctx, logs = P.make_ctx(browser, live=live)
    page = ctx.new_page()
    P.wire(page, logs)
    page.add_init_script("try { localStorage.setItem('juchagak.theme.v1', JSON.stringify('%s')); } catch (e) {}" % theme)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=20000)
    page.wait_for_timeout(800)
    page.evaluate("() => { const b = document.querySelector('.jamBig'); if (b) b.click(); }")
    page.wait_for_function("() => !!document.querySelector('#modalWrap .dtTo')", timeout=8000)
    page.wait_for_timeout(600)
    m = page.evaluate(DETOUR_JS)
    pfx = ("[LIVE 우회 %s]" % ("밤" if theme == "dark" else "낮")) if live else ("[우회 %s]" % ("밤" if theme == "dark" else "낮"))
    tag = ("live_" if live else "after_") + theme
    if not m.get("open") or m.get("toTag") != "BUTTON":
        P.ok(pfx + " 우회 모달 열림 · 대체 카드가 누를 수 있는 버튼(.dtTo.dtToBtn) + '지도에서 보기›' 큐", False, {"open": m.get("open"), "toTag": m.get("toTag")})
        ctx.close()
        return
    P.ok(pfx + " 우회 모달 — 대체 카드 button.dtToBtn[data-mact=detour-map] · data-pin=%s · '지도에서 보기›' 큐 · 원래 문구(제목·설명) 유지" % m.get("pin"),
         m["isBtn"] and m["mact"] == "detour-map" and bool(m["pin"]) and "지도에서 보기" in (m["cue"] or "") and "›" in (m["cue"] or "")
         and m["title"] == "🔄 방향을 바꿨어요" and "지금 막힌 안내" in m["text"] and bool(m["noteTxt"]),
         {"pin": m["pin"], "cue": m["cue"], "text": m["text"][:120]})
    P.ok(pfx + " 모달 내비 3버튼이 홈과 같은 패널(.dtNav) 안에 — 티맵·네이버지도·카카오내비 · 모달이 한 화면에 다 들어옴(스크롤 0)",
         [b["app"] for b in m["navBtns"]] == ["tmap", "naver", "kakao"] and m["navBtn"]["n"] == 3
         and m["scrollH"] <= m["clientH"] + 1 and m["box"]["b"] <= 846,
         {"n": m["navBtn"]["n"], "scrollH": m["scrollH"], "clientH": m["clientH"], "boxB": m["box"]["b"]})

    # ---- 스크린샷 + 3단 명도 실측(그레이스케일)
    full = os.path.join(DOWN, tag + "_detour_modal.png")
    page.screenshot(path=full)
    gray = Image.open(full).convert("L")
    gray.save(os.path.join(DOWN, tag + "_detour_modal_grayscale.png"))
    fb, tb, nb, db = m["fromBox"], m["toBox"], m["navBtn"]["box"], m["dtNav"]["box"]
    boxm = m["box"]
    modal_spot = {"l": boxm["l"] + 26, "t": fb["b"] + 2, "r": boxm["l"] + 110, "b": tb["t"] - 2}   # dtFrom 과 dtTo 사이(화살표 옆) = 모달 바탕
    panel_spot = {"l": db["l"] + 16, "t": db["t"] + 2.5, "r": db["l"] + 120, "b": db["t"] + 6.5}     # .dtNav 위쪽 여백
    btn_spot = {"l": nb["l"] + nb["w"] * 0.55, "t": nb["t"] + 3.2, "r": nb["r"] - 8, "b": nb["t"] + 7.0}  # 버튼 윗쪽 빈 면
    g_mod = sample_gray(gray, modal_spot); g_pan = sample_gray(gray, panel_spot); g_btn = sample_gray(gray, btn_spot)
    msg = "%s 모달 3단 명도(그레이스케일 실측) — 모달 %.1f · 패널 %.1f · 버튼 %.1f" % (pfx, g_mod, g_pan, g_btn)
    if theme == "dark":
        P.ok(msg + " · 모달<패널<버튼 단차 각 ≥ 8", g_pan - g_mod >= 8 and g_btn - g_pan >= 8, {"modal": g_mod, "panel": g_pan, "btn": g_btn})
    else:
        P.ok(msg + " · 패널<모달(트레이) 단차 ≥ 6 · 패널<버튼 단차 ≥ 8", g_mod - g_pan >= 6 and g_btn - g_pan >= 8, {"modal": g_mod, "panel": g_pan, "btn": g_btn})
    if theme == "dark":
        P.ok(pfx + " 밤 모달 버튼 = 홈과 같은 고체 #34495A·글자 #F2F7FB·윗면 하이라이트/아래 그림자 · 패널 #223546→#1C2E3D · 배지 밤 티맵 #F62B42·윤곽 링",
             "34, 53, 70" in m["dtNav"]["bg"] and "28, 46, 61" in m["dtNav"]["bg"]
             and m["navBtn"]["bg"] == "rgb(52, 73, 90)" and m["navBtn"]["color"] == "rgb(242, 247, 251)"
             and "inset" in m["navBtn"]["shadow"] and "0px 2px 5px" in m["navBtn"]["shadow"]
             and m["ico"]["bg"] == "rgb(246, 43, 66)" and "inset" in (m["ico"]["shadow"] or "")
             and m.get("cueColor") == "rgb(95, 227, 212)",
             {"panelBg": m["dtNav"]["bg"][:60], "btnBg": m["navBtn"]["bg"], "ico": m["ico"], "cue": m.get("cueColor")})
    else:
        P.ok(pfx + " 낮 모달 버튼 = 홈과 같은 흰 고체 + 테두리·그림자 · 패널 #E7F1F5→#DFEBF0(옅은 서늘한 트레이)",
             "231, 241, 245" in m["dtNav"]["bg"] and "223, 235, 240" in m["dtNav"]["bg"]
             and m["navBtn"]["bg"] == "rgb(255, 255, 255)" and "inset" in m["navBtn"]["shadow"] and "0px 3px 7px" in m["navBtn"]["shadow"]
             and m.get("cueColor") == "rgb(5, 107, 100)" and m.get("emColor") == "rgb(5, 107, 100)",
             {"panelBg": m["dtNav"]["bg"][:60], "btnBg": m["navBtn"]["bg"], "cue": m.get("cueColor"), "em": m.get("emColor")})
    # 누름 피드백
    cx, cy = (nb["l"] + nb["r"]) / 2, (nb["t"] + nb["b"]) / 2
    page.mouse.move(cx, cy); page.mouse.down(); page.wait_for_timeout(260)
    act = page.evaluate("""() => { const a = document.querySelector('#modalWrap .dtNav .navBtn'); const c = getComputedStyle(a); const m = c.transform; let s = 1; if (m && m !== 'none') { const v = m.slice(7, -1).split(',').map(Number); s = Math.sqrt(v[0] * v[0] + v[1] * v[1]); } return { scale: +s.toFixed(3), bg: c.backgroundColor }; }""")
    page.mouse.move(4, 4); page.mouse.up(); page.wait_for_timeout(260)   # 버튼 밖에서 떼 클릭(내비 안내 시트) 방지
    up = page.evaluate("""() => { const a = document.querySelector('#modalWrap .dtNav .navBtn'); const c = getComputedStyle(a); const m = c.transform; let s = 1; if (m && m !== 'none') { const v = m.slice(7, -1).split(',').map(Number); s = Math.sqrt(v[0] * v[0] + v[1] * v[1]); } return { scale: +s.toFixed(3), bg: c.backgroundColor }; }""")
    want_bg = "rgb(42, 60, 76)" if theme == "dark" else "rgb(241, 247, 250)"
    P.ok(pfx + " 모달 버튼 누름 피드백 — 누르면 scale %.3f(≈0.98)·배경 %s, 떼면 복귀" % (act["scale"], act["bg"]),
         abs(act["scale"] - 0.98) <= 0.005 and act["bg"] == want_bg and abs(up["scale"] - 1.0) <= 0.005 and up["bg"] == m["navBtn"]["bg"], {"down": act, "up": up})
    if logs["console"] or logs["pageerror"]:
        P.ok(pfx + " 우회 모달 콘솔 오류 0", False, {"c": logs["console"][:2], "e": logs["pageerror"][:2]})

    # ---- 카드 탭 → 주차지도에서 그 핀 강조(실제 후보 경로)
    pin_want = m["pin"]
    page.click("#modalWrap .dtToBtn")
    page.wait_for_function("() => state.route === 'map'", timeout=8000)
    page.wait_for_timeout(1400)
    st = page.evaluate(MAPSTATE_JS)
    P.ok(pfx + " 대체 카드 탭 → 모달 닫힘 · 주차지도 탭(#/map)으로 이동 · mapPin=%s 강조(.mp.on) · 핀 카드 펼침" % pin_want,
         not st["hasModal"] and st["route"] == "map" and st["hash"] == "#/map" and st["tabOn"] == ["map"]
         and st["pin"] == pin_want and st["onPin"] == pin_want and "on" in (st["onClass"] or "")
         and st["cardOpen"] is True and bool(st["cardText"]) and st["filter"] == "all" and st["filterOn"] == "전체"
         and not logs["console"] and not logs["pageerror"],
         {"route": st["route"], "pin": st["pin"], "onPin": st["onPin"], "onClass": st["onClass"], "pins": st["pins"], "card": (st["cardText"] or "")[:60]})
    P.ok(pfx + " 지도 초점 — 강조 핀이 상단 컨트롤과 핀 카드 사이 화면에 보이고 · 지도 뷰가 그 핀 쪽으로 당겨짐(zoom %.2f · 기본 1.96)" % st["zoom"],
         st["onBox"] is not None and st["onBox"]["t"] > st["topBox"]["b"] - 2 and st["onBox"]["b"] < st["cardBox"]["t"] + 2
         and st["zoom"] > 2.0 and st["routeBar"] and st["cardNav"] == 3,
         {"onBox": st["onBox"], "topB": st["topBox"]["b"] if st["topBox"] else None, "cardT": st["cardBox"]["t"] if st["cardBox"] else None, "zoom": st["zoom"]})
    mapshot = os.path.join(DOWN, tag + "_detour_map_alt.png")
    page.screenshot(path=mapshot)
    Image.open(mapshot).convert("L").save(os.path.join(DOWN, tag + "_detour_map_alt_grayscale.png"))
    page.evaluate("() => history.back()")
    page.wait_for_timeout(900)
    bk = page.evaluate("() => ({ route: state.route, modal: !!document.querySelector('#modalWrap'), hash: location.hash })")
    P.ok(pfx + " 흐름 뒤 브라우저 뒤로가기 → 홈으로 복귀(모달 다시 안 뜸)", bk["route"] == "home" and not bk["modal"], bk)
    ctx.close()

    # ---- 사용자 스크린샷과 같은 '다른 입출구 · 주차장'(남4문 입구 · 그린존) 후보 경로
    ctx2, logs2 = P.make_ctx(browser, live=live)
    page2 = ctx2.new_page()
    P.wire(page2, logs2)
    page2.add_init_script("try { localStorage.setItem('juchagak.theme.v1', JSON.stringify('%s')); } catch (e) {}" % theme)
    page2.goto(base, wait_until="domcontentloaded", timeout=60000)
    page2.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=20000)
    page2.wait_for_timeout(800)
    picked = page2.evaluate("""() => { const v = venue(); const cs = detourCandidates(v); const c = cs.find((x) => x.gateId === 'g-nam4') || cs.find((x) => x.kind === 'gate'); if (!c) return null; openDetourModal(v, activeEntryPlan(v), c, 0); return { key: c.key, pair: c.pair, name: c.name }; }""")
    page2.wait_for_function("() => !!document.querySelector('#modalWrap .dtToBtn')", timeout=8000)
    page2.wait_for_timeout(500)
    m2 = page2.evaluate(DETOUR_JS)
    P.ok(pfx + " [입구 후보 %s] 대체 카드 탭 가능 · data-pin=%s · 카드 문구에 '%s' · '지도에서 보기›'" % (picked and picked.get("pair"), m2.get("pin"), picked and picked.get("pair")),
         bool(picked) and m2.get("isBtn") and m2.get("pin") == "g-nam4" and (picked.get("pair") in (m2.get("toText") or "")) and "지도에서 보기" in (m2.get("cue") or ""),
         {"picked": picked, "pin": m2.get("pin"), "toText": (m2.get("toText") or "")[:80]})
    if theme == "dark":
        page2.screenshot(path=os.path.join(DOWN, tag + "_detour_modal_gate.png"))
    page2.click("#modalWrap .dtToBtn")
    page2.wait_for_function("() => state.route === 'map'", timeout=8000)
    page2.wait_for_timeout(1400)
    st2 = page2.evaluate(MAPSTATE_JS)
    P.ok(pfx + " [입구 후보] 탭 → 주차지도에서 그 입구(남4문) 강조 — .mp.mpS.on · 핀 카드에 '남4문' · 핀이 카드 위·컨트롤 아래에 보임 · zoom %.2f" % st2["zoom"],
         not st2["hasModal"] and st2["pin"] == "g-nam4" and st2["onPin"] == "g-nam4" and "on" in (st2["onClass"] or "").split()
         and "남4문" in (st2["cardText"] or "") and st2["cardOpen"] is True
         and st2["onBox"] is not None and st2["onBox"]["t"] > st2["topBox"]["b"] - 2 and st2["onBox"]["b"] < st2["cardBox"]["t"] + 2
         and st2["zoom"] > 2.0 and not logs2["console"] and not logs2["pageerror"],
         {"pin": st2["pin"], "onPin": st2["onPin"], "onClass": st2["onClass"], "onBox": st2["onBox"], "cardT": st2["cardBox"]["t"] if st2["cardBox"] else None, "topB": st2["topBox"]["b"] if st2["topBox"] else None, "card": (st2["cardText"] or "")[:70]})
    p2 = os.path.join(DOWN, tag + "_detour_map_gate.png")
    page2.screenshot(path=p2)
    Image.open(p2).convert("L").save(os.path.join(DOWN, tag + "_detour_map_gate_grayscale.png"))
    if theme == "dark":
        # 이미 주차지도 위에서 모달을 열고 탭하는 경우(내비 복귀 배너 경로)
        r3 = page2.evaluate("""() => { const v = venue(); const cs = detourCandidates(v); const c = cs.find((x) => x.gateId === 'g-nam4') || cs.find((x) => x.kind === 'gate'); state.mapPin = null; state.mapFilter = 'lot'; render(null); openDetourModal(v, activeEntryPlan(v), c, 0); return true; }""")
        page2.wait_for_function("() => !!document.querySelector('#modalWrap .dtToBtn')", timeout=8000)
        page2.wait_for_timeout(500)
        page2.click("#modalWrap .dtToBtn")
        page2.wait_for_timeout(1200)
        st3 = page2.evaluate(MAPSTATE_JS)
        P.ok(pfx + " 이미 주차지도 위(필터 '주차장')에서 탭 → 화면 유지한 채 필터 전체·그 입구 강조·카드 갱신",
             st3["route"] == "map" and not st3["hasModal"] and st3["pin"] == "g-nam4" and st3["onPin"] == "g-nam4"
             and st3["filter"] == "all" and st3["filterOn"] == "전체" and "남4문" in (st3["cardText"] or "")
             and not logs2["console"] and not logs2["pageerror"],
             {"route": st3["route"], "pin": st3["pin"], "onPin": st3["onPin"], "filter": st3["filter"]})
    ctx2.close()


VENUES_JS = r"""() => {
  const rows = [];
  VENUES.forEach((v) => {
    const cs = detourCandidates(v);
    const c = cs[0] || null;
    if (!c) { rows.push({ id: v.id, none: true }); return; }
    const pin = candMapPin(v, c);
    const mv = mven(v);
    const okPin = !!pin && (pin.indexOf('alt') === 0 ? !!(mv.alts || [])[Number(pin.slice(3))] : (mv.pins || []).some((p) => p.id === pin));
    const fv = okPin ? mapPinView(mv, pin, 430, 390 / 844, { top: 127, bottom: 212, Hpx: 844 }) : null;
    rows.push({ id: v.id, kind: c.kind, key: c.key, pin: pin, okPin: okPin,
      fv: fv ? { z: +fv.z.toFixed(2), cx: +fv.cx.toFixed(1), cy: +fv.cy.toFixed(1) } : null,
      finite: !!(fv && isFinite(fv.z) && isFinite(fv.cx) && isFinite(fv.cy) && fv.z >= 1.6 && fv.z <= 2.8) });
  });
  return rows;
}"""


def check_venues(browser, base, live):
    """8개 거점 모두 — 우선 우회 후보가 지도 핀으로 이어지고 mapPinView 가 유한한 뷰를 돌려주는지"""
    ctx, logs = P.make_ctx(browser, live=live)
    page = ctx.new_page()
    P.wire(page, logs)
    page.goto(base, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=20000)
    page.wait_for_timeout(900)
    rows = page.evaluate(VENUES_JS)
    bad = [r for r in rows if not r.get("none") and not (r.get("okPin") and r.get("finite"))]
    P.ok(("[LIVE 8거점]" if live else "[8거점]") + " 우선 우회 후보 %d곳 모두 주차지도 핀으로 이어짐(입구·주차장·우회) · mapPinView 유한한 뷰(1.6≤z≤2.8)" % sum(1 for r in rows if not r.get("none")),
         len(rows) >= 6 and not bad, {"rows": rows, "bad": bad})
    # olpark: alt0(소마미술관) → 같은 자리 공식 주차장 핀 s3 규칙 · gate 남4문 → g-nam4
    rule = page.evaluate("""() => { const v = VENUES.find((x) => x.id === 'olpark'); const cs = detourCandidates(v);
      const a = cs.find((x) => x.kind === 'alt' && x.altIndex === 0); const g = cs.find((x) => x.gateId === 'g-nam4');
      return { altPin: a ? candMapPin(v, a) : null, gatePin: g ? candMapPin(v, g) : null }; }""")
    P.ok(("[LIVE 규칙]" if live else "[규칙]") + " 올림픽공원 — alt0(소마미술관)은 같은 자리 공식 주차장 핀 s3 로 · 남4문 입구 후보는 g-nam4 로",
         rule.get("altPin") == "s3" and rule.get("gatePin") == "g-nam4", rule)
    ctx.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--url", default=LIVE_URL_DEFAULT)
    a = ap.parse_args()
    if not a.live:
        static_checks()
    httpd = None if a.live else P.serve(ROOT)
    base = a.url if a.live else f"http://127.0.0.1:{P.PORT}/"
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)
        for theme in ("dark", "light"):
            run_theme(browser, base, a.live, theme)
        for theme in ("dark", "light"):
            check_detour(browser, base, a.live, theme)
        check_venues(browser, base, a.live)
        browser.close()
    if httpd:
        httpd.shutdown()
    fail = [r for r in P.results if not r["ok"]]
    with open(os.path.join(DOWN, "report_live_v6639.json" if a.live else "report_local_v6639.json"), "w", encoding="utf-8") as f:
        json.dump(P.results, f, ensure_ascii=False, indent=1)
    print(f"\n=== v6.6.39 NAVI UI {'LIVE' if a.live else 'LOCAL'}: {len(P.results) - len(fail)}/{len(P.results)} PASS ===")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
