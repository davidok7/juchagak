#!/usr/bin/env python3
"""주차각 v6.6.9 검증 — 홈 맨 아래 Contact Us(메일 연결 + 복사) 추가 + 무회귀

확인 항목
  · 홈 최하단 DOM 순서: 이용약관 줄 → 특허·상표 출원번호 줄 → Contact Us(메일) → 복사 버튼
  · Contact Us 링크 = mailto:davidok7@naver.com?subject=[주차각 문의] (누르면 메일 앱 경로)
  · 복사 버튼 → 토스트 'davidok7@naver.com 복사됨' + 버튼 '복사됨' 1.5초 표시
  · 360·390·412 폭에서 잘림·가로 넘침 없음, 기존 푸터 톤 유지
  · 무회귀: 첫 화면 내비 3종·한 화면(390×844)·출원번호 푸터
  · 첫 화면 DOM 순서: 거점 사진 → 신호등/예측 → 내비 3종 → [지금 막히나요?] 카드
  · 내비 3종 목적지 = '지금 안내 중인 진입 입구' 좌표(activeEntryPlan) — 세 앱 모두 같은 좌표
  · 우회 전환하면 첫 화면 내비 3종도 그 입구 좌표로 바뀐다(원래 추천으로 되돌리면 복귀)
  · 내비 직전 안내 시트 → 확인 시 실제 스킴으로 나간다(무회귀)
  · 390×844 스크롤 0에서 신호등 + 내비 3종 + 지금 막히나요? 카드가 탭바 위로 다 들어온다
  · 상세(길안내 카드)·지도·우회주차·요금비교 페이지 무회귀, 첫 화면 압축이 다른 화면으로 새지 않음
  · 버전·캐시 v6.6.9 일괄 반영, 콘솔·페이지 오류 0
스크린샷·리포트: downloads/juchagak_v669_verify/
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v669_verify")
PORT = 8159
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Mobile Safari/537.36")
USER_FILES = ["app.js", "style.css", "index.html", "data.js", "legal.js", "privacy.html",
              "terms.html", "sw.js", "manifest.webmanifest", "map.js", "kakaomap.js", "fee.js"]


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
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:700]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, f)) else ""
    appjs, css, idx, sw = read("app.js"), read("style.css"), read("index.html"), read("sw.js")
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    # ------------------------------------------------------------------ 정적 검사
    ok("버전·캐시 v6.6.9",
       "const VERSION = 'v6.6.9'" in appjs and "juchagak-6.6.9" in sw and man.get("version") == "6.6.9"
       and "app.js?v=6.6.9" in idx and "style.css?v=6.6.9" in idx and "sw.js?v=6.6.9" in idx,
       {"VERSION": "v6.6.9" in appjs, "sw": "juchagak-6.6.9" in sw, "manifest": man.get("version")})
    stale = [f for f in ("index.html", "terms.html", "privacy.html", "sw.js", "manifest.webmanifest")
             if "6.6.8" in read(f)]
    stale_tok = [t for t in ("?v=6.6.8", "v=668") if t in idx]
    ok("예전 캐시 토큰 잔재 없음(6.6.8·v=668)", not stale and not stale_tok, {"files": stale, "tokens": stale_tok})
    ok("Contact Us 상수·마크업 존재",
       "CONTACT_MAILTO" in appjs and "CONTACT_SUBJECT" in appjs and 'class="contactUs"' in appjs
       and "cuCopy" in appjs and ".contactUs{" in css and ".cuCopy{" in css)
    ok("mailto 제목 인코딩 [주차각 문의]",
       "%5B%EC%A3%BC%EC%B0%A8%EA%B0%81%20%EB%AC%B8%EC%9D%98%5D" in appjs)
    ok("quickNav 마크업·홈 전용 압축 규칙 존재",
       "function quickNavHTML" in appjs and "class=\"quickNav" in appjs
       and ".quickNav{" in css and "#app.home .heroCard .heroPhoto" in css)
    ok("홈 전용 클래스 토글(#app.home)", "classList.toggle('home', state.route === 'home')" in appjs)
    ok("내비 3종 버튼 home 변형", "${o.home ? ' home' : ''}" in appjs and ".nav3.home .navBtn" in css)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, user_agent=UA,
            locale="ko-KR", timezone_id="Asia/Seoul",
            permissions=["clipboard-read", "clipboard-write"])
        ctx.route("https://abacus.jasoncameron.dev/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8", body='{"value": 1}'))
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8",
            body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.goto(base, wait_until="load")
        page.wait_for_timeout(2000)

        def close_modal():
            page.evaluate("""() => { const mw = document.querySelector('#modalWrap');
              if (mw && !mw.hidden) { const x = mw.querySelector('[data-mclose]'); if (x) x.click(); } }""")
            page.wait_for_timeout(300)

        close_modal()
        page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
        page.wait_for_timeout(200)

        # ---------------------------------------------------------- DOM 순서·구성
        order = page.evaluate("""() => {
          const hero = document.querySelector('.heroCard');
          const q = (s) => hero.querySelector(s);
          const idxOf = (el) => el ? Array.from(hero.querySelectorAll('*')).indexOf(el) : -1;
          const photo = q('.heroPhoto'), verdict = q('.verdict2'),
                nav = q('.quickNav'), jam = q('.jamNowCard');
          const rect = (el) => el ? Math.round(el.getBoundingClientRect().top) : null;
          return {
            hasPhoto: !!photo, hasVerdict: !!verdict, hasNav: !!nav, hasJam: !!jam,
            tops: {photo: rect(photo), verdict: rect(verdict), nav: rect(nav), jam: rect(jam)},
            navInsideHero: !!hero.querySelector('.quickNav'),
            navBeforeJam: idxOf(nav) > -1 && idxOf(jam) > -1 && idxOf(nav) < idxOf(jam),
            navAfterVerdict: idxOf(nav) > idxOf(verdict),
            navBtnCount: hero.querySelectorAll('.quickNav .navBtn').length,
            navLabels: Array.from(hero.querySelectorAll('.quickNav .navBtn')).map((a) => a.innerText.trim()),
            kicker: (q('.qnKick') || {}).innerText, to: (q('.qnTo') || {}).innerText,
            why: (q('.qnWhy') || {}).innerText,
            jamBtn: (q('.jamBig') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            qnWhyHeight: q('.qnWhy') ? Math.round(q('.qnWhy').getBoundingClientRect().height) : null
          };
        }""")
        ok("첫 화면 순서: 사진 → 신호등 → 내비 3종 → 지금 막히나요?",
           order["hasPhoto"] and order["hasVerdict"] and order["navBeforeJam"] and order["navAfterVerdict"]
           and order["tops"]["photo"] < order["tops"]["verdict"] < order["tops"]["nav"] < order["tops"]["jam"],
           order["tops"])
        ok("내비 3종 버튼 3개(티맵·네이버지도·카카오내비)",
           order["navBtnCount"] == 3 and order["navLabels"][:1] == ["티맵"]
           and order["navLabels"][1] == "네이버지도" and order["navLabels"][2] == "카카오내비", order["navLabels"])
        ok("설명 문구에 두 장점(입구 최근접 주차장·덜 막히는 입출구) 모두 포함",
           "제일 가깝" in order["why"] and "덜 막히는" in order["why"] and "입출구" in order["why"]
           and "주차장" in order["why"], order["why"])
        ok("설명 한 줄 + 목적지 표기", order["qnWhyHeight"] is not None and order["qnWhyHeight"] <= 20
           and ("목적지" in order["to"] or "우회 전환" in order["to"]), {"why_h": order["qnWhyHeight"], "to": order["to"]})

        # ---------------------------------------------------------- 좌표 일치
        coord = page.evaluate("""() => {
          const v = VENUES.find((x) => x.id === state.venueId) || VENUES[0];
          const plan = activeEntryPlan(v);
          const btns = Array.from(document.querySelectorAll('.quickNav .navBtn'));
          const parse = (href) => {
            const m = href.match(/[?&](?:goalx|x|dlng)=(\\-?[0-9.]+)/);
            const n = href.match(/[?&](?:goaly|y|dlat)=(\\-?[0-9.]+)/);
            return m && n ? [Number(m[1]), Number(n[1])] : null;
          };
          return {
            planName: plan.name, planShort: plan.short, lat: plan.lat, lng: plan.lng,
            coords: btns.map((a) => parse(a.getAttribute('href'))),
            anchor: [v.anchor.lat, v.anchor.lng],
            pair: plan.pair
          };
        }""")
        same = all(c and abs(c[0] - coord["lng"]) < 1e-6 and abs(c[1] - coord["lat"]) < 1e-6 for c in coord["coords"])
        far = abs(coord["anchor"][1] - coord["lng"]) > 1e-4 or abs(coord["anchor"][0] - coord["lat"]) > 1e-4
        ok("세 내비 모두 '지금 안내 중인 진입 입구' 좌표로 연결", same and far, coord)
        ok("목적지 이름이 입구 기준(정문 아님)", ("입구" in coord["planName"] or "주차장" in coord["planName"]), coord["planName"])

        # ---------------------------------------------------------- 한 화면(390×844)
        fit = page.evaluate("""() => {
          const tab = document.querySelector('#tabbar').getBoundingClientRect().top;
          const r = (s) => { const e = document.querySelector(s); if (!e) return null;
            const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom)}; };
          return {tabTop: Math.round(tab), scrollTop: document.querySelector('#view').scrollTop,
            photo: r('.heroPhoto'), light: r('.verdict2 .light'), nav: r('.quickNav'),
            jam: r('.jamNowCard'), jamBtn: r('.jamBig'), jamMeta: r('.jamMeta'),
            overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        ok("스크롤 0에서 신호등 + 내비 3종 + 지금 막히나요? 카드가 한 화면",
           fit["scrollTop"] == 0 and fit["photo"]["t"] >= 0 and fit["jamBtn"]["b"] <= fit["tabTop"]
           and fit["jamMeta"]["b"] <= fit["tabTop"] and fit["nav"]["b"] <= fit["tabTop"],
           fit)
        ok("가로 넘침 없음", fit["overflowX"] <= 0, fit["overflowX"])
        page.screenshot(path=os.path.join(OUT, f"{tag}01_home_first_screen.png"))

        # 실시간 미연결(폴백 안내문이 뜨는 경우)에서도 한 화면인지 — 안내문이 한 줄 더 붙는 조건
        page.evaluate("""() => { state.live = { parking: null, at: null }; state.date = isoDate(); render(null); }""")
        page.wait_for_timeout(500)
        fit2 = page.evaluate("""() => {
          const tab = document.querySelector('#tabbar').getBoundingClientRect().top;
          const jm = document.querySelector('.jamMeta').getBoundingClientRect();
          return {tabTop: Math.round(tab), jamMetaBottom: Math.round(jm.bottom),
                  fallback: !!document.querySelector('.vFallback'),
                  photoH: Math.round(document.querySelector('.heroPhoto').getBoundingClientRect().height)};
        }""")
        ok("실시간 미연결 폴백 문구가 있어도 한 화면", fit2["jamMetaBottom"] <= fit2["tabTop"], fit2)
        page.screenshot(path=os.path.join(OUT, f"{tag}02_home_nolive.png"))

        page.reload(wait_until="load")
        page.wait_for_timeout(1800)
        close_modal()

        # ---------------------------------------------------------- 내비 직전 안내 시트 무회귀
        page.evaluate("""() => { window.__navTestNoJump = true; window.__navLaunched = []; }""")
        page.click(".quickNav .navBtn >> nth=0")
        page.wait_for_timeout(700)
        sheet = page.evaluate("""() => {
          const mw = document.querySelector('#modalWrap');
          const body = mw ? mw.innerText : '';
          return {open: mw ? !mw.hidden : false, hasTitle: body.includes('도착 전, 이것만 기억해 주세요'),
                  hasDest: /목적지:/.test(body)};
        }""")
        ok("첫 화면 내비 버튼 → '내비 열기 전' 안내 시트(무회귀)", sheet["open"] and sheet["hasTitle"] and sheet["hasDest"], sheet)
        page.screenshot(path=os.path.join(OUT, f"{tag}03_nav_sheet.png"))
        page.click("[data-mact='nav-go']")
        page.wait_for_timeout(600)
        launched = page.evaluate("() => (window.__navLaunched || [])")
        ok("시트 확인 → 티맵 스킴으로 실제 이동(목적지 좌표 유지)",
           launched and launched[0]["href"].startswith("tmap://") and "동" in launched[0]["name"],
           launched)

        # ---------------------------------------------------------- 우회 전환 → 내비 3종 목적지 교체
        page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
        page.evaluate("() => document.querySelector('.jamBig').click()")
        page.wait_for_timeout(900)
        detour = page.evaluate("""() => {
          const mw = document.querySelector('#modalWrap');
          const to = mw ? mw.querySelector('.dtTo b') : null;
          const modalNav = mw ? Array.from(mw.querySelectorAll('.dtModal .navBtn, .dtTo ~ .nav3 .navBtn, .nav3 .navBtn')) : [];
          return {modalOpen: mw ? !mw.hidden : false, title: to ? to.innerText : null,
                  modalNavCount: modalNav.length};
        }""")
        ok("막힘 제보 → 우회 전환 모달(무회귀)", detour["modalOpen"] and detour["title"], detour)
        page.screenshot(path=os.path.join(OUT, f"{tag}04_detour_modal.png"))
        page.click(".dtAct [data-mclose='1']")
        page.wait_for_timeout(600)
        after = page.evaluate("""() => {
          const v = VENUES.find((x) => x.id === state.venueId) || VENUES[0];
          const plan = activeEntryPlan(v);
          const parse = (href) => {
            const m = href.match(/[?&](?:goalx|x|dlng)=(\\-?[0-9.]+)/);
            const n = href.match(/[?&](?:goaly|y|dlat)=(\\-?[0-9.]+)/);
            return m && n ? [Number(m[1]), Number(n[1])] : null;
          };
          const btns = Array.from(document.querySelectorAll('.quickNav .navBtn'));
          return {switched: !!document.querySelector('.quickNav.switched'),
                  to: (document.querySelector('.qnTo') || {}).innerText,
                  planShort: plan.short, planPair: plan.pair, lat: plan.lat, lng: plan.lng,
                  coords: btns.map((a) => parse(a.getAttribute('href'))),
                  jamCur: (document.querySelector('.jamCur') || {}).innerText};
        }""")
        moved = all(c and abs(c[0] - after["lng"]) < 1e-6 and abs(c[1] - after["lat"]) < 1e-6 for c in after["coords"])
        ok("우회 전환 후 첫 화면 내비 3종도 그 입구 좌표로 바뀐다", after["switched"] and moved, after)
        page.screenshot(path=os.path.join(OUT, f"{tag}05_home_switched.png"))
        page.click(".jamReset")
        page.wait_for_timeout(700)
        reset = page.evaluate("""() => ({switched: !!document.querySelector('.quickNav.switched'),
          to: (document.querySelector('.qnTo') || {}).innerText})""")
        ok("원래 추천으로 되돌리면 내비 3종도 원래 입구로", not reset["switched"], reset)

        # ---------------------------------------------------------- 다른 페이지 무회귀
        page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
        page.evaluate("() => document.querySelector('[data-act=\"page\"][data-route=\"venue\"]').click()")
        page.wait_for_timeout(800)
        detail = page.evaluate("""() => {
          const navs = Array.from(document.querySelectorAll('.nav3'));
          const navCard = Array.from(document.querySelectorAll('.card')).find((c) => c.innerText.includes('길안내'));
          return {route: state.route, nav3Count: navs.length,
            inGuideCard: navCard ? navCard.querySelectorAll('.navBtn').length : 0,
            quickNav: document.querySelectorAll('.quickNav').length,
            photoH: Math.round(document.querySelector('.subHero').getBoundingClientRect().height),
            homeClass: document.getElementById('app').classList.contains('home')};
        }""")
        ok("상세 페이지: 길안내 카드에 내비 3종 유지, 첫 화면 블록은 없음",
           detail["nav3Count"] == 1 and detail["inGuideCard"] == 3 and detail["quickNav"] == 0, detail)
        ok("홈 압축 규칙이 상세로 새지 않음(#app.home 아님)", not detail["homeClass"], detail)
        page.screenshot(path=os.path.join(OUT, f"{tag}06_venue_detail.png"))
        page.evaluate("() => document.querySelector('#backBtn').click()")
        page.wait_for_timeout(600)

        for route in ("map", "alts", "calc"):
            page.evaluate("(r) => go(r)", route)
            page.wait_for_timeout(900)
            state = page.evaluate("""() => ({route: state.route,
              view: document.querySelector('#view').innerText.length,
              errs: (window.__errs || []).length})""")
            ok(f"{route} 페이지 정상 렌더", state["route"] == route and state["view"] > 200, state)
            page.screenshot(path=os.path.join(OUT, f"{tag}07_{route}.png"))
        page.evaluate("() => go('home')")
        page.wait_for_timeout(700)

        # ---------------------------------------------------------- 홈 맨 아래 Contact Us
        foot = page.evaluate("""() => {
          const v = document.querySelector('#view'); v.scrollTop = v.scrollHeight;
          const r = (s) => { const e = document.querySelector('#view ' + s); if (!e) return null;
            const b = e.getBoundingClientRect();
            return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), rr: Math.round(b.right)}; };
          const ip = document.querySelector('#view .ipNote');
          const link = document.querySelector('#view .cuLink');
          const copy = document.querySelector('#view .cuCopy');
          const kids = Array.from(document.querySelector('#view').children);
          return {
            ip: ip ? ip.textContent.trim() : null,
            hasCu: !!document.querySelector('#view .contactUs'),
            cuText: link ? link.innerText.replace(/ +/g, ' ').trim() : null,
            href: link ? link.getAttribute('href') : null,
            label: link ? link.getAttribute('aria-label') : null,
            copyText: copy ? copy.innerText.trim() : null,
            copyAct: copy ? copy.dataset.act : null,
            lastChild: kids.length ? (kids[kids.length - 1].className || kids[kids.length - 1].tagName) : null,
            tops: {foot: r('.homeFoot'), ip: r('.ipNote'), cu: r('.contactUs'), link: r('.cuLink'), copy: r('.cuCopy')},
            viewW: Math.round(document.getElementById('view').clientWidth),
            ox: document.documentElement.scrollWidth - document.documentElement.clientWidth
          };
        }""")
        ok("출원번호 푸터 무회귀", foot["ip"] == "특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799", foot["ip"])
        ok("Contact Us가 푸터 맨 아래(출원번호 줄 아래)",
           foot["hasCu"] and foot["tops"]["cu"]["t"] >= foot["tops"]["ip"]["b"]
           and foot["tops"]["ip"]["t"] >= foot["tops"]["foot"]["b"], foot["tops"])
        ok("Contact Us가 홈 화면 마지막 블록", "contactUs" in str(foot["lastChild"]), foot["lastChild"])
        ok("문구 'Contact Us · davidok7@naver.com'",
           re.sub(r"\s+", " ", foot["cuText"] or "").strip() == "Contact Us · davidok7@naver.com", foot["cuText"])
        ok("링크 = mailto + 제목 [주차각 문의]",
           foot["href"] == "mailto:davidok7@naver.com?subject=%5B%EC%A3%BC%EC%B0%A8%EA%B0%81%20%EB%AC%B8%EC%9D%98%5D", foot["href"])
        ok("복사 버튼 = copyemail · 라벨 '복사'",
           foot["copyAct"] == "copyemail" and foot["copyText"] == "복사",
           {"act": foot["copyAct"], "label": foot["copyText"]})
        ok("한 줄로 안잘리고 화면 폭 안에 들어감",
           foot["tops"]["copy"]["rr"] <= foot["viewW"] and foot["tops"]["link"]["l"] >= 0 and foot["ox"] <= 0,
           {"link": foot["tops"]["link"], "copy": foot["tops"]["copy"], "viewW": foot["viewW"], "ox": foot["ox"]})
        page.screenshot(path=os.path.join(OUT, f"{tag}09_home_contactus.png"))

        # 링크를 누를 때 mailto로 나가는지(브라우저 이탈 없이 경로만 확인)
        hit = page.evaluate("""() => {
          const a = document.querySelector('#view .cuLink');
          const seen = [];
          a.addEventListener('click', (e) => { seen.push(a.getAttribute('href')); e.preventDefault(); }, { once: true });
          a.click();
          return seen;
        }""")
        ok("Contact Us 누르면 mailto 링크가 열린다",
           len(hit) == 1 and hit[0].startswith("mailto:davidok7@naver.com?subject="), hit)

        # 복사 버튼 → 버튼 문구·토스트·클립보드
        page.evaluate("() => { const v = document.querySelector('#view'); v.scrollTop = v.scrollHeight; }")
        page.wait_for_timeout(250)
        page.click("#view .cuCopy")
        page.wait_for_timeout(350)
        copied = page.evaluate("""async () => {
          const b = document.querySelector('#view .cuCopy');
          const t = document.querySelector('.toast');
          let clip = '';
          try { clip = await navigator.clipboard.readText(); } catch (e) { clip = ''; }
          return {label: b.innerText.trim(), ok: b.classList.contains('ok'),
                  toast: t ? t.innerText.trim() : '', clip: clip};
        }""")
        ok("복사 → 버튼 '복사됨' + 토스트 'davidok7@naver.com 복사됨'",
           copied["label"] == "복사됨" and copied["ok"] and "davidok7@naver.com 복사됨" in copied["toast"], copied)
        ok("클립보드에 주소가 들어감", copied["clip"].strip() == "davidok7@naver.com", copied["clip"])
        page.screenshot(path=os.path.join(OUT, f"{tag}10_contactus_copied.png"))
        page.wait_for_timeout(1700)
        back = page.evaluate("() => document.querySelector('#view .cuCopy').innerText.trim()")
        ok("복사 버튼 라벨 원래대로 복귀", back == "복사", back)

        # 다른 화면 폭에서 넘침 없음
        for w, h in ((360, 740), (412, 915)):
            page.set_viewport_size({"width": w, "height": h})
            page.evaluate("() => { document.querySelector('#view').scrollTop = 0; }")
            page.wait_for_timeout(500)
            m = page.evaluate("""() => ({ox: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              navW: Math.round(document.querySelector('.nav3.home').getBoundingClientRect().width),
              cuW: Math.round((document.querySelector('#view .contactUs') || {getBoundingClientRect(){return {width:0}}}).getBoundingClientRect().width),
              cuWrap: document.querySelector('#view .contactUs') ? document.querySelector('#view .contactUs').getBoundingClientRect().height > 40 : true,
              cuLines: document.querySelector('#view .cuLink') ? Math.round(document.querySelector('#view .cuLink').getBoundingClientRect().height) : 0,
              labelClip: Array.from(document.querySelectorAll('.nav3.home .navBtn span:last-child'))
                .some((s) => s.scrollWidth > s.clientWidth + 1)})""")
            ok(f"{w}×{h} 가로 넘침·버튼 라벨 잘림 없음",
               m["ox"] <= 0 and not m["labelClip"] and not m["cuWrap"] and m["cuLines"] <= 32, m)
            page.screenshot(path=os.path.join(OUT, f"{tag}08_home_{w}.png"))
        page.set_viewport_size({"width": 390, "height": 844})

        leftover = [e for e in console_errors if "/api/" not in e and "Failed to load resource" not in e]
        ok("콘솔 오류 없음", not leftover, leftover[:5])
        ok("페이지 예외 없음", not page_errors, page_errors[:5])
        browser.close()

    fail = [r for r in results if not r["ok"]]
    summary = {"version": "v6.6.9", "total": len(results), "pass": len(results) - len(fail), "fail": len(fail),
               "results": results, "console_errors": console_errors[:10], "page_errors": page_errors[:10]}
    with open(os.path.join(OUT, f"{tag}report.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n== {summary['pass']}/{summary['total']} 통과 · 실패 {summary['fail']} · 스크린샷 {OUT}")
    if srv:
        srv.shutdown()
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
