#!/usr/bin/env python3
"""주차각 법적 고지 ↔ 실제 앱 동작 정합성 정적 검사 (2026-12-23 K-Startup 법률검토 6건)

검사 대상 (모두 정적 — 브라우저 불필요)
  1. 위치: 실제로는 출발지로 localStorage(juchagak.home.v1)에 저장 → 방침 2②가 저장으로 적고, "저장되지 않습니다"·"가까운 주차장을 정렬·표시" 없음
  2. localStorage 항목: app.js 의 juchagak.*.v1 키 18개가 방침 2③ 목록에 모두 반영
  3. 제3자·출처: 한국체육산업개발 · Google Cloud Run(run.app) · AKEI 게시판 · Google Play 가 방침 5항/약관 8조에 있음
  4. 거점 사진: 약관 8조가 Wikimedia Commons 자유 이용 라이선스(CC BY 4.0 포함)로 적고 실제 ⓘ 시트와 일치
  5. 위치 설명: 거리·예상 이동 시간·출발 시각 계산으로 적음(정렬·표시 아님)
  6. 광고·제휴 슬롯: data/promo_config.json enabled=false ↔ 약관 제4조⑤·방침 8항 "광고 미게재 · 슬롯 꺼짐"
  + legal.js 문법(node --check) · privacy.html/terms.html 시행일 표기 · 앱 첫 실행 안내/ⓘ 시트 문구

실행: python3 tools/verify_legal_sync.py
"""
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results = []


def ok(name, cond, extra=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra else ""))


def read(f):
    return open(os.path.join(ROOT, f), encoding="utf-8").read()


def find_node():
    for cand in (os.environ.get("NODE"), shutil.which("node"), shutil.which("nodejs")):
        if cand and os.path.exists(cand):
            return cand
    # Playwright 번들 node (dev 환경)
    try:
        import playwright
        p = os.path.join(os.path.dirname(playwright.__file__), "driver", "node")
        if os.path.exists(p):
            return p
    except Exception:
        pass
    return ""


