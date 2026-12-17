#!/usr/bin/env python3
"""주차각 v6.6.10 검증 — ≡ 메뉴(앱 설정·안내·문의) 분리 + 화면 모드(낮/밤) + 푸시 알림 + 실용 설정

확인 항목
  · 상단 ≡ → 전용 메뉴 시트. [지역·종류 ▾] → 기존 지역·종류 드로어. 서로 다른 것을 연다
  · 메뉴 구성/순서: 앱 설정(출발지·자주 쓰는 내비·화면 모드·푸시 알림·행사 도착 여유·공영 감면·저장 데이터 초기화)
                    → 안내·문의(Contact Us·이용약관/개인정보처리방침·출원번호·버전 v6.6.10)
  · 화면 모드 자동/낮/밤 — data-theme 즉시 반영·localStorage 저장·meta theme-color·새로고침 유지
  · 다크 모드에서 카드·시트·탭바·선택 칩·글자 대비 확인(계산된 색 대비 측정) + 화면별 스크린샷
  · 푸시 알림 토글(출발/만차·우회) — 권한 허용 시 ON·저장, 미지원 환경에서 오류 없이 안내 토스트
  · 자주 쓰는 내비 저장 → 길안내 3버튼에 '기본' 표시 / 도착 여유 → 출발 시각 계산 반영
  · 공영주차장 감면 → 요금비교 금액 반영 / 저장 데이터 초기화(확인 후) 동작
  · 뒤로가기: 메뉴 → 닫힘(앱 종료 아님), 메뉴 › 약관 시트 → 닫으면 메뉴로 복귀
  · 무회귀: 홈 첫 화면 · 내비 3종 · 푸터 Contact Us · 지도/우회/요금비교
스크린샷·리포트: downloads/juchagak_v6610_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v6610_verify")
PORT = 8181
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), lambda *a, **k: Quiet(*a, directory=ROOT, **k))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def lum(rgb):
    r, g, b = [c / 255 for c in rgb[:3]]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(fg, bg):
    a, b = lum(fg), lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def parse_rgb(s):
    m = re.findall(r"[\d.]+", s or "")
    return tuple(int(float(x)) for x in m[:3]) if len(m) >= 3 else (0, 0, 0)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    results, console_errors, page_errors = [], [], []

    def ok(name, cond, extra=""):
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:800]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, css, idx, sw = read("app.js"), read("style.css"), read("index.html"), read("sw.js")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    # ------------------------------------------------------------------ 정적 검사
    ok("버전·캐시 v6.6.10 일괄 반영",
       "const VERSION = 'v6.6.10'" in appjs and "juchagak-6.6.10" in sw and man.get("version") == "6.6.10"
       and "app.js?v=6.6.10" in idx and "style.css?v=6.6.10" in idx and "sw.js?v=6.6.10" in idx,
       {"VERSION": "v6.6.10" in appjs, "sw": "juchagak-6.6.10" in sw, "manifest": man.get("version")})
    stale = [f for f in ("index.html", "terms.html", "privacy.html", "sw.js", "manifest.webmanifest", "app.js")
             if "6.6.9" in read(f)]
    ok("예전 버전 문자열(6.6.9) 잔재 없음", not stale, stale)
    ok("≡ 메뉴 마크업·스크립트·스타일 존재",
       'id="menuWrap"' in idx and 'id="menuBody"' in idx and "function openMenu" in appjs
       and "function menuHTML" in appjs and ".menuPanel{" in css and ".mSegBtn{" in css)
    ok("≡ 는 openMenu, [지역·종류]는 openDrawer 로 분리",
       "$('#menuBtn').addEventListener('click', openMenu)" in appjs
       and "if (act === 'drawer') { openDrawer(); return; }" in appjs
       and "$('#menuBtn').addEventListener('click', openDrawer)" not in appjs)
    ok("다크 모드 변수·오버라이드 존재",
       '[data-theme="dark"]{' in css and "--bg:#0E1621" in css and '[data-theme="dark"] .tabbar' in css
       and 'data-theme' in idx and "function applyTheme" in appjs)
    ok("설정 저장 키 5종(테마·알림·내비·여유·감면)", all(
        k in appjs for k in ("juchagak.theme.v1", "juchagak.notify.v1", "juchagak.navpref.v1",
                             "juchagak.buffer.v1", "juchagak.discount.v1")))
    ok("출원번호·버전이 메뉴에 그대로", "IP_LINE" in appjs and "${VERSION}" in appjs)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True, user_agent=UA, locale="ko-KR",
            timezone_id="Asia/Seoul", color_scheme="light",
            permissions=["clipboard-read", "clipboard-write", "notifications"])
        # 외부 API는 이번 검증과 무관 — 짧게 끊어 로딩만 보장
        ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8", body='{"value": 1}'))
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8", body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("crash", lambda: page_errors.append("renderer crashed"))
        page.goto(base, wait_until="load")
        page.wait_for_timeout(2200)

        def close_modal():
            page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
              if (mw) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
            page.wait_for_timeout(250)

        def st():
            return page.evaluate("""() => ({
              theme: document.documentElement.getAttribute('data-theme'),
              menuOpen: !document.querySelector('#menuWrap').hidden,
              drawerOpen: !document.querySelector('#drawer').hidden,
              sheetOpen: !document.querySelector('#sheetWrap').hidden,
              modalOpen: !!document.querySelector('#modalWrap'),
              meta: (document.querySelector('meta[name="theme-color"]') || {}).content,
              ls: Object.fromEntries(['juchagak.theme.v1','juchagak.notify.v1','juchagak.navpref.v1',
                    'juchagak.buffer.v1','juchagak.discount.v1'].map(k => [k, localStorage.getItem(k)]))
            })""")

        close_modal()
        page.evaluate("() => { const v = document.querySelector('#view'); if (v) v.scrollTop = 0; }")
        page.wait_for_timeout(200)
        s0 = st()
        ok("첫 진입: 낮 모드(자동·시스템 라이트) + 메뉴/드로어 닫힘",
           s0["theme"] == "light" and not s0["menuOpen"] and not s0["drawerOpen"], s0)

        # ---------------------------------------------------------- ≡ → 전용 메뉴
        page.click("#menuBtn")
        page.wait_for_timeout(500)
        s1 = st()
        menu = page.evaluate("""() => {
          const b = document.querySelector('#menuBody');
          const rows = Array.from(b.children).map((e) => e.tagName === 'H3' ? e.innerText.trim()
            : ((e.querySelector('.mLabel b') || e.querySelector('.mT b') || e).innerText || '').split(String.fromCharCode(10))[0].trim());
          const h3 = Array.from(b.querySelectorAll('h3')).map((e) => e.innerText.trim());
          const cu = b.querySelector('.cuLink');
          return {
            title: document.querySelector('#menuTitle').innerText.trim(),
            sub: document.querySelector('.menuHead p').innerText.trim(),
            order: rows, sections: h3,
            hasHome: !!b.querySelector('[data-mnact="sethome"]'),
            cuText: cu ? cu.innerText.replace(/\\s+/g, ' ').trim() : null,
            cuHref: cu ? cu.getAttribute('href') : null,
            copyBtn: !!b.querySelector('.cuCopy'),
            legal: Array.from(b.querySelectorAll('[data-mnact="legal"]')).map(x => x.innerText.trim()),
            ip: (b.querySelector('.mIp') || {}).innerText,
            ver: (b.querySelector('.mVer') || {}).innerText,
            swCount: b.querySelectorAll('.mSwitch').length,
            segCount: b.querySelectorAll('.mSeg').length,
            themeBtns: Array.from(b.querySelectorAll('[data-mnact="theme"]')).map(x => x.innerText.trim()),
            bufBtns: Array.from(b.querySelectorAll('[data-mnact="buffer"]')).map(x => x.innerText.trim()),
            discBtns: Array.from(b.querySelectorAll('[data-mnact="discount"]')).map(x => x.innerText.trim()),
            navBtns: Array.from(b.querySelectorAll('[data-mnact="navapp"]')).map(x => x.innerText.trim()),
            overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };
        }""")
        ok("≡ 클릭 → 전용 메뉴 시트가 열리고 지역·종류 드로어는 닫혀 있음",
           s1["menuOpen"] and not s1["drawerOpen"] and menu["title"] == "메뉴", {"state": s1, "title": menu["title"]})
        ok("메뉴 순서: 앱 설정 → 안내·문의", menu["sections"] == ["앱 설정", "안내·문의"], menu["sections"])
        ok("앱 설정 항목 순서(출발지→내비→화면 모드→알림→여유→감면→초기화)",
           menu["order"][:9] == ["앱 설정", "출발지", "자주 가는 거점", "자주 쓰는 내비 앱", "화면 모드",
                                 "푸시 알림", "행사 도착 여유시간", "공영주차장 감면", "저장 데이터 초기화"], menu["order"][:10])
        ok("세그먼트 3종: 내비(3)·화면 모드(자동/낮/밤)·여유(1/1.5/2시간)·감면(일반/경차/다자녀)",
           menu["navBtns"] == ["티맵", "네이버지도", "카카오내비"]
           and menu["themeBtns"] == ["자동", "낮", "밤"]
           and menu["bufBtns"] == ["1시간 전", "1시간 반 전", "2시간 전"]
           and len(menu["discBtns"]) == 3 and menu["discBtns"][0] == "일반",
           {"nav": menu["navBtns"], "theme": menu["themeBtns"], "buf": menu["bufBtns"], "disc": menu["discBtns"]})
        ok("푸시 알림 스위치 2개(출발·만차/우회)", menu["swCount"] == 2, menu["swCount"])
        ok("안내·문의: Contact Us · mailto · 복사 · 약관/방침 · 출원번호 · 버전",
           re.sub(r"\s+", " ", menu["cuText"] or "") == "Contact Us · davidok7@naver.com"
           and (menu["cuHref"] or "").startswith("mailto:davidok7@naver.com?subject=")
           and menu["copyBtn"] and menu["legal"] == ["이용약관", "개인정보처리방침"]
           and menu["ip"] == "특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799"
           and "v6.6.10" in (menu["ver"] or ""), menu)
        ok("메뉴 가로 넘침 없음", menu["overflowX"] <= 0, menu["overflowX"])
        page.screenshot(path=os.path.join(OUT, f"{tag}01_menu_light.png"))

        # 복사 버튼 (메뉴 안)
        page.click("#menuBody .cuCopy")
        page.wait_for_timeout(350)
        copied = page.evaluate("""async () => {
          const b = document.querySelector('#menuBody .cuCopy');
          let clip = ''; try { clip = await navigator.clipboard.readText(); } catch (e) {}
          const t = document.querySelector('.toast');
          return {label: b.innerText.trim(), toast: t ? t.innerText.trim() : '', clip};
        }""")
        ok("메뉴 Contact Us 복사 → '복사됨' + 클립보드에 주소",
           copied["label"] == "복사됨" and copied["clip"].strip() == "davidok7@naver.com", copied)
        page.wait_for_timeout(1500)

        # ---------------------------------------------------------- 뒤로가기 = 메뉴 닫힘
        page.evaluate("() => history.back()")
        page.wait_for_timeout(700)
        s2 = st()
        ok("뒤로가기 1회 → 메뉴만 닫히고 앱은 그대로", (not s2["menuOpen"]) and (not s2["modalOpen"]), s2)

        # ≡ 두 번 · ESC 로 닫기
        page.click("#menuBtn"); page.wait_for_timeout(300)
        page.click(".menuHead .x"); page.wait_for_timeout(500)
        page.click("#menuBtn"); page.wait_for_timeout(300)
        page.evaluate("() => openMenu()")      # 열린 상태에서 한 번 더
        page.wait_for_timeout(300)
        depth = page.evaluate("() => (window.history.length, document.querySelector('#menuWrap').hidden)")
        page.evaluate("() => history.back()"); page.wait_for_timeout(600)
        s2b = st()
        ok("≡ 를 두 번 열어도 히스토리 1칸 · 뒤로가기 한 번에 닫힘", (not s2b["menuOpen"]), s2b)
        page.click("#menuBtn"); page.wait_for_timeout(300)
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
        ok("ESC 로 메뉴 닫기", not st()["menuOpen"], st())

        # ---------------------------------------------------------- [지역·종류 ▾] → 드로어
        page.click("[data-act='drawer']")
        page.wait_for_timeout(600)
        s3 = st()
        drawer = page.evaluate("""() => ({
          title: (document.querySelector('#drawerTitle') || {}).innerText,
          regions: Array.from(document.querySelectorAll('#drBody [data-act="region"]')).map(e => e.innerText.trim().split('\\n')[0]),
          types: document.querySelectorAll('#drBody [data-act="type"]').length,
          menuOpen: !document.querySelector('#menuWrap').hidden
        })""")
        ok("[지역·종류 ▾] → 지역·종류 드로어(어디로 갈까요?)가 열리고 메뉴는 닫힘",
           s3["drawerOpen"] and not drawer["menuOpen"] and drawer["title"] == "어디로 갈까요?"
           and len(drawer["regions"]) >= 4 and drawer["types"] >= 5, {"state": s3, **drawer})
        page.screenshot(path=os.path.join(OUT, f"{tag}02_drawer_light.png"))
        page.click("#drawer .drHead [data-dclose]")
        page.wait_for_timeout(500)
        ok("드로어 닫기 정상", not st()["drawerOpen"])

        # 메뉴의 '자주 가는 거점' → 지역·종류 드로어로
        page.evaluate("() => { try { localStorage.setItem('juchagak.favs.v1', JSON.stringify(['jamsil'])); } catch (e) {} }")
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        favRow = page.evaluate("""() => { const b = document.querySelector('[data-mnact="favs"]');
          return {text: b ? b.innerText.replace(/\\s+/g, ' ').trim() : '', value: b ? (b.querySelector('.mV')||{}).innerText : ''}; }""")
        page.click("[data-mnact='favs']")
        page.wait_for_timeout(700)
        favNav = st()
        ok("메뉴 '자주 가는 거점'(즐겨찾기 수) → 지역·종류 드로어로 이동",
           "자주 가는 거점" in (favRow["text"] or "") and favNav["drawerOpen"] and not favNav["menuOpen"], {"row": favRow, "state": favNav})
        page.click("#drawer .drHead [data-dclose]")
        page.wait_for_timeout(400)
        page.evaluate("() => { try { localStorage.removeItem('juchagak.favs.v1'); } catch (e) {} }")

        # ---------------------------------------------------------- 약관 시트(메뉴 위) → 닫으면 메뉴
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("#menuBody [data-mnact='legal'][data-doc='terms']")
        page.wait_for_timeout(600)
        legal = page.evaluate("""() => ({
          sheet: !document.querySelector('#sheetWrap').hidden,
          title: (document.querySelector('#sheetTitle') || {}).innerText,
          len: (document.querySelector('#sheetBody') || {}).innerText.length,
          menu: !document.querySelector('#menuWrap').hidden
        })""")
        ok("메뉴 › 이용약관 → 약관 시트가 메뉴 위에 열림", legal["sheet"] and legal["title"] == "이용약관"
           and legal["len"] > 200 and legal["menu"], legal)
        page.screenshot(path=os.path.join(OUT, f"{tag}03_menu_legal.png"))
        page.click("#sheetWrap .sheetHead [data-close]")
        page.wait_for_timeout(600)
        s4 = st()
        ok("약관 닫으면 메뉴로 복귀", s4["menuOpen"] and not s4["sheetOpen"], s4)

        # ---------------------------------------------------------- 화면 모드
        page.click("[data-mnact='theme'][data-k='dark']")
        page.wait_for_timeout(500)
        d1 = st()
        ok("화면 모드 '밤' → data-theme=dark · 저장 · theme-color 어둡게",
           d1["theme"] == "dark" and d1["ls"]["juchagak.theme.v1"] == '"dark"' and d1["meta"] == "#0E1621", d1)
        page.screenshot(path=os.path.join(OUT, f"{tag}04_menu_dark.png"))
        page.click(".menuHead .x")
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, f"{tag}05_home_dark.png"))

        dark_colors = page.evaluate("""() => {
          const g = (s) => { const e = document.querySelector(s); if (!e) return null;
            const c = getComputedStyle(e); return {bg: c.backgroundColor, color: c.color, bgi: c.backgroundImage}; };
          return {body: getComputedStyle(document.body).backgroundColor,
            app: g('#app'), tabbar: g('.tabbar'), card: g('.card'), dateOn: g('.date.on'),
            qnav: g('.quickNav'), chip: g('.chip'), bar: g('.bar')};
        }""")
        def bg_of(o):
            if not o:
                return None
            c = parse_rgb(o["bg"])
            if sum(c) == 0 and o.get("bgi", "none") != "none":
                return (20, 29, 40)
            return c
        ok("밤 모드에서 배경·탭바·카드가 어둡게 바뀜",
           lum(parse_rgb(dark_colors["body"])) < 0.06 and lum(bg_of(dark_colors["tabbar"])) < 0.2
           and lum(bg_of(dark_colors["card"])) < 0.2 and lum(bg_of(dark_colors["chip"])) < 0.25, dark_colors)
        ok("밤 모드 선택 칩(.date.on)은 민트 바탕 + 어두운 글자(대비 4.5:1 이상)",
           contrast(parse_rgb(dark_colors["dateOn"]["color"]), parse_rgb(dark_colors["dateOn"]["bg"])) >= 4.5,
           {"fg": dark_colors["dateOn"]["color"], "bg": dark_colors["dateOn"]["bg"]})

        # 새로고침 유지
        page.reload(wait_until="load")
        page.wait_for_timeout(2000)
        close_modal()
        r1 = st()
        ok("새로고침해도 밤 모드 유지(첫 페인트부터)", r1["theme"] == "dark", r1)

        # 시스템 다크 + 자동
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='theme'][data-k='auto']")
        page.wait_for_timeout(400)
        page.emulate_media(color_scheme="dark")
        page.wait_for_timeout(500)
        a1 = st()
        page.emulate_media(color_scheme="light")
        page.wait_for_timeout(500)
        a2 = st()
        ok("화면 모드 '자동' → 기기 설정을 따라감(다크↔라이트)",
           a1["theme"] == "dark" and a2["theme"] == "light", {"dark": a1["theme"], "light": a2["theme"]})
        page.click("[data-mnact='theme'][data-k='light']")
        page.wait_for_timeout(400)
        l1 = st()
        ok("화면 모드 '낮' → data-theme=light · theme-color 밝게",
           l1["theme"] == "light" and l1["ls"]["juchagak.theme.v1"] == '"light"' and l1["meta"] == "#F5F7F9", l1)

        # ---------------------------------------------------------- 푸시 알림 토글
        # 헤드리스 크롬은 실제 권한 창을 띄울 수 없어 '허용된 기기'를 스텁으로 재현합니다
        # (앱 코드 경로는 그대로: Notification.permission === 'granted' → 예약/즉시 알림).
        ctx.add_init_script("""
          (function () {
            function FakeNotification(title, opts) {
              window.__notified = (window.__notified || []).concat([{title: title, body: (opts || {}).body || ''}]);
            }
            FakeNotification.permission = 'granted';
            FakeNotification.requestPermission = function () { return Promise.resolve('granted'); };
            Object.defineProperty(window, 'Notification', { value: FakeNotification, configurable: true, writable: true });
          })();
        """)
        page.reload(wait_until="load")
        page.wait_for_timeout(2000)
        close_modal()
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        perm = page.evaluate("() => (typeof Notification === 'undefined' ? 'none' : Notification.permission)")
        page.click("[data-mnact='notify'][data-k='jam']")
        page.wait_for_timeout(700)
        n1 = page.evaluate("""() => ({
          perm: typeof Notification === 'undefined' ? 'none' : Notification.permission,
          jam: (document.querySelector('[data-mnact="notify"][data-k="jam"]') || {}).getAttribute('aria-checked'),
          depart: (document.querySelector('[data-mnact="notify"][data-k="depart"]') || {}).getAttribute('aria-checked'),
          ls: localStorage.getItem('juchagak.notify.v1'),
          toast: (document.querySelector('.toast') || {}).innerText || ''
        })""")
        ok("만차·우회 알림 켜기 → 권한 허용 시 스위치 ON + 저장",
           n1["jam"] == "true" and json.loads(n1["ls"] or "{}").get("jam") is True, {"perm": perm, **n1})
        page.screenshot(path=os.path.join(OUT, f"{tag}06_menu_notify_on.png"))
        page.click("[data-mnact='notify'][data-k='jam']")
        page.wait_for_timeout(500)
        n2 = page.evaluate("""() => ({
          jam: (document.querySelector('[data-mnact="notify"][data-k="jam"]') || {}).getAttribute('aria-checked'),
          ls: localStorage.getItem('juchagak.notify.v1')
        })""")
        ok("만차·우회 알림 끄기 → OFF + 저장", n2["jam"] == "false"
           and json.loads(n2["ls"] or "{}").get("jam") is False, n2)
        # 다시 켜고, 실제 우회 전환에서 알림이 오는지 확인
        page.click("[data-mnact='notify'][data-k='jam']")
        page.wait_for_timeout(500)
        page.click(".menuHead .x")
        page.wait_for_timeout(500)
        page.evaluate("() => { window.__notified = []; const b = document.querySelector('.jamBig'); if (b) b.click(); }")
        page.wait_for_timeout(1200)
        noti = page.evaluate("() => (window.__notified || [])")
        ok("만차·우회 알림 ON 상태에서 우회 전환이 실제 알림으로 도착",
           any('우회' in (x.get('title') or '') for x in noti), noti)
        page.evaluate("() => { const mw = document.querySelector('#modalWrap'); if (mw) { const c = mw.querySelector('[data-mclose]'); if (c) c.click(); } }")
        page.wait_for_timeout(400)
        page.evaluate("() => { const r = document.querySelector('.jamReset'); if (r) r.click(); }")
        page.wait_for_timeout(400)
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='notify'][data-k='jam']")  # 확인 후 다시 꺼 둡니다
        page.wait_for_timeout(500)
        page.click("[data-mnact='notify'][data-k='depart']")
        page.wait_for_timeout(500)
        d2 = page.evaluate("""() => ({depart: (document.querySelector('[data-mnact="notify"][data-k="depart"]') || {}).getAttribute('aria-checked'),
          ls: localStorage.getItem('juchagak.notify.v1')})""")
        ok("출발 알림 끄기 → OFF + 저장", d2["depart"] == "false"
           and json.loads(d2["ls"] or "{}").get("depart") is False, d2)
        page.click("[data-mnact='notify'][data-k='depart']")
        page.wait_for_timeout(500)
        # 미지원 환경(미니앱·구형 브라우저) — Notification 없음
        page.wait_for_timeout(2800)  # 앞 토스트가 사라진 뒤에 읽습니다
        page.evaluate("() => Object.defineProperty(window, 'Notification', { value: undefined, configurable: true })")
        page.click("[data-mnact='notify'][data-k='jam']")
        page.wait_for_timeout(700)
        n3 = page.evaluate("""() => ({
          jam: (document.querySelector('[data-mnact="notify"][data-k="jam"]') || {}).getAttribute('aria-checked'),
          toast: Array.from(document.querySelectorAll('.toast')).map(t => t.innerText).pop() || '',
          errs: (window.__errs || []).length
        })""")
        ok("알림 미지원 환경: 오류 없이 안내 토스트 + 켜지지 않음",
           n3["jam"] == "false" and "지원하지 않아요" in n3["toast"], n3)
        page.reload(wait_until="load")
        page.wait_for_timeout(1800)
        close_modal()

        # ---------------------------------------------------------- 자주 쓰는 내비 앱
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='navapp'][data-k='kakao']")
        page.wait_for_timeout(600)
        nav = page.evaluate("""() => ({
          ls: localStorage.getItem('juchagak.navpref.v1'),
          menuOn: (document.querySelector('[data-mnact="navapp"][data-k="kakao"]') || {}).className,
          badges: Array.from(document.querySelectorAll('.quickNav .navBtn')).map(a => ({
            app: a.dataset.navApp, pref: a.classList.contains('pref'),
            badge: (a.querySelector('.navPref') || {}).innerText || ''}))
        })""")
        ok("자주 쓰는 내비 '카카오내비' 저장 + 메뉴 선택 표시",
           json.loads(nav["ls"] or "{}").get("app") == "kakao" and "on" in (nav["menuOn"] or ""), nav)
        ok("길안내 3버튼에 카카오내비만 '기본' 표시",
           [b["pref"] for b in nav["badges"]] == [False, False, True]
           and nav["badges"][2]["badge"] == "기본", nav["badges"])
        page.screenshot(path=os.path.join(OUT, f"{tag}07_menu_navpref.png"))
        page.click(".menuHead .x")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, f"{tag}08_home_navpref.png"))

        # ---------------------------------------------------------- 행사 도착 여유시간
        before_buf = page.evaluate("""() => {
          const v = VENUES.find(x => x.id === state.venueId) || VENUES[0];
          const ev = eventsOn(v, state.date)[0];
          const p = ev ? departPlan(v, state.date, ev) : null;
          return {lead: p ? p.lead : null, meta: (document.querySelector('.dMeta') || {}).innerText || ''};
        }""")
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='buffer'][data-k='60']")
        page.wait_for_timeout(600)
        after_buf = page.evaluate("""() => {
          const v = VENUES.find(x => x.id === state.venueId) || VENUES[0];
          const ev = eventsOn(v, state.date)[0];
          const p = ev ? departPlan(v, state.date, ev) : null;
          return {lead: p ? p.lead : null, ls: localStorage.getItem('juchagak.buffer.v1'),
                  meta: (document.querySelector('.dMeta') || {}).innerText || ''};
        }""")
        ok("도착 여유 '1시간 전' → 출발 계산·표시가 2시간→1시간 전으로 반영",
           "행사 2시간 전 도착 기준" in (before_buf["meta"] or "")
           and "행사 1시간 전 도착 기준" in (after_buf["meta"] or "")
           and json.loads(after_buf["ls"] or "0") == 60, {"before": before_buf, "after": after_buf})
        page.click(".menuHead .x")
        page.wait_for_timeout(400)

        # ---------------------------------------------------------- 공영주차장 감면
        page.evaluate("() => go('calc')")
        page.wait_for_timeout(900)
        calc_before = page.evaluate("""() => ({
          main: (document.querySelector('.cmpRow.main .cmRight b') || {}).innerText,
          hint: (document.querySelector('.calcHint') || {}).innerText,
          rows: Array.from(document.querySelectorAll('.cmpRow .cmRight b')).map(e => e.innerText)
        })""")
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='discount'][data-k='compact']")
        page.wait_for_timeout(700)
        page.click(".menuHead .x")
        page.wait_for_timeout(600)
        calc_after = page.evaluate("""() => ({
          main: (document.querySelector('.cmpRow.main .cmRight b') || {}).innerText,
          hint: (document.querySelector('.calcHint') || {}).innerText,
          rows: Array.from(document.querySelectorAll('.cmpRow .cmRight b')).map(e => e.innerText),
          firstRule: (document.querySelector('.cmpRow.main .cmSub') || {}).innerText,
          ls: localStorage.getItem('juchagak.discount.v1')
        })""")
        won = lambda s: int(re.sub(r"[^\d]", "", s or "0") or 0)
        ok("공영 감면 '경차·저공해 50%' → 요금비교 금액 50% 반영 + 조건 표기",
           won(calc_after["main"]) and abs(won(calc_after["main"]) * 2 - won(calc_before["main"])) <= 1
           and "경차·저공해 50%" in (calc_after["hint"] or "") and "적용" in (calc_after["firstRule"] or "")
           and json.loads(calc_after["ls"] or '""') == "compact",
           {"before": calc_before, "after": calc_after})
        page.screenshot(path=os.path.join(OUT, f"{tag}09_calc_discount.png"))
        page.evaluate("() => go('home')")
        page.wait_for_timeout(700)

        # ---------------------------------------------------------- 무회귀(홈·내비·푸터)
        page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
        reg = page.evaluate("""() => {
          const tab = document.querySelector('#tabbar').getBoundingClientRect().top;
          const jm = document.querySelector('.jamMeta').getBoundingClientRect();
          const cards = ['#menuBtn'].map(s => document.querySelector(s)).filter(Boolean).length;
          return {jamFits: jm.bottom <= tab, navBtns: document.querySelectorAll('.quickNav .navBtn').length,
                  menuBtnVisible: document.querySelector('#menuBtn').offsetParent !== null,
                  horizontal: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        ok("홈 첫 화면 무회귀(지금 막히나요 카드가 탭바 위) + ≡ 보임 + 내비 3종",
           reg["jamFits"] and reg["navBtns"] == 3 and reg["menuBtnVisible"] and reg["horizontal"] <= 0, reg)
        page.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = v.scrollHeight; }")
        page.wait_for_timeout(400)
        foot = page.evaluate("""() => ({
          cu: (document.querySelector('#view .cuLink') || {}).innerText,
          href: (document.querySelector('#view .cuLink') || {}).getAttribute && document.querySelector('#view .cuLink').getAttribute('href'),
          ip: (document.querySelector('#view .ipNote') || {}).innerText,
          legal: document.querySelectorAll('#view .homeFoot button').length
        })""")
        ok("홈 푸터 Contact Us·약관·출원번호 그대로 유지",
           re.sub(r"\s+", " ", foot["cu"] or "").strip() == "Contact Us · davidok7@naver.com"
           and (foot["href"] or "").startswith("mailto:") and foot["legal"] == 2
           and foot["ip"] == "특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799", foot)
        page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
        page.wait_for_timeout(300)
        # 내비 직전 안내 시트 무회귀
        page.evaluate("() => { window.__navTestNoJump = true; window.__navLaunched = []; }")
        page.click(".quickNav .navBtn >> nth=2")
        page.wait_for_timeout(700)
        navsheet = page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
          return {open: !!mw, title: mw ? mw.innerText.includes('도착 전, 이것만 기억해 주세요') : false}; }""")
        ok("내비 버튼 → '내비 열기 전' 안내 시트(무회귀)", navsheet["open"] and navsheet["title"], navsheet)
        page.click("[data-mact='nav-go']")
        page.wait_for_timeout(500)
        launched = page.evaluate("() => (window.__navLaunched || [])[0] || null")
        ok("안내 확인 → 카카오내비 스킴으로 이동", bool(launched) and launched["href"].startswith("kakaonavi://"), launched)

        # ---------------------------------------------------------- 저장 데이터 초기화
        page.wait_for_timeout(400)
        page.evaluate("""() => { localStorage.setItem('juchagak.favs.v1', JSON.stringify(['jamsil'])); }""")
        page.click("#menuBtn")
        page.wait_for_timeout(400)
        page.click("[data-mnact='reset']")
        page.wait_for_timeout(500)
        confirm = page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
          return {open: !!mw, text: mw ? mw.innerText.replace(/\\s+/g,' ').slice(0, 240) : ''}; }""")
        ok("저장 데이터 초기화 → 확인 모달(지우는 범위 명시)",
           confirm["open"] and "저장 데이터를 지울까요?" in confirm["text"] and "즐겨찾기" in confirm["text"], confirm)
        page.screenshot(path=os.path.join(OUT, f"{tag}10_reset_confirm.png"))
        page.click("[data-mact='reset-yes']")
        page.wait_for_timeout(900)
        reset = page.evaluate("""() => ({
          keys: Object.fromEntries(['juchagak.theme.v1','juchagak.notify.v1','juchagak.navpref.v1','juchagak.buffer.v1',
                 'juchagak.discount.v1','juchagak.favs.v1','juchagak.home.v1'].map(k => [k, localStorage.getItem(k)])),
          theme: document.documentElement.getAttribute('data-theme'),
          menuOpen: !document.querySelector('#menuWrap').hidden,
          home: (document.querySelector('[data-mnact="sethome"] .mV') || {}).innerText,
          navOn: document.querySelectorAll('[data-mnact="navapp"].on').length,
          toast: (document.querySelector('.toast') || {}).innerText || ''
        })""")
        ok("초기화 실행 → 저장값 삭제 · 화면 모드 기본(낮/자동) · 메뉴 상태 갱신",
           all(v is None for v in reset["keys"].values()) and reset["theme"] == "light"
           and reset["menuOpen"] and reset["navOn"] == 0 and "초기화" in (reset["toast"] or ""), reset)
        page.click(".menuHead .x")
        page.wait_for_timeout(500)

        # ---------------------------------------------------------- 밤 모드 화면별 확인
        page.evaluate("() => setTheme('dark')")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, f"{tag}11_home_dark_final.png"))
        page.evaluate("() => openMenu()")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(OUT, f"{tag}12_menu_dark_final.png"))
        page.evaluate("() => closeMenu()")
        page.wait_for_timeout(400)
        page.evaluate("() => openDrawer()")
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(OUT, f"{tag}13_drawer_dark.png"))
        page.evaluate("() => closeDrawer()")
        page.wait_for_timeout(400)
        page.evaluate("() => openSheet()")
        page.wait_for_timeout(700)
        page.screenshot(path=os.path.join(OUT, f"{tag}14_infosheet_dark.png"))
        page.evaluate("() => closeSheet()")
        page.wait_for_timeout(300)
        for route, name in (("venue", "15_venue_dark"), ("map", "16_map_dark"), ("alts", "17_alts_dark"), ("calc", "18_calc_dark")):
            if route == "venue":
                page.evaluate("() => go('venue')")
            else:
                page.evaluate("(r) => go(r)", route)
            page.wait_for_timeout(1100)
            page.screenshot(path=os.path.join(OUT, f"{tag}{name}.png"))
        dark_checks = page.evaluate("""() => {
          const bad = [];
          const pairs = [['.card', null], ['.calcCard', null], ['.cmpRow', null], ['.tabbar', null]];
          const g = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; };
          const L = (s) => { const m = (s || '').match(/[\\d.]+/g); if (!m) return null;
            const [r, gg, b] = m.slice(0, 3).map(Number); const f = c => (c /= 255) <= .03928 ? c/12.92 : Math.pow((c+.055)/1.055, 2.4);
            return .2126*f(r) + .7152*f(gg) + .0722*f(b); };
          pairs.forEach(([sel]) => { const c = g(sel); if (!c) return;
            if (L(c.backgroundColor) > 0.35) bad.push([sel, c.backgroundColor]); });
          const ink = g('#view').color;
          return {bad, ink, inkLum: L(ink), viewLen: document.querySelector('#view').innerText.length,
                  errs: (window.__errs || []).slice(0, 5)};
        }""")
        ok("밤 모드: 요금비교 카드·행 배경이 밝게 남지 않음 + 본문 글자 밝음",
           not dark_checks["bad"] and dark_checks["inkLum"] > 0.5 and dark_checks["viewLen"] > 200, dark_checks)
        page.evaluate("() => go('home')")
        page.wait_for_timeout(600)

        leftover = [e for e in console_errors if "/api/" not in e and "Failed to load resource" not in e]
        ok("콘솔 오류 없음", not leftover, leftover[:5])
        ok("페이지 예외 없음", not page_errors, page_errors[:5])
        ok("앱 내 오류 기록(window.__errs) 없음", not page.evaluate("() => (window.__errs || []).length"),
           page.evaluate("() => (window.__errs || []).slice(0, 3)"))
        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.10", "base": base, "total": len(results), "pass": len(results) - len(fail),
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
