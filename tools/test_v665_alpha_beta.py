#!/usr/bin/env python3
"""주차각 v6.6.5 — 특허 핵심 제어 규칙 α(배분 상한)·β(히스테리시스+최소 유지시간)·κ(감산 상한) 검증

특허 명세서 v2 [0064]~[0069]·실시예 2 수치 그대로:
  κ = 20점(감산 상한), γ = 2점/건, α = 0.40(당일 배분 비율 상한), β = 4점(히스테리시스 폭), 최소 유지 시간 10분

단위 검증(브라우저 안에서 실제 앱 함수 실행)
  1. CONTROL 상수(κ 20 · γ 2 · α 0.40 · β 4 · 유지 10분)
  2. κ 감산 상한 — n=5 → 10점, n=15 → 30점이 아니라 κ=20점에서 멈춤
  3. α 초과 시 차순위 분산 — alt-0 비율 0.75 > 0.40 → alt-0 제외, alt-2(차순위) 선택
  4. α 경계 — 비율 정확히 0.40은 허용(≤ α)
  5. α로 후보가 모두 초과하면 폴백(안내가 끊기지 않음)
  6. β 미만 유지 — 지금 안내(alt-2 36) vs 차순위(alt-0 40) 차 4 ≤ β → 기존 안내 유지
  7. β 초과 전환 — 차 6 > β → 전환 + 최소 유지시간(hold_until) 설정
  8. 최소 유지시간 — 전환 3분 뒤(hold 남음)엔 후보가 8점 앞서도 유지, 만료 후 전환
화면(클릭) 검증
  9. 기본 추천 → 막힘 버튼 → 우회 전환 모달 + 배분 상태 레코드(alloc·last_switch_at·hold_until)
 10. 바로 다시 막힘 → 최소 유지시간으로 유지(모달 없음·토스트)
 11. 유지시간 만료 + 점수차 6 > β → 전환
 12. α 초과 세그먼트는 건너뛰고 차순위로 분산(클릭)
 13. 기존 화면·문구 무회귀(전환 카드·분산 배지·레이아웃·console/page error 0)

실행:
  LD_LIBRARY_PATH=<chromium dir> python3 tools/test_v665_alpha_beta.py            # 로컬
  LD_LIBRARY_PATH=<chromium dir> python3 tools/test_v665_alpha_beta.py --url https://davidok7.github.io/juchagak/ --tag live
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "downloads", "juchagak_v665_verify")
PORT = 8153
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
    ap.add_argument("--tag", default="", help="스크린샷·리포트 파일 접두어")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    srv = None if args.url else serve()
    base = (args.url.rstrip("/") + "/") if args.url else f"http://127.0.0.1:{PORT}/"
    tag = (args.tag + "_") if args.tag else ""
    from playwright.sync_api import sync_playwright
    results = []
    console_errors, page_errors = [], []

    def ok(name, cond, extra=""):
        row = {"check": name, "ok": bool(cond), "note": str(extra)[:600]}
        results.append(row)
        print(("PASS " if row["ok"] else "FAIL ") + name + (("  — " + row["note"]) if row["note"] else ""), flush=True)

    # ------------------------------------------------------------ 정적 검사(작업 사본)
    if not args.url:
        idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
        sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
        appjs = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
        man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))
        ok("index.html 캐시 ?v=6.6.5 전면 교체",
           all(x in idx for x in ["app.js?v=6.6.5", "style.css?v=6.6.5", "sw.js?v=6.6.5",
                                  "manifest.webmanifest?v=6.6.5", "legal.js?v=6.6.5"])
           and "?v=6.6.4" not in idx)
        ok("og:image ?v=665", idx.count("assets/og-juchagak.png?v=665") >= 2 and "?v=664" not in idx)
        ok("app.js v6.6.5 · sw juchagak-6.6.5 · manifest 6.6.5",
           "const VERSION = 'v6.6.5'" in appjs and "juchagak-6.6.5" in sw and man.get("version") == "6.6.5")
        ok("특허 제어 상수(κ20·γ2·α0.40·β4·유지10분) 코드 존재",
           all(x in appjs for x in ["const CONTROL_KAPPA = 20;", "const CONTROL_GAMMA = 2;",
                                    "const CONTROL_ALPHA = 0.40;", "const CONTROL_BETA = 4;",
                                    "const CONTROL_HOLD_MS = 10 * 60 * 1000;", "const CONTROL_KEY = 'juchagak.control.v1';"]))
        ok("α·β 제어 함수 코드 존재",
           all(x in appjs for x in ["function detourPool(", "function allocCapExceeded(",
                                    "function allocRatio(", "function recordSwitch(",
                                    "function seedBaseAllocation(", "function reportJamOnly("]))
        ok("κ 감산 상한이 CONTROL_KAPPA(20)로 반영", "Math.min(CONTROL_KAPPA, n * CONTROL_GAMMA)" in appjs
           and "Math.min(12, n * 2)" not in appjs)

    counts = {}

    def handle_abacus(route):
        parts = route.request.url.split("/")
        action = parts[3] if len(parts) > 3 else ""
        key = parts[5] if len(parts) > 5 else ""
        if action == "hit":
            counts[key] = counts.get(key, 0) + 1
            val = counts[key]
        else:
            val = counts.get(key, 0)
        route.fulfill(status=200, content_type="application/json; charset=utf-8",
                      body=json.dumps({"value": val}))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                  is_mobile=True, has_touch=True, user_agent=UA,
                                  locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.route("https://abacus.jasoncameron.dev/**", handle_abacus)
        ctx.route("https://www.ksponco.or.kr/**", lambda r: r.fulfill(
            status=200, content_type="application/json; charset=utf-8",
            body=json.dumps([{"parking_sum": 1047}])))
        ctx.route("**/api/live", lambda r: r.fulfill(status=200, content_type="application/json", body="{}"))
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        def shot(name):
            path = os.path.join(OUT, tag + name + ".png")
            page.screenshot(path=path)
            return path

        page.goto(base + "index.html?anon=1", wait_until="load")
        page.wait_for_timeout(2600)
        if page.locator('[data-mact="intro-later"]').count():
            page.click('[data-mact="intro-later"]')
            page.wait_for_timeout(300)

        page.evaluate("""() => {
          window.__t5 = {
            reset(vid) {
              ['juchagak.detour.v1','juchagak.blocked.v1','juchagak.anon.v1','juchagak.control.v1']
                .forEach((k) => localStorage.removeItem(k));
              state.detours = {}; state.blocked = {}; state.anon = { remote: {}, pending: {} };
              state.control = { date: isoDate(), venues: {} };
              state.venId = vid || 'olpark'; state.date = isoDate(); state.route = 'home';
              state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7);
              if (document.querySelector('#modalWrap')) modalClose();
              document.querySelectorAll('.toast').forEach((t) => t.remove());
              loadControl(); render(null);
            },
            toast() { const ts = document.querySelectorAll('.toast'); return ts.length ? ts[ts.length - 1].innerText : ''; },
            modal() { return document.querySelector('#modalWrap .detourModal') ? true : false; },
            target() { const b = document.querySelector('#modalWrap .dtTo b'); return b ? b.innerText.trim() : ''; }
          };
          state.live.parking = 1047; state.live.at = new Date(2026, 11, 17, 6, 53, 7);
          render(null);
        }""")
        page.wait_for_timeout(300)

        # ------------------------------------------------------------ 1. 상수
        c = page.evaluate("""() => ({ ver: VERSION, kappa: CONTROL_KAPPA, gamma: CONTROL_GAMMA,
            alpha: CONTROL_ALPHA, beta: CONTROL_BETA, holdMin: CONTROL_HOLD_MS / 60000 })""")
        ok("앱 버전 v6.6.5 · 특허 제어 상수 κ20·γ2·α0.40·β4·유지10분",
           c["ver"] == "v6.6.5" and c["kappa"] == 20 and c["gamma"] == 2 and c["alpha"] == 0.4
           and c["beta"] == 4 and c["holdMin"] == 10, c)

        # ------------------------------------------------------------ 2. κ 감산 상한
        k = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const cand = sortedDetourCandidates(v).find((x) => x.key === 'alt-2');
            const s0 = scoreCandidate(v, cand);
            state.anon.remote['to-olpark-alt-2'] = 5;   // 5건 × 2점 = 10점 < κ 20
            const s5 = scoreCandidate(v, cand);
            state.anon.remote['to-olpark-alt-2'] = 15;  // 15건 × 2점 = 30점 → κ 20에서 멈춤
            const s15 = scoreCandidate(v, cand);
            state.anon.remote['to-olpark-alt-2'] = 0;
            return { s0, s5, s15 };
        }""")
        ok("κ 감산 상한 20 — n=5 → −10점(26), n=15 → −30이 아니라 −20점(16)",
           k["s0"] == 36 and k["s5"] == 26 and k["s15"] == 16, k)

        # ------------------------------------------------------------ 3. α 초과 시 차순위 분산
        a1 = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const all = sortedDetourCandidates(v);
            const before = pickDetourCandidate(v).key;
            const top = all[0].key;   // alt-0 (44점)
            seedBaseAllocation(v, baseEntryPlan(v).key);
            recordAllocation(v, top); recordAllocation(v, top); recordAllocation(v, top);
            const ratio = allocRatio(v, top);
            const exceeded = allocCapExceeded(v, top);
            const after = pickDetourCandidate(v).key;
            const ledger = Object.assign({}, controlOf(v).alloc);
            return { before, top, ratio, exceeded, after, second: all[1].key, ledger };
        }""")
        ok("α 초과 시 차순위 분산 — alt-0 비율 0.75 > 0.40 → alt-0 제외, alt-2(36점) 선택",
           a1["before"] == "alt-0" and a1["ratio"] == 0.75 and a1["exceeded"] is True
           and a1["after"] == "alt-2" and a1["after"] == a1["second"], a1)

        # ------------------------------------------------------------ 4. α 경계(정확히 0.40은 허용)
        a2 = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const top = sortedDetourCandidates(v)[0].key;
            const base = baseEntryPlan(v).key;
            for (let i = 0; i < 6; i++) recordAllocation(v, base);
            for (let i = 0; i < 4; i++) recordAllocation(v, top);
            return { ratio: allocRatio(v, top), exceeded: allocCapExceeded(v, top), picked: pickDetourCandidate(v).key };
        }""")
        ok("α 경계 — 비율 정확히 0.40은 통과(≤ α), 최고점 alt-0 선택",
           a2["ratio"] == 0.4 and a2["exceeded"] is False and a2["picked"] == "alt-0", a2)

        # ------------------------------------------------------------ 5. 모두 상한 초과 시 폴백
        a3 = page.evaluate("""() => {
            __t5.reset('bexco');
            const v = venue();
            const all = sortedDetourCandidates(v);
            all.forEach((x) => recordAllocation(v, x.key));   // 2개 후보 각 1/2 = 0.5 > 0.40
            const ratios = all.map((x) => allocRatio(v, x.key));
            const picked = pickDetourCandidate(v);
            return { keys: all.map((x) => x.key), ratios, picked: picked ? picked.key : null };
        }""")
        ok("α로 후보가 모두 초과해도 안내 폴백 — bexco 후보 2개 0.5씩, 끊기지 않고 최고점 선택",
           a3["picked"] is not None and a3["picked"] in a3["keys"] and all(r == 0.5 for r in a3["ratios"]), a3)

        # ------------------------------------------------------------ 6. β 미만 유지(단위)
        b1 = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const all = sortedDetourCandidates(v);
            const cur = all.find((x) => x.key === 'alt-2');   // 36점
            setActiveDetour(v, cur);
            const ctrl = controlOf(v);
            ctrl.last_switch_at = Date.now() - 20 * 60000; ctrl.hold_until = Date.now() - 60000; saveControl();
            state.anon.remote['to-olpark-alt-0'] = 2;   // alt-0 44 − 4 = 40 → 차 4 (≤ β 4)
            const gap = Math.round((sortedDetourCandidates(v).find((x) => x.key === 'alt-0').score - cur.score) * 10) / 10;
            doBlockedNow();
            return { gap, key: getActiveDetour(v).key, blocked: Array.from(blockedSet(v)),
                     modal: __t5.modal(), toast: __t5.toast(),
                     jam: anonCached('jam-olpark-alt-2') };
        }""")
        ok("β 미만 유지 — 지금 안내 alt-2(36) vs 차순위 alt-0(40) 차 4 ≤ β 4 → 유지(전환·차단 없음, 막힘 제보만 집계)",
           b1["gap"] == 4 and b1["key"] == "alt-2" and "alt-2" not in b1["blocked"]
           and b1["modal"] is False and "유지" in b1["toast"] and b1["jam"] >= 1, b1)

        # ------------------------------------------------------------ 7. β 초과 전환(단위)
        b2 = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const all = sortedDetourCandidates(v);
            setActiveDetour(v, all.find((x) => x.key === 'alt-2'));
            const ctrl = controlOf(v);
            ctrl.last_switch_at = Date.now() - 20 * 60000; ctrl.hold_until = Date.now() - 60000; saveControl();
            state.anon.remote['to-olpark-alt-0'] = 1;   // alt-0 44 − 2 = 42 → 차 6 (> β 4)
            const gap = Math.round((sortedDetourCandidates(v).find((x) => x.key === 'alt-0').score - 36) * 10) / 10;
            const t0 = Date.now();
            doBlockedNow();
            const c2 = controlOf(v);
            return { gap, key: getActiveDetour(v).key, blocked: Array.from(blockedSet(v)),
                     modal: __t5.modal(), target: __t5.target(),
                     holdSpan: c2.hold_until - c2.last_switch_at, holdFromNow: c2.hold_until - t0,
                     alloc: Object.assign({}, c2.alloc), now: Date.now() };
        }""")
        ok("β 초과 전환 — 차 6 > β 4 → alt-0으로 전환, alt-2 재안내 제외(Z), 유지 종료 = 전환+10분",
           b2["gap"] == 6 and b2["key"] == "alt-0" and "alt-2" in b2["blocked"] and b2["modal"] is True
           and b2["holdSpan"] == 600000 and 590000 <= b2["holdFromNow"] <= 610000 and b2["alloc"].get("alt-0") == 1, b2)

        # ------------------------------------------------------------ 8. 최소 유지시간(단위)
        h1 = page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            const all = sortedDetourCandidates(v);
            setActiveDetour(v, all.find((x) => x.key === 'alt-2'));
            recordAllocation(v, baseEntryPlan(v).key); recordAllocation(v, baseEntryPlan(v).key);
            recordSwitch(v, Date.now() - 3 * 60000);   // 전환 3분 경과 → hold_until 까지 7분 남음
            const holdLeft = Math.round((controlOf(v).hold_until - Date.now()) / 60000);
            doBlockedNow();   // 후보 alt-0(44)가 8점 앞서지만 hold 중 → 유지
            const kept = { key: getActiveDetour(v).key, modal: __t5.modal(), toast: __t5.toast(),
                           holdLeftBefore: holdLeft, blocked: Array.from(blockedSet(v)) };
            controlOf(v).hold_until = Date.now() - 1; saveControl();   // 유지시간 만료
            doBlockedNow();
            return { kept, switched: getActiveDetour(v).key, modal: __t5.modal(), target: __t5.target(),
                     holdSpan: controlOf(v).hold_until - controlOf(v).last_switch_at };
        }""")
        ok("최소 유지시간 — 전환 3분 뒤(7분 남음) 후보가 8점 앞서도 유지, 만료 후 전환",
           h1["kept"]["key"] == "alt-2" and h1["kept"]["modal"] is False and "유지" in h1["kept"]["toast"]
           and "alt-2" not in h1["kept"]["blocked"] and h1["switched"] == "alt-0" and h1["modal"] is True
           and h1["holdSpan"] == 600000, h1)

        # ------------------------------------------------------------ 9. 화면: 첫 막힘 → 전환 모달
        page.evaluate("() => { __t5.reset('olpark'); }")
        page.wait_for_timeout(300)
        top_pair = page.evaluate("() => sortedDetourCandidates(venue())[0].pair")
        page.locator(".heroCard .jamNowCard .jamBig").first.click()
        page.wait_for_timeout(700)
        ui1 = page.evaluate("""() => { const c = controlOf(venue());
            return { modal: __t5.modal(), target: __t5.target(),
                     badge: document.querySelector('#modalWrap .detourCount')?.innerText || '',
                     holdSpan: c.hold_until - c.last_switch_at,
                     alloc: Object.assign({}, c.alloc), detour: getActiveDetour(venue())?.key || null };
        }""")
        ok("화면) 첫 막힘 클릭 → 최고점 우회 세그먼트로 전환 모달 + 분산 배지",
           ui1["modal"] is True and ui1["target"] == top_pair
           and "입출구 분산 안내가 적용된 대체 주차장입니다" in ui1["badge"], ui1)
        ok("화면) 전환 시 배분 상태 레코드 기록 — alloc(기본 추천 1 + 선택 1), 최소 유지 10분",
           ui1["holdSpan"] == 600000 and ui1["alloc"].get("main-g-dong2-p2") == 1 and ui1["alloc"].get("alt-0") == 1,
           ui1["alloc"])
        shot("02_ui_first_switch_modal")
        page.evaluate("() => { modalClose(); }")
        page.wait_for_timeout(250)

        # ------------------------------------------------------------ 10. 화면: 바로 다시 막힘 → 유지
        page.locator(".heroCard .jamNowCard .jamBig").first.click()
        page.wait_for_timeout(500)
        ui2 = page.evaluate("""() => ({ modal: __t5.modal(), toast: __t5.toast(),
            detour: getActiveDetour(venue())?.key || null, blocked: Array.from(blockedSet(venue())),
            holdLeftMin: Math.round((controlOf(venue()).hold_until - Date.now()) / 60000) })""")
        ok("화면) 최소 유지시간 — 바로 다시 눌러도 전환하지 않고 유지 토스트",
           ui2["modal"] is False and "유지" in ui2["toast"] and ui2["detour"] == "alt-0"
           and "alt-0" not in ui2["blocked"] and 1 <= ui2["holdLeftMin"] <= 10, ui2)
        shot("03_ui_hold_keep_toast")

        # ------------------------------------------------------------ 11. 화면: 유지시간 만료 + β 초과 → 전환
        page.evaluate("""() => {
            controlOf(venue()).hold_until = Date.now() - 1; saveControl();
            state.anon.remote['to-olpark-alt-0'] = 7;   // alt-0 44 − 14 = 30 → 차순위 alt-2(36)가 6점 앞섬 (> β 4)
            saveAnon();
        }""")
        page.wait_for_timeout(200)
        page.locator(".heroCard .jamNowCard .jamBig").first.click()
        page.wait_for_timeout(600)
        ui3 = page.evaluate("""() => ({ modal: __t5.modal(), target: __t5.target(),
            detour: getActiveDetour(venue())?.key || null, blocked: Array.from(blockedSet(venue())),
            alloc: Object.assign({}, controlOf(venue()).alloc),
            holdSpan: controlOf(venue()).hold_until - controlOf(venue()).last_switch_at })""")
        ok("화면) 유지시간 만료 + 점수차 6 > β → alt-2로 전환(alt-0은 재안내 제외)",
           ui3["modal"] is True and ui3["target"] == "올림픽공원 P4 주차장 (북2문)" and ui3["detour"] == "alt-2"
           and "alt-0" in ui3["blocked"] and ui3["alloc"].get("alt-2") == 1 and ui3["holdSpan"] == 600000, ui3)
        shot("04_ui_beta_switch")
        page.evaluate("() => { modalClose(); }")
        page.wait_for_timeout(250)

        # ------------------------------------------------------------ 12. 화면: α 초과 → 차순위 분산
        page.evaluate("""() => {
            __t5.reset('olpark');
            const v = venue();
            seedBaseAllocation(v, baseEntryPlan(v).key);
            recordAllocation(v, 'alt-0'); recordAllocation(v, 'alt-0'); recordAllocation(v, 'alt-0');
            saveControl();
            window.__ratio0 = allocRatio(v, 'alt-0');   // 클릭 전 = 3/4 = 0.75 > 0.40
        }""")
        page.wait_for_timeout(300)
        page.locator(".heroCard .jamNowCard .jamBig").first.click()
        page.wait_for_timeout(600)
        ui4 = page.evaluate("""() => ({ modal: __t5.modal(), target: __t5.target(),
            ratioBefore: window.__ratio0, ratioAlt0: allocRatio(venue(), 'alt-0'),
            detour: getActiveDetour(venue())?.key || null,
            alloc: Object.assign({}, controlOf(venue()).alloc) })""")
        ok("화면) α 배분 상한 — 클릭 전 alt-0 비율 0.75 > 0.40 → alt-0 건너뛰고 차순위 alt-2로 분산",
           ui4["modal"] is True and ui4["target"] == "올림픽공원 P4 주차장 (북2문)"
           and ui4["ratioBefore"] == 0.75 and ui4["ratioAlt0"] == 0.6
           and ui4["detour"] == "alt-2" and ui4["alloc"].get("alt-2") == 1, ui4)
        shot("05_ui_alpha_spread")

        # ------------------------------------------------------------ 13. 무회귀: 카드 레이아웃·문구
        page.evaluate("() => { modalClose(); }")
        page.wait_for_timeout(250)
        lay = page.evaluate("""() => {
            const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
                return { top: +b.top.toFixed(1), bottom: +b.bottom.toFixed(1) }; };
            return { jamCard: r('.heroCard .jamNowCard'), jamMeta: r('.heroCard .jamMeta'), jamHint: r('.heroCard .jamHint'),
                     heroCta: r('.heroCta'), docW: document.documentElement.scrollWidth, winW: window.innerWidth,
                     metaText: document.querySelector('.heroCard .jamMeta')?.innerText || '',
                     badge: document.querySelector('.heroCard .jamBadge')?.innerText || '' };
        }""")
        ok("무회귀) 우회 전환 후 카드가 탭바 위(≤779)에 온전히 + 가로 넘침 0 + 분산 배지",
           lay["jamCard"] and lay["jamCard"]["bottom"] <= 779 and lay["jamMeta"] and lay["jamMeta"]["bottom"] <= 774
           and lay["docW"] == lay["winW"] and "입출구 분산 안내가 적용된 대체 주차장입니다" in lay["badge"], lay)
        ok("무회귀) 카드 문구 유지(지금 안내·기본 추천·원래 추천으로·일행에게 공유하기)",
           "지금 안내" in lay["metaText"] and "원래 추천으로" in lay["metaText"] and "일행에게 공유하기" in lay["metaText"],
           lay["metaText"])
        shot("06_ui_home_after_detour")

        errs = page.evaluate("() => window.__errs || []")
        ok("window.__errs 0건", len(errs) == 0, errs[:5])
        ok("pageerror 0건", len(page_errors) == 0, page_errors[:5])
        local_static = not args.url
        ce = [c for c in console_errors if not (local_static and ("Failed to load resource" in c or "net::ERR" in c or "SSL" in c or "CORS" in c))]
        ok("console error 0건" + (" (로컬 정적 서버 외부 리소스 제외)" if local_static else ""), len(ce) == 0, ce[:6])

        browser.close()
    if srv:
        srv.shutdown()
    passed = sum(1 for r in results if r["ok"])
    print(f"\n{passed}/{len(results)} 통과 · 스크린샷 {OUT}")
    with open(os.path.join(OUT, tag + "report.json"), "w", encoding="utf-8") as f:
        json.dump({"url": base, "results": results, "console_errors": console_errors,
                   "page_errors": page_errors, "passed": passed, "total": len(results)},
                  f, ensure_ascii=False, indent=1)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