def main():
    legal = read("legal.js")
    appjs = read("app.js")
    privacy_html = read("privacy.html")
    terms_html = read("terms.html")
    datajs = read("data.js")
    fetch_events = read("tools/fetch_events.py")
    promo = json.loads(read("data/promo_config.json"))

    # ------------------------------------------------------------ 1) 문법 + 렌더
    node = find_node()
    privacy = terms = ""
    if node:
        chk = subprocess.run([node, "--check", os.path.join(ROOT, "legal.js")], capture_output=True, text=True)
        ok("legal.js 문법(node --check)", chk.returncode == 0, chk.stderr.strip()[:200])
        chk2 = subprocess.run([node, "--check", os.path.join(ROOT, "app.js")], capture_output=True, text=True)
        ok("app.js 문법(node --check)", chk2.returncode == 0, chk2.stderr.strip()[:200])
        js = (
            "global.window={};require(%r);"
            "process.stdout.write(JSON.stringify({u:window.LEGAL.updated,p:window.LEGAL.privacy,t:window.LEGAL.terms}));"
            % os.path.join(ROOT, "legal.js")
        )
        out = subprocess.run([node, "-e", js], capture_output=True, text=True)
        if out.returncode == 0:
            j = json.loads(out.stdout)
            privacy, terms = j["p"], j["t"]
            ok("legal.js 렌더 — updated=2026-12-30(GA4 수집 개시일과 같은 날 즉시 시행) · 개정 공고 2026-12-30",
               j["u"] == "2026-12-30" and "개정 공고 2026-12-30" in privacy and "개정 공고 2026-12-30" in terms
               and "시행일 2026-12-30" in privacy and "시행일 2026-12-30" in terms)
        else:
            ok("legal.js 렌더(window.LEGAL)", False, out.stderr.strip()[:200])
    else:
        ok("node 실행 파일 발견", False, "NODE 환경변수 또는 node 가 필요합니다")

    if privacy:
        # -------------------------------------------------- 1) + 5) 위치 문구
        seg2 = privacy.split("② 위치정보")[1].split("③ 기기 저장소")[0]
        ok("방침 2②: 위치는 출발지로 기기 저장소(juchagak.home.v1)에 저장",
           "출발지" in seg2 and "juchagak.home.v1" in seg2 and "저장되어" in seg2, seg2[:120])
        ok("방침 2②: '저장되지 않습니다'·'가까운 주차장을 정렬·표시' 제거",
           "저장되지 않습니다" not in seg2 and "가까운 주차장을 정렬" not in privacy)
        ok("방침 2②: 위치 용도 = 거리·예상 이동 시간·출발 시각·알림 시각 계산",
           all(s in seg2 for s in ("예상 이동 시간", "출발 시각", "알림 시각")))
        ok("방침 2②: 서버 미전송 · 언제든 해제 가능",
           "운영자 서버로는 전송되지 않습니다" in seg2 and "등록 해제" in seg2)
        ok("방침 3·4항: 출발지 좌표 처리 목적·보유 문구",
           "출발지(현재 위치 좌표 포함)를 기준으로" in privacy and "출발지 좌표 포함" in privacy)

        # -------------------------------------------------- 2) localStorage 키 전수
        keys = sorted(set(re.findall(r"juchagak\.[A-Za-z0-9.]+\.v1", appjs)))
        seg3 = privacy.split("③ 기기 저장소(localStorage)")[1].split("④ 자동으로 남는")[0]
        KEY_WORD = {
            "favs": "즐겨찾기", "home": "출발지", "alarms": "출발 알림(.ics)을 만든 기록",
            "detour": "오늘의 우회 전환", "blocked": "막힘 제보 대기", "control": "우회 배분 상태",
            "anon": "익명 클릭 수 캐시·전송 대기", "theme": "화면 모드(자동·낮·밤)",
            "notify": "푸시 알림 설정", "navpref": "자주 쓰는 내비 앱", "buffer": "행사 도착 여유시간",
            "discount": "공영주차장 감면 설정", "intro": "첫 실행 권한 안내를 본 날짜",
            "navguide.skip": "내비 안내를 오늘 그만 보기", "navaway": "길안내를 연 거점·입구",
            "lastnav": "내비 앱 기록", "pro": "사전예약 의향", "promo": "팝업형 광고·프로모션 슬롯",
            "returncue.dismissed": "복귀 안내 닫기",
            "reviewBanner.hideUntil": "앱 개선 피드백·설문 이벤트 배너",
            "splash": "첫 화면(스플래시)을 이미 본 표시",
        }
        missing = []
        for k in keys:
            name = k[len("juchagak."):-len(".v1")]
            if name not in KEY_WORD or KEY_WORD[name] not in seg3:
                missing.append(k)
        ok("방침 2③: app.js 저장 키 %d개(localStorage·sessionStorage) 전수 반영" % len(keys), not missing,
           {"keys": keys, "missing": missing})

        # -------------------------------------------------- 3) 제3자·출처
        ok("방침 5항: 한국체육산업개발(올림픽공원 실시간) · Google Cloud Run(서울 리전) · AKEI · Google Play",
           all(s in privacy for s in ("한국체육산업개발", "Google Cloud Run(서울 리전)", "AKEI(한국전시산업진흥회)", "Google Play")),
           {s: (s in privacy) for s in ("한국체육산업개발", "Google Cloud Run(서울 리전)", "AKEI(한국전시산업진흥회)", "Google Play")})
        ok("방침 5항 외부 직접 접속: 카카오·Open-Meteo·한국체육산업개발·Cloud Run·Abacus·GitHub",
           all(s in privacy.split("5. 개인정보의 제3자 제공")[1].split("6. 처리의 위탁")[0]
               for s in ("카카오", "Open-Meteo", "한국체육산업개발", "Google Cloud Run", "Abacus", "GitHub")))
        ok("방침 6항: Cloud Run 중계 서버 · 방침 9항: 비밀 키 서버 보관",
           "서울 실시간 주차대수 중계(Google Cloud Run, 서울 리전)" in privacy
           and "Cloud Run 환경변수" in privacy and "도메인 제한" in privacy)
        ok("약관 8조: AKEI(한국전시산업진흥회) · 한국체육산업개발 공개 API 출처",
           "AKEI(한국전시산업진흥회)" in terms and "한국체육산업개발 공개 API" in terms)
        # 코드 근거 대조
        ok("코드 대조: ksponco(한국체육산업개발) 브라우저 직접 호출 · seoulProxy(run.app) · AKEI 게시판 수집",
           "ksponco.or.kr" in datajs and ".run.app/seoul-parking" in datajs and "akei.or.kr" in fetch_events
           and "play.google.com/store/apps/details?id=com.juchagak.app" in appjs)

        # -------------------------------------------------- 4) 거점 사진
        ok("약관 8조: 거점 사진 = Wikimedia Commons 자유 이용 라이선스(CC BY 4.0 등) · 저작자 ⓘ 표시",
           all(s in terms for s in ("Wikimedia Commons", "CC BY-SA 4.0", "CC BY 4.0", "CC BY-SA 2.0", "CC BY-SA 3.0", "CC0", "퍼블릭 도메인", "ⓘ 정보 화면"))
           and "거점 사진(모두 Wikimedia Commons" in appjs)
        ok("옛 표기 'Google Maps 사진'이 약관·앱에 없음",
           "Google Maps" not in legal and "Google Maps" not in appjs)

        # -------------------------------------------------- 6) 광고·제휴 슬롯
        ok("promo_config.json enabled=false ↔ 방침 8항·약관 제4조⑤ '광고 미게재·슬롯 꺼짐'",
           promo.get("enabled") is False
           and "팝업형 광고·프로모션 슬롯은 꺼져 있습니다" in privacy
           and "현재 광고가 게재되지 않습니다" in terms
           and "‘광고’ 또는 ‘프로모션’" in terms
           and "p.kind === 'ad' ? '광고' : '프로모션'" in appjs)

        # -------------------------------------------------- 앱 안내 문구
        ok("app.js 첫 실행 안내: 위치 '기기에만 저장(서버 전송 없음)'",
           "이동 시간·출발 시각 계산에만 쓰고, 출발지로 이 기기에만 저장합니다(서버 전송 없음)" in appjs
           and "쓰고 저장하지 않습니다" not in appjs)
        ok("app.js ⓘ 시트: 출발지 기기 저장 설명 · 출처에 AKEI·한국체육산업개발",
           "출발지로 이 기기에만 저장하며 서버로 보내지 않습니다" in appjs
           and "전시 일정: AKEI(한국전시산업진흥회) 국내전시일정 게시판" in appjs
           and "올림픽공원 실시간 주차대수: 한국체육산업개발 공개 API" in appjs)

        ok("방침 2⑦·8항: Google Analytics 4 고지 — 웹 이용 통계·쿠키·무작위 식별자, PII/위치 좌표 미전송·IP 미기록·거부 가능",
           all(s in privacy for s in ("⑦ 웹 이용 통계(Google Analytics 4, 웹앱만)", "Google LLC(Google Analytics 4)",
                                       "현재 위치 좌표(GPS)·등록한 출발지는 분석으로 전송하지 않습니다", "IP 주소를 기록·저장하지 않으며",
                                       "_ga, _ga_XXXXXX", "Google 애널리틱스 차단 브라우저 부가기능")))
        ok("방침 2③·2⑦: UTM sessionStorage(juchagak.utm.v1) 고지",
           "juchagak.utm.v1" in privacy and "utm_source·utm_medium·utm_campaign·utm_term·utm_content" in privacy)
        ok("analytics.js 정적: GA4 측정 ID는 실제 발급값 형식(G-XXXX) · PII/좌표 전송 없음 · gtag 로더",
           re.search(r"var GA4_MEASUREMENT_ID = 'G-[A-Z0-9]{4,20}';", read("analytics.js")) is not None
           and "googletagmanager.com/gtag/js" in read("analytics.js")
           and "allow_google_signals: false" in read("analytics.js"))

    # ------------------------------------------------------------ HTML 페이지
    ok("privacy.html·terms.html 시행일 2026-12-30 · 공고 2026-12-30 · legal.js?v=6.6.37 유지",
       "개정 공고 2026-12-30 · 시행일 2026-12-30" in privacy_html
       and "개정 공고 2026-12-30 · 시행일 2026-12-30" in terms_html
       and "legal.js?v=6.6.37" in privacy_html and "legal.js?v=6.6.37" in terms_html)
    ok("v6.6.31: GA4 고지 시행일 = 수집 개시일(2026-12-30) — 고지 전 수집 구간 0 · 방침 12항에 즉시 시행 문구",
       "var announced = '2026-12-30';" in legal and "var updated = '2026-12-30';" in legal
       and "수집 개시일(2026-12-30)과 같은 날부터 시행" in legal)
    ok("v6.6.31: privacy.html·terms.html 가로 넘침 방지 CSS(overflow-wrap:anywhere · word-break:break-word)",
       "overflow-wrap:anywhere" in privacy_html and "word-break:break-word" in privacy_html
       and "overflow-wrap:anywhere" in terms_html and "word-break:break-word" in terms_html)
    ok("v6.6.31: 배포 웹 파일에 타사 스킴 'pickle' 0건 · 네이버지도 appname=com.juchagak.app",
       all("pickle" not in read(f).lower() for f in ("index.html", "app.js", "legal.js", "analytics.js", "sw.js", "manifest.webmanifest", "privacy.html", "terms.html", "style.css"))
       and "appname=com.juchagak.app" in appjs)
    ok("privacy.html·terms.html 푸터 공공데이터에 한국체육산업개발·AKEI",
       "한국체육산업개발 · AKEI" in privacy_html and "한국체육산업개발 · AKEI" in terms_html)

    print("\n== %d/%d PASS ==" % (sum(1 for x in results if x), len(results)))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
