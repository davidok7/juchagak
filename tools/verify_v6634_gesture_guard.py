#!/usr/bin/env python3
"""주차각 v6.6.34 검증 — 홈 가드는 '진짜 사용자 제스처' 안에서만 (Chromium History Manipulation Intervention 대응)

배경: Bubblewrap TWA(Play 앱 60604)는 Chrome 이 뒤로가기를 처리합니다. Chromium 의 History Manipulation
Intervention 은 user activation 없이 pushState 로 쌓은 same-document 항목을 뒤로가기에서 통째로 건너뛰어
TWA 를 곧바로 닫습니다(부팅·타이머·자동 안내 모달의 pushState 가 원인). v6.6.34 는
  · 홈 가드(pushHomeGuard)를 pointerup·touchend·click·keydown(신뢰된 진짜 제스처) 안에서만 장전
  · 2.5초 종료 창 마감 타이머(maybeRearmHomeGuard)는 pushState 를 하지 않고 다음 제스처를 기다림
  · back/forward(popstate 로 state 항목 복귀) 뒤에는 새 제스처 전까지 쌓지 않음
  · 제스처 없이 자동으로 열리는 오버레이(첫 실행 안내 700ms 타이머)는 히스토리 칸을 쌓지 않음(nohist)
  · EXIT_TOAST_MSG / EXIT_WINDOW_MS=2500 · 1회 토스트 · 2.5초 안 2회째 종료 · 오버레이 닫기 그대로

확인 항목
  [G1] 첫 실행 안내(700ms 타이머) 자동 표시 — 제스처 없이 pushState 0 · overlay 기록은 nohist
  [G2] 부팅 + 자동 안내 + 2.6초 팝업 타이머까지 — 제스처 없는 pushState 총 0
  [G3] 안내 '나중에' 클릭 → 모달 닫힘(history.back 없음) · 닫은 제스처로 가드 장전 · 이어서 뒤로가기 → 토스트
  [G4] 합성 .click()(신뢰되지 않은 이벤트) → pushState 0 · nohist 시트 열림 · 진짜 닫기 클릭 → 가드 장전
  [G5] 키보드 제스처(keydown) → 가드 장전
  [G6] 터치 → 가드 장전 → 뒤로가기 1회 토스트 → 2.5초 만료(타이머 pushState 0) → 다음 터치로 재장전 → 다시 토스트
  [G7] 외부 페이지 → 앱 → 터치 → 뒤로 1회 토스트 → 2.5초 안 2회째 → 이전 페이지로 이탈
실행: python3 tools/verify_v6634_gesture_guard.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_v6633_double_back as V  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

V.DOWN = os.path.join(V.WS, "downloads", "juchagak_v6634_gesture_guard")
os.makedirs(V.DOWN, exist_ok=True)
TOAST = V.TOAST_MSG
results = V.results


def ok(name, cond, extra=""):
    results.append({"ok": bool(cond), "name": name})
    print(("PASS " if cond else "FAIL ") + name + (("  — " + json.dumps(extra, ensure_ascii=False)) if extra else ""), flush=True)


def overlay_detail(page):
    return page.evaluate("() => (typeof overlayStack !== 'undefined' ? overlayStack : []).map((x) => ({key: x.key, nohist: !!x.nohist}))")


def ctx_no_intro(browser):
    """첫 실행 안내(localStorage juchagak.intro.v1)를 막지 않는 컨텍스트."""
    saved = V.INIT_JS
    V.INIT_JS = saved.replace("localStorage.setItem('juchagak.intro.v1', '2026-12-20');", "/* intro not suppressed (v6.6.34 test) */")
    try:
        return V.make_ctx(browser, width=390, height=844)
    finally:
        V.INIT_JS = saved


def main():
    httpd = V.serve(ROOT)
    base = f"http://127.0.0.1:{V.PORT}/"
    ext = f"http://127.0.0.1:{V.PORT}{V.EXTERNAL_PATH}"
    with sync_playwright() as p:
        env = {**os.environ}
        sysroot = "/workspace/.libs/sysroot/usr/lib/x86_64-linux-gnu"
        if os.path.isdir(sysroot):
            env["LD_LIBRARY_PATH"] = sysroot
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"], env=env)

        # ---------- G1~G3: 첫 실행 안내(700ms 타이머, 제스처 0) ----------
        ctx, logs = ctx_no_intro(browser)
        page = ctx.new_page(); V.wire(page, logs)
        page.goto(base, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=25000)
        page.wait_for_timeout(1400)
        s1 = V.snap(page)
        od = overlay_detail(page)
        ok("[G1] 첫 실행 안내가 제스처 없이 자동으로 열림(모달 표시 · overlay 기록 1칸 nohist)",
           s1["modal"] is True and s1["overlayLen"] == 1 and len(od) == 1 and od[0]["key"] == "modal" and od[0]["nohist"] is True,
           {"modal": s1["modal"], "overlay": od})
        ok("[G1] 자동 안내를 여는 동안 pushState 0 (히스토리 칸 안 쌓음 · hg≠overlay)",
           s1["psN"] == 0 and s1["hg"] != "overlay", {"psN": s1["psN"], "hg": s1["hg"], "ps": s1["psLog"]})
        page.wait_for_timeout(2200)   # 부팅 후 약 3.6초 — 2.6초 팝업 타이머 구간까지
        s2 = V.snap(page)
        ok("[G2] 부팅 + 자동 안내 + 2.6초 타이머까지 제스처 없는 pushState 총 0 · 가드 없음",
           s2["psN"] == 0 and s2["hg"] != "guard" and s2["hg"] != "overlay" and s2["modal"] is True,
           {"psN": s2["psN"], "hg": s2["hg"], "modal": s2["modal"]})
        page.screenshot(path=os.path.join(V.DOWN, "g1_auto_intro_no_history.png"))
        page.click('[data-mact="intro-later"]')
        page.wait_for_timeout(450)
        s3 = V.snap(page)
        od3 = overlay_detail(page)
        ok("[G3] 안내 '나중에' 클릭 → 모달 닫힘 · overlay 기록 0 · 닫은 제스처로 홈 가드 장전(hg=guard · pushState 1회)",
           s3["modal"] is False and s3["overlayLen"] == 0 and len(od3) == 0 and s3["hg"] == "guard" and s3["psN"] == 1,
           {"modal": s3["modal"], "hg": s3["hg"], "psN": s3["psN"], "ps": s3["psLog"]})
        V.back(page); page.wait_for_timeout(450)
        s4 = V.snap(page)
        ok("[G3] 이어서 뒤로가기 1회 → 토스트 「뒤로가기를 한 번 더 누르면 종료됩니다」 · 홈 유지",
           s4["toast"] == TOAST and s4["toastOn"] is True and s4["route"] == "home" and s4["exitReleased"] is True,
           {"toast": s4["toast"], "route": s4["route"], "exitReleased": s4["exitReleased"]})
        ok("[G3] 콘솔 오류·페이지 예외 0", not logs["pageerror"] and not logs["console"],
           {"pageerror": logs["pageerror"][:2], "console": logs["console"][:2]})
        ctx.close()

        # ---------- G4: 합성 .click()(신뢰되지 않은 이벤트) → pushState 0 · nohist 시트 ----------
        ctx, logs = V.make_ctx(browser, width=390, height=844)
        page = V.boot_page(ctx, base, logs)
        s0 = V.snap(page)
        ok("[G4] 부팅 직후(제스처 0) — 가드 없음 · pushState 0", s0["hg"] != "guard" and s0["psN"] == 0,
           {"hg": s0["hg"], "psN": s0["psN"]})
        page.evaluate("() => { document.querySelector('#infoBtn').click(); }")   # 합성 클릭 = user activation 없음
        page.wait_for_timeout(450)
        s1 = V.snap(page)
        od = overlay_detail(page)
        ok("[G4] 합성 .click() → 정보 시트 열림 · pushState 0 · nohist 기록(hg≠overlay)",
           s1["sheetOpen"] is True and s1["overlayLen"] == 1 and s1["psN"] == 0 and s1["hg"] != "overlay"
           and len(od) == 1 and od[0]["nohist"] is True,
           {"sheet": s1["sheetOpen"], "psN": s1["psN"], "hg": s1["hg"], "overlay": od})
        page.click('#sheetWrap .x')   # 진짜 클릭으로 닫기
        page.wait_for_timeout(450)
        s2 = V.snap(page)
        ok("[G4] 시트를 진짜 클릭으로 닫음 → 시트 닫힘 · history.back 없음 · 닫은 제스처로 가드 장전(hg=guard · pushState 1회)",
           s2["sheetOpen"] is False and s2["overlayLen"] == 0 and s2["hg"] == "guard" and s2["psN"] == 1 and s2["route"] == "home",
           {"sheet": s2["sheetOpen"], "hg": s2["hg"], "psN": s2["psN"], "ps": s2["psLog"]})
        ok("[G4] 콘솔 오류·페이지 예외 0", not logs["pageerror"] and not logs["console"],
           {"pageerror": logs["pageerror"][:2], "console": logs["console"][:2]})
        ctx.close()

        # ---------- G5: 키보드 제스처(keydown) ----------
        ctx, logs = V.make_ctx(browser, width=390, height=844)
        page = V.boot_page(ctx, base, logs)
        s0 = V.snap(page)
        page.keyboard.press("Tab")
        page.wait_for_timeout(300)
        s1 = V.snap(page)
        ok("[G5] 키보드 제스처(keydown, 신뢰된 이벤트) → 홈 가드 장전(hg=guard · pushState 1회)",
           s0["hg"] != "guard" and s1["hg"] == "guard" and s1["psN"] == 1, {"hg0": s0["hg"], "hg1": s1["hg"], "psN": s1["psN"]})
        ctx.close()

        # ---------- G6: 터치 → 가드 → 토스트 → 2.5초 만료(타이머 pushState 0) → 다음 터치 재장전 → 토스트 ----------
        ctx, logs = V.make_ctx(browser, width=390, height=844)
        page = V.boot_page(ctx, base, logs)
        V.tap_neutral(page)
        s1 = V.snap(page)
        ok("[G6] 터치(pointerup) → 홈 가드 장전(hg=guard · i=1 · pushState 1회)", s1["hg"] == "guard" and s1["hi"] == 1 and s1["psN"] == 1,
           {"hg": s1["hg"], "hi": s1["hi"], "psN": s1["psN"]})
        V.back(page); page.wait_for_timeout(420)
        s2 = V.snap(page)
        ok("[G6] 뒤로가기 1회 → 토스트 · 홈 유지 · exitReleased · 기준 칸 i=0",
           s2["toast"] == TOAST and s2["toastOn"] is True and s2["route"] == "home" and s2["hash"] == "#/home"
           and s2["exitReleased"] is True and s2["hi"] == 0, {"toast": s2["toast"], "hi": s2["hi"]})
        page.screenshot(path=os.path.join(V.DOWN, "g6_exit_toast_390x844.png"))
        page.wait_for_timeout(2700)
        s3 = V.snap(page)
        ok("[G6] 2.5초 만료 → 타이머는 pushState 하지 않음(psN 그대로 1 · hg≠guard · i=0 · exitReleased=false · 토스트 사라짐)",
           s3["psN"] == 1 and s3["hg"] != "guard" and s3["hi"] == 0 and s3["exitReleased"] is False and s3["toast"] is None,
           {"psN": s3["psN"], "hg": s3["hg"], "hi": s3["hi"], "exitReleased": s3["exitReleased"]})
        V.tap_neutral(page)
        s4 = V.snap(page)
        ok("[G6] 만료 뒤 다음 터치(제스처) → 가드 재장전(hg=guard · psN 2)", s4["hg"] == "guard" and s4["psN"] == 2,
           {"hg": s4["hg"], "hi": s4["hi"], "psN": s4["psN"]})
        V.back(page); page.wait_for_timeout(420)
        s5 = V.snap(page)
        ok("[G6] 재장전 뒤 뒤로가기 1회 → 토스트 재등장 · 홈 유지", s5["toast"] == TOAST and s5["route"] == "home" and s5["exitReleased"] is True,
           {"toast": s5["toast"], "route": s5["route"]})
        ok("[G6] 콘솔 오류·페이지 예외 0", not logs["pageerror"] and not logs["console"],
           {"pageerror": logs["pageerror"][:2], "console": logs["console"][:2]})
        ctx.close()

        # ---------- G7: 외부 페이지 → 앱 → 터치 → 뒤로 1회 토스트 → 2.5초 안 2회째 → 이탈 ----------
        ctx, logs = V.make_ctx(browser, width=390, height=844)
        page = ctx.new_page(); V.wire(page, logs)
        page.goto(ext, wait_until="load", timeout=30000)
        page.goto(base, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => typeof state !== 'undefined' && state.booted", timeout=25000)
        page.wait_for_timeout(1200)
        sg0 = V.snap(page)
        V.tap_neutral(page)
        sg1 = V.snap(page)
        V.back(page); page.wait_for_timeout(300)
        sg2 = V.snap(page)
        page.evaluate("() => { setTimeout(() => history.back(), 0); }")
        page.wait_for_timeout(900)
        ok("[G7] 외부 페이지 → 앱(부팅 가드 없음) → 터치로 가드 장전 → 뒤로 1회 토스트 → 2회째(2.5초 안) 이전 페이지로 이탈",
           sg0["hg"] != "guard" and sg1["hg"] == "guard" and sg2["toast"] == TOAST and sg2["exitReleased"] is True
           and page.url.endswith(V.EXTERNAL_PATH),
           {"hg0": sg0["hg"], "hg1": sg1["hg"], "toast": sg2["toast"], "url": page.url})
        ctx.close()
        browser.close()
    httpd.shutdown()
    fail = [r for r in results if not r["ok"]]
    print(f"\n=== v6.6.34 GESTURE GUARD LOCAL: {len(results) - len(fail)}/{len(results)} PASS ===")
    json.dump({"results": results}, open(os.path.join(V.DOWN, "report_local.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
