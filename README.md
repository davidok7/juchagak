# 주차각 v6.6.39 — 홈 「내비 바로 연결」 3단 입체 위계 + 우회 모달 '지도에서 보기'

서울·경기·부산 **8개 거점**의 주차 혼잡을 신호등 하나로 알려주고, **실제 도로·공원 위 지도**에서
입구 → 주차장 → 행사장 동선을 확인한 뒤 **원탭 길안내**로 이어지는 모바일 앱 화면.

- 라이브: https://davidok7.github.io/juchagak/
- 미니앱 ID: `e78720c8-de0b-449b-88a3-68e4546c240d`
- `davidok7/olpark-go`(검은망고 입점 진행 중)는 읽기만 했고 한 줄도 수정하지 않았습니다.

## v6.6.39에서 바뀐 것 — 홈 내비 3단 입체 위계 + 우회 모달 → 주차지도 강조 (2027-01-02)

사용자가 올린 홈 스크린샷의 **「내비 바로 연결」 패널과 티맵·네이버지도·카카오내비 3버튼**이 모두 같은 어두운 톤 + 얇은 1px 테두리뿐이라 납작하고 눌러지는 버튼으로 읽히지 않던 문제를 **절제된 3단 명도 위계(바탕 → 패널 → 버튼)**로 고쳤습니다. 우회 버튼(`우회 입구 · 주차장 찾기 ›`)은 손대지 않았습니다.
같은 날 추가 요청으로 **우회 전환 모달의 「다른 입출구 · 주차장」 카드를 누르면**(`지도에서 보기 ›`) 모달을 닫고 **주차지도 탭에서 그 대체 입구·주차장을 중심으로 당겨 강조**하도록 했고, 모달 안 내비 3버튼도 홈과 같은 패널+버튼 스타일로 맞췄습니다.

| 항목 | 내용 |
|---|---|
| ① 홈 3단 위계(밤) | 바탕 `#0E1621`(L* 7.0) → 카드 `#161F2B`(11.4) → **패널 `#223546→#1C2E3D`**(21.3→18.1 · 테두리 `rgba(95,227,212,.18)` · 은은한 윗면 하이라이트·아래 그림자) → **버튼 `#34495A`**(30.0 · 글자 `#F2F7FB` · 대비 8.67:1 · 윗면 하이라이트 `rgba(255,255,255,.16)` + 아래 그림자 `0 2px 5px`) — 이전엔 패널 13.2~9.2 · 버튼 11.4 로 한 덩어리 |
| ② 누름 피드백 | 버튼 `:active` → `transform:scale(.98)` · 배경 `#2A3C4C`(밤) / `#F1F7FA`(낮) · 눌린 그림자로 바뀜 (실측 scale 0.980 → 손 떼면 1.000 복귀) |
| ③ 브랜드 배지 | 밤 테마에서 티맵 빨강만 `#F62B42` 로 한 단계 밝게 · 셋 다 얇은 윤곽 링(`inset 0 0 0 1px rgba(255,255,255,.20)`) · 기본(pref) 민트 테두리 유지 |
| ④ 홈 3단 위계(낮) | 카드 `#fff` → **패널 `#E7F1F5→#DFEBF0`**(옅은 서늘한 트레이 · L* 95.4→92.3) → **흰 버튼** `#fff` + 테두리 `#C9DBE3` + 그림자 · 민트 글자 `#056B64`(AA 5.3:1↑) |
| ⑤ 그레이스케일 | 390×844 실측(0~255) 밤 **카드 29.0 → 패널 42.5 → 버튼 69.0**(단차 각 ≥ 8) · 낮 **패널 230 → 카드 253 / 버튼 255** · 흑백 캡처 `downloads/juchagak_v6639_navi_ui/after_{dark,light}_grayscale.png` |
| ⑥ 우회 모달 카드 | 「다른 입출구 · 주차장」 이 `button.dtTo.dtToBtn[data-mact=detour-map][data-pin]` 으로 누를 수 있음 + 오른쪽 아래 '지도에서 보기 ›' 큐 · 대체 안내에 맞춘 청록 패널(밤 `#1E3A3F→#193133` · 낮 `#E3F4F0→#DAEFEA`) · 지도에 없는 주변 공영 주차장(pub) 후보는 큐 없이 기존 div 유지 |
| ⑦ 모달 내비 3버튼 | `.dtNav` 패널로 감싸 홈과 같은 3단 위계(밤 모달 28 → 패널 49 → 버튼 69 그레이스케일 실측 · 버튼 `#34495A`·글자 `#F2F7FB`) · 모달 높이 583→629px(390×844 한 화면에 그대로, 스크롤 0) |
| ⑧ 지도에서 보기 | 탭 → 모달 닫힘 → `#/map` · `state.mapPin`=그 핀(입구→`gateId`·`gateLabel` · 우회→같은 자리 공식 주차장 핀 80m 규칙 `alt0→s3`, 없으면 `altN`) · `mapFilter='all'` · SVG 지도는 `map.js mapPinView()` 가 상단 컨트롤·하단 카드 사이 가운데로 그 핀을 당겨 표시(기본 1.96 → 2.80배) · 카카오맵 SDK 모드에서는 `KM.centerPin()` 이 그 핀을 가운데로 옮기고(한 단계 당김) 화면 밖 오버레이 노드에도 `on` 클래스를 유지 · 고른 핀은 진한 민트 칩+흰 글씨(`.mp.mpS.on` · 카카오 `.kpn.on`) · 핀 카드에 입구 이름·안내 문구·내비 3버튼 · 이미 지도 위면 화면 전환 없이 필터·카드·강조 갱신 · 뒤로가기 → 홈 복귀 |
| ⑨ 무변경 | 우회 버튼(`.jamBig` 그라데이션·높이·문구) · 홈 문구·구조·첫 화면(스크롤 0) · 스플래시 v6.6.38 · GA4 · 기존 화면 |
| 버전·캐시 | v6.6.39 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.39`) · `map.js?v=6.6.39` · `sw.js` `juchagak-6.6.39` · manifest 6.6.39 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.39` |
| 시험 | `tools/verify_v6639_navi_ui.py` 로컬 **55/55** (정적 13 · 홈 밤 10·낮 9 · 우회 모달·지도 강조 밤 11·낮 10 · 8거점 핀 해석 2) · `LD_LIBRARY_PATH=… verify_v6635_splash` **31/31** · `verify_v6631_patch` **19/19** · `verify_v6632_home_v3` **61/61** · `verify_v6633_double_back` **73/73** · `verify_v6634_gesture_guard` **18/18** · `verify_v6630_analytics` **40/40** · `verify_legal_sync` **27/27** · owner QA `check_owner_rules.py --scope webapp` blocker **0** |
| 실배포 | `verify_v6639_navi_ui.py --live` **42/42 PASS** — v6.6.39 · `app.js?v=6.6.39`·`map.js?v=6.6.39`·`kakaomap.js?v=6.6.39` · 밤 실측 페이지 18.5 → 카드 28.0 → 패널 42.5 → 버튼 69.0 · 낮 패널 230 → 카드 253 / 버튼 255 · 우회 모달 밤 28 → 49 → 69 · 카카오맵 SDK 실지도에서 남4문 핀 `.mp.kpn.kbA.on` 초점(392~407px)·핀 카드 '남4문' · 8거점 핀 해석 통과 · 캡처 `live_{dark,light}_navi.png` · `live_{dark,light}_full.png` · `live_dark_detour_modal.png` · `live_{dark,light}_detour_map_gate.png`(+grayscale) · 코드 `bd1ad5d`·`aa8081b` |
| 캡처 | `downloads/juchagak_v6639_navi_ui/` — `before_{dark,light}_{full,navi,grayscale}.png` · `after_{dark,light}_{full,navi,grayscale}.png` · `after_{dark,light}_detour_modal.png`(+grayscale) · `after_{dark,light}_detour_map_gate.png`(+grayscale) · `after_{dark,light}_detour_map_alt.png`(+grayscale) · `after_dark_detour_modal_gate.png` |

## v6.6.38에서 바뀐 것 — 스플래시 여유 타이밍 + 뿌연 웜 옐로우 아우라 (2027-01-02)

스플래시 받침 ㄱ(`gBot`)의 좌 → 우 전진 진입·브레이크·반동·광택·텍스트 타이밍을 눈으로 따라가기 좋게 **여유롭게 재조정**하고, 사용자 시각 디렉팅에 따라 **정차 순간(`0.75s~`)의 반짝임을 민트 링 대신 뿌연 웜 옐로우 아우라(치링—)**로 바꿨습니다. 받침 ㄱ은 `0.30s`에 화면 바깥 왼쪽에서 출발해 `0.45s` 감속 주차 커브로 `0.75s` 제자리에 들어오고, `0.75~1.03s` 오른쪽 브레이크 쏠림(+6°)과 서스펜션 1회 반동 뒤 정차합니다. 그 순간부터 `0.75~1.45s`까지 받침 ㄱ 뒤 배경에 `radialGradient` 웜 옐로우 아우라(`#FFE58F`→`#FFD454`, 피크 opacity 0.68)가 뿌옇게 퍼졌다가 잦아들고, 하드했던 대각선 섬광은 은은한 웜 화이트 광택(opacity 0.55)으로 줄였습니다. 민트 ㄱ 본체는 그대로 또렷하고 주변 배경만 노랗게 물듭니다. 좌→우 방향·`SPLASH_HOLD_MS = 2200`·행사일 카드 '외 N건'·전체 행사 모달(v6.6.36~37)·reduced-motion 정적 로고는 그대로입니다. AAB(60604)는 올리지 않았습니다(TWA가 라이브 웹을 그대로 읽음).

| 항목 | 내용 |
|---|---|
| ① 받침 ㄱ 여유 진입 | `gBotIn .45s cubic-bezier(.22,.61,.36,1) .3s both` — `translateX(calc(-62vw * 12)) skewX(-8deg) scaleX(1.14)` (왼쪽 바깥 출발) → 0.75s 제자리. 실측: 0.30s gBot 오른쪽 끝 −20.1px(화면 왼쪽 바깥·skewX −8°·scaleX 1.14) → 0.38s 46.7~83.8px(로고 왼쪽 154px 보다 왼쪽·화면 안·skewX −4.4°) → 0.48s 126.1~160.7px(제자리 왼쪽 49px·진입 중) → 0.52s 143.4~177.5px(제자리 왼쪽 32px) |
| ② 주차 브레이크 '찍' | `gBotBrake .28s cubic-bezier(.3,.6,.35,1) .75s forwards` — 25%(0.82s) `translateX(28%) skewX(6deg) scaleX(.93)` 오른쪽 쏠림(실측 +115.92 사용자단위·skewX +6°) → 58%(0.91s) `translateX(-8%) skewX(-2.5deg) scaleX(1.04)` 서스펜션 반동 → 100%(1.03s) 정차 |
| ③ 카드 반동 | `splashMarkKick .42s cubic-bezier(.25,.6,.35,1) .75s` — 0.82s `scale(1.032) translateX(+1.44px)` 오른쪽 먼저 → 반동 → 정지. **민트 box-shadow 링 제거**, 1px 웜 림 `rgba(255,240,200,.20)`만 |
| ④ 뿌연 웜 옐로우 아우라(치링—) | `<clipPath id="splashCardClip">` 안, 받침 ㄱ **뒤 배경**에 `radialGradient id="splashAuraGrad"`(`#FFE58F` .95 → `#FFD454` .62/.18/0) · `circle.gBotAura`(cx 471 cy 705 r 430) · `gBotAuraPulse .70s cubic-bezier(.16,.68,.32,1) .75s both` — opacity `0 → .68(20%) → .42(55%) → 0`, scale `.70 → 1.12`. 실측 0.82s opacity 0.616 / 0.86s **0.671** / 0.92s **0.569** / 1.55s 0 · 웜 옐로우 픽셀(R−B≥15·R≥40) 820ms 4267 · 860ms 4205 · 920ms 3792 · 380/480/1550ms 0 |
| ⑤ 부드러운 광택 | `gBotSheenShow/Sweep .38s .75s` — 하드 화이트(.95) → 웜 화이트 `#FFF3C4` stop-opacity `.55`, show opacity `0→.55→.42→0`(실측 0.86s 0.506 · 0.92s 0.473) · 스위프 `translateX(700→1380)` 그대로 |
| ⑥ 웜 글로우 | `gBotGlow .70s ease-out .75s both` — 민트 drop-shadow → `drop-shadow(0 0 10px rgba(255,229,143,.75)) drop-shadow(0 0 28px rgba(255,212,84,.45))` (실측 0.86s `rgba(255, 229, 143, 0.624)` · 0.92s `0.745`), 1.55s 꺼짐 |
| ⑦ 텍스트 | `.splashName` 지연 `0.98s` · `.splashSlogan` 지연 `1.12s` → 약 `1.47~1.50s` 완성 → `SPLASH_HOLD_MS = 2200`까지 약 0.70초 정지 감상 + 0.25s 페이드아웃(총 약 2.45초, 실측 outAt−t0 2200ms / goneAt−t0 2480ms) |
| ⑧ 무변경 | 좌→우 진입 방향 · `SPLASH_HOLD_MS = 2200` · `SPLASH_OUT_MS = 250` · `SPLASH_SKIP_MS = 120` · reduced-motion 정적 로고(아우라·광택 opacity 0) · 행사일 카드 '외 N건' → 오늘 행사 전체 모달 · 같은 세션 재방문 숨김 · v6.6.34 제스처 가드 |
| 버전·캐시 | v6.6.38 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.38`) · `sw.js` `juchagak-6.6.38` · manifest 6.6.38 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.38` |
| 시험 | `tools/verify_v6635_splash.py` 로컬 **31/31** (정적 12 · 자동 종료 outAt−t0 2200ms / goneAt−t0 2480ms · 탭→제거 192ms · reduced-motion 2231ms · 기하 0.30s/0.38s/0.48s/0.52s/0.82s/0.86s/0.92s/1.55s · 캡처 6장 · 아우라 픽셀 · 행사 모달 6건) · `verify_v6631_patch` **19/19**(스플래시 사라짐 2509ms) · `verify_v6632_home_v3` **61/61** · `verify_v6633_double_back` **73/73** · `verify_v6634_gesture_guard` **18/18** · `verify_v6630_analytics` **40/40** · `verify_legal_sync` **27/27** · `deploy/test_app_wiring` ALL PASS · `qa/check_owner_rules.py --scope webapp` BLOCKER 0 (WARN 35) |
| 실배포 | `verify_v6635_splash.py --live` **19/19 PASS** — v6.6.38 · `app.js?v=6.6.38` · 실측 outAt−t0 2200ms / goneAt−t0 2480ms · 탭→제거 181ms · reduced-motion 2231ms · 기하 0.30s gBot 오른쪽 끝 −20.1px(화면 왼쪽 바깥·skewX −8°) → 0.38s 46.7~83.8px(로고 왼쪽 154px 보다 왼쪽·화면 안) → 0.48s 126.1~160.7px(제자리 왼쪽 49px·진입 중) → 0.52s 143.4~177.5px(제자리 왼쪽 32px) → 0.82s 오른쪽 쏠림 +115.92(+6°)·카드 +1.44px(scale 1.032, 민트 링 0) → 0.86s 광택 0.506·웜 옐로우 아우라 0.671·웜 글로우 rgba(255,229,143,0.624) → 0.92s 아우라 0.569 → 1.55s 완성 · 아우라 픽셀 820/860/920ms 4267/4205/3792 · 모달 「오늘 행사 전체 (총 6건)」 · 코드 커밋 `b976920` · 캡처 `downloads/juchagak_v6638_splash/live_splash_0480ms.png`(전진 진입 중) · `_0860ms.png`(브레이크+광택+웜 옐로우 아우라) · `_0920ms.png`(아우라 뚜렷) · `_0380ms.png` · `_0820ms.png` · `_1550ms.png`(완성) · `live_day_events_modal.png` |


서울·경기·부산 **8개 거점**의 주차 혼잡을 신호등 하나로 알려주고, **실제 도로·공원 위 지도**에서
입구 → 주차장 → 행사장 동선을 확인한 뒤 **원탭 길안내**로 이어지는 모바일 앱 화면.

- 라이브: https://davidok7.github.io/juchagak/
- 미니앱 ID: `e78720c8-de0b-449b-88a3-68e4546c240d`
- `davidok7/olpark-go`(검은망고 입점 진행 중)는 읽기만 했고 한 줄도 수정하지 않았습니다.

## v6.6.37에서 바뀐 것 — 받침 ㄱ 좌→우 전진 진입 + 2.2초 홀드 (2027-01-02)

스플래시에서 민트 받침 ㄱ(`gBot`)이 **화면 바깥 오른쪽에서 왼쪽으로 날아오던 것**을 사용자 디렉팅에 따라 **왼쪽 화면 바깥에서 오른쪽으로 전진 진입**하도록 정확히 반전했습니다. 오른쪽→왼쪽은 총알이 날아와 박히는 느낌이었고, 왼쪽→오른쪽은 차가 앞으로 주차하듯 들어오는 느낌입니다. 브레이크 '찍!' 쏠림·서스펜션 반동·카드 흔들림 방향도 진행 방향(오른쪽)에 맞췄고, 완성된 [각] 로고를 확실히 보여 주고 넘어가도록 표시 시간을 `SPLASH_HOLD_MS = 2200`(1800→2200, 페이드아웃 250ms 포함 총 약 2.45초)으로 늘렸습니다. AAB(60604)는 올리지 않았습니다(TWA가 라이브 웹을 그대로 읽음). `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·`SPLASH_OUT_MS = 250`·`SPLASH_SKIP_MS = 120`·최소 홀드 220 · 행사일 카드 '외 N건'·전체 행사 모달(v6.6.36) · v6.6.34 제스처 가드 무변경.

| 항목 | 내용 |
|---|---|
| ① 받침 ㄱ 진입 방향 | `gBotIn .24s cubic-bezier(.25,.4,.4,1) .26s` — `translateX(calc(-62vw * 12)) skewX(-8deg) scaleX(1.14)` (왼쪽 바깥 출발) → `translateX(0) skewX(0) scaleX(1)` 0.50s 제자리. 실측: 0.20s gBot 오른쪽 끝 −20.1px(뷰포트 390 왼쪽 바깥, skewX −8°) → 0.34s 80.5~116.6px(로고 박스 왼쪽 154px 보다 왼쪽·화면 안, skewX −3.2°) → 0.48s 착지(±4px), 가로 넘침 0 |
| ② 주차 브레이크 '찍' | `gBotBrake .16s cubic-bezier(.3,.6,.35,1) .50s forwards` — 25% `translateX(28%) skewX(6deg) scaleX(.93)` **오른쪽 쏠림**(실측 +115.92 사용자단위·skewX +6°) → 58% `translateX(-8%) skewX(-2.5deg) scaleX(1.04)` 서스펜션 1회 뒤로 반동 → 82% `translateX(3%) skewX(1deg) scaleX(.99)` → 100% 칼같이 정차 |
| ③ 카드 반동 | `splashMarkKick .34s .50s` — `scale(1.045) translateX(+4px)` **오른쪽 먼저** → `-2.5px` → `+1.2px` → `-.8px` → `+.4px` → 0 (실측 0.54s +4.14px·scale 1.045 + 민트 링 box-shadow) |
| ④ 광택 스위프 | `gBotSheenShow/Sweep .3s .48s` — 좌→우 `translateX(700→1380)` **그대로 유지**(진행 방향과 일치) · 0.56s opacity 1 + 민트 글로우 |
| ⑤ 홀드 2.2초 | `SPLASH_HOLD_MS = 2200` (1800→2200) · 완성 1.12s → 2.20s까지 **약 1.1초 정지 감상** · 페이드 0.25s → 총 약 2.45초(실측 outAt−t0 2200ms / goneAt−t0 2480ms) · 탭/클릭 즉시 스킵(0.12s, 실측 탭→제거 185ms) |
| ⑥ 무변경 | `gTopIn`·`gAhVIn`·`gAhHIn`·텍스트 지연 0.65s/0.77s · reduced-motion 정적 로고 ~2.2초 뒤 즉시 닫힘 · 행사일 카드 '외 N건' → 오늘 행사 전체 모달 · 같은 세션 재방문 숨김 |
| 버전·캐시 | v6.6.37 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.37`) · `sw.js` `juchagak-6.6.37` · manifest 6.6.37 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.37` |
| 시험 | `tools/verify_v6635_splash.py` 로컬 **28/28** (정적 12 · 자동 종료 outAt−t0 2200ms / goneAt−t0 2480ms · 탭→제거 185ms · reduced-motion 2230ms · 기하 0.20s 왼쪽 바깥 → 0.34s 로고 왼쪽 바깥 → 0.48s 착지 → 0.54s 오른쪽 쏠림 → 0.56s 반짝임 → 1.05s 완성 · 캡처 4장 · 행사 모달 6건) · `verify_v6631_patch` **19/19**(스플래시 사라짐 2507ms) · `verify_v6632_home_v3` **61/61** · `verify_v6633_double_back` **73/73** · `verify_v6634_gesture_guard` **18/18** · `verify_v6630_analytics` **40/40** · `verify_legal_sync` **27/27** · `deploy/test_app_wiring` ALL PASS · `qa/check_owner_rules.py --scope webapp` BLOCKER 0 (WARN 35) |
| 실배포 | `verify_v6635_splash.py --live` **16/16 PASS** — v6.6.37 · `app.js?v=6.6.37` · 실측 outAt−t0 2200ms / goneAt−t0 2481ms · 탭→제거 195ms · reduced-motion 2230ms · 기하 0.20s gBot 오른쪽 끝 −20.1px(화면 왼쪽 바깥·skewX −8°) → 0.34s 80.5~116.6px(로고 왼쪽 154px 보다 왼쪽·화면 안) → 0.48s 착지 → 0.54s 오른쪽 쏠림 +115.92(+6°)·카드 +4.14px(scale 1.045) → 0.56s 광택 opacity 1·민트 글로우 → 1.05s 완성 · 모달 「오늘 행사 전체 (총 6건)」 · 코드 커밋 `94cc92f` · 캡처 `downloads/juchagak_v6637_splash/live_splash_0340ms.png`(왼쪽 화면 바깥에서 오른쪽으로 진입) · `_0480ms.png`(착지) · `_0560ms.png`(광택 반짝임+민트 링) · `_1050ms.png`(완성) · `live_day_events_modal.png` |

## v6.6.36에서 바뀐 것 — 민트 받침 ㄱ 고속 진입·주차 브레이크·광택 반짝임 + 1.8초 홀드 + 행사일 카드 '외 N건'·전체 행사 모달 (2027-01-02)

브랜드 스플래시의 민트 받침 ㄱ(`gBot`)이 로고 박스 안에서 떨어지던 것을 **화면 바깥 오른쪽에서 0.24초 만에 쫙 날아와 '찍!' 브레이크를 밟고 차가 주차하듯 정차**하도록 바꿨습니다. 도착 직후 왼쪽으로 살짝 쏠렸다가 서스펜션처럼 1회 튕긴 뒤 제자리에 칼같이 서고, 그 충격에 카드가 흔들리며 민트 링·글로우가 번쩍이고 민트 받침 위로 대각선 광택이 한 번 쓸고 지나갑니다. 표시 시간은 `SPLASH_HOLD_MS = 1800`(페이드아웃 250ms 포함 총 약 2.05초)으로 늘려 여유 있게 감상하고, 급하면 탭 한 번(0.12초 스킵)으로 넘어갑니다. 함께, 실기기에서 헷갈리던 행사일 카드의 `+5` 를 **`외 5건`** 으로 고치고 **카드를 누르면 그날 그 거점의 모든 행사를 모달로** 보여 줍니다. AAB(60604)는 올리지 않았습니다(TWA가 라이브 웹을 그대로 읽음). `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·`SPLASH_OUT_MS = 250`·`SPLASH_SKIP_MS = 120`·최소 홀드 220 · v6.6.34 제스처 가드 · `maybeIntro` `Math.max(700, splashMs + 300)` 무변경.

| 항목 | 내용 |
|---|---|
| ① 홀드 1.8초 | `SPLASH_HOLD_MS = 1800` (1200→1800) · 페이드아웃 0.25초 → 총 약 2.05초 · 탭/클릭/키 즉시 스킵(0.12초 페이드) 그대로 |
| ② 흰 ㄱ·ㅏ | `gTopIn .24s 0s` · `gAhVIn .2s .16s` · `gAhHIn .2s .2s` — v6.6.35 그대로 |
| ③ 받침 ㄱ 화면 바깥 진입 | `.splashMark{overflow:visible}` + `.splash{overflow:hidden}` · `gBotIn .24s cubic-bezier(.25,.4,.4,1) .26s` — `translateX(calc(62vw * 12)) skewX(8deg) scaleX(1.14)` → 0.50s에 제자리. 실측: 0.20s gBot 왼쪽 403.5px(뷰포트 390 바깥) → 0.34s 266.9~302.9px(로고 박스 오른쪽 235.9px 보다 바깥·화면 안), 가로 넘침 0 |
| ④ 주차 브레이크 '찍' | `gBotBrake .16s cubic-bezier(.3,.6,.35,1) .50s forwards` — 25% `translateX(-28%) skewX(-6deg) scaleX(.93)` 왼쪽 쏠림(실측 −115.92 사용자단위 ≈ −9.3px) → 58% `translateX(8%) skewX(2.5deg) scaleX(1.04)` 서스펜션 1회 튕김 → 100% 정차 |
| ⑤ 반동·반짝임 | `splashMarkKick .34s .50s` — `scale(1.045) translateX(-4px)` 흔들림 + 민트 링 `box-shadow` · `gBotGlow .5s .50s` 민트 `drop-shadow` · 대각선 광택 스위프 `gBotSheenShow/Sweep .3s .48s`(clipPath `#splashBotClip` 으로 gBot 모양 안만 훑고 지나감, `translateX 700→1380`) |
| ⑥ 텍스트 | `.splashName` 지연 `0.65s` · `.splashSlogan` 지연 `0.77s` → 약 `1.12s` 완성 → `1.80s`까지 여유 감상 뒤 `0.25s` 페이드아웃 |
| ⑦ 행사일 카드 '외 N건' | `+${extra}` → `외 ${extra}건` (예: `KSPO DOME 성시경 연말 콘서트: 성시경 외 5건`) — 다른 목록의 `외 N건` 표기와 통일 |
| ⑧ 눌러서 오늘 행사 전체 | `.vEvent` 가 `<button type="button" data-mact="day-events">` + 오른쪽 `›`(`evAr`)로 바뀌고, 탭하면 `openDayEvents()` — 기존 `modalOpen('sheetish')` 모달 **「오늘 행사 전체 (총 6건)」** · 거점·날짜 부제 · 각 행 **홀 배지(`.evHall`) · 시작~종료 · 행사명** · 규모(예상 관량 차량) 큰 순 → 시작 시각 순 · 닫기 버튼·백드롭·뒤로가기 닫기 그대로 |
| reduced-motion | 전역 규칙(`animation:none`)으로 정적 완성 로고(광택 그룹 기본 opacity 0) · ~1.8초 뒤 즉시 닫힘 |
| 버전·캐시 | v6.6.36 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.36`) · `sw.js` `juchagak-6.6.36` · manifest 6.6.36 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.36` |
| 시험 | `tools/verify_v6635_splash.py`(v6.6.36 검증서로 갱신) 로컬 **28/28** (정적 12 · 자동 종료 실측 outAt−t0 1800ms / goneAt−t0 2080ms · 탭 스킵 탭→제거 209ms · reduced-motion 1830ms · 기하 실측 0.20s/0.34s/0.48s/0.54s/0.56s/1.05s · 캡처 4장 · 행사 카드→모달 6건 · 닫기 3경로) · `verify_v6634_gesture_guard` **18/18** · `verify_v6633_double_back` **73/73** · `verify_v6632_home_v3` **61/61** · `verify_v6631_patch` **19/19** (스플래시 사라짐 실측 2116ms) · `verify_v6630_analytics` **40/40** · `verify_legal_sync` **27/27** · `deploy/test_app_wiring` ALL PASS · `qa/check_owner_rules.py --scope webapp` BLOCKER 0 (WARN 35) |
| 실배포 | `verify_v6635_splash.py --live` **16/16 PASS** — v6.6.36 · `app.js?v=6.6.36` · 실측 outAt−t0 1800ms / goneAt−t0 2080ms · 탭→제거 191ms · reduced-motion 1830ms · 모달 「오늘 행사 전체 (총 6건)」 성시경 포함 6건 · `verify_v6633_double_back --live` **9/9** · `verify_v6632_home_v3 --live` **22/22** · `verify_v6631_patch --live` **10/10** · `verify_v6630_analytics --live` **6/6** — 코드 커밋 `660472e` · 캡처 `downloads/juchagak_v6636_splash/live_splash_0340ms.png`(화면 바깥 고속 진입) · `_0480ms.png`(착지) · `_0560ms.png`(광택 반짝임+민트 링) · `_1050ms.png`(완성) · `live_day_events_modal.png` |

## v6.6.35에서 바뀐 것 — 스플래시 1.2초 홀드 + [각] 조립 애니메이션 (2027-01-02)

브랜드 스플래시(「각」 심볼 + 주차각 + 슬로건) 표시 시간을 `0.45초 → 1.2초`(`SPLASH_HOLD_MS = 1200`, 페이드아웃 `250ms` 포함 총 약 `1.45초`)로 늘리고, 스플래시 SVG 의 4개 path 를 순수 CSS 로 차례로 조립하는 애니메이션을 넣었습니다. AAB(60604)는 올리지 않았습니다(TWA가 라이브 웹을 그대로 읽음). `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·`SPLASH_OUT_MS = 250`·`SPLASH_SKIP_MS = 120`·최소 홀드 220 · v6.6.34 제스처 가드 · `maybeIntro` `Math.max(700, splashMs + 300)` 무변경.

| 항목 | 내용 |
|---|---|
| ① 홀드 1.2초 | `SPLASH_HOLD_MS = 1200` (450→1200) · 페이드아웃 0.25초 → 총 약 1.45초 · 탭/클릭/키 즉시 스킵(0.12초 페이드) 그대로 |
| ② ㄱ (`gTop`, 흰색) | `gTopIn .24s cubic-bezier(.2,.8,.2,1) 0s` — 왼쪽 위에서 `translate(-26%,-22%) scale(.72)` → 제자리 |
| ③ ㅏ (`gAhV`·`gAhH`) | 세로획 `gAhVIn .2s .16s`(위에서) · 가로획 `gAhHIn .2s .2s`(왼쪽에서) |
| ④ 받침 ㄱ (`gBot`, 민트 `#0FB5A6`) | `gBotIn .24s cubic-bezier(.5,0,.28,1.5) .34s` — 위에서 살짝 크게(`translateY(-44%) scale(1.34)`) 가속해 떨어져 0.44~0.48초에 **오버슈트하며 '푹' 꽂힘** · `gBotGlow .42s .44s` 민트 `drop-shadow` 1회 반짝 · `.splashMark` `splashMarkKick .3s .44s` 카드 `scale(1.035)` 미세 반동 |
| ⑤ 텍스트 | `.splashName` 지연 `0.50s`(받침 꽂힌 직후) · `.splashSlogan` 지연 `0.62s` → 약 `0.98s` 완성 → `1.20s` 까지 또렷이 보인 뒤 `0.25s` 페이드아웃 |
| ⑥ reduced-motion | 전역 규칙(`animation:none`)으로 애니메이션 끔 → transform/filter 없는 최종 완성 로고 정적 노출 · ~1.2초 뒤 즉시 닫힘 |
| 버전·캐시 | v6.6.35 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.35`) · `sw.js` `juchagak-6.6.35` · manifest 6.6.35 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.35` |
| 시험 | `tools/verify_v6635_splash.py` 로컬 **13/13** (정적 7 · 자동 종료 실측 outAt−t0 1200ms / goneAt−t0 1480ms · 조립 4 path 애니메이션 · 텍스트 지연 0.5s/0.62s · 탭 스킵 탭→제거 190ms · 세션 재방문 숨김 · reduced-motion 정적·30ms 닫힘 · 프레임 4장 캡처) · `verify_v6634_gesture_guard` **18/18** · `verify_v6633_double_back` **73/73** · `verify_v6632_home_v3` **61/61** · `verify_v6631_patch` **19/19** (스플래시 사라짐 실측 1502ms) · `verify_v6630_analytics` **40/40** · `verify_legal_sync` **27/27** · `deploy/test_app_wiring` ALL PASS · `qa/check_owner_rules.py --scope webapp` BLOCKER 0 (WARN 34) |
| 실배포 | `verify_v6635_splash.py --live` **6/6 PASS** — v6.6.35 · `app.js?v=6.6.35` · 실측 outAt−t0 1200ms / goneAt−t0 1480ms · 탭→제거 188ms · reduced-motion 1230ms · `verify_v6633_double_back --live` **9/9** · `verify_v6632_home_v3 --live` **22/22** · `verify_v6631_patch --live` **10/10** · `verify_v6630_analytics --live` **6/6** — 코드 커밋 `b472a43` · 조립 프레임 `downloads/juchagak_v6635_splash/local_splash_0180ms.png` · `_0400ms.png` · `_0470ms.png` · `_0950ms.png` |

## v6.6.34에서 바뀐 것 — 홈 가드 '제스처 장전' (Chromium History Manipulation Intervention 대응, 2027-01-01)

Play 앱(60604, Bubblewrap TWA)은 Chrome 이 뒤로가기를 처리합니다. 실기기에서 홈 뒤로가기 **1회에 앱이 바로 닫히던** 원인은 Chromium 의 **History Manipulation Intervention** 이었습니다 — user activation 없이 `pushState` 로 쌓은 same-document 항목은 브라우저 뒤로가기에서 통째로 건너뜁니다(부팅 직후 홈 가드 · 2.5초 만료 타이머 재무장 · 첫 실행 안내 모달의 pushState). 그래서 홈 가드를 **진짜 사용자 제스처 안에서만** 장전하도록 바꿨습니다. AAB(60604)는 올리지 않았습니다(TWA가 라이브 웹을 그대로 읽음). `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·후기 배너 가드(`REVIEW_EVENT_ENABLED=false`)·`data/events_live.json` 무변경.

| 항목 | 내용 |
|---|---|
| ① 홈 가드 장전 | `armHomeGuardFromGesture` — `pointerup`·`touchend`·`click`·`keydown` 캡처 리스너에서 **신뢰된(isTrusted) 진짜 제스처**일 때만 `pushHomeGuard()`. 코드가 부른 합성 `.click()` 은 제외 |
| ② activation 판정 | `gestureActivationActive()` — 마지막 제스처 시각(`GESTURE_ACTIVE_MS = 5000`, transient activation 수명) 안 · `navigator.userActivation.isActive` 살아 있음 · 그 뒤 back/forward(`popstate` 로 state 항목 복귀) 없음 — 세 조건일 때만 true |
| ③ 부팅·타이머·popstate | 부팅 `onRoute()` 는 제스처가 없으니 쌓지 않음 · `maybeRearmHomeGuard()`(2.5초 만료 타이머·탭 복귀)는 **pushState 하지 않고** 다음 제스처를 기다림 · popstate 뒤에는 `backFwdSinceGesture` 로 차단 |
| ④ 자동 안내 모달 | 첫 실행 안내(`maybeIntro`, 700ms 타이머)처럼 제스처 없이 열리는 오버레이는 히스토리 칸을 쌓지 않음(`nohist`) — 닫을 때 `history.back()` 없이 기록만 지우고, 닫은 클릭 제스처 창 안이면 그때 홈 가드를 장전 |
| ⑤ 유지되는 동작 | 토스트 `뒤로가기를 한 번 더 누르면 종료됩니다` · `EXIT_WINDOW_MS = 2500` · 2.5초 안 2번째 뒤로가기 종료 · 내부 칸 접기 · 모달/시트/드로어/메뉴 그대로 닫힘 · 지도↔홈 이동 |
| 한계 (정직) | 앱을 열고 **아무것도 만지지 않은 채** 처음 누르는 뒤로가기는 Chromium 정책상 웹에서 막을 수 없어 그대로 종료됩니다(TWA 유지 시). 한 번이라도 화면을 만지면 가드가 장전됩니다 |
| 버전·캐시 | v6.6.34 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.34`) · `sw.js` `juchagak-6.6.34` · manifest 6.6.34 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.34` |
| 시험 | `tools/verify_v6634_gesture_guard.py` 로컬 **18/18** (첫 실행 자동 안내 pushState 0 · 합성 클릭 0 · 키보드/터치 장전 · 만료 뒤 타이머 pushState 0 · 재장전 · 2회째 이탈) · `tools/verify_v6633_double_back.py` **73/73** · `tools/verify_v6632_home_v3.py` **61/61** · `tools/verify_v6631_patch.py` **19/19** · `tools/verify_v6630_analytics.py` **40/40** · `tools/verify_legal_sync.py` **27/27** · `deploy/test_app_wiring.py` ALL PASS · `qa/check_owner_rules.py --scope webapp` BLOCKER 0 (WARN 34) |
| 실배포 | `tools/verify_v6633_double_back.py --live --url https://davidok7.github.io/juchagak/` **9/9 PASS** — v6.6.34 · `app.js?v=6.6.34` · 부팅 가드 없음(pushState 0) → 터치로 가드 장전 → 뒤로가기 1회 토스트(대비 17.4:1·한 줄) → 2.5초 만료(타이머 pushState 0) → 터치 재장전 → 다시 토스트 · 캡처 `downloads/juchagak_v6633_double_back/live_390x844_exit_toast.png` — 코드 커밋 `31b4f5d` |

## v6.6.33에서 바뀐 것 — 홈 뒤로가기 토스트 · 2.5초 종료 창 (2027-01-01)

배민·네이버지도·티맵·카카오T 식 「뒤로가기를 한 번 더 누르면 종료됩니다」 UX를 홈 화면에 적용했습니다. 홈에서 뒤로가기를 누르면 뜨던 차단형 「앱을 닫을까요?」 모달을 없애고, 비차단 토스트 + 2.5초 종료 창으로 바꿨습니다. `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·후기 배너 가드(`REVIEW_EVENT_ENABLED=false`)·`data/events_live.json`은 한 줄도 건드리지 않았습니다.

| 항목 | 내용 |
|---|---|
| ① 홈 뒤로가기 1회 | 차단형 모달(`openExitConfirm` · `앱을 닫을까요?` · `네, 닫아 주세요`/`아니요, 계속 보기`) 제거 → 비차단 토스트 **`뒤로가기를 한 번 더 누르면 종료됩니다`** + 홈 가드 해제(`exitReleased = true`) → 기준 칸(`i: 0`) |
| ② 2.5초 안 2번째 뒤로가기 | 가로채지 않고 OS/브라우저에 맡김 — TWA·앱은 바로 종료, 이전 페이지에서 들어온 경우 그 페이지로 이탈 |
| ③ 2.5초 경과 → 자동 재무장 | 홈(`#/home`)·오버레이 없음·문서 활성(`visibilityState === 'visible'`)·이탈 안 함일 때만 홈 가드(`hg: 'guard'`)를 조용히 다시 겁니다(오버레이 닫힘·탭 복귀 시에도 재확인). 실수로 한 번 눌렀다고 나중에 갑자기 앱이 닫히지 않습니다 |
| ④ 내부 히스토리 접기 | 홈→지도→홈·딥링크(`?v=…` → 기준 칸 `#/map`)처럼 이 문서 안에 내부 칸이 남아 있으면 종료 창 시작 때 기준 칸(`i: 0`)으로 조용히 접습니다 → 2번째 뒤로가기가 `#/map` 같은 내부 화면을 다시 열지 않고 문서 밖으로 나갑니다(기준 칸이 `#/map`이면 URL만 `#/home`으로 맞춤 · `exitSuppressRoute`로 hashchange 1회 무시) |
| ⑤ 나머지 뒤로가기 그대로 | 모달·바텀시트·드로어·≡ 메뉴는 그것만 닫힘(종료 토스트 없음) · 하위 화면(`#/map`·`#/alts`·`#/calc`·`#/venue/…`)은 홈으로 · 다른 화면 갔다 오면 종료 창 닫고 가드 재장전 |
| ⑥ 토스트 가독성 | CSS `.toast` — 불투명 다크 슬레이트 `#0d1b2a` + 흰 글씨 13px(다크 `#16202e`) · `width:max-content` 한 줄 고정(390·360px 넘침 0) · 명도 대비 17.4:1 · `role="status"` `aria-live="polite"` · 이전 토스트 겹침 제거 · 표시 시간 인자(`toast(msg, ms)`) |
| ⑦ dead code 정리 | `openExitConfirm`·`closeExitAndLeave`·`finishExitReleased`·`EXIT_RELEASED_MSG`·`data-mact="exit-yes"/"exit-no"`·`leavingApp`·`exitAttempt` 제거 · `pagehide`/`pageshow`(bfcache 복원) 시 종료 창 정리·가드 재무장 |
| 버전·캐시 | v6.6.33 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.33`) · `sw.js` `juchagak-6.6.33` · manifest 6.6.33 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.33`. Play AAB 무변경(TWA가 라이브 GitHub Pages URL을 읽음) |
| 시험 | `tools/verify_v6633_double_back.py` 로컬 **63/63** (정적 9 · 실브라우저 54: 390×844·360×780 뒤로가기 1회→토스트·2.5초 재무장→재등장 · 홈→지도→홈 · 딥링크 기준 칸 · 종료 창 안 오버레이 · 시트/모달/메뉴/드로어 · 외부 페이지 2연타 이탈) · `tools/verify_v6632_home_v3.py` **61/61** · `tools/verify_v6631_patch.py` **19/19** · `tools/verify_v6630_analytics.py` **40/40** · `tools/verify_legal_sync.py` **27/27** · `deploy/test_app_wiring.py` ALL PASS · `qa/check_owner_rules.py projects/juchagak --scope webapp` **BLOCKER 0** (WARN 34) |
| 실배포 | `tools/verify_v6633_double_back.py --live --url https://davidok7.github.io/juchagak/` **7/7 PASS** — 실브라우저 390×844 캡처 `downloads/juchagak_v6633_double_back/live_390x844_exit_toast.png`(토스트 대비 17.4:1·한 줄) · 로컬 캡처 `downloads/juchagak_v6633_double_back/local_390x844_exit_toast.png`·`local_360x780_exit_toast.png` — 커밋 `903975f` |

## v6.6.32에서 바뀐 것 — 홈 v3 UI 간결화 (2027-01-01)

사용자 승인 시안 `scratch/juchagak-ui-preview/compare_before_after_v3.png`(Gemini 검수 v1 64 → v2 84, BEFORE 70)를 홈 화면(`#app.home`)에 그대로 반영했습니다. `analytics.js`(GA4 `G-CG581YNZ52`)·법적 고지 시행일(2026-12-30)·후기 배너 가드(`REVIEW_EVENT_ENABLED=false`)·`data/events_live.json`은 한 줄도 건드리지 않았습니다.

| 항목 | 내용 |
|---|---|
| ① 거점 힌트 제거 | 「어디 가나요?」 옆 `좌우로 넘겨 보세요` 삭제 — 거점 레일 접근성 이름은 `거점 선택 — 좌우로 넘겨 고르세요`로 유지 |
| ② 히어로 중복 배지 제거 | 홈 사진 위 `.lvlBadge`(「현재 보통」) 삭제 — 바로 아래 신호등이 같은 상태를 크게 표시. ☆ 즐겨찾기·제목·시설 줄(`공연·음악당 · 경기장·돔 · KSPO DOME · 올림픽홀 · 88잔디마당`)은 그대로(상세 페이지 subHero 배지는 유지) |
| ③ 신호등 아래 요금 | meta 줄 맨 앞에 거점별 요금 한 줄 — `10분 600원 · 현재 주차 1,455 / 2,200대 (66%) · 빈자리 약 745대 · 14:45 기준`. `mapdata.js price.main`을 거점마다 동적 사용(8곳: 10분 600원·5분 200원·5분 150원·15분 1,500원·10분 2,000원·10분당 1,000원·10분당 450원·기본 2시간 3,000원), 실시간 없는 거점은 기존대로 `현재 주차 약 … (예측)` |
| ④ 내비 카드 | 설명 `행사장 입구에서 제일 가깝고 덜 막히는 주차장·입출구로 연결` → **`혼잡 분산 기준 입구 연결`** · 오른쪽 제목 `목적지 동2문 입구` → **`동2문 입구`** (우회 전환 시 `우회 전환 · 남3문 주차장`) |
| ⑤ 우회 카드 | 상단 `● 막힘 제보 · 익명` / `익명 클릭 수만 분산 안내에 활용해요` 줄 삭제 · 버튼 `지금 막히나요? 다른 입출구 · 우회 주차장 바로 찾기` → **`우회 입구 · 주차장 찾기 ›`**(1줄 고정, 390·360px 넘침 0) · 아래 **`기준: 동2문 · P2 · 익명 분산 집계`** 한 줄(거점·입구·주차장 동적, 우회 전환 시 `지금 안내: 남3문 주차장 · 익명 분산 집계` + `원래 추천으로`) · 카드 높이 116 → 89px |
| 문구 일관성 | 내비 열기 전 안내 시트 `[우회 입구 · 주차장 찾기]를 눌러 주세요` · 내비 복귀 배너(`data-rcc=now`)도 같은 `JAM_BTN_HTML` |
| 버전·캐시 | v6.6.32 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·`manifest.webmanifest?v=6.6.32`) · `sw.js` `juchagak-6.6.32` · manifest 6.6.32 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.32`. Play AAB 무변경 |
| 시험 | `tools/verify_v6632_home_v3.py` 로컬 **61/61** (정적 14 · 실브라우저 47: 홈 390×844/360×780/390 밤 · 우회 전환·되돌리기 · 8거점 · 안내 시트 · 복귀 배너) · `tools/verify_v6631_patch.py` **19/19** · `tools/verify_v6630_analytics.py` **40/40** · `tools/verify_legal_sync.py` **27/27** · `deploy/test_app_wiring.py` ALL PASS · `qa/check_owner_rules.py projects/juchagak --scope webapp` **BLOCKER 0** (WARN 34) |
| 실배포 | `tools/verify_v6632_home_v3.py --live --url https://davidok7.github.io/juchagak/` **22/22 PASS** — 실브라우저 390×844·360×780 캡처 `downloads/juchagak_v6632_home_v3/live_390x844_home.png`·`live_360x780_home.png`(요금 접두·기준 줄·버튼 1줄·겹침 0) · 원격 브라우저 캡처 `live_remote_1920_home.png` — 커밋 `4788429` |

## v6.6.31에서 바뀐 것 — Gemini 검수 P0 5건 + UX 핵심 3건 패치 (2026-12-30)

Gemini 냉정 심사(`documents/juchagak-v6630-gemini-review_2026-12-30.md`, 72/100 · P0 5건)를 모두 반영하고, 체감 UX 3건을 함께 고쳤습니다. `analytics.js`(GA4 `G-CG581YNZ52` · `gtag('set','send_page_view',false)` 선행)는 한 줄도 건드리지 않았습니다.

| 항목 | 내용 |
|---|---|
| P0① 타사 스킴 | `app.js` 네이버지도 길안내 `appname=kr.pickle.juchagak` → `com.juchagak.app`. 배포 웹 파일 전체에서 `pickle` 대소문자 무관 0건 |
| P0② 방침 가로 넘침 | `privacy.html`·`terms.html`·앱 내 법적 고지(style.css `.legal`)에 `overflow-wrap:anywhere; word-break:break-word` — 실브라우저 **360·390·412px `scrollWidth == clientWidth`** (privacy·terms 모두, 넘침 요소 0) |
| P0③ GA4 고지 시행일 | `legal.js` `announced = updated = '2026-12-30'`(수집 개시일과 같은 날 즉시 시행) · 방침 12항·약관 부칙에 즉시 시행 문구 · `privacy.html`·`terms.html` 헤더도 「개정 공고 2026-12-30 · 시행일 2026-12-30」 — 고지 전 수집 구간 0 |
| P0④ 후기 보상 문구 | 「실사용 후기 무료 이벤트」 → **「앱 개선 피드백 설문 이벤트」** — Google Play 스토어 리뷰·평점과 무관한 앱 내 의견 접수임을 배너 aria-label·모달·mailto 양식·방침 고지에 명시. `REVIEW_EVENT_ENABLED=false` 유지(기본 숨김) |
| P0⑤ FB-001 | `index.html` 배너 버튼 aria-label에 「기존 기능은 계속 무료」 추가 → `check_owner_rules.py --scope webapp` **BLOCKER 0** |
| UX⑥ 지도 핀 카드 | `onRoute()`에서 지도 탭·거점 진입(`prevRoute !== 'map'`) 시 `state.mapCardOpen = true` → 대표 핀 카드가 펼쳐진 채 열려 내비 3종 버튼이 바로 보임. 핀 선택 · × 닫기 · 카드 접기/펼치기 · 다른 핀 전환 동작 그대로(검증 포함) |
| UX⑦ 첫 방문 시트 | 「권한 2가지」 → **「알림 권한 1가지만 여쭤볼게요」** + 위치는 「현 위치로 설정」을 누를 때 길안내용으로 따로 여쭌다고 별도 안내(실제 동작과 일치) |
| UX⑧ 스플래시 | `SPLASH_HOLD_MS` 950 → **450ms** (최소 표시 220ms · 페이드아웃 250ms · 탭 스킵 유지) — 실브라우저 제거 시점 약 0.75초 |
| 버전·캐시 | v6.6.31 일괄: `index.html`(`style.css`·`legal.js`·`analytics.js`·`app.js`·`sw.js`·**`manifest.webmanifest?v=6.6.31`**) · `sw.js` `juchagak-6.6.31` · `manifest.webmanifest` version 6.6.31 · `app.js` VERSION/PRODID · `privacy.html`·`terms.html` `legal.js?v=6.6.31`. Play AAB(60604) 무변경 |
| 시험 | `tools/verify_legal_sync.py` **27/27** · `tools/verify_v6630_analytics.py`(로컬 격리, v6.6.31 기대값으로 갱신) **40/40** · `tools/verify_v6631_patch.py` 로컬 **19/19** · `qa/check_owner_rules.py projects/juchagak --scope webapp` **BLOCKER 0** (WARN 34) |
| 실배포 | `--live --url https://davidok7.github.io/juchagak/` **10/10 PASS** — 실브라우저 390px 캡처: `downloads/juchagak_v6631_patch/live_390_privacy.png`·`live_390_privacy_utm.png`(무넘침·시행일 2026-12-30) · `live_390_map_open.png`(핀 카드 기본 펼침·내비 3종 노출) · `live_390_intro.png`(알림 권한 1가지 문구) — 커밋 `2a644c6` |

## v6.6.30에서 바뀐 것 — 웹 분석(GA4 · UTM) 계측 추가 (2026-12-30)

방문 수·유입 채널(UTM)·내비 클릭 같은 핵심 행동을 보기 위해 얇은 분석 레이어 `analytics.js` 를 추가하고 GA4 웹 스트림을 연결했습니다. 개인식별 정보(PII)·현재 위치 좌표(GPS)·등록 출발지는 보내지 않습니다.

> **v6.6.30 (같은 날 hotfix)** — 첫 배포(v6.6.29) 실측에서 `gtag('config', …, {send_page_view:false})` 만으로는 최신 gtag.js 가 자동 `page_view` 를 한 번 더 보내는 것을 확인(GA collect 에 `en=page_view` 2건) → 공식 문서대로 `gtag('set', 'send_page_view', false)` 를 `gtag('js', new Date())` 보다 먼저 호출하도록 고치고 버전을 6.6.30 으로 올려 재배포했습니다. 수정 뒤 GA collect `page_view` 1건(자동 중복 0).

| 항목 | 내용 |
|---|---|
| 새 파일 | `analytics.js` — GA4(gtag.js) 1줄 연결(`GA4_MEASUREMENT_ID = 'G-CG581YNZ52'`) · UTM 5종 sessionStorage(`juchagak.utm.v1`) 보존 · 공개 API `JGA.track/pageView/screenView/utm/isLive/events` · 모든 경로 try/catch(차단 시에도 앱 오류 0) · localhost·`?jga_debug=1` 콘솔 디버그 |
| GA4 속성 | 계정 `주차각`(422202262) · 속성 `주차각 웹앱`(571881967) · 웹 스트림 `주차각 웹`(16653637430 · `https://davidok7.github.io/juchagak/`) · 측정 ID `G-CG581YNZ52` · 향상된 측정 OFF · 광고 시그널/개인화 OFF |
| 이벤트 | `page_view` · `screen_view` · `venue_select` · `lot_select` · `navi_click`(tmap/naver/kakao · via guide/direct · beacon) · `share_click`(plan/detour/companion) · `web_to_app_cta`(게이트/스토어 링크) · `splash_skip` · `deep_link_open` — 모든 이벤트에 utm_* 자동 첨부 |
| 프라이버시 | 전송 값 = 공개 장소 키(거점·주차장·입구)·내비 앱 이름·화면 이름·utm_*·페이지 주소뿐. GA4 는 IP 주소를 기록하지 않음(Google 자동 익명 처리) |
| 법적 고지 | `legal.js` 2⑦·3·4·5·6·7·8항에 Google Analytics 4 고지 추가 — 개정 공고 2026-12-30 · 시행일 2027-01-06(7일 전 공지 규칙) · `privacy.html`·`terms.html` 동기화 |
| 버전·캐시 | v6.6.30 (`analytics.js?v=6.6.30` · `app.js?v=6.6.30` · `sw.js?v=6.6.30` `juchagak-6.6.30` CORE+analytics.js · manifest 6.6.30) · Play AAB(60604) 무변경 |
| 시험 | `tools/verify_v6630_analytics.py` — 로컬 **40/40 통과**(정적 14 · [A] UTM 진입·핵심 흐름 19 · [B] UTM 없음 1 · [C] splash_skip 3 · [D] 게이트 리다이렉트 1 · [E] GA 차단 1 · [F] 파라미터 화이트리스트 1) · `tools/verify_legal_sync.py` **24/24 통과** |
| 실배포 | `--live --url https://davidok7.github.io/juchagak/` **6/6 통과** — v6.6.30 · JGA LIVE(G-CG581YNZ52) · `?utm_source=instagram&utm_campaign=launch` 실브라우저에서 `page_view`→`venue_select`→`screen_view`→`lot_select`→`navi_click`(티맵·beacon) 발생 · GA `g/collect` 실수신 2건 중 `page_view` 1건(자동 중복 0) · 콘솔·페이지 예외 0 · GA4 실시간 개요(`downloads/juchagak_v6630_analytics/ga4_realtime_v6630.png`)에 page_view·venue_select·screen_view·lot_select·navi_click 수신 확인 |

## v6.6.23에서 바뀐 것 — 닫기 무한 루프 수정 (홈 가드 해제 · 토스트)

안드로이드 대화면(폴드/태블릿)에서 사용자가 직접 제보한 **닫기 무한 루프**를 고쳤습니다(2026-12-22: "닫아주세요 버튼 누르면 이거 뜨면서 안닿고 다시 닫아주세요가 떠" · "버그"). `앱을 닫을까요?` 확인 모달(`네, 닫아 주세요` / `아니요, 계속 보기`)은 **그대로 유지**하고, `네, 닫아 주세요` 뒤에 뜨던 차단형 `주차각을 닫으려면` 안내 모달(`openExitGuide`)과 홈 가드 재장전(`maybeArmHomeGuard()`)만 없앴습니다(2026-12-22 사용자 추가 확인: "닫아주세요랑 되돌아가기 그거는 남겨야지").

| 항목 | 내용 |
|---|---|
| 증상 | 홈 → 지도 → 홈 → 뒤로가기 → `앱을 닫을까요?` → `네, 닫아 주세요` → `주차각을 닫으려면` 모달(계속 보기) → 다시 뒤로가기 → 또 `앱을 닫을까요?` … 무한 반복(새 탭·홈 화면 추가·TWA처럼 진입 전 페이지가 없는 환경) |
| 원인 | ① `closeExitAndLeave()`가 이 문서에 남는 경우 `maybeArmHomeGuard()`로 홈 가드를 다시 걸고 `openExitGuide()` 모달을 다시 띄움 ② Chromium은 범위를 넘는 `history.go(-steps)`(이전 페이지 없음)를 no-op으로 처리해 같은 자리에 남음 ③ v6.6.22 `removeModalDom()`의 `.closing` 170ms 지연과 `modalClose()` 뒤 80ms 타이밍이 겹침 |
| 확인 모달(유지) | 홈에서 뒤로가기 → `앱을 닫을까요?` (`네, 닫아 주세요` / `아니요, 계속 보기`) · `아니요, 계속 보기`는 모달만 닫고 홈·가드 유지 · 일반 뒤로가기(상세→홈, 지도→홈, 시트/메뉴/모달 닫기) 그대로 |
| `네, 닫아 주세요` | ① `leavingApp = true` 먼저 ② `removeModalDom(true)`로 확인 모달 **즉시 제거**(`.closing` 잔재 0) ③ `window.close()` 시도 → 안 닫히면 `history.go(-steps)`로 이 문서에서 쌓은 칸을 전부 건너뛰어 **진입 전 페이지로 이탈**(`#/map` 등 앱 화면 재방문 0) |
| 진입 전 페이지가 없을 때 | 이 문서 첫 칸(`i:0`)까지 되돌아가 **스택을 늘리지 않는** `history.replaceState({ hg: 'route', i: 0, exitReleased: true }, '', '#/home')` 표식만 남기고 `leavingApp = false` — **홈 가드를 절대 다시 걸지 않음** → 한 번 더 뒤로가기를 누르면 OS가 앱을 닫음 · 차단형 안내 모달 대신 **짧은 토스트 1회** `한 번 더 뒤로가기를 누르면 닫혀요` |
| 가드 방어 | `onOverlayPopState()` — `leavingApp`·`exitReleased`면 `openExitConfirm()`·`pushHomeGuard()` 금지 · `onRoute()` — 종료 처리 중 재렌더 금지 + 다른 라우트로 이동하면 해제 표식을 리셋해 홈 가드가 자연스럽게 다시 걸림(지도→홈 복귀 뒤 뒤로가기 → 다시 `앱을 닫을까요?`) · `pagehide`/`pageshow`로 실제 이탈·bfcache 복원 구분 |
| 제거 | `openExitGuide()` 함수·`exit-guide-ok` 처리·`주차각을 닫으려면` 문구·`브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요.` 문구 |
| 범위 밖 | `test/` 초대 페이지·`.gitignore`·미추적 감사 스크립트는 손대지 않음 |
| 버전·캐시 | v6.6.23 (`?v=6.6.23`, OG `?v=6623`, `sw.js` `juchagak-6.6.23`, manifest `6.6.23`, `terms.html`·`privacy.html` `legal.js?v=6.6.23`, `.ics` `PRODID:-//juchagak//v6.6.23//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6623.py` — 로컬 **262/262 통과**(v6.6.22 검사 258개 승계·갱신 + v6.6.23 검사 4개 순증: 정적 5 — closeExitAndLeave·해제 표식·onOverlayPopState/onRoute 방어·확인 모달 유지·히스토리 호출 횟수 / E1 새 탭 9 — 확인 모달 유지·`아니요, 계속 보기` 가드 유지·즉시 제거·차단 모달 0·가드 재장전 0·토스트·한 번 더 뒤로가기 무한 루프 0·가드 정상 복귀·오류 0 / E2 이전 페이지 1. 첫 로컬 실행은 `/tmp`(128MB tmpfs) 부족으로 D구간 1건 `ERR_INSUFFICIENT_RESOURCES` → 작업 폴더 `TMPDIR`로 재실행해 전부 통과) |
| 실배포 | `--url https://davidok7.github.io/juchagak/` **56/56 통과**(v6.6.23 반영 · 실배포 확인 모달 유지 · `네, 닫아 주세요` 즉시 제거·`#/map` 재오픈 0·차단 모달 0·가드 재장전 0(hg='route'·i=0·exitReleased)·토스트 · 한 번 더 뒤로가기 무한 루프 0 · 딥링크 `?v=olpark&lot=P2` · 실제 Abacus `/hit/pro-preorder`·`/hit/share-companion`·`/hit/save-ics` **200 OK** · 페이지 예외 0 · 콘솔 오류 0) |
| 스크린샷 | `downloads/juchagak_v6623_exit_toast.png`(토스트) · `downloads/juchagak_v6623_exit_released_home.png`(가드 해제된 홈 상태) · 실배포 `downloads/juchagak_v6623_live_exit_toast.png` · `juchagak_v6623_live_exit_released_home.png` · 전체 `downloads/juchagak_v6623_verify/` |

## v6.6.22에서 바뀐 것 — 글래스모피즘 · 마이크로 인터랙션

흰 배경 위에서도 유리 질감이 보이도록 아주 옅은 메시 배경을 깔고(2026-12-21 사용자 지시: "글래스모피즘이 잘 안 보이면 배경으로 색을 조금 깔아도 된다"), 헤더·플로팅 탭바·지도 컨트롤·시트/모달·핵심 카드에 frosted glass를 적용했습니다. 진한 네이비 + 민트 테마와 본문 대비, v6.6.21의 무료 경계 문구(`지금 기능은 계속 무료 · 추가 기능만 PRO`)·출원 표기(`특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799`)·`PLAY_PUBLIC_RELEASE` 스위치·공유 딥링크(`?v=<venue>&lot=<lot>`)·닫기 히스토리(`docIdx`·`history.go`) 동작은 그대로입니다.

| 항목 | 내용 |
|---|---|
| 배경 메시 | `.app` 에 민트 18%·아이스블루 12%·소프트네이비 9% radial-gradient(라이트) / 민트 18%·블루 13%·소프트네이비 32%(밤). 카드 뒤·여백에서만 은은하게 보이고 본문 글자 대비는 그대로 |
| 헤더 유리 | `.bar` rgba(245,247,249,.66)+`blur(14px) saturate(140%)`(밤 rgba(14,22,33,.64)) · 위쪽 inset 하이라이트 · 하단 1px 민트 그라데이션 라인. 스크롤이 6px을 넘으면 `.is-scrolled` → 알파 .86·아래쪽 그림자·라인 진해짐(맨 위로 오면 해제) |
| 플로팅 4탭 바 | 좌우 10px·아래 8px 띄운 radius 22px 알약. rgba(255,255,255,.68)+`blur(18px) saturate(150%)` · inset 하이라이트 · 그림자(밤 rgba(18,26,37,.70)) |
| 탭 인디케이터 | `#tabInd` — 활성 탭 자리로 `translateX(calc(var(--tabi) * 100%))` `.34s cubic-bezier(.22,1,.36,1)` 이동, 아이콘 `tabPop`(.36s). 활성 탭 글자는 `#06746B`(대비 4.73:1)·아이콘은 브랜드 민트 |
| 지도 유리 | 거점 선택 `.mfTitle`·`.mfBtn`·`.mfReopen` rgba(255,255,255,.78)+blur(16px) · 필터 .76+blur(12px) · 확대·범례 .76+blur(14px) · 핀 카드 rgba(255,255,255,.86)+blur(20px)+inset ring. 밤 테마는 어두운 유리 rgba(22,31,43,.72~.86) |
| 시트/모달 | 백드롭 `blur(10px)` + 패널(정보·메뉴 .93 / 모달 .95)+`blur(20~22px)`, 핸들 그라데이션, 헤더 1px 라인. 열림 `sheetIn`/`modalIn`, 닫힘 `.closing`(160~190ms) 뒤 hidden(170/190ms) — 히스토리 칸은 기존 그대로 |
| 카드 sheen | 막힘 제보 카드·PRO 사전예약 카드·내비 바로 연결·heroCard의 `::before` 레이어(민트 radial+상단 하이라이트+inset) — 기존 배경 그라데이션·버튼 색은 손대지 않아 검증 값 보존 |
| 마이크로 인터랙션 | 버튼·알약·리스트 항목 `:active scale(.97)` 스프링 · 카드 스태거 등장(라우트 진입 때만 `#view.v-enter`, riseIn .24s, 같은 화면 재렌더에는 안 붙어 깜빡임 0) · 상태 점 절제된 pulse(2.8~3초) · 토스트 팝-인/아웃+다크 유리 |
| 호환성 | 반투명 유리는 `@supports ((-webkit-backdrop-filter: blur(2px)) or (backdrop-filter: blur(2px)))` 안에서만 → 구형 Android WebView/TWA는 기존 불투명 배경 폴백. `prefers-reduced-motion: reduce`면 애니메이션·전환 모두 끄고 시트는 닫힘 애니메이션 없이 즉시 닫힘 |
| 범위 밖 | `test/` 초대 페이지는 손대지 않음(그대로) |
| 버전·캐시 | v6.6.22 (`?v=6.6.22`, OG `?v=6622`, `sw.js` `juchagak-6.6.22`, manifest `6.6.22`, `terms.html`·`privacy.html` `legal.js?v=6.6.22`, `.ics` `PRODID:-//juchagak//v6.6.22//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6622.py` — 로컬 **258/258 통과**(v6.6.21 검사 승계·갱신 + v6.6.22 검사 25개: 정적 3 · H1~H13 배경·헤더·탭바·인디케이터·카드 sheen·스태거·스크롤·시트·메뉴·모달 유리/닫힘·지도 유리·reduced-motion·360 폭·밤 테마 22). 12/20 행사가 데이터에서 빠지며 날짜 의존 4개 검사는 '가장 가까운 행사 날짜' 기준으로 보정 |
| 실배포 | `--url https://davidok7.github.io/juchagak/` **46/52 통과** — 실패 6건은 모두 외부 Open-Meteo **429 Too Many Requests**(이 실행 호스트 IP 레이트리밋)로 온도 배지 '날씨 확인 중'·콘솔 429만 발생한 결과이고, 기능·글래스 검사는 전부 통과(v6.6.22 반영 · 배경 메시·헤더 rgba(245,247,249,.66)+blur(14px) · 플로팅 탭바 rgba(255,255,255,.68)+blur(18px)·#tabInd · 시트 rgba(255,255,255,.93)+blur(22px) · 실배포 딥링크 `?v=olpark&lot=P2` → P2 선택·`공유`·내비 3종 · 종료 안내 흐름 · 실제 Abacus `/hit/pro-preorder`·`/hit/share-companion`·`/hit/save-ics` **200 OK** · 페이지 예외 0) |
| 스크린샷 | `downloads/qa_glass_20261221/juchagak_before_home.png`·`_before_map.png`·`_before_sheet.png` → `juchagak_after_home.png`·`_after_map.png`·`_after_sheet.png` (+ `_after_home_scrolled`·`_after_menu`·밤 테마) · 실배포 `downloads/juchagak_v6622_live_home.png`·`juchagak_v6622_live_sheet.png` · 전체 `downloads/juchagak_v6622_verify/` |

## v6.6.21에서 바뀐 것 — '지금 기능은 계속 무료' 명시 + 막힘 제보 카드 색 복원

`PRO 사전예약`만 보고 **지금 쓰는 기능까지 나중에 유료로 바뀐다**고 오해하지 않도록, 카드·모달 첫머리에 "지금 기능은 계속 무료, 추가 기능만 선택 유료(PRO)"를 한눈에 보이게 적었고(2026-12-20 사용자 지시), 홈 `막힘 제보·익명` 카드는 **v6.6.18의 진한 네이비 + 민트 그라데이션 버튼**으로 되돌렸습니다.

| 항목 | 내용 |
|---|---|
| 홈 카드 | `주차각 프로 사전예약` 타이틀 바로 아래 민트 강조 줄 **`지금 기능은 계속 무료 · 추가 기능만 PRO`** (12.5px·굵기 800/900·`#054B46` 글자, 연민트 상자 `#D9F6F0→#D0F0F6`·테두리 `#9FE2D8`; 밤 테마 `#B7F5EE` 글자 + `rgba(37,205,188,.14)` 상자). 기존 배지 `PRO 사전예약`·`지금은 결제되지 않아요 · 프로 기능 출시 전`·혜택 줄·가격 줄·1기 테스터 줄 그대로, 세로 넘침 0 |
| 모달 | `지금 0원 · 출시 시 알림` 바로 아래 **`지금 쓰는 기능(지도·입구 추천·내비·요금비교·공유)은 계속 무료예요.`** (2줄, 끝 구절 굵게) → 기존 2줄 혜택 상자 `정가 연 12,900원 예상 → 얼리버드 평생 30% (연 9,000원 수준)` / `1기 테스터 별도 무료 · 변동 가능`(높이 51.8px) 그대로 → 기능 4·이메일·신청 버튼. 390×844 스크롤 없이 전체 표시(상자 높이 710px ≤ 742.7) |
| 막힘 제보 카드 색 복원 | v6.6.19에서 연회색으로 낮췄던 홈 `막힘 제보·익명` 카드를 v6.6.18 그대로: 진한 네이비 그라데이션(`linear-gradient(145deg,#0F1B2D 0%,#123747 100%)`, 밤 `#0A121B`) + 민트 그라데이션 버튼(`linear-gradient(135deg,#25DCCB 0%,#0FB5A6 100%)`, 굵은 다크 글씨 `#05262B`, 높이 54px). 중복 `일행에게 공유하기` 버튼은 계속 없음(hero 공유는 `만날 시간 공유` 1개) |
| 내비 바로 연결·첫 화면 | 1순위 흰 바탕 + 민트 테두리(1.5px `#9FDFD5`) + 그림자 유지. 복원한 버튼 높이만큼 두 카드 사이 여백만 7px 덜어 390×844 첫 화면에 막힘 제보 카드가 탭바 위로 통째로 들어옴(카드 아래 6.2px 여유) |
| 버전·캐시 | v6.6.21 (`?v=6.6.21`, OG `?v=6621`, `sw.js` `juchagak-6.6.21`, manifest `6.6.21`, `terms.html`·`privacy.html` `legal.js?v=6.6.21`, `test/index.html` 포스터 토큰 `?v=6.6.21`, `.ics` `PRODID:-//juchagak//v6.6.21//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6621.py` — 로컬 **233/233 통과**(v6.6.20 검사 216개 승계·갱신 + v6.6.21 검사 17개: 정적 2 · 6조합 카드 무료 줄 6 · 무료 안내 글자색 6 · 밤 CTA 스타일 3) · 실배포 `--url https://davidok7.github.io/juchagak/` **49/49 통과** (v6.6.21 반영 · 홈 카드 `지금 기능은 계속 무료 · 추가 기능만 PRO` · 모달 `지금 쓰는 기능(…)은 계속 무료예요.` · 막힘 제보 카드 진한 네이비 + 민트 그라데이션(높이 54.1px) 복원 · 카드 아래 6.2px 여유 · 실제 Abacus `/hit/pro-preorder` **200 OK** `{"value":11}` · `/hit/share-companion` **200 OK** `{"value":10}` · `/hit/save-ics` **200 OK** `{"value":7}` · 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6621_home.png` · `juchagak_v6621_jam_card.png`(막힘 제보 카드) · `juchagak_v6621_pro_card.png` · `juchagak_v6621_pro_modal.png` · 실배포 `juchagak_v6621_live_home.png` · `juchagak_v6621_live_jam_card.png` · `juchagak_v6621_live_pro_modal.png` · 전체 `downloads/juchagak_v6621_verify/` |

## v6.6.20에서 바뀐 것 — 공유 딥링크(`?v=<venue>&lot=<lot>`) + Play 공개 전환 스위치(`PLAY_PUBLIC_RELEASE`)

일행에게 보내는 공유 링크를 **주차각 짧은 딥링크 하나**(예: `https://davidok7.github.io/juchagak/?v=olpark&lot=P2`)로 바꾸고, 정식 출시 때 한 줄만 켜면 되는 **Play 공개 전환 스위치**를 심었습니다(2026-12-20 사용자 확정).

| 항목 | 내용 |
|---|---|
| 공유 딥링크 | `https://davidok7.github.io/juchagak/?v=<venue>&lot=<lot>` — 거점 ID + 추천/선택된 주차장 코드/ID. 받는 사람은 해당 거점의 주차장 지도(`#/map`)로 바로 들어와 그 주차장 핀이 선택(`.mp.on`)되고 카드가 열립니다(`공유` 태그 + 해당 주차장 좌표 기준 **내비 3종**: 티맵·네이버지도·카카오내비). `lot`은 핀 id(`p2`)·라벨(`P2`·`제2주차장`·`제1전시장`)·이름·우회 토큰(`alt0`) 모두 인식(대소문자 무시) |
| 공유 문구 | v6.6.19 확정 문구 유지 — `📍 행사장 입구 제일 가까운 주차장 & 쓰던 내비(티맵·네이버·카카오) 바로 연결` 바로 아래 `👉 https://davidok7.github.io/juchagak/?v=<venue>&lot=<lot>` 하나만(카카오맵 URL 0건). `만날 시간 공유`·`일행에게 공유`·우회 전환 공유 모두 같은 딥링크를 씁니다 — 예: 올림픽공원 P2 → `?v=olpark&lot=P2`, 잠실 제2주차장 → `?v=jamsil&lot=제2주차장`(URL 인코딩) |
| Play 공개 전환 스위치 | `app.js` 상단 `const PLAY_PUBLIC_RELEASE = false;` 한 줄. **false(지금)**: `?v=&lot=`로 들어온 모든 사용자(앱·웹)에게 해당 거점·주차장을 바로 열어 주며 테스터 초대 페이지(`/test/`)로는 절대 보내지 않습니다(테스터 12명 조건 이미 통과). **true(Play 프로덕션 승인 후, 이르면 2027-01-02 전후)**: Android 일반 브라우저(TWA·PWA standalone 아님)는 `https://play.google.com/store/apps/details?id=com.juchagak.app`으로 직행해 다운로드를 우선 유도 · iOS(아이폰·아이패드)는 아직 앱이 없어 예외로 웹 화면 그대로(그 주차장 + 내비 3종, 추후 `IOS_APP_STORE_URL = ''` 자리 주석) · 이미 설치된 Android TWA/PWA(`display-mode: standalone` 또는 referrer `android-app://com.juchagak.app`)는 스토어로 보내지 않고 앱 안에서 그대로 엽니다 |
| 안전 폴백 | `lot`이 없거나 잘못된 값 → 오류 없이 그 거점의 기본 추천 주차장(올림픽공원 P2·벡스코 제1전시장 등) · `v`가 없거나 잘못된 값 → 기본 거점 `olpark` · `?lot=P2`만 있어도 `olpark`에서 동작 · 딥링크로 들어온 사람은 첫 안내·팝업 없이 바로 해당 주차장 화면 |
| 버전·캐시 | v6.6.20 (`?v=6.6.20`, OG `?v=6620`, `sw.js` `juchagak-6.6.20`, manifest `6.6.20`, `terms.html`·`privacy.html` `legal.js?v=6.6.20`, `test/index.html` 포스터 토큰 `?v=6.6.20`, `.ics` `PRODID:-//juchagak//v6.6.20//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6620.py` — 로컬 **216/216 통과**(v6.6.19 검사 198개 승계·갱신 + v6.6.20 검사 18개: 정적 3 · G1 `?v=bexco` 1 · G2 `?v=olpark&lot=P2` 1 · G3 안전 폴백·선택 4 · G4 `PLAY_PUBLIC_RELEASE = true` 목 시뮬레이션(Android 일반 브라우저→Play 스토어 · iOS 웹 예외 · TWA standalone/referrer · `playPublicGate` 분기표) 7 · G5 공유 문구 딥링크·왕복 2) · 실배포 `--url https://davidok7.github.io/juchagak/` **46/46 통과** (v6.6.20 반영 · 실배포 딥링크 `?v=olpark&lot=P2` → 올림픽공원 P2 선택·카드 `공유`·내비 3종(P2 좌표)·테스터 페이지 이동 0 · 동행자 공유 링크 `👉 https://davidok7.github.io/juchagak/?v=olpark&lot=P2` · 카카오맵 URL 0건 · 실제 Abacus `/hit/pro-preorder` **200 OK** `{"value":10}` · `/hit/share-companion` **200 OK** `{"value":8}` · `/hit/save-ics` **200 OK** `{"value":6}` · 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6620_home.png` · `juchagak_v6620_deeplink_p2.png` · `juchagak_v6620_deeplink_bexco.png` · `juchagak_v6620_ios_public_deeplink.png` · 실배포 `juchagak_v6620_live_home.png` · `juchagak_v6620_live_deeplink.png` · `juchagak_v6620_live_exit_guide.png` · 전체 `downloads/juchagak_v6620_verify/` |

## v6.6.19에서 바뀐 것 — 제미나이 재검수 TOP 4 반영 · 공유 문구 링크 정리

제미나이 보완 후 재검수(`downloads/gemini_juchagak_rereview_20261220.md`, 종합 80점 · 실사용자 별점 3.5)에서 짚은 **즉시 수정 TOP 4**와 사용자가 승인한 **공유 문구 정리**를 반영했습니다.

| 항목 | 내용 |
|---|---|
| ① 시간대별 상태 문구 정합성 | `preOpenInfo()` 추가 — 지금 시각이 거점 `openFrom` 전이거나 00:00~06:00 심야이고 당일 첫 행사 전이면 `지금(새벽) 한산`(06시 이후 `개장 전 · 한산`) + `09:00 개장 전 · 예측 기준` · `09:00 개장 · 첫 행사 14:00 · 오늘 14:00 피크 예상(100%)` · `12:30 이전 도착 권장 · HH:MM 기준 실시간 집계 812 / 2,200대 (37%)`로 안내(`현재 한산`·`지금 실시간 기준`·`빈자리` 표기 0). 개장 후에는 기존 `현재 …` · `지금 실시간 기준` 유지. 피크 시각 표기는 `14시` → `14:00`으로 통일 |
| ① 온도 배지 출처 | 헤더 `-3°` 칩을 `<button>`으로 바꿔 title·aria-label에 `올림픽공원 기준 -3° · Open-Meteo 실시간 응답 · HH:MM 갱신`을 동적 표시하고, 탭하면 ⓘ 정보 시트가 열려 `지금 연결 › 날씨` 줄에 `… · 올림픽공원 기준 · HH:MM 갱신 · Open-Meteo`를 보여 줍니다(하드코딩 아님 — Open-Meteo 응답이 5.4°면 배지·시트가 `5°`로 바뀜) |
| ② 홈 카드 CTA 위계 | `내비 바로 연결`(흰 바탕 + 민트 테두리 + 그림자, 내비 3버튼 유지)을 1순위 메인 행동으로 세우고 `막힘 제보·익명` 카드는 연회색 보조 카드 + 흰 테두리 보조 버튼(높이 48px)으로 한 단계 낮췄습니다. 막힘 제보 카드 안 `일행에게 공유하기` 버튼을 빼고 hero 공유 버튼은 `만날 시간 공유` 하나로 통일(중복·겹침 0). 390×844 첫 화면(3열 헤더·신호등·내비 3종·막힘 제보 카드) 유지 |
| ③ PRO 사전예약 모달 2줄 압축 | 라이브 모달 최상단 제목 `지금 0원 · 출시 시 알림`, 혜택 상자는 `정가 연 12,900원 예상 → 얼리버드 평생 30% (연 9,000원 수준)` 1줄 + 작은 보조줄 `1기 테스터 별도 무료 · 변동 가능` (390·360 모두 상자 69px·2줄). 옛 긴 혜택 문단(`사전예약 · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인`·제휴 변동 문구·1기 테스터 문구)은 모달에서 제거 — 홈 카드·완료 화면·`deploy/supabase/legal-drafts/`·제안 시안은 그대로 |
| ④ 종료 안내 모달 카피 순화 | 제목 `주차각을 닫으려면` · 본문 `브라우저 탭을 닫거나 휴대폰 홈 버튼으로 나가 주세요.` · 버튼 `계속 보기` — v6.6.18 `docIdx`·`history.go(-(i+1))` 동작과 `#/map` 재오픈 0 유지 |
| 공유 문구(사용자 승인) | `만날 시간 공유`·`일행에게 공유` 텍스트에서 긴 카카오맵 URL(`https://map.kakao.com/link/to/…`) 제거 → 빈 줄 후 `📍 행사장 입구 제일 가까운 주차장 & 쓰던 내비(티맵·네이버·카카오) 바로 연결` 바로 아래 `👉 https://davidok7.github.io/juchagak/` 하나만 남김 · `share-companion` 익명 카운트(Abacus `/hit`), Web Share·클립보드 복사 동작 유지 |
| 버전·캐시 | v6.6.19 (`?v=6.6.19`, OG `?v=6619`, `sw.js` `juchagak-6.6.19`, manifest `6.6.19`, `terms.html`·`privacy.html` `legal.js?v=6.6.19`, `test/index.html` 포스터 토큰 `?v=6.6.19`, `.ics` `PRODID:-//juchagak//v6.6.19//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6619.py` — 로컬 **198/198 통과**(v6.6.18 검사 157개 승계·갱신 + v6.6.19 검사 41개: 정적 8 · 6조합 CTA·상태·온도 15 · 모달 2줄 12 · F1 시간대 4 · F2 온도 배지·시트 5) · 실배포 `--url https://davidok7.github.io/juchagak/` **42/42 통과** (v6.6.19 반영 · 실배포 상태 문구 `지금(새벽) 한산` · `09:00 개장 전 · 예측 기준` · `09:00 개장 · 첫 행사 14:00 · 오늘 15:00 피크 예상(100%)` · 온도 배지 `올림픽공원 기준 -6° · Open-Meteo 실시간 응답 · 04:57 갱신` · 동행자 공유 카드 카카오맵 URL 0건 · `주차각을 닫으려면` 종료 안내 · 실제 Abacus `/hit/pro-preorder` **200 OK** `{"value":8}` · `/hit/share-companion` **200 OK** `{"value":6}` · `/hit/save-ics` **200 OK** `{"value":4}` · 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6619_home.png` · `juchagak_v6619_pro_modal.png` · `juchagak_v6619_exit_guide.png` · `juchagak_v6619_info_weather.png` · `juchagak_v6619_meet_share.png` · 실배포 `juchagak_v6619_live_*.png` · 전체 `downloads/juchagak_v6619_verify/` |

## v6.6.18에서 바뀐 것 — '네, 닫아 주세요'가 앱 안 이전 화면을 다시 열던 버그 수정

홈 → 주차지도(`#/map`) → 홈 → 뒤로가기 → `앱을 닫을까요?` → **`네, 닫아 주세요`** 를 누르면 앱 밖으로 나가는 대신 `history.back()` 2연타가 같은 문서의 이전 항목(`#/map`)으로 되돌아가 **주차지도가 다시 열리던 버그**를 고쳤습니다. (그 뒤 가드만 `#/map` 위에 다시 걸려 지도 화면이 그대로 남았습니다.)

| 항목 | 내용 |
|---|---|
| 원인 | `closeExitAndLeave()` 가 `window.close()` 실패 후 `history.back()` 을 두 번 호출 — 가드 → 홈 라우트 항목 → (홈으로 돌아온 경로에 따라) 같은 문서의 `#/map` 해시 항목으로 되돌아가 `hashchange` → 지도 화면이 다시 렌더링됨 |
| 수정 | 같은 문서 안에서 쌓은 히스토리 칸마다 번호 `state.i`(0부터)를 심고(`docIdx` · `histIdxOf` · `histPush` · `histReplace`), 닫을 때는 `history.go(-(i+1))` 한 번으로 **이 문서의 칸을 전부 건너뛰어 앱 진입 전 페이지로만** 나갑니다. 같은 문서 안 해시 항목(`#/map`·`#/alts`·`#/calc`·`#/detail` 등)으로는 되돌아가지 않습니다 |
| 종료 안내 | 앱 진입 전 페이지가 없어 `history.go` 가 아무 일도 하지 않으면 **홈 가드를 그대로 둔 채** `이 화면(탭)을 닫아 주세요` 안내 모달(브라우저 탭 `×` 버튼 / 홈 화면 아이콘(앱)은 홈 버튼으로 나가기)을 띄웁니다 — `알겠어요` 로 닫으면 홈·가드 유지, 다시 뒤로가기 → `앱을 닫을까요?` |
| 유지 | `window.close()` 시도 · `아니요, 계속 보기` · 일반 뒤로가기(상세→홈, 지도→홈, 정보 시트 등 오버레이 1개만 닫기) · 390×844 첫 화면 |
| 버전·캐시 | v6.6.18 (`?v=6.6.18`, OG `?v=6618`, `sw.js` `juchagak-6.6.18`, manifest `6.6.18`, `terms.html`·`privacy.html` `legal.js?v=6.6.18`, `test/index.html` 포스터 토큰 `?v=6.6.18`, `.ics` `PRODID:-//juchagak//v6.6.18//KO`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6618.py` — 로컬 **157/157 통과**(v6.6.17 검사 140개 + v6.6.18 검사 17개: 정적 3 · E1 새 탭 종료 안내 8 · E2 이전 페이지 이탈 1 · E3 무회귀 5) · 실배포 `--url https://davidok7.github.io/juchagak/` **34/34 통과** (v6.6.18 반영 · 홈 → 지도 → 홈 → 뒤로가기 → `네, 닫아 주세요` → `#/map` 재오픈 0 · `이 화면(탭)을 닫아 주세요` 종료 안내 모달 · `만날 시간 공유`·`.ics` 유지 · 실제 Abacus `/hit/pro-preorder` **200 OK** `{"value":7}` · `/hit/share-companion` **200 OK** `{"value":5}` · `/hit/save-ics` **200 OK** `{"value":3}` · 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6618_exit_guide.png`(종료 안내 모달 390×844) · `downloads/juchagak_v6618_live_exit_guide.png`(실배포) · 전체 `downloads/juchagak_v6618_verify/` |

## v6.6.17에서 바뀐 것 — 동행자 공유 카드('우리 몇 시에 만나?') · 출발 D-1 알림(.ics) · 익명 클릭 카운트

제미나이 중간 점검(2026-12-20)의 바이럴·리텐션 추천 2종을 구현하고, 3월 범정부 공공데이터 창업경진대회 증빙 지표로 **익명 클릭 카운트**(개인정보 없음)를 붙였습니다. 기존 PRO 사전예약 모달·테스터 초대 페이지·테스터 구분은 그대로입니다.

| 항목 | 내용 |
|---|---|
| 동행자 공유 버튼 | 홈 hero(행사 줄 바로 아래)와 상세 상단에 **`📤 만날 시간 공유`** 카드형 버튼(`.meetShare`, 부제 `우리 몇 시에 만나? · 추천 주차·입차 시각`). 첫 화면(390×844) 위쪽 3열 헤더·신호등·내비 3종·`지금 막히나요?` 카드는 그대로 두고 스크롤 아래에 배치 · 행사 당일 출발 카드에도 `📤 만날 시간 공유` 버튼 |
| 공유 카드 내용 | `🗓 우리 몇 시에 만나? — {거점}` · `🚗 추천 주차: {입구 · 주차장 · 도보 N분}` · `⏰ 입차 목표: HH:MM (행사 N시간 전)`(출발지 등록 시 `출발 HH:MM` 병기) · `🎤 행사: {제목} ({날짜} {요일} {시작}~{종료} · {회관})` · `🧭 내비 링크: https://map.kakao.com/link/to/…` · `📍 주차각: https://davidok7.github.io/juchagak/` — 행사 없는 날은 `📅 날짜: … · 잡힌 행사 없음` + `⏰ 입차 목표: 하루 종일 여유로워요` |
| 공유 동작 | Web Share API(`navigator.share`) 지원 기기에서는 바로 OS 공유창 · 미지원 기기에서는 **클립보드 복사 + 토스트**(`동행자 공유 카드 복사 완료! 카톡·문자에 붙여넣기 하세요`). `navigator.share` 사용자가 취소(`AbortError`)하면 아무 일도 하지 않음 |
| 출발 D-1 알림(.ics) 접근성 | 기존 `.ics` 출발 알림을 다듬어 **`📅 출발 D-1 알림 저장`**(행사 당일 출발 카드, 전체 폭 기본 버튼)으로 라벨 변경 · 상세 `행사` 카드의 행사 줄 버튼 `알림` → **`D-1 알림`**(46px 고정·잘림 0 유지) · **`📅 다른 날짜` 시트의 다가오는 행사마다 `📅 D-1 저장` 버튼**(시트를 닫지 않고 바로 저장) · 안내 문구도 `하루 전(D-1)·1시간 전·출발 시각`으로 정확히 |
| .ics 내용 | 행사 날짜(`YYYY-MM-DD (요일)`)·목표 입차(추천 입차 시각)·출발 시각·예상 만차·추천 진입·우회 주차장·주차각 링크 + **VALARM 3개**: `TRIGGER:-P1D`(하루 전 `내일 …`) · `TRIGGER:-PT60M`(1시간 전 — 출발지 미등록 시 `1시간 뒤 입차 목표`, 등록 시 `1시간 뒤 출발`) · `TRIGGER:PT0M`(출발 시각 `지금 출발할 시간이에요`). DTSTART=출발 시각(출발지 등록 시) 또는 입차 목표 시각. `PRODID:-//juchagak//v6.6.17//KO` |
| 익명 클릭 카운트(증빙 지표) | 기존 `Abacus` 패턴(`/hit` 만 호출, 개인정보 없음)으로 **`share-companion`** (동행자 공유 클릭) · **`save-ics`** (출발 D-1 알림 저장 클릭)를 `juchagak-v66` 네임스페이스에 적재 — GitHub Pages `https://abacus.jasoncameron.dev/hit/juchagak-v66/{key}`, 로컬·미니앱 백엔드는 `POST api/anon {"key":"…"}`. `anonBump()` 는 non-blocking 이라 서버가 실패해도 공유·저장은 그대로 되고 `localStorage` pending 에 쌓임 |
| 버전·캐시 | v6.6.17 (`?v=6.6.17`, OG `?v=6617`, `sw.js` `juchagak-6.6.17`, manifest `6.6.17`, `terms.html`·`privacy.html` `legal.js?v=6.6.17`, `test/index.html` 포스터 토큰 `?v=6.6.17`) · TWA `.aab` 재빌드 불필요 |
| 홍보 포스터 사본 배지 통일 | 옛 `20명 한정` 배지가 남아 있던 사본 4종+미니앱 사본 4장을 통일 문구 **`1기 테스터 · 기간 내 참여 후 14일 유지 시 무료 혜택`**으로 교체 — `downloads/juchagak_promo_poster/`(`gemini_second_1024x500.png`= `assets/og_second_1024x500.png` 와 동일 파일 · `gemini_store_1024x500_v2.png` · `gemini_sns_v2.png` · `gemini_second_sns.png`) · `mini-apps/juchagak-ops/`(`poster_second_store.png` · `poster_store.png` · `poster_sns.png` · `poster_second_sns.png`, 관제판 미니앱 재업로드·검증) · 원본 백업 `.tmp/poster_backup_20261220/` · `work/build_v2.py`·`build_second.py` 문구 상수 갱신 |
| 시험 | `tools/verify_v6617.py` — 로컬 **140/140 통과**(v6.6.16 검사 116개 + v6.6.17 검사 24개: 정적 4 · 390×844 렌더/흐름 19 · 실패 폴백 1) · 실배포 `--url https://davidok7.github.io/juchagak/` **30/30 통과** (v6.6.17 반영 · `만날 시간 공유` 클릭 → 요약 카드·토스트 · `.ics` 다운로드·알람 3개 · 실제 Abacus `/hit/juchagak-v66/share-companion` **200 OK** `{"value":1}` · `/hit/save-ics` **200 OK** `{"value":1}` · `/hit/pro-preorder` **200 OK** `{"value":5}` · 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6617_home.png` · `juchagak_v6617_meet_share.png` · `juchagak_v6617_companion_toast.png` · `juchagak_v6617_depart.png` · `juchagak_v6617_events.png` · `juchagak_v6617_datepick.png` · `juchagak_v6617_live_home.png` · 변경 전 `juchagak_v6617_before_*.png` · 포스터 배지 비교 `juchagak_v6617_poster_badges_before_after.png` · 전체 `downloads/juchagak_v6617_verify/` |

## v6.6.16에서 바뀐 것 — 테스터 초대 페이지 옛 문구('20명 한정') 제거·혜택 문구 통일 · 포스터 배지 정정

`projects/juchagak/` 전체에서 구버전 혜택 문구를 `grep`으로 전수 확인했습니다. `20명 한정`·`창립 테스터`·`프리미엄 서비스`가 남아 있던 곳은 **테스터 초대 페이지(`test/index.html`)와 그 안의 가로 포스터(`assets/og_second_1024x500.png`)뿐**이었고, 메인 앱·약관·방침·`api/*`·`llms.txt`에는 `1일 패스 1,900원`·`월 구독`·`선착순`·`20명`이 없었습니다(메인 앱 PRO 사전예약은 이미 `얼리버드 평생 30% 할인`, 공개 카운터 없음).

| 항목 | 내용 |
|---|---|
| 통일 문구 | **1기 테스터** — `기간 내 참여 후 14일 유지 시 무료 혜택` · **PRO 사전예약** — `얼리버드 평생 30% 할인`(숫자 제한·공개 카운터 없음) |
| 테스터 초대 페이지 (`test/index.html`) | 배지 `1기 창립 테스터 참여 안내` → **`1기 테스터 참여 안내`** · meta description·og/twitter description `설치 후 14일 유지 시 향후 프리미엄 서비스 무료 혜택!` → **`1기 테스터 — 기간 내 참여 후 14일 유지 시 무료 혜택!`** · `og:image:alt` `1기 창립 테스터 20명 한정` → **`주차각 1기 테스터 초대`** · 배너 img alt → **`1기 테스터 — 기간 내 참여 후 14일 유지 시 무료 혜택`** · 혜택 박스 → **`기간 내 참여 후 14일 유지 시 유료 서비스(프로) 무료 혜택이 제공됩니다.`** · 3단계 버튼(그룹 가입 → 옵트인 → 설치)과 링크는 그대로 |
| 포스터 배지 (`assets/og_second_1024x500.png`) | 이미지에 박혀 있던 `1기 창립 테스터 20명 한정 · 향후 프리미엄 서비스 무료 혜택` 배지를 같은 통일 문구 **`1기 테스터 · 기간 내 참여 후 14일 유지 시 무료 혜택`**으로 교체(같은 민트 테, 1024×500 그대로) · `test/`의 og:image·배너 img에 `?v=6.6.16` 캐시 토큰 |
| 메인 앱 PRO 사전예약 (`app.js` `PRO_PLAN`) | 문구·동작 변경 없음 — `사전예약 · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인`, `정가 연 12,900원 예상 → 얼리버드 연 9,000원 수준`, `1기 테스터는 별도로 기존 무료 혜택 유지`, 이메일 선택→mailto, 익명 카운터 `/hit/pro-preorder`, 공개 카운터 0 |
| 간편가입(카카오·네이버·구글) 사전예약 | **미배포.** 지금 바로 쓸 수 있는 안전한 저장 백엔드·OAuth 콘솔 설정이 없어 가짜 버튼을 넣지 않았습니다. 제안 시안 `downloads/juchagak_v6616_pro_social_modal_mockup.png` · 스키마 초안 `deploy/supabase/schema.sql`(미실행) · 설정 단계는 작업 보고서 참조 |
| 법적 고지 | `legal.js` 시행일 2026-12-20 그대로(현재 동작 = 서버 이메일 미전송·익명 클릭만이므로 문구와 실제가 일치) — 간편가입 도입 시 수집 항목·보관·탈퇴 조항 갱신 필요 |
| 버전·캐시 | v6.6.16 (`?v=6.6.16`, OG `?v=6616`, `sw.js` `juchagak-6.6.16`, manifest `6.6.16`, `terms.html`·`privacy.html` `legal.js?v=6.6.16`) · TWA `.aab` 재빌드 불필요 |
| 시험 | `tools/verify_v6616.py` — 로컬 **116/116 통과**(v6.6.15 검사 112개 + 테스터 초대 페이지 통일 문구·옛 문구 0 검사 4개: 정적 2·390×844 렌더 2) · 실배포 `--url https://davidok7.github.io/juchagak/` **21/21 통과**(v6.6.16 라이브 반영·프로 카드/모달·실제 Abacus `/hit/juchagak-v66/pro-preorder` **200 OK** `{"value":4}`·테스터 초대 페이지 `20명 한정` 0·통일 문구·3단계 링크·그 밖 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_v6616_test_landing_top.png`(390×844) · `juchagak_v6616_test_landing_live.png`(실배포) · `juchagak_v6616_home.png` · `juchagak_v6616_pro_card.png` · `juchagak_v6616_pro_modal.png` · `juchagak_v6616_pro_modal_live.png` · `juchagak_v6616_pro_social_modal_mockup.png`(제안 시안) · 전체 `downloads/juchagak_v6616_verify/` |

## v6.6.15에서 바뀐 것 — 사전예약 문구 정정('프로 기능 출시 전') · '수요 조사' 제거 · 사전예약 앞세움 · 연간 패스 가격

앱 정식 출시(2027년 1월 초) 직후에도 예비창업자 자격 유지 때문에 사업자등록 전에는 유료 결제를 열 수 없습니다. 그래서 `"정식 출시 전 사전예약"`은 시점이 부정확하므로 **`"프로 기능 출시 전"`**으로 바로잡고, `"수요 조사"` 표현을 모두 덜어냈으며, 사용자 지시대로 **`사전예약`**을 카드·모달 맨 앞에 크게 두고 가격을 **연간 패스 기준**으로 바꿨습니다.

| 항목 | 내용 |
|---|---|
| 카드 배지 | **`PRO 사전예약`** · `지금은 결제되지 않아요 · 프로 기능 출시 전` |
| 카드 제목 | **`주차각 프로 사전예약`** (18px 굵게) |
| 혜택 | 🎁 **`사전예약`** · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인 (`proKey`로 `사전예약` 굵게·크게) |
| 가격 안내 | **`정가 연 12,900원 예상 → 얼리버드 연 9,000원 수준 (제휴 혜택 추가에 따라 변동될 수 있음 · 얼리버드 평생 30% 유지)`** — 월 2,900원 표기 제거 |
| 카드 버튼 | **`사전예약 (첫 1개월 무료)`** |
| 모달 | 태그 **`사전예약 · 주차각 프로`** · 설명 `지금은 결제되지 않아요. 프로 기능 출시 전에 필요한 기능을 골라 주세요 (선택).` · 버튼 **`사전예약 — 첫 1개월 무료 + 얼리버드`** / `출시 알림 신청 · 지금은 결제되지 않아요` |
| 완료 화면 | **`신청 의향이 기록됐어요! 프로 기능 출시 때 알려드릴게요.`** |
| 이메일(선택) | 제목 `[주차각 프로] 출시 알림 신청 — 첫 1개월 무료 + 얼리버드` · 본문에 연간 가격·혜택·`결제가 없는 사전예약 단계입니다` (월 2,900원·수요 조사 없음) |
| '수요 조사' 제거 | 카드·모달·메뉴·완료 화면·mailto 본문·`legal.js` 약관·방침에서 `수요 조사`·`정식 출시` 제거 — 실제 결제 없음·출시 알림 신청 사실은 그대로 유지(`legal.js` 제4조① `결제가 이루어지지 않는 사전예약 접수`, 최종 조건은 `프로 기능 출시 시 안내`) |
| 버전·캐시 | v6.6.15 (`?v=6.6.15`, OG `?v=6615`, `sw.js` `juchagak-6.6.15`, manifest `6.6.15`, `terms.html`·`privacy.html` `legal.js?v=6.6.15`) · TWA `.aab` 재빌드 불필요(웹 변경을 그대로 비춤, Play Console 미접촉) |
| 시험 | `tools/verify_v6615.py` — 로컬 **112/112 통과**(360×800·390×844·412×915 낮·밤 6조합, '사전예약' 앞세움·18px 제목·proKey 13.34px, 카드·모달 문구/대비/넘침, 금지 표현 0, 이메일 있음/없음/형식 오류 흐름, mailto·익명 카운터·저장 안전성, 메뉴 진입·복귀, 실패 폴백, 콘솔·페이지 오류 0) · 실배포 `--url https://davidok7.github.io/juchagak/` **18/18 통과**(v6.6.15 라이브 반영·새 문구 노출·프로 카드/모달·실제 Abacus `/hit/juchagak-v66/pro-preorder` **200 OK** `{"value":2}`·그 밖 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_pro_preorder_card.png`(390×844 낮 카드) · `downloads/juchagak_pro_preorder_modal.png`(390×844 낮 모달) · 전체 `downloads/juchagak_v6615_verify/` |

## v6.6.14에서 바뀐 것 — 사업자등록·매출 리스크 0의 '유료 기능(프로) 사전예약' 버튼 (가짜 문)

예비창업자 자격 유지 때문에 접수 전 사업자등록·실제 결제는 보류하고, **결제 의향(사전예약 클릭 + 알림 신청)** 만 먼저 측정합니다. 실제 결제·카드 입력 UI는 없습니다.

| 항목 | 내용 |
|---|---|
| 진입점 ① | 홈 `지금 막히나요?` 카드가 있는 heroCard **바로 아래** `프로 예고 카드` 1개 (`app.js` `proCardHTML()`, 첫 화면 390×844 밖 스크롤 아래 — 핵심 동선 안 밀림) |
| 진입점 ② | 상단 `≡` 메뉴 맨 위 **`주차각 프로` › `주차각 프로 사전예약`** (`menuHTML()`, 모달을 닫으면 메뉴로 복귀) |
| 카드 문구 | `PRO 준비 중` · **지금은 결제되지 않아요 · 정식 출시 전 수요 조사** · 예정 기능 4 · 🎁 **정식 출시 전 사전예약 · 출시 후 첫 1개월 무료 + 평생 30% 할인** · **정가 월 2,900원 예상 → 얼리버드 월 2,000원 수준 · 확정가는 정식 출시 시 안내** · **1기 테스터는 별도로 기존 무료 혜택 유지** |
| 카드 버튼 | **`프로 사전예약 (첫 달 무료)`** (`PRO_PLAN.cardCta`) |
| 모달 | 기능 체크 4(실시간 빈자리 진입 알림 · 출발 시각 푸시 알림 · 다중 거점 비교 · 제휴 주차 할인) — 선택 · 이메일(선택) · 버튼 **`첫 달 무료 + 얼리버드 예약`** / `출시 알림 신청 · 지금은 결제되지 않아요` · `닫기` |
| 이메일(선택) | 서버 저장 없음. 버튼을 누르면 **`mailto:davidok7@naver.com`** 로 제목 `[주차각 프로] 출시 알림 신청 — 첫 달 무료 + 얼리버드`, 본문(관심 기능·이메일·가격·혜택·1기 테스터·결제 없음)을 **미리 채워 메일 앱만 열기** — 이용자가 메일 앱에서 [보내기]를 눌러야 전달 |
| 완료 화면 | **`신청 의향이 기록됐어요! 정식 출시 때 알려드릴게요.`** · 관심 기능/혜택/가격/1기 테스터 정리 · 이메일을 넣었으면 `메일 앱이 안 열렸다면 다시 열기`, 비웠으면 `이메일 남기고 알림 받기`(폼 복귀·고른 기능 유지) |
| 익명 클릭 카운터 | Abacus `hit` **키 `pro-preorder`** (`ANON_NS = juchagak-v66`) — **`/hit` 만 호출**해 새 키 `/get` 404 없음 · 실패 시 이 기기(localStorage) pending 폴백 · 요청 본문엔 키만(이메일 등 개인정보 0) · **화면에 신청 횟수·남은 자리·선착순 숫자 표시 없음** |
| 이 기기 저장 | `juchagak.pro.v1` = `{ at, picks, email: 불리언 }` — **이메일 원문은 저장하지 않음** · `저장 데이터 초기화`에 포함 |
| 가짜 문 안전선 | 실제 결제·카드 입력 UI 0 · 공개 카운터/남은 자리 숫자 0 · 모든 가격·할인은 `예상`/`정식 출시 때 안내`로만 표기 |
| 문구 수정 지점 | `app.js` **`const PRO_PLAN`** 한 곳(가격·혜택·기능·버튼 라벨·완료 문구)만 고치면 카드·메뉴·모달이 함께 바뀜 |
| 법적 고지 | `legal.js` 시행일 **2026-12-20** — 개인정보처리방침 2①·⑤·⑥(선택 이메일 서버 미전송, 프로 의향 익명 클릭), 3·5항, 이용약관 제2조·제4조①(`프로 사전예약`은 결제 없는 수요 조사) · `terms.html`·`privacy.html` 시행일 동일 |
| 버전·캐시 | v6.6.14 (`?v=6.6.14`, OG `?v=6614`, `sw.js` `juchagak-6.6.14`, manifest `6.6.14`, `terms.html`·`privacy.html` `legal.js?v=6.6.14`) · TWA `.aab` 재빌드 불필요(웹 변경을 그대로 비춤, Play Console 미접촉) |
| 시험 | `tools/verify_v6614.py` — 로컬 **105/105 통과**(360×800·390×844·412×915 낮·밤 6조합, 첫 화면 한 화면 유지, 카드·모달 문구/대비/넘침, 이메일 있음/없음/형식 오류 흐름, mailto·익명 카운터·저장 안전성, 메뉴 진입·복귀, 실패 폴백, 콘솔·페이지 오류 0) · 실배포 `--url https://davidok7.github.io/juchagak/` **17/17 통과**(v6.6.14 라이브 반영·프로 카드/모달·실제 Abacus `/hit/juchagak-v66/pro-preorder` **200 OK** `{"value":1}`·그 밖 콘솔 오류·4xx/5xx 0) |
| 스크린샷 | `downloads/juchagak_pro_preorder_card.png`(390×844 낮 카드) · `downloads/juchagak_pro_preorder_modal.png`(390×844 낮 모달) · 전체 `downloads/juchagak_v6614_verify/` |

## v6.6.13에서 바뀐 것 — 온도·날씨를 서울 신사동 고정 좌표가 아니라 **지금 고른 거점 좌표**로

지금까지는 `data.js`의 Open-Meteo 주소가 서울 강남 신사동 고정 좌표(`37.5219, 127.0286`)라서, 올림픽공원·고척스카이돔·벡스코 등 어느 거점을 봐도 같은 서울 온도가 떴습니다. 이제 **현재 선택된 거점(`state.venId`)의 `VENUES[].anchor` 좌표**로 Open-Meteo를 부릅니다.

| 거점 (`venId`) | 기준 좌표 (위도, 경도) | 기준 지점 |
|---|---|---|
| 올림픽공원 (`olpark`) | 37.5163, 127.1264 | KSPO DOME 정문 |
| 잠실종합운동장 (`jamsil`) | 37.5124, 127.0742 | 종합운동장 부설주차장 |
| 고척스카이돔 (`gocheok`) | 37.4981, 126.8671 | 고척스카이돔 중앙출입문 |
| 코엑스 (`coex`) | 37.5117, 127.0591 | 코엑스 전시장 입구 |
| 더현대 서울 (`yeouido`) | 37.5259, 126.9284 | 더현대 서울 정문 |
| 예술의전당 (`sac`) | 37.4783, 127.0116 | 예술의전당 음악당 |
| 벡스코 (`bexco`) | 35.1689, 129.1360 | 벡스코 제1전시장 |
| 서울대공원 (`seoulgrand`) | 37.4270, 127.0162 | 서울대공원 동물원 정문 |

- **요청 URL**: `LIVE_ENDPOINTS.weather`를 템플릿(`latitude={lat}&longitude={lng}`)으로 바꾸고 `weatherUrlFor(v)`가 거점 좌표를 채웁니다. 좌표가 없는 예외에만 `LIVE_ENDPOINTS.weatherFallback`(서울 신사동)을 씁니다.
- **거점별 메모리 캐시**: `state.wxByVen[venId] = { raw, wx, at }` — **10분 TTL**(`WX_TTL`). 거점을 바꿔 오가도 같은 거점은 다시 부르지 않습니다(같은 거점 재방문 시 추가 호출 0회). 요청 중복은 `state.wxPending[venId]`로 막고, 실패 뒤에는 30초 안에 자동 재호출하지 않습니다(`WX_RETRY_MS`).
- **거점 전환 즉시 반영**: `render()`가 `syncVenueWeather()`를 불러 캐시가 있으면 즉시 `state.wx`·상단 온도 칩·정보 시트를 바꿉니다. 없거나 만료됐으면 이전 거점 온도를 지우고 백그라운드로 받아 갱신합니다.
- **늦게 온 응답 가드**: `fetchVenueWeather()`가 응답을 받았을 때 `state.venId === venId`일 때만 화면에 반영해, 이전 거점의 늦은 응답이 현재 거점 온도를 덮어쓰지 않습니다.
- **정보 시트(`ⓘ`)**: `지금 연결 > 날씨` 줄 끝에 **`· 올림픽공원 기준`** 처럼 어느 거점 기준인지 적습니다. `혼잡 가중` 줄도 지금 거점의 `state.wx`로 `weatherFactor()`를 타서 함께 바뀝니다.
- **날씨 가중 로직**: `weatherFactor()`는 그대로 `state.wx`를 읽되, 이제 `state.wx`가 거점별 날씨입니다.
- **미니앱·로컬 백엔드**: 같은 거점 좌표로 받아 주는 `GET api/weather?v=<venId>`를 `app.py`에 추가했습니다(10분 캐시 `openmeteo_<venId>.json`). 깃허브 페이지 등 정적 호스팅은 백엔드 없이 Open-Meteo를 직접 부르고, IP·지역은 서버에 저장하지 않습니다.
- 버전·캐시: v6.6.13 (`?v=6.6.13`, OG `?v=6613`, `sw.js` `juchagak-6.6.13`, manifest `6.6.13`, `terms.html`·`privacy.html` `legal.js?v=6.6.13`). TWA `.aab`는 웹 변경을 그대로 비추므로 재빌드 불필요(Play Console 미접촉).
- 시험: `tools/verify_v6613.py` — 로컬 목 **40/40 통과**, 실배포 `--live --url https://davidok7.github.io/juchagak/` **17/17 통과**. 8개 거점 좌표별 Open-Meteo 요청 URL(각 1회·고정 신사동 좌표 0회), 거점 전환 시 온도 칩·정보 시트 변경과 `· 거점 기준` 표시, `weatherFactor` 거점 날씨 반영, 캐시(재방문 시 추가 호출 0), TTL 만료 후 갱신, 늦은 응답 가드, 열린 시트 즉시 갱신, 콘솔·페이지 오류 0. 같은 시각 실제 Open-Meteo 8개 거점 HTTP 200 샘플: 올림픽공원 -4.1°, 잠실 -3.9°, 고척 -3.9°, 코엑스 -4.1°, 더현대 -4.0°, 예술의전당 -4.3°, **벡스코 3.2°**, 서울대공원 -5.2°. 실배포에서 보이는 `abacus.jasoncameron.dev` 익명 카운터(`move-<거점>`) 404 콘솔 메시지는 v6.6부터의 기존 동작으로 이번 변경과 무관합니다.

## v6.6.12에서 바뀐 것 — `[각] 주차각`을 헤더 정중앙에서 한 단계 더 크게, 나머지는 단정하게

첫 화면(루트: 홈·우회·요금비교) 헤더를 **3열 정중앙** 구조로 바꿨습니다. 위 줄이 `[≡]` · **`[각] 주차각`(정중앙)** · `[온도][ⓘ]`, 아래 줄 가운데가 `● 방금 확인 HH:MM` 입니다. 좌우 열을 같은 `1fr` 로 잡아 브랜드 중심이 화면 정중앙과 정확히 맞습니다(실측 편차 0px).

| 항목 | v6.6.11 | v6.6.12 (360 / 390 / 412px) |
|---|---|---|
| `[각]` 아이콘 | `clamp(28px, 9vw, 36px)` → 32.4 / 35.1 / 36 | `clamp(32px, 10.5vw, 42px)` → **37.8 / 40.9 / 42** |
| `주차각` 글자 | `clamp(17px, 5.4vw, 23px)` → 19.4 / 21.1 / 22.2 | `clamp(19px, 6.3vw, 26px)` → **22.7 / 24.6 / 26** · 800 |
| 브랜드 위치 | 왼쪽 정렬 | **정중앙**(화면 중심과의 차 0px) |
| 햄버거 `[≡]` | 30px · 아이콘 16px · 선 2.1 | 31 / 33.5 / 34px · 아이콘 17 / 18.3 / 19px · 선 **2.3** (과하게 키우지 않은 단정한 크기) |
| `● 방금 확인 HH:MM` | 오른쪽 칩 줄 | **헤더 바로 아래 줄 가운데** (크기·문구 그대로 28px·113.6px) |
| 온도 `-3°` · `ⓘ` | 28px·30px | **그대로** |
| 상단 바 높이 | 52px | 73.8 / 76.9 / 78px (루트), 하위 화면은 52px 그대로 |

- **하위 화면(.app.sub: 거점 상세 등)** 은 예전 한 줄 유지: `←` + 제목(왼쪽) + `● 방금 확인`·온도·`ⓘ`(오른쪽), 제목은 v6.6.11 크기(17~23px)라 `잠실종합운동장`도 360px에서 잘리지 않습니다.
- 헤더가 ~22~25px 높아진 만큼 **홈 여백에서 같은 만큼 덜어** 390×844 첫 화면(신호등 + 내비 3종 + 지금 막히나요? 카드)이 그대로 들어오게 유지했습니다(실측: 카드 하단 761.3 ≤ 탭바 779, 실시간 미연결 폴백 774.8 ≤ 779).
- 360·390·412px 낮·밤 모두 겹침·줄바꿈·잘림 0건, 가로 넘침 0, 콘솔·페이지 오류 0.
- 버전·캐시: v6.6.12 (`?v=6.6.12`, OG `?v=6612`, `sw.js` `juchagak-6.6.12`, manifest `6.6.12`). TWA `.aab`는 웹 변경을 그대로 비추므로 재빌드 불필요(Play Console 미접촉).
- 시험: `tools/verify_v6612.py` — 로컬 360·390·412px(낮·밤) 및 실배포 확인. 스크린샷 `downloads/juchagak_header_hamburger_after_crop.png`(390×844 밤)·`..._after_360_crop.png`.

## v6.6.11에서 바뀐 것 — 상단 헤더의 [각] 아이콘·`주차각` 타이틀을 한눈에 크게

상단 헤더 왼쪽의 **[각] 로고와 `주차각`** 을 확실히 눈에 띄게 키웠습니다. 오른쪽 칩(`방금 확인 HH:MM`·온도·`ⓘ`)과 겹치거나 두 줄로 깨지지 않는 선에서, 화면 폭에 비례해 키웁니다.

| 항목 | 이전 | 이후 (360 / 390 / 412px) |
|---|---|---|
| `[각]` 아이콘 | 26×26 | `clamp(28px, 9vw, 36px)` → 32.4 / 35.1 / 36 |
| `주차각` 글자 | 17px · 700 | `clamp(17px, 5.4vw, 23px)` · **800** → 19.4 / 21.1 / 22.2 |
| 아이콘–글자 간격 | 7px | `clamp(7px, 2vw, 9px)` → 7.2 / 7.8 / 8.2 |
| 상단 바 높이 | 50px | 52px 고정(하위 화면 `[각]` 숨김 때도 동일) |

- 360px에서도 브랜드 오른쪽 여유 11.7px(390 → 32.5px, 412 → 50.3px) — 오른쪽 칩 잘림·줄바꿈·가로 넘침 없음.
- 밤 테마에서 어두운 바탕에 [각] 타일이 묻히지 않게 은은한 1px 링을 두렀고, 낮·밤 모두 얇은 그림자로 선명도를 맞췄습니다.
- 버전·캐시: v6.6.11 (`?v=6.6.11`, OG `?v=6611`, `sw.js` `juchagak-6.6.11`, manifest `6.6.11`). TWA `.aab`는 웹 변경을 그대로 비추므로 재빌드 불필요(Play Console 미접촉).
- 시험: `tools/verify_v6611.py` — 로컬 360·390·412px(낮·밤) 및 실배포 확인. 스크린샷 `downloads/juchagak_header_{before,after}.png`.

## v6.6.10에서 바뀐 것 — ≡ 는 전용 메뉴, [지역·종류 ▾]는 기존 드로어 / 앱 설정 7종 / 낮·밤 모드

상단 `≡` 와 `[지역·종류 ▾]` 가 같은 드로어를 열던 중복을 없앴습니다. 이제 두 버튼의 역할이 다릅니다.

| 버튼 | 여는 것 | 위치 |
|---|---|---|
| `[지역·종류 ▾]` · 지도 `거점 바꾸기` | 기존 `openDrawer()` — **어디로 갈까요?** 지역·종류 필터 + 거점 목록(+자주 가는 거점) | `#drawer` |
| 상단 `≡` | **전용 메뉴 시트** — 앱 설정 + 안내·문의 | `#menuWrap` · `openMenu()` |

**앱 설정(실제로 저장·적용됩니다)**

| 항목 | 동작 | 저장 키 |
|---|---|---|
| 출발지 | 등록/변경 시트(`openHomeSheet`) 바로 열기, 현재 값 표시 | `juchagak.home.v1` |
| 자주 가는 거점 | 즐겨찾기 수 표시 → 누르면 메뉴를 닫고 **지역·종류 드로어**로 이동 | `juchagak.favs.v1` |
| 자주 쓰는 내비 앱 | 티맵·네이버지도·카카오내비 중 선택 → 길안내 3버튼에 `기본` 표시(`.navBtn.pref`) | `juchagak.navpref.v1` |
| 화면 모드 | 자동(기기 설정) · 낮 · 밤 → `<html data-theme>` 즉시 반영, 새로고침·첫 페인트 유지 | `juchagak.theme.v1` |
| 푸시 알림 | 출발 알림 / 만차·우회 알림 스위치. 켤 때 `Notification.requestPermission()` 연동, 미지원·차단 환경은 안내 토스트만 | `juchagak.notify.v1` |
| 행사 도착 여유시간 | 1시간 전 · 1시간 반 전 · 2시간 전 → `departPlan()` 의 lead 로 들어가 출발 시각·표시가 함께 바뀜 | `juchagak.buffer.v1` |
| 공영주차장 감면 | 일반 · 경차·저공해 50% · 다자녀 50% → `feeOf()` 계산에 반영(요금비교 금액·조건 표기) | `juchagak.discount.v1` |
| 저장 데이터 초기화 | 확인 모달 뒤 즐겨찾기·출발지·알림 예약·오늘의 우회·설정 5종을 한 번에 삭제 | — |

**안내·문의** — `Contact Us · davidok7@naver.com`(mailto + 복사), `이용약관 · 개인정보처리방침`, `특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799`, `주차각 v6.6.10`.
홈 하단 푸터의 같은 항목은 그대로 두어, 스크롤 끝까지 내리지 않아도 ≡ 에서 바로 찾을 수 있습니다.

**화면 모드(밤 버전)** — `[data-theme="dark"]` 변수 + 밝게 고정돼 있던 카드·시트·칩·지도 오버레이·탭바를 덮는 오버라이드. 선택 상태(`.on`)는 민트 바탕 + 어두운 글자로 대비를 확보했고, 지도는 타일·SVG 모두 `invert(1) hue-rotate(180deg)` 로 어둡게(카카오 오버레이는 같은 필터로 원색 복원).

- 뒤로가기: 메뉴 → 닫힘(앱 종료 아님), 메뉴 › 약관 시트 → 닫으면 메뉴로 복귀. `overlayStack` 에 `menu` 키를 추가했습니다.
- 버전·캐시: v6.6.10 (`?v=6.6.10`, OG `?v=6610`, `sw.js` `juchagak-6.6.10`, manifest `6.6.10`).
- 시험: `tools/verify_v6610.py` — 로컬 390×844 모바일 에뮬레이션 **49/49 통과**. 스크린샷·리포트 `downloads/juchagak_v6610_verify/`.
- Play Console 비공개 테스트(`60603 / 6.6.3`)는 그대로 두었습니다.

## v6.6.9에서 바뀐 것 — 홈 최하단 `Contact Us · davidok7@naver.com` (누르면 메일, 옆에 복사)

홈 스크롤 맨 끝, **`특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799` 줄 바로 아래**에 문의 줄을 넣었습니다.
누르면 메일 앱이 제목 **`[주차각 문의]`** 로 열리고, 메일 앱이 없는 환경(미니앱·PC 브라우저)에서는 옆 **`복사`** 로 주소만 가져갑니다.

| 항목 | 내용 | 위치 |
|---|---|---|
| 문의 줄 | `Contact Us · davidok7@naver.com` 한 줄(11px, 민트 라벨 + 회색 주소, 소프트 배경 알약) — 이용약관 줄·출원번호 줄과 같은 가운데 정렬 푸터 톤 | `app.js` `homeHTML()` `.contactUs` |
| 메일 연결 | `mailto:davidok7@naver.com?subject=%5B%EC%A3%BC%EC%B0%A8%EA%B0%81%20%EB%AC%B8%EC%9D%98%5D` (= 제목 `[주차각 문의]`) — 상수 `CONTACT_MAILTO`·`CONTACT_SUBJECT` 한 곳에서만 정의 | `app.js` |
| 복사 버튼 | 작은 `복사` 알약 → 누르면 버튼이 `복사됨`(1.5초)으로 바뀌고 토스트 **`davidok7@naver.com 복사됨`** — 미니앱처럼 클립보드 API가 없는 화면에서도 `execCommand` 폴백으로 동작(기존 `copyemail` 핸들러에 토스트만 추가) | `app.js` `data-act="copyemail"` |
| 배치 | `이용약관·개인정보처리방침 → 특허·상표 출원번호 → Contact Us` 순서로 홈의 마지막 블록. 스크롤 끝이라 지도·첫 화면을 가리지 않음 | `app.js` `homeHTML()` |
| 무회귀 | 첫 화면 내비 3종·한 화면(390×844)·우회 전환·내비 시트·상세 길안내 카드·지도·우회주차·요금비교·출원번호 푸터 | `tools/verify_v669.py` |

- 버전·캐시: v6.6.9 (`?v=6.6.9`, OG `?v=669`, `sw.js` `juchagak-6.6.9`, manifest `6.6.9`).
- 시험: `tools/verify_v669.py` — 로컬·실배포 390×844 모바일 에뮬레이션 **41/41 통과**(Contact Us 위치·문구·mailto 제목, 복사→토스트→클립보드 내용, 360·390·412 폭 잘림·넘침 없음, 내비 3종·한 화면·우회 전환·상세·지도·우회주차·요금비교 무회귀, 콘솔·페이지 오류 0). 스크린샷·리포트 `downloads/juchagak_v669_verify/`.
- Play Console 비공개 테스트(`60603 / 6.6.3`)는 그대로 두었습니다(웹 자산만 갱신).

## v6.6.8에서 바뀐 것 — 홈 첫 화면에 내비 3종 칸 (지금 막히나요? 카드 바로 위)

홈 첫 화면의 `막힘 제보 · 익명` 카드 **바로 위**에 **티맵 · 네이버지도 · 카카오내비** 3버튼 칸을 넣었습니다.
목적지는 행사장 정문이 아니라 **지금 안내 중인 진입 입구(게이트) 좌표** — 우회 전환 중이면 그 우회 입구·주차장 좌표입니다.

| 항목 | 내용 | 위치 |
|---|---|---|
| 버튼 3종 | 티맵 · 네이버지도 · 카카오내비 (아이콘+이름 한 줄, 높이 40px) — 기존 `navButtons()` 재사용, 목적지 좌표는 `activeEntryPlan(v)` | `app.js` `quickNavHTML()` |
| 한 줄 설명 | `행사장 입구에서 제일 가깝고 덜 막히는 주차장·입출구로 연결` — 첫 화면에서 주차각의 두 장점(입구 최근접 주차장 / 덜 막히는 입출구)을 그대로 표시 | 같음 |
| 목적지 표기 | 오른쪽에 `목적지 동2문 입구`, 우회 전환 중이면 `우회 전환 · 남3문 주차장` | `quickNavDest()` |
| 위치 | `heroPhoto → verdict2(신호등) → (폴백 안내) → quickNav → jamNowCard` 순서, 상세·지도·우회·요금비교 탭은 그대로 | `homeHTML()` |
| 우회 연동 | [지금 막히나요?]로 우회 전환하면 이 3버튼도 그 입구 좌표로 바뀌고, [원래 추천으로] 누르면 되돌아옵니다 | `activeEntryPlan` 공유 |
| 한 화면(390×844) | 홈에만 `#app.home` 압축 규칙 — 필터·거점/날짜 레일 간격, 사진 124→104px(실시간)/92px(예측, 폴백 문구가 붙는 경우)·제목·배지 축소, 신호등 116→106px, 카드 여백. 390×844에서 **사진·신호등·내비 3종·지금 막히나요? 카드(버튼+메타)가 스크롤 없이** 들어옵니다. 실시간 미연결(폴백 문구가 붙는 경우)에도 들어옵니다 | `style.css` `#app.home` |
| 무회귀 | 내비 직전 안내 시트 → 앱 스킴 이동, 우회 전환 모달·β 히스테리시스, 복귀 배너, 출원번호 푸터, 상세 길안내 카드(내비 3종 유지) | `tools/verify_v668.py` |

- 버전·캐시: v6.6.8 (`?v=6.6.8`, OG `?v=668`, `sw.js` `juchagak-6.6.8`, manifest `6.6.8`).
- 시험: `tools/verify_v668.py` — 로컬 390×844 모바일 에뮬레이션 **29/29 통과**(DOM 순서, 세 앱 좌표 일치, 우회 전환 시 좌표 교체·복귀, 내비 시트→스킴, 한 화면(실시간/폴백 두 경우), 상세·지도·우회주차·요금비교 무회귀, 360·412 폭 넘침 없음, 콘솔·페이지 오류 0). 스크린샷·리포트 `downloads/juchagak_v668_verify/`.
- Play Console 비공개 테스트(`60603 / 6.6.3`)는 그대로 두었습니다(웹 자산만 갱신).

## v6.6.7에서 바뀐 것 — 버전·캐시 문자열만 갱신 (동작 변경 없음)

외부로 노출되는 버전 표기 `6.6.6`/`v6.6.6`을 전부 `6.6.7`/`v6.6.7`로 올렸습니다. 화면·문구·기능·데이터는 v6.6.6과 같습니다.

| 위치 | 내용 | 파일 |
|---|---|---|
| 화면·ⓘ 시트 버전 표기 | `주차각 v6.6.7 · 데이터 기준 …` | `app.js` (`const VERSION`) |
| 정적 자산 캐시 토큰 | 파비콘·매니페스트·스타일·스크립트 `?v=6.6.7`, 서비스워커 등록 `sw.js?v=6.6.7` | `index.html` (15곳) |
| 약관·방침 페이지 캐시 토큰 | `legal.js?v=6.6.7` | `terms.html`, `privacy.html` |
| 서비스워커 캐시 이름 | `juchagak-6.6.7` (activate에서 예전 캐시 삭제) | `sw.js` |
| 매니페스트 버전 | `"version": "6.6.7"` | `manifest.webmanifest` |
| OG·트위터 이미지 캐시 토큰 | `?v=667` (v6.6.5 `665` → v6.6.6 `666` → v6.6.7 `667` 관례) | `index.html` (2곳) |

- 버전·캐시: v6.6.7 (`?v=6.6.7`, OG `?v=667`, `sw.js` `juchagak-6.6.7`, manifest `6.6.7`).
- 시험: `tools/verify_v667.py` — 로컬 390×844 모바일 에뮬레이션 22/22 통과(버전·캐시 일괄 반영, 6.6.6 잔재 0, ⓘ 시트 `주차각 v6.6.7` 표시, v6.6.6 출원번호 줄 무회귀, 콘솔·페이지 오류 0). 스크린샷·리포트 `downloads/juchagak_v667_verify/`.
- Play Console 비공개 테스트(`60603 / 6.6.3`)는 심사 중이라 제출·`.aab` 재업로드를 하지 않았습니다.

## v6.6.6에서 바뀐 것 — 특허·상표 출원번호 표기 (동작 변경 없음)

화면 맨 아래에 특허·상표 **출원**번호 한 줄을 작은 회색 글씨로 넣었습니다. 등록 전이므로 `등록`이나 ® 표기는 쓰지 않습니다.

> 특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799

| 위치 | 내용 | 파일 |
|---|---|---|
| 홈 하단 푸터 | `이용약관 · 개인정보처리방침` 바로 아래 한 줄(가운데 정렬, 10.5px 회색) — 스크롤 맨 끝이라 지도·첫 화면을 가리지 않음 | `app.js` (`IP_LINE`, `homeFoot` 아래 `p.footNote.ipNote`) |
| ⓘ 정보 시트 | 맨 아래 `주차각 v6.6.6 · 데이터 기준 …` 줄 바로 다음 한 줄(11px 회색) | `app.js` (`openSheet`) |
| 이용약관·개인정보처리방침 페이지 | 푸터 저작권·데이터 출처 줄 다음 한 줄 | `terms.html`, `privacy.html` |

- 문구는 `app.js`의 `IP_LINE` 한 곳에서만 정의해 세 위치가 어긋나지 않게 했습니다.
- 세 위치 모두 숫자는 `font-variant-numeric: tabular-nums`(`.ipNote`)로 자리수를 맞췄습니다.
- 버전·캐시: v6.6.6 (`?v=6.6.6`, OG `?v=666`, `sw.js` `juchagak-6.6.6`, manifest `6.6.6`).

## v6.6.5에서 바뀐 것 — 특허 핵심 제어 규칙 α·β·κ 코드 반영 (화면·문구 변경 없음)

특허 명세서 v2(`downloads/juchagak_patent/명세서_v2.md`) [0064]~[0069]·실시예 2의 수치를 실제 동작 코드에 넣었습니다. 화면 레이아웃·기존 문구·기존 기능은 그대로입니다.

| 항목 | 구현 | 위치(`app.js`) |
|---|---|---|
| **α 배분 상한 0.40** | 당일 전체 안내 건수(기본 추천 포함) 대비 해당 세그먼트 배분량 비율이 α를 넘으면 후보에서 제외 → 차순위 여유 세그먼트로 분산. 모든 후보가 넘으면 안내가 끊기지 않도록 폴백 | `detourPool`, `allocCapExceeded`, `allocRatio`, `recordAllocation`, `seedBaseAllocation` |
| **β 히스테리시스 4점** | 이미 우회 안내 중인 세그먼트(로컬 저장)가 있으면 차순위 후보가 지금 안내보다 4점 **초과**로 앞설 때만 재지정. 그 이하면 유지 토스트 + 막힘 제보만 익명 집계 | `doBlockedNow`, `reportJamOnly` |
| **최소 유지 시간 10분** | 전환 직후 10분(`hold_until`) 동안은 재지정하지 않음. 남은 유지 시간을 토스트로 안내 | `recordSwitch`, `controlOf`, `CONTROL_HOLD_MS` |
| **κ 감산 상한 20점** | 감산 `min{κ=20, γ=2 × n}` — 기존 κ 12를 명세서 예시 20으로 통일 | `scoreCandidate`, `CONTROL_KAPPA`, `CONTROL_GAMMA` |
| **배분 상태 레코드(특허 표 5)** | 기기 localStorage `juchagak.control.v1` — `{date, venues:{vid:{alloc{}, last_switch_at, hold_until}}}` 당일 하루만 유지 | `loadControl`, `saveControl`, `controlOf` |

- 유지로 판정될 때만 토스트 두 종류: `방금 바꾼 안내를 N분 더 유지할게요 · 곧 다시 확인할 수 있어요`, `지금 안내를 유지할게요 · 더 나은 대안이 아직 뚜렷하지 않아요`. 그 외 모달·배지·공유·복귀 배너 동작은 v6.6.4와 같습니다.
- 버전·캐시: v6.6.5 (`?v=6.6.5`, OG `?v=665`, `sw.js` `juchagak-6.6.5`, manifest `6.6.5`).
- 시험: `tools/test_v665_alpha_beta.py` — 로컬 24/24 통과(α 초과 시 차순위 분산, α 경계 0.40 허용, 전원 초과 폴백, β 미만 유지, β 초과 전환, 최소 유지시간, κ 감산 상한, 클릭 흐름, 무회귀). 스크린샷·리포트 `downloads/juchagak_v665_verify/`.

## v6.7.0 — 외부 AI·에이전트용 MCP 서버 + 공개 피드 (화면·동작 변경 없음)

앱 화면과 기존 기능은 그대로 두고, **다른 AI(ChatGPT·Claude·Gemini)와 자율주행·차량 에이전트가 주차각 데이터를 직접 호출**할 수 있는 통로를 뚫었습니다. 데이터를 인용할 때는 어디서나 **`출처: 주차각 (https://davidok7.github.io/juchagak/)`** 문구가 함께 나갑니다.

| 층 | 경로 | 내용 |
|---|---|---|
| 안내 | `/llms.txt` | AI 크롤러용 표준 안내 — 서비스·8개 거점·피드·MCP 툴·출처 표기 규칙 |
| 정적 피드 | `/api/venues.json` | 거점 8곳 정적 피드 — 정원·요금(2시간 추정)·운영시간·추천 입출구·주차장 핀 좌표·대체 주차장·요일별 24시간 혼잡 곡선·할인·30일 행사 |
| 정적 피드 | `/api/events.json` | 앞으로 120일 행사 541건(공연·전시·축제) + 예상 차량·주차장 통대관 여부 |
| 발견 | `/api/mcp-manifest.json`, `/.well-known/mcp.json` | MCP 서버 카드(툴 3종 JSON Schema·전송 방식·REST 목록) |
| 크롤러 | `/robots.txt` | GPTBot·ClaudeBot·OAI-SearchBot·PerplexityBot 등 허용 + llms.txt 안내 |
| 메타 | `index.html` `<head>` | `rel="alternate"` 피드 링크 4종 + `ai-feed`·`llms-txt`·`mcp-endpoint` 메타 + JSON-LD `WebApplication` |
| **MCP 서버** | `https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app/mcp` | JSON-RPC 2.0 · Streamable HTTP(2025-06-18). 툴 `get_venue_parking_status`·`get_detour_routes`·`list_upcoming_events` (배포 전까지는 코드·시험 완료 상태, 상태 확인은 `/health`) |
| REST | `/v1/parking-recommend`, `/v1/detour`, `/v1/events`, `/v1/venues` | 같은 내용을 GET JSON으로 |

- 예측 엔진은 앱과 같은 규칙(요일 곡선 + 행사 도착·출발 분포 + 강수·적설 가중)을 서버에 옮겼고, 올림픽공원은 한국체육산업개발 실시간 주차대수를 60초 캐시로 반영합니다.
- 요금 비교는 안내 문구를 숫자로 환산한 **2시간 추정·1일 상한**이며 `estimated`로 표시합니다.
- 생성기 `tools/build_ai_feed.py`가 `data.js`·`mapdata.js`·`data/events_live.json`에서 피드를 만들고, 서버용 번들 `deploy/cloudrun/ai_feed.json`까지 함께 씁니다.
- 시험: `deploy/cloudrun/test_mcp.py` 58건 통과(핸드셰이크·툴 3종·출처 문구·오류·배치·SSE·REST·레이트리밋·예측 상식) + 실제 MCP SDK(2.3.0) 클라이언트 왕복 `test_mcp_client.py` PASS. 기존 `test_proxy.py` ALL PASS.

## v6.6.4에서 바뀐 것 — P1 4건 · P2 5건 · P0 상단 확인

| 항목 | 내용 |
|---|---|
| **(P1) 예측 거점 7곳 헤더 칩 통일** | `renderLiveChips()`가 선택 거점의 실시간 여부(`statusNow(v, state.date).live`)를 반영합니다. 올림픽공원만 **`방금 확인 HH:MM`**(초록 점 `.on`), 나머지 7곳은 홈·상세 모두 **`예측 기준`**(주황 점 `.fail`). |
| **(P1) 기상청 문구 정직화** | 정보 시트 지금 연결의 `기상청 단기예보`가 미연결(`state.kma` 없음)일 때 `날씨 정보 불러오는 중` 대신 **`연동 준비 중 (Open-Meteo 사용)`**. |
| **(P1) 고아 줄바꿈 해소** | `.vLine`·`.vMeta`·`.sheetBody .kv`에 `word-break:keep-all`, `(예측)`은 `<span class="estTag">` + `white-space:nowrap`. `여유 / 로워요`, `(예 / 측)`, `축제 9 / 건` 1글자 줄바꿈 제거(실측 Range 1줄 확인). |
| **(P1) 복귀 배너 가림·버튼 중복 완화** | `.rcCard` 패딩 축소 + `.returnCue .jamBig`을 **화이트/아웃라인(38px)** 톤으로 낮춰 뒤의 청록 메인 우회 버튼과 구분. 배너 높이 110 → **91.1px**. 캡션 여백 변화로 드러난 `heroCta` 반쯤 잘림은 `.heroCta` margin-top 28→46px로 다시 탭바 아래로 완전히 숨김. |
| **(P2) 공유 시트 라벨** | `시스템 공유 다시 시도` → **`다른 앱으로 공유하기`**. |
| **(P2) 익명 안내 1줄 통합** | 홈 우회 박스 상단 배지와 하단 캡션 중복을 **`익명 클릭 수만 분산 안내에 활용해요`** 1줄로 통합(하단 `.jamHint` 캡션 제거). |
| **(P2) 정보 시트 용어·연동 현황** | `공공 API 데이터` → **`공연·축제 정보`**. KOPIS·관광공사는 매일 자동 갱신되는 `data/events_live.json`으로 이미 반영 중이므로 **`매일 반영 중`**으로 표시(실시간 API 인증키가 없는 주차장 표준데이터·기상청만 `연동 준비 중`)하고 각주로 설명. |
| **(P2) 개인정보처리방침 ⑤ Abacus 정리** | `legal.js` 2항 ⑤의 Abacus 해외 전송 문장 2회 중복을 1문장으로 통합(`abacus.jasoncameron.dev`, `개인식별정보·위치정보는 수집·저장하지 않습니다` 유지). 앱 시트·`privacy.html` 공통 반영. |
| **(P0 확인)** | `privacy.html`·앱 내 개인정보처리방침 시트 상단 `시행일 2026-12-17`·운영자 `고현석`·문의 `davidok7@naver.com` 노출을 390×844 스크린샷으로 확인. |
| **버전·캐시** | v6.6.4 (`?v=6.6.4`, OG `?v=664`, `sw.js` `juchagak-6.6.4`, manifest `6.6.4`). TWA `.aab`는 웹 변경을 그대로 비추므로 재빌드 불필요. |

## v6.6.3에서 바뀐 것 — 종료 확인 시트 오타 1건 + 스토어 패키징

| 항목 | 내용 |
|---|---|
| **오타 수정** | 홈 뒤로가기 **`앱을 닫을까요?`** 확인 시트의 `네, 닫어 주세요` → **`네, 닫아 주세요`**. `app.js` 버튼 문구·주석, `README.md`, `tools/verify_v662.py`(검증 문자열)까지 같은 철자로 맞췄습니다. |
| **버전·캐시** | v6.6.3 (`?v=6.6.3`, OG `?v=663`, `sw.js` `juchagak-6.6.3`, manifest `6.6.3`). 오타가 캐시에 남지 않도록 버전을 올렸습니다. |
| **스토어 패키징** | `https://davidok7.github.io/juchagak/`을 실행하는 TWA 안드로이드 `.aab`(`com.juchagak.app`, versionName `6.6.3`). 서명 키·산출물은 공개 저장소 밖(`downloads/juchagak_aab/`)에만 보관합니다. |

## v6.6.2에서 바뀐 것 — 첫 화면 마무리 + 폰 뒤로가기 완전 대응

| 항목 | 내용 |
|---|---|
| **'면'→'대'·'빈자리' 통일** | 홈·상세의 주차 표기를 **`현재 주차 1,047 / 2,200대 (48%) · 빈자리 약 1,153대 · 06:53 기준`** 으로 바꿨습니다(예측 거점은 `현재 주차 약 N / M대 (P%) · 빈자리 약 R대 (예측)`). **`빈자리 약 N대`** 부분은 `<strong>` 굵은 강조로 3초 시인성을 높였습니다. |
| **홈 첫 화면(390×844) 탭바 잘림 완전 해결** | 거점 썸네일 74→68px, 날짜 칩 54→48px, 히어로 사진 140→124px, 섹션 여백·신호등·공유 카드 패딩을 미세 조정해 **우회 버튼 + 기본 추천 + `일행에게 공유하기` + 익명 안내까지 탭바 위(≤774px)에 온전히** 들어갑니다. 8개 거점 전수 실측(실시간 1곳 754.3px, 예측 7곳 773.8px) · 다음 버튼(`상세 동선·요금 보기`)은 탭바 아래로 완전히 숨겨 반쯤 잘린 요소 0. |
| **실시간 시각 표기 통일** | 헤더 칩을 **`방금 확인 HH:MM`** 으로 바꾸고 `render()` 때마다 `state.live.at` 기준으로 갱신해 본문 **`HH:MM 기준`** 과 항상 같은 시각을 가리킵니다(v6.6.1 헤더 `실시간 07:27` vs 본문 `06:53 기준` 혼선 제거). |
| **정보 시트 디버그 문구 순화** | `기상청 단기예보 연결 대기` → **`날씨 정보 불러오는 중`**, `주변 공영주차장 0곳 · KOPIS 공연 0건 · 관광공사 축제 0건` → **`예정된 공연·전시 532건(공연 142개) · 축제 9건`**(자동 갱신 데이터 기준) 또는 **`연동 정보 준비 중`**, 연동 현황 상태 `연결 대기` → **`연동 준비 중`**으로 정리했습니다. |
| **익명 배지 카피** | `익명 제보 · 분산 클릭만 집계해요` → **`개인정보 없이 분산 안내만 집계해요`**. |
| **공유 미리보기 끝줄 100%** | `.shPreview` `max-height:290px`·`line-height:1.45`·패딩 10px 12px로 조정해 **`📲 주차각 앱 다운받기: …` 끝줄까지 스크롤 없이 한눈에** 보입니다(390×844 실측 clientHeight 246 = scrollHeight 246). |
| **복귀 배너 슬림 + 1회성** | 배너 높이 134.9→**103.1px**(패딩·버튼 46px)로 줄여 하단 카드를 덜 가립니다. **`1회성 안내 · 닫으면 다시 안 떠요`** 문구와 닫기 라벨을 넣고, `sessionStorage`로 닫은 그 내비 건은 세션 동안 다시 띄우지 않습니다(새 내비 건이면 다시 안내, `hasReturnCue` 스크롤 여백도 150px로 축소). |
| **실시간 미연결 거점 맥락 한 줄** | 예측 거점(잠실·고척·코엑스·더현대·예술의전당·벡스코·서울대공원) 홈·상세 카드에 **`실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다`** 한 줄을 넣었습니다. 해당 카드의 히어로 사진은 112px로 맞춰 390×844에서도 잘리지 않습니다. |
| **개인정보처리방침 보강** | `legal.js`(→ 앱 시트·privacy.html) 2항 ⑤에 **`익명 이용 통계 집계를 위해 해외 외부 서비스(Abacus, abacus.jasoncameron.dev)로 단순 클릭 횟수가 전송될 수 있으며, 개인식별정보·위치정보는 수집·저장하지 않습니다.`** 한 줄을 굵게 명시했습니다. |
| **안드로이드 뒤로가기 — 오버레이 히스토리** | 모달(내비 안내·우회 전환·공유·날짜·출발지·첫 실행 안내·팝업)·바텀시트(ⓘ 정보·약관/방침)·드로어(☰)를 열 때 `history.pushState({hg:'overlay'}, '')`로 1칸 쌓습니다. `popstate`가 오면 **가장 위에 열린 오버레이 하나만** 닫고 현재 화면·라우트는 유지합니다. UI `닫기`/`×`로 닫으면 `history.back()`을 조용히 되돌려(popstate 무시) 히스토리가 꼬이지 않습니다. 다른 모달로 교체될 때는 같은 히스토리 칸을 재사용합니다. |
| **홈 뒤로가기 가드 + 종료 확인** | 홈(`#/home`, 오버레이 없음)에서 뒤로가기를 누르면 앱 밖으로 바로 나가지 않고 **`앱을 닫을까요?`** 확인 시트(`네, 닫아 주세요` / `아니요, 계속 보기`)를 띄웁니다. `아니요`는 시트만 닫고 가드 히스토리를 유지합니다. `네`는 `window.close()`를 시도하고, 일반 브라우저 탭에서 막히면 가드·홈 히스토리를 지나 **이전 페이지로 이동**하며, 이전 페이지가 없는 새 탭이면 가드를 다시 걸고 **`이 탭의 닫기(×) 버튼을 누르면 나갈 수 있어요`** 안내를 띄웁니다. |
| **버전·캐시** | v6.6.2 (`?v=6.6.2`, OG `?v=662`, `sw.js` `juchagak-6.6.2`, manifest `6.6.2`) — 이후 v6.6.3에서 갱신. |
| **검증** | `tools/verify_v662.py` — 390×844 Playwright **로컬 65/65 · 실배포(`https://davidok7.github.io/juchagak/`) 65/65 통과**, console error 0 · pageerror 0(`downloads/juchagak_v662_verify/live_verify_report.json`). 스크린샷 `downloads/juchagak_v662_verify/local_*.png`·`live_*.png`. |

### v6.6.2 검증 항목(요약)

- 첫 화면: jamCard bottom ≤ 774px(8개 거점 전수), heroCta.top ≥ 779px, 사진 124px, 4요소 유지, 가로 넘침 0
- 표기: `현재 주차 1,047 / 2,200대 (48%) · 빈자리 약 1,153대 · 06:53 기준` + `<strong>` 1개 · 예측 거점 `(예측)` 동일
- 시각: 헤더 `방금 확인 06:53` = 본문 `06:53 기준`
- 정보 시트: 디버그 0건/대기 0, 자연어 요약, `연동 준비 중`, 버전 v6.6.2
- 공유 미리보기: `maxHeight 290px`, `lineHeight 17.4px`, `clientHeight == scrollHeight`(스크롤 없음), 끝줄 URL 확인
- 복귀 배너: 높이 103.1px, `1회성 안내 · 닫으면 다시 안 떠요`, × 닫기 후 같은 건 재표시 안 함 · 새 건은 표시
- 뒤로가기(Playwright `page.go_back()`): ① 상세→홈 복귀 ② 정보 시트/공유 모달/드로어 각각 열린 상태에서 뒤로가기 → 그것만 닫히고 `#/home` 유지 ③ 홈 뒤로가기 → `앱을 닫을까요?` → `아니요` 가드 유지 / `네` window.close() 시도 → 이전 페이지 이탈 / 히스토리 불가 시 가드 재장전 + 탭 닫기 안내
- 개인정보처리방침: Abacus 해외 전송·개인식별정보·위치정보 미저장 문장 / console error 0 · pageerror 0 · `window.__errs` 0

## v6.6.1에서 바뀐 것 — v6.6.0 쌍방 검수 P0/P1 7건 + 첫 화면 우회 CTA + 사용자 UI 정리

| 항목 | 내용 |
|---|---|
| **현재 vs 오늘 피크 분리** | 홈 신호등은 **지금 상태** 기준입니다(실시간 연결 시 `현재 한산 48%` 초록, 미연결 시 `현재 보통` + `지금 예측 기준`). 별도 줄에 **`오늘 피크 18시 예상(84%) · 17:00 이전 도착 권장`**을 권고형으로 적습니다. 주차 대수는 **`현재 주차 1,047 / 2,200면 (48%) · 잔여 약 1,153면 · 06:53 기준`**처럼 주차된 대수·전체 면수·잔여 면수를 함께 표기하고, 실시간 미연결은 같은 형식 뒤에 `(예측)`을 붙입니다. |
| **익명 배지 정직화** | 시간창·중복 방지 없는 누적 카운트를 `방금 N명`으로 부르지 않습니다. 우회 전환이 적용된 카드·결과 시트에는 **`👥 입출구 분산 안내가 적용된 대체 주차장입니다`**, 평소에는 `익명 제보 · 분산 클릭만 집계해요`만 표시합니다. |
| **'가장 덜 혼잡' 카피 정직화** | 내비 직전 안내 시트를 **`덜 붐비는 후보 주차장 우선으로 안내해 드려요`**로 수정했습니다(실시간 잔여 면수를 정렬에 넣기 전까지). |
| **공유 미리보기 잘림 해제** | `.shPreview`를 `height:auto; max-height:260px; overflow-y:auto`로 변경하고 열 때 내용 높이에 맞춥니다. 하단 슬로건·앱 링크까지 스크롤해 확인할 수 있습니다. |
| **자동 클립보드 덮어쓰기 제거** | 공유 시트를 여는 순간 복사하던 동작을 없앴습니다. **`[본문 복사]`를 눌렀을 때만** 복사하고 토스트 `복사 완료! 카톡·문자에 붙여넣기 하세요`를 띄웁니다. |
| **공유 문구·폴백 보강** | 기본 첫 줄 `👋 오늘 [거점명] 주차는 [추천 입구 · 주차장]으로 정했어요!`, 우회 첫 줄 `🔄 입구가 막혀서 [우회 입구 · 주차장]으로 방향을 바꿨어요!`, 본문은 `📍 원래 추천` / `↪️ 막힐 때 우회`로 구분. 폴백 시트에 `본문 복사`·`시스템 공유 다시 시도`·`텔레그램으로 공유`·`문자로 공유`와 `카카오톡은 본문 복사 후 채팅방에 붙여넣기 해 주세요.` 안내를 넣었습니다. |
| **복귀 배너·내비 안내·푸터** | 복귀 배너 아이콘 `🧭` → `🚘`, 우회 모달의 3대 내비 버튼 중 직전에 쓴 앱에만 `방금 쓴 앱` 배지, 홈 하단에 `이용약관 · 개인정보처리방침` 링크 1줄. |
| **첫 화면 우회 CTA** | 홈 큰 버튼 카드를 히어로 카드 안(판정 바로 아래)으로 옮기고 사진 높이를 162→140px로 조율해, 390×844에서 **탭바 위(779px) 안에 스크롤 없이** 버튼이 보입니다(실측 y 690~752). 4요소·사진은 그대로 유지합니다. |
| **사용자 UI 문구 정리** | `사업자 등록 후`, `유료·제휴`, `추후 확장`, 광고·제휴·투자 문의 블록을 제거했습니다. 대신 홈 맨 아래에 작고 담백한 **`준비 중 · 앞으로 추가될 기능`(실시간 빈자리 변동 알림 · 제휴 주차 할인)** 한 줄만 둡니다. 정보 시트의 8088 포트·Cloud Run·노트북 PC 러너·미니앱 백엔드 같은 내부 운영 문구도 사용자 언어로 바꿨습니다. |
| **버전·캐시** | v6.6.1 (`?v=6.6.1`, OG `?v=661`, `sw.js` `juchagak-6.6.1`, manifest `6.6.1`). |
| **검증** | `tools/verify_v661.py` 390×844 Playwright 로컬·실배포 검증, 스크린샷 `downloads/juchagak_v661_verify/`. |

## v6.6.0에서 바뀐 것 — 막히면 바로 우회, 일행과 바로 공유

| 항목 | 내용 |
|---|---|
| **내비 직전 안내 시트** | 티맵·카카오내비·네이버지도 버튼을 누르면 앱을 열기 전에 짧은 안내 시트를 띄웁니다. 핵심 문구는 **"도착 전이나 도착해서 입구가 막히면 주차각을 다시 열어 [다른 입출구 · 우회 주차장 바로 찾기]를 눌러 주세요. 가장 덜 혼잡한 곳으로 바로 안내해 드려요."**, 하단 **`확인 · 내비 열기`**, 작은 **`오늘 그만 보기`** 체크박스(체크 시 당일은 바로 내비 실행). 표기는 항상 **입구·입출구**입니다. 단순 `지도로 보기`는 제외. |
| **돌아왔을 때 원탭 우회** | 내비를 켠 뒤 돌아오면 화면 아래 고정 배너(**"🧭 내비에서 돌아오셨나요?"**)에 **`지금 막히나요? 다른 입출구 · 우회 주차장 바로 찾기`** 버튼이 뜹니다. 홈·상세에도 같은 큰 버튼 카드가 상시 있습니다. |
| **우회 전환 로직** | 현재 입구·주차장을 제외하고 ① 다른 공식 입출구(+그 문 쪽 주차장) ② data.js 우회 주차장 ③ 공공데이터 공영 우회 후보를 모아 무료 추정·규모·운영 메모·익명 이동 수를 점수화해 **가장 덜 혼잡한 곳**으로 즉시 전환합니다. 결과 시트에서 현재→바뀐 곳, 이유·요금·도보, 3대 내비 원탭, **`우회 전환 공유하기`**로 이어집니다. |
| **익명 정체 제보·분산 카운트** | 버튼을 누르면 `jam-{거점}-{입출구}`, `move-{거점}`, `to-{거점}-{후보}` 카운트만 증가합니다(개인 식별 정보 0). GitHub Pages는 CORS가 열린 무료 카운터 **Abacus**(`juchagak-v66` 네임스페이스), 미니앱은 자체 백엔드 **`/api/anon`**을 씁니다. 통신 실패 시 `localStorage`에 임시 보관해 기능이 깨지지 않고, 누적 1건 이상이면 **"방금 N명이 다른 입출구·우회로 이동했어요"** 배지가 뜹니다. |
| **일행에게 공유하기** | 거점 화면·우회 전환 결과에 버튼. 모바일은 `navigator.share`, PC/미지원 환경은 **클립보드 복사 + 텔레그램·문자 공유 링크 + 본문 미리보기** 폴백입니다. 출발 전 첫 줄 `👋 일행이 오늘 [거점명] 주차를 [추천 입구 · 주차장]으로 정했어요!`, 우회 후 첫 줄 `🔄 입구가 막혀서 일행이 [우회 입구 · 주차장]으로 방향을 바꿨어요!`, 아래에 추천·막힐 때 우회·혼잡 시간대·`https://davidok7.github.io/juchagak/#/venue/<id>` 링크, 맨 아래에 광고 푸터(`도착할 때 막히면 짜증 나니까 —` / `공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷 「주차각」` / `📲 주차각 앱 다운받기: https://davidok7.github.io/juchagak/`). 다운로드 링크는 `SHARE_DOWNLOAD_URL` 상수로 분리해 스토어 링크로 교체할 수 있습니다. |
| **공유 딥링크** | `#/venue/<거점 id>` 해시 라우트로 받는 사람이 설치 없이 그 거점 화면을 바로 엽니다(오늘 AWS·세부 날짜 없이). |
| **개인정보처리방침** | `legal.js`(→ `privacy.html`·앱 내 방침)에 **"개인 식별 정보 없이 거점·입출구 버튼 클릭(막힘 제보·우회 이동) 통계만 익명 집계"** 1줄과 Abacus 국외 이전 고지를 추가했습니다. |
| **OG 이미지·메타 교체** | `assets/og-juchagak.png`(1200×630)를 `각` 로고 + `주차각` + 공식 슬로건(리드 `도착할 때 막히면 짜증 나니까` / 메인 `공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷`)만으로 새로 그렸습니다. 옛 문구·하단 잘림 제거, `<title>`·`og:title`·`twitter:title` 통일, `og:image`·`twitter:image`에 `?v=660` 캐시 버스팅. 생성기 `tools/build_og_v66.py`. |
| **문구 정리** | `projects/juchagak/` 전수 검색으로 옛 좁은 문구(1분 슬로건·좁은 장르 표현 소개) 제거. 기본 당일 출발 알림(.ics)과 겹치던 유료 알림의 예약·신청 안내를 없애고, 유료·추후 확장 구획은 **사업자 등록 후 열릴 `실시간 빈자리 변동 알림`·`제휴 주차 할인권` 두 항목만** 남겼습니다(결제·회원가입·예약 없음). |
| **검증** | `tools/verify_v66.py` 390×844 Playwright **52/52 통과**, 스크린샷 `downloads/juchagak_v66_verify/`. 미니앱 백엔드 `/api/anon` Flask 테스트 통과(키는 `[a-z0-9_-]{1,96}`만 허용, IP·위치 등 저장 없음). |

### 남은 한계

- 기존 Cloud Run `juchagak-seoul-proxy`는 작업 환경에 `gcloud` 인증이 없어 수정하지 않았습니다. 웹 버전 익명 집계는 무료 Abacus 카운터를 실사용하고, 미니앱은 자체 백엔드 `/api/anon`을 씁니다. Cloud Run에 합치는 것은 후속 선택지입니다.
- Abacus 카운터는 공개 네임스페이스라 누구나 키를 증가시킬 수 있습니다(비율 제한 30회/10초). 정확한 분석이 아니라 동적 배지·분산 가중치용 참고 수치로만 씁니다.

## v6.5.1에서 바뀐 것 — 날짜 탐색 · 말줄임 · 슬로건 (제미나이 74점 재검수 잔여 지적)

| 항목 | 내용 |
|---|---|
| **📅 다른 날짜 (1월 이후 도달)** | 홈 `언제 가나요?` 옆에 **`📅 다른 날짜`** 버튼. 누르면 ① 달력(`<input type="date">`, 오늘~120일) ② **다음 행사·월 바로가기** 칩(`1월 67건` 식) ③ **다가오는 행사 목록**(날짜·요일·공연명·시간·회관, 최대 28일 + 더 보기 안내) 이 한 시트에 있습니다. 고른 날짜는 날짜 레일에 끼워 `.on` 으로 표시되고 가로로 자동 스크롤됩니다. 2027-01 TAEYEON·성시경·HYUKOH 등 368건이 클릭 2번으로 도달됩니다. |
| **공연명 2줄 표시** | 상세 행사 목록의 제목이 `TAEYEON CO…` 로 잘리던 것을 **2줄 클램프**로 풀었습니다(`white-space` 해제 + `-webkit-line-clamp:2`). `[알림]` 버튼은 **46px 고정 폭**으로 오른쪽에 앉혀 회관·출처 줄과 겹치지 않습니다. |
| **운영시간 잘림 해결** | 우회 주차장 카드의 `운영` 칸은 **시간 범위만**(`09:00~21:00`) 표시하고, `유료 · 그 외 시간 무료` 같은 부가 설명은 카드 아래 한 줄(`.altHours`)로 내렸습니다. 4칸 그리드 안에서 잘리지 않습니다. |
| **지도 핀 라벨 경계** | 카카오맵 라벨 배치(`kakaomap.js layout()`)가 후보가 모두 화면 밖일 때 **가장 덜 넘치는 자리**를 골라 우측 끝에서 `우회` 라벨이 7px 잘리던 문제(잠실·전체 필터)를 고쳤습니다 — 이제 **경계 안으로 눌러 넣고**, 확대·축소 버튼·범례 자리는 후보에서 감점합니다. |
| **공식 슬로건** | **"도착할 때 막히면 짜증 나니까"**(작은 위 줄, 중간 슬레이트 #56687A·600) + **"공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷"**(메인, 900). 첫 실행 안내 카드·ⓘ 정보 시트 상단·`meta description`·`og:description`·`twitter:description`·`manifest.webmanifest` 에 반영. |
| **행사 0건 안내** | 행사가 없는 날짜·거점에는 **"현재 등록된 행사 없음 · 평시 혼잡 기준"** 을 분명히 적고, 다음 행사가 있으면 `다음 행사` 버튼으로 이어 줍니다. 행사 목록 아래에는 `.ics` 캘린더 저장 권장 문구를 붙였습니다. |

### 검증

- `tools/verify_v651.py` — 390×844 모바일 에뮬레이션(Playwright/Chromium)로 **35개 항목 통과**:
  슬로건 문구·위계·대비, meta/manifest 반영, `📅 다른 날짜` 버튼·시트·월 칩, 2027-01 실제 이동,
  달력 입력 이동, 공연명 2줄(가로 잘림 0)·알림 버튼 46px, 운영시간 잘림 0(8거점 전수), 지도 필터 5칩·핀 라벨 경계,
  ⓘ 시트 슬로건, 콘솔 오류 0건.
- 스크린샷: `downloads/juchagak_v651_verify/`

## v6.5.0에서 바뀐 것 — 2단계 (행사 자동 갱신 · 재방문 설계 · 수익 구획)

| 항목 | 내용 |
|---|---|
| **8거점 행사 자동 갱신** | `data.js`에 손으로 적어 둔 일정은 2026-12-31 까지였습니다. 이제 `tools/fetch_events.py` 가 **매일 1회** KOPIS(공연)·AKEI 국내전시일정(전시·박람회)·한국관광공사 KorService2(축제) 를 모아 `data/events_live.json` 을 만들어 커밋하고, 앱은 이 파일을 **앞으로 120일치**로 읽습니다. 2027-01 이후 공백이 사라졌습니다(첫 발행: 이벤트 528건 — KOPIS 497 · 전시 31 · 축제 9). |
| **미니앱도 같은 범위** | 미니앱 백엔드 `app.py` 의 KOPIS 수집 범위를 14일 → **120일**로 늘리고, AKEI 전시 수집(6시간 캐시, 백그라운드 갱신)을 추가했습니다. 새 API `/api/events` 로 지금 이 기기가 보는 일정을 확인할 수 있습니다. |
| **행사 당일 출발 알림(.ics)** | 24시간 혼잡 곡선을 역산해 70% 이상으로 일찍 차는 날은 **2시간 반~3시간 전**, 아니면 **2시간 전** 도착을 목표로 잡고, 이동 시간을 빼 **출발 시각**을 정합니다. 알림 본문에 예상 만차 시각·추천 진입 게이트·우회 주차장·주차각 링크가 들어갑니다. *(v6.6.17 — 티켓 예매 직후 저장 흐름으로 라벨 `출발 D-1 알림 저장`·`D-1 알림`·`📅 D-1 저장`, 알람은 **하루 전(D-1)·1시간 전·출발 시각** 3개로 늘렸습니다.)* |
| **우리 집(출발지) 등록** | `localStorage`(`juchagak.home.v1`)에만 저장. '현 위치로 설정' 또는 16곳 지역 프리셋. 등록하면 어느 거점을 열어도 이동 시간·출발 시각·알림 시각이 자동 계산됩니다. 거리 원탭(`30분 이내 / 1시간 / 1시간 반+`)도 함께 제공. |
| **첫 실행 1회 권한 안내** | 설치·첫 실행 때 1회만 뜨는 카드 — 위치(앱 쓰는 동안 · 이동시간 계산)와 알림(행사 전 출발 팁) 두 가지만 설명하고 `허용하고 시작 / 나중에`. 위치는 '현 위치로 설정'을 누를 때만 묻습니다. |
| **무료 / 유료·제휴 분리** | 홈에 `무료`로 지금 다 되는 것과 `유료·제휴`로 사업자 등록 후 열릴 확장(실시간 빈자리 변동 알림·제휴 주차 할인권)을 나눠 표기. 결제 기능·회원가입·예약은 없습니다. |
| **팝업 광고/프로모션 슬롯** | `data/promo_config.json` 의 `enabled` 가 기본 `false` — 평소엔 아무것도 뜨지 않습니다. 스폰서가 생기면 JSON 한 줄만 `true` 로 바꾸면 다음 실행부터 팝업이 뜹니다(하루 1회, '오늘 하루 보지 않기'). 미니앱은 백엔드 `/api/promo` 가 같은 파일을 읽습니다. |
| **문구 통일** | '공연 당일 빈자리·우회 알림' → **'행사 당일'** 기준으로 앱 전체 문구 통일(경기·전시·팝업·축제·공연 모두 포함). |
| **지도 한 손가락 드래그** | v6.4.4 는 미리보기 지도가 `draggable:false` 라 두 손가락 확대만 되고 끌기가 먹혔습니다. 카카오맵은 **모든 지도에서 draggable** 로 바꾸고, 지도 페이지에서 우리 포인터 핸들러가 카카오맵 터치를 가로채지 않게 했으며, SVG 폴백 지도는 홈 미리보기·상세 300px 에서도 **한 손가락 드래그·핀치**가 됩니다. |
| **홈 ☰ 중복 제거** | 앱바 `☰` 와 필터 칩 `☰` 가 나란히 있던 것을, 필터 칩은 **깔때기 아이콘 + '지역·종류 ▾'** 로 바꿔 11시 방향 삼선은 1개만 남겼습니다. |
| **우회·카페 세그먼트 탭** | 작은 알약 칩이던 `우회 주차장 3 / 주변 카페 2` 를 **가로 50:50 · 높이 46px** 세그먼트 탭(아이콘+굵은 글씨+활성 색 대비+개수 배지)으로 키웠습니다. |

### 검증

- `tools/verify_v650.py` — 390×844 모바일 에뮬레이션(Playwright/Chromium, 터치 이벤트 주입)로
  **25개 항목 통과**: 첫 실행 안내 1회성, 출발지 등록 후 출발 시각 계산, `.ics` 내용(VCALENDAR·TZID·VALARM),
  행사 줄 알림 버튼, 세그먼트 탭 50:50/46px, 자동 갱신 일정 로드·2027-01 일정, 터치 한 손가락 드래그,
  팝업 기본 꺼짐 + 켜면 뜸 + '오늘 하루 보지 않기', 콘솔 오류 0건.
- 스크린샷: `downloads/juchagak_v650_verify/`

## v6.4.4에서 바뀐 것 — 출시 필수 보강 (대표님 피드백 + 제미나이 66점 지적 반영)

| 항목 | 내용 |
|---|---|
| **풀스크린 지도** | "지도로 보기"를 누르면 상단 앱바·하단 탭바를 걷고 **지도가 화면 세로 100dvh 전체**를 씁니다(390×844 실측 stage 844px). 상단은 플로팅 닫기(×)·거점 이름·★·ⓘ 1줄, 하단은 접힌 요약 한 줄(54px) — 눌러서 상세 카드를 펼치거나 접을 수 있습니다. "지도만" 버튼으로 상단 메뉴까지 접을 수 있습니다. |
| **즐겨찾기 ★** | 홈 히어로·상세·지도 플로팅 바·☰ 드로어에서 토글. `localStorage`에만 저장(서버 전송 없음), 드로어 최상단 "★ 자주 가는 거점"에 모아 원탭 이동. |
| **개인정보처리방침·이용약관** | `privacy.html`·`terms.html` 신설 + 앱 안(ⓘ 시트·☰ 드로어 하단)에서 시트로 바로 열기. 단일 원본은 `legal.js`. 회원가입 없음·위치 기기 내 사용·localStorage 서버 미저장·공공데이터/지도 출처·참고용 성격과 면책을 명기. |
| **거점 core 좌표 보정** | 올림픽공원(+333m)·잠실(+199m)·예술의전당(+102m)·서울대공원(+561m)을 실제 위치로 보정. 폴백 SVG 지도는 `geoShift`로 OSM 밑그림을 같은 미터만큼 함께 이동. |
| **혼잡도 기준 통일** | 상단 결론(도착 기준) vs ④혼잡도 카드(지금 기준) 불일치를 `basis` 라벨로 분리해 같은 기준을 쓰게 정리하고, ④ 숫자 색을 상태색(여유 초록/혼잡 주황/만차 빨강)에 연동. 실시간 미연결 거점은 "(예측)" 표기. |
| **지도 라벨 겹침** | 카카오맵 추천 배지(①②③)에 화면 픽셀 기반 겹침 해소(layout) 추가 — 잠실·고척·여의도 등 가까운 핀 배지가 더 이상 겹치지 않습니다. 동선 배너 3단 라벨을 짧게 정리해 잘림 제거. |
| **상세 화면 ☰+←** | `[hidden]{display:none!important}`로 `.iconbtn` display 규칙이 hidden을 덮던 문제 제거 — 상세에서는 ←만 남습니다. |
| **요금비교** | 본 주차장을 항상 1행 "기준"으로 고정, 나머지는 도보 가까운 순 → 싼 순. 도보 15분 우회가 최저가 1등으로 밀어 올리던 표기 개선(도보 12분 이상 우회는 "최저가" 대신 "절약" 배지). |
| **출시 요건** | 카톡·스레드 공유용 Open Graph 메타 + 1200×630 `og-juchagak.png`, PWA `sw.js`(오프라인 캐시) 추가, ⓘ 시트 버전 표기 최신화. Google Maps 출처 사진 5장을 Wikimedia Commons(CC/PD) 실사로 교체하고 출처를 ⓘ에 표기. |
| **수익·제휴 창구** | 주변 카페 탭 "제휴 · 쿠폰/광고 입점 문의" 메일 원탭 연결, 결제 기능·개인정보 저장 없음. v6.6에서 기본 당일 출발 알림(.ics)과 겹치는 유료 알림 안내 문구는 정리하고 사업자 등록 후 확장 항목만 남겼습니다. 카카오내비 버튼은 웹에서 눌러도 카카오맵 길찾기로 안전하게 폴백. |

## v6.4.3에서 바뀐 것 — 앱 아이콘 최종 확정 (제미나이 교차검수 반영)

시안 E(한글 '각')의 다듬은 버전으로 확정했습니다. 상단 흰색 초성 'ㄱ'의 곡선을 없애고 하단 청록 받침 'ㄱ'과 같은 **90도 직각·직선**으로 통일해, 위아래 두 'ㄱ'이 위에서 내려다본 주차칸 양쪽 모서리처럼 읽히게 했습니다.

| 항목 | 반영 |
|---|---|
| 앱 아이콘 | `assets/icon-gak.svg`(정밀 플랫 벡터) + `icon-gak-1024/512/192/180.png` (다크 네이비 `#0F172A` · 화이트 '가' · 청록 `#0FB5A6` 받침) |
| 웹 파비콘 | `icon-gak-favicon.svg`(둥근 모서리·글리프 확대판) + `icon-gak-32.png`·`icon-gak-16.png` |
| 홈화면 추가 | `manifest.webmanifest` 신설 — 192·512(any/maskable)·apple-touch 180 등록으로 홈화면에 새 '각' 아이콘이 바로 뜹니다 |
| 헤더 | 상단 브랜드 로고를 초록 3점 신호등 → 새 '각' 심볼(26px)로 교체 |
| 캐시 | `?v=6.4.2` |

아이콘 생성기는 `tools/build_icon_gak.py`(SVG·PNG 동시 생성, 4x 슈퍼샘플)입니다.

### 제미나이 교차검수 → 수치 반영 (v6.4.3)

생성형 PNG는 우하단 워터마크·배경 얼룩·획 두께 편차 때문에 배포용으로 쓸 수 없어, **100% 벡터본을 마스터**로 확정하고 제미나이가 지적한 5가지를 수치로 반영했습니다.

| 지적 | 반영 |
|---|---|
| 둥근 획 끝(round cap)과 직각 모서리의 충돌 | 스트로크를 버리고 **폴리곤 채우기**로 전환, 모든 꼭짓점을 r=10(1%) 미세 라운드로 통일 |
| 초성 'ㄱ' 세로획이 짧아 '가' 바닥선이 어긋남 | 세로획 끝 y 512 → **545** ('ㅏ' 바닥 552와 수평) |
| 자모 간격 과다 | ㄱ–ㅏ 가로 65 → **59px**, 가–받침 세로 41 → **33px** |
| 받침 'ㄱ' 우측축이 'ㅏ'보다 안쪽 | 받침 우측 외곽 662 → **678** ('ㅏ' 우측과 0px 정렬) |
| 상하 시각 중심 | 심볼 bbox 211~813 × 200~824, 사방 여백 19.9% 균등 |

## v6.4에서 바뀐 것 (대표님 지시 → 반영)

| 지시 | v6.4 |
|---|---|
| "지도를 카카오맵으로 바꿔라" | 커스텀 SVG 지도 위에 **카카오맵 JavaScript SDK 실타일**을 깔았습니다. 카카오가 실제 도로·건물·지하철역·POI를 그리고, 그 위에 우리 추천 동선(청록 실선: 입구→추천 주차장, 파란 점선: 주차장→도착지)·핀(여유 초록·혼잡 노랑·만차 빨강·우회 파랑)·추천 배지(①②③)를 CustomOverlay·Polyline으로 얹습니다. 앱 키: `주차각`(앱 ID 1697875), JS 키는 `kakaomap.js` 상단 `KAKAO_JS_KEY`(도메인 `https://davidok7.github.io`, `http://localhost:8765`, `http://127.0.0.1:8765` 등록). |
| "④ 붐빔이라는 말" | **`붐빔` → `혼잡도`**로 앱 전체(홈 4요소·핀 카드·상세·메타 설명)를 교체했습니다. |
| "요금계산 탭" | **`요금비교`** 탭으로 개편했습니다. 시간(1·2·3·5시간 + 30분 단위 조정)을 바꾸면 **본 주차장 + 주변 우회 2~3곳**의 요금을 같은 시간으로 다시 계산해 한 표에 나란히 보여 주고, 가장 싼 곳에 `최저가`·`N원 절약` 배지를 답니다. 행을 누르면 그 주차장의 우회 상세/주차지도로 넘어가 길안내를 받습니다. 무료 시간·1일 상한·주말 할증은 각 행 아래 보조 문구로 남겼습니다. |

### 지도 폴백 (중요)

미니앱은 **외부 호스트 스크립트를 막는 환경**이라 카카오 SDK가 로드되지 않습니다. 그래서 위젯은
① 카카오 SDK를 불러오고 ② 타일이 실제로 그려지면 그 위의 SVG 폴백을 감추며,
③ SDK 로드가 실패하면(미니앱·도메인 미등록·네트워크 실패) **기존 SVG 지도로 자동 대체**합니다.
즉 GitHub Pages = 카카오 실지도, 미니앱 = 기존 벡터 지도(같은 동선·핀)로 동작합니다.

## v6.2에서 바뀐 것 (대표님 피드백 → 반영)

| 지적 | v6.2 |
|---|---|
| "지도로 보기 하고 클릭하면 지도가 되게 작게 나와. 양옆 사이드는 끝까지 채워야 될 것 같고, 위아래가 너무 좁아" | 주차지도 탭에서는 앱 프레임의 `max-width`를 풀어 **지도가 화면 좌우 끝까지 100% 풀블리드**로 깔립니다(넓은 화면의 좌우 여백 제거). 상단 거점 칩·필터·동선 배너와 하단 핀 카드는 지도 위에 뜨는 **오버레이**로 바꿔, 지도 뷰포트가 `헤더·탭바를 뺀 화면 전체 높이`(390×844에서 약 728px = 86dvh, 이전 약 368px)를 씁니다. 핀 카드는 4요소를 한 줄 라벨+값으로 줄이고 중복 동선 줄을 뺐으며, 범례는 카드 위 알약으로, 확대 버튼은 오른쪽 가운데로 옮겼습니다. |
| "예술의전당·벡스코·서울대공원 사진이 임시 그래픽" | 세 곳을 Wikimedia Commons **실사 사진**으로 교체했습니다 — 예술의전당(오페라하우스 전경·간판) / 벡스코(제1전시장 전경·BEXCO 간판) / 서울대공원(장미정원·산 전경). 모두 1200×760 원본과 260×260 썸네일로 크롭·리사이즈했고, ⓘ 출처 시트에 작가·라이선스를 적었습니다. |
| 라벨이 새 오버레이·카드에 가리지 않게 | 지도 라벨 배치 엔진이 상단 오버레이 높이(`safeTop`)·하단 핀 카드 높이(`safeBottom`)·오른쪽 확대 버튼 자리를 비워 두고 라벨을 놓습니다. '지도 밖 N곳' 칩과 북쪽 화살표도 오버레이 아래로 옮겼고, 창 크기·회전이 바뀌면 지도 비율과 라벨을 다시 잡습니다. |

## v6.1에서 바뀐 것 (대표님 피드백 → 반영)

| 지적 | v6.1 |
|---|---|
| "주차지도가 한눈에 인지가 안 되고 어떻게 보라는지 모르겠다" | 지도 위에 **한 줄 동선 배너** `1 동2문 진입 ➔ 2 P2 추천주차 ➔ 3 도보 5분 KSPO DOME`을 띄웠습니다. 추천 동선(입구→추천 주차장→목적지)만 **번호 배지가 붙은 큰 알약 라벨(1 네이비 · 2 청록 · 3 잉크)** 과 **발광 화살표 실선**으로 띄우고, 나머지 주차장·입구·우회 핀은 **작고 톤다운된 칩**으로 낮췄습니다(탭하면 상세 카드). 지도를 열면 추천 동선이 화면 가운데에 크게 잡히는 **기본 프레임**으로 시작하고, `⌖`는 그 프레임으로 돌아갑니다. 우회 필터는 우회 주차장들이 한눈에 들어오게 따로 프레임을 잡습니다. |
| 핀 글자가 서로 가리고(`P4`↔`북2문`, `남3문`↔`소마미술관`, 배지↔`P2`) 동선 점선이 안 보임 | 라벨 배치 엔진을 새로 썼습니다. **중요도 순서(목적지 → 추천 주차장 → 추천 입구 → 보조 핀)** 로 자리를 잡고, 이미 놓인 라벨·거점 본체·동선 회랑·화면 오버레이(확대 버튼·범례)와 겹치면 **12방향 × 9거리**로 밀어낸 뒤 실제 좌표까지 얇은 지시선을 붙입니다. 8개 거점 모두 기본 화면에서 **라벨 겹침 0건**(실브라우저 좌표 검사·육안 확인)이고, 프레임 밖으로 나간 핀은 `지도 밖 N곳 · 축소해서 보기` 칩으로 알려 줍니다(누르면 전체 보기). |
| "두 손가락으로 넓힌 뒤 손을 떼면 다시 줄어든다" | 원인을 없앴습니다. 배율·중심을 **state(zoom·mx·my) 하나**에만 두고, 화면은 viewBox만 즉시 갱신하며 SVG 재생성은 제스처가 끝난 뒤 한 번만 합니다. **핀치 중 손가락 하나를 떼면 남은 손가락으로 팬이 이어지고**, 탭으로 오인해 핀을 고르거나 더블탭 확대가 걸리지 않게 400ms 차단합니다. `touch-action:none`·`overscroll-behavior:contain`도 지도 전체에 적용했습니다. 실브라우저 PointerEvent 2핑거로 확대/축소/탭/＋버튼을 전부 검증했습니다. |
| "21대, 12대… '면'이 뭘 얘기하는 지 모르겠다" | 주차 구획 단위 `N면`을 앱 전체에서 없애고 운전자 언어로 바꿨습니다 — 잔여 **`빈자리 21대`**, 규모 **`총 357대`/`전체 2,200대 중`**, 서울 실시간 행 **`빈자리 21대 / 전체 357대`**, 라벨 `총 대수`. 지도 핀 카드·홈 ③자리·상세·우회/공영 카드·ⓘ 시트까지 모두 적용했습니다. |

## v6.0에서 바뀐 것 (제미나이 냉정 평가 5대 급소 → 반영)

| 급소 | v6.0 |
|---|---|
| 실시간 66% vs 24시간 그래프 '18시 최고 54%' 모순 | 곡선을 한 곳(`viewSeries`)으로 통일했습니다. 오늘 실시간 대수가 있으면 그 시각에 실측을 앉히고(anchor) 이후 시간은 같은 차이만큼 평행 이동합니다. 상단 `최고 X%`·④혼잡도·24시간 그래프가 모두 같은 곡선에서 나오고, 실측 막대는 따로 표시하며 `실측 66% 반영 · 이후 최고 X%`로 적습니다. |
| 실시간 미연결 우회 주차장의 '빈자리 약 29%' | 실시간 근거 없는 퍼센트·게이지를 없앴습니다. 실시간 대수가 연결된 주차장만 `빈자리 1,234대`으로 표시하고, 나머지는 `실시간 미제공 · 평시 보통/혼잡 추정`만 적습니다. 거점 ③자리도 같은 규칙(실시간 미연결이면 빈자리 숫자를 만들지 않음)입니다. |
| 10분 무료가 P2만 적용 / 정액권 없음 / 상단 라벨 고정 버그 | 공원 공통 무료 시간(`freeMin`)을 도입해 올림픽공원은 P2·P3·P4·남3문·남4문 모두 `최초 10분 무료`로 계산합니다(2시간 6,600원 동일). 관람객 **정액 할인권 옵션**을 추가했습니다 — 예술의전당은 공식 정액(공연 5시간 6,000원·주말 9,000원, 전시 3시간 4,000원·주말 6,000원)으로 계산하고, 올림픽공원은 공식 확인 결과 '공연 티켓 할인·정액권 없음'을 그대로 적으며, 확인되지 않은 거점은 금액을 만들지 않고 '공연/매장 할인 별도 확인'으로 표시합니다. 결과 박스 라벨은 선택한 주차장 이름과 유형(`공식 주차`/`같은 공원`/`우회 주차`)을 그대로 보여 줍니다. |
| 길안내가 행사장 정문으로 감 / 우회 카드에 티맵만 | 상세 화면 길안내도 **STEP 1 진입 게이트 좌표**(올림픽공원 동2문 주차장 입구)를 쏩니다. 주차지도 핀 카드도 각 핀의 실제 좌표를 씁니다. **티맵·네이버지도·카카오내비** 3대 내비를 상세·핀 카드·우회 카드·카페 카드에 똑같이 붙였습니다. |
| 하단 탭 라벨 없음 / 홈 상단 필터 2줄 중복 / 거점명 | 하단 4탭에 `홈 · 주차지도 · 우회·카페 · 요금계산` 라벨을 넣었습니다. 홈 상단의 지역·종류 2줄을 `지역·종류` 한 줄 요약 칩으로 줄이고(필터는 ☰ 드로어에서 그대로), 거점명을 `더현대 서울`·`고척스카이돔`으로 통일했습니다. |

## v4에서 바뀐 것 (대표님 피드백 → 반영)

| 피드백 | v4 |
|---|---|
| "우리 쪽 앱에는 지도가 표시가 잘 안 돼 있어" | **OpenStreetMap 실제 도로망·공원·물·건물 형상**을 거점 좌표 기준으로 투영해 그립니다. 간선도로는 흰 노면+회색 테두리, 고속화도로는 노란 노면, 공원 안 산책로는 점선. **도로명 라벨**(올림픽로·위례성대로·남부순환로 등)이 길 방향으로 눕혀 표시되고, 공원·하천·호수 이름도 함께 나옵니다. 하단에는 범례 띠(공식P·혼잡·만차·우회·입구·진입 동선)를 지도를 가리지 않게 붙였습니다. |
| "동선이 크게 시원시원하게 안 나옴" | **진입 입구 → 추천 주차장** 동선을 흰 테두리 + 청록 굵은 점선 + 화살촉 + 진행 화살표로 그리고, 양 끝에 **STEP 1 / STEP 2 배지**를 찍었습니다. 상세 화면과 핀 카드에는 **STEP 1 진입 입구 → STEP 2 주차 구역 → STEP 3 행사장 도보** 3단 카드가 들어갑니다. |
| "지도 확대를 해 봐도 똑같다" | 확대는 **100% → 160% → 240% → 350%** 4단계로 viewBox 창이 실제로 좁아집니다. **손가락 드래그 이동·두 손가락 핀치·더블탭**도 됩니다(`touch-action:none`). 확대해도 글자·핀은 화면 크기 그대로라 읽기 편합니다. |
| "금·토·일에 행사라고만 되고 날짜가 안 보인다" | 날짜 칩을 2줄로 만들어 **날짜(12/18) + 요일(금) + 행사 배지**를 누르기 전부터 함께 보여 줍니다. 오늘·내일은 `오늘·수`, `내일·목`처럼 표시합니다. |
| "만차 아래에 행사 시간이 같이 보였으면" | 결론(신호등) 바로 아래에 **행사명 + 시작~종료 + 추천 도착 시각**을 한 블록으로 넣었습니다. 예: `KSPO DOME · DAY6 … / 19:00~21:30 · 17:30까지 도착 추천`. |
| "페이지 넘김이 안 된 것 같다" | 하단 **4탭(홈·타이밍 / 주차지도 / 우회·카페 / 요금계산기)** + 상세는 오른쪽에서 슬라이드(Push)·뒤로는 왼쪽(Pop)로 전환하고 상단 `←`가 뜹니다. 전환 시 스크롤은 항상 맨 위로 초기화됩니다. |
| "단조로운 1페이지 탈피" | 좌상단 **☰ 드로어**에서 **지역**(서울 송파·강남 / 서울 서초 / 서울 영등포·구로 / 경기·과천 / 부산·기타)과 **종류**(경기장·돔 / 공연·음악당 / 전시·컨벤션 / 쇼핑·핫플 / 공원)로 거점을 좁힙니다. 홈에도 같은 섹터 칩 줄이 있습니다. |
| "제미나이 버전과 v3를 합쳐라" | 제미나이의 **①금액 ②위치·진입 동선 ③자리 ④혼잡도 번호 고정 2×2 카드**, **요금 계산기**, **STEP 도식**, **입·출차 체크리스트**, 지도 밀도를 가져오고, v3의 **실사 사진·실시간 API·진짜 내비 딥링크·검증된 공공데이터·실제 상호**를 그대로 유지했습니다. **폰트는 v3의 정갈한 고딕(Pretendard 계열)만** 쓰고 제미나이의 Outfit·900 굵기는 쓰지 않습니다. |
| "문의 채널이 있냐" | **광고·제휴·투자·서비스 문의** 블록을 ☰ 드로어 하단, ⓘ 정보 시트 하단, 홈 최하단에 넣었습니다. `davidok7@naver.com` 원탭 메일(`mailto:`, 제목 `[주차각 문의]`)과 **주소 복사** 버튼이 있습니다. |
| "공공 API 받을 수 있는 건 다 넣자" | `app.py`에 **어댑터 구조**를 열어 두었습니다. `SEOUL_API_KEY`(서울 열린데이터광장 공영주차장 실시간), `DATA_GO_KR_KEY`(전국주차장정보), `KOPIS_KEY`(공연 일정), `KMA_KEY`(기상청)가 들어오면 같은 규격으로 값을 채웁니다. ⓘ 시트에 **연동 가능 공공 API 현황**(연결됨/키 필요)을 표시합니다. |

## 화면 구조

```
상단: [☰] 거점이름 · 실시간 09:39 · 4° · ⓘ      (상세에서는 ☰ → ←)
홈·타이밍   지역/종류 섹터 → 거점 사진 칩 → 날짜 칩(요일+날짜+행사)
           히어로(사진+신호등+결론) → 행사 줄(시작~종료+추천 도착) → ①~④ 4요소
           지도 미리보기 → 만차면 여기 / 일찍 왔다면 → 문의 채널
주차지도    거점 칩 → 필터(전체/주차장/입구/우회) → 카카오맵(확대·이동·핀치) → 핀 카드(4요소+STEP+길안내)
우회·카페   우회 주차장 / 주변 카페 세그먼트 → 카드(금액·총 대수·빈자리·운영) → 상세(도보 동선 지도)
요금비교    시간(1·2·3·5시간 + 30분 단위) → 정액·할인 옵션 → 본 주차장+우회 2~3곳 비교표(최저가·절약) → 행 탭으로 지도·길안내 → 출차 공략
상세(Push) 사진 → 결론+행사 → ①~④ 큰 카드 → STEP 3단 → 지도 → 24시간 예측 → 행사 → 체크리스트 → 길안내
```

## 구성

| 파일 | 역할 |
|---|---|
| `index.html` | 화면 뼈대(헤더·드로어·페이지·4탭·정보 시트), 인라인 SVG 파비콘 |
| `style.css` | 화이트 톤, 신호등 컬러, 섹터/날짜 칩, STEP 카드, 계산기, 드로어, 지도 오버레이 |
| `data.js` | 거점 8곳 · 지역/종류 섹터 · 우회 주차장 · 카페 · 행사 · 실시간 API 주소 · **공공 API 목록** |
| `mapdata.js` | 거점별 지도 데이터 — 본체 좌표, 주차장/입구 핀, 추천 동선, STEP 문구, 실전 체크리스트 |
| `mapdata_geo.js` | **OpenStreetMap 실제 형상**(도로·공원·물·건물·철도)을 거점 기준 미터로 투영·단순화한 데이터 |
| `map.js` | 폴백 SVG 지도 렌더러 — 도로 등급별 스타일, 도로명 라벨, 동선 화살표, STEP 배지, 라벨 배치 엔진(겹침 회피·지시선), 확대 창 |
| `kakaomap.js` | 카카오맵 위젯 — SDK 로드·타일 확인·핀/배지 CustomOverlay·동선 Polyline·바운즈 핏·겹침 정리·SVG 폴백 |
| `fee.js` | 공개 요금 문구 파서("10분당 600원 · 최초 10분 무료 · 1일 최대 20,000원")와 계산 |
| `app.js` | 실시간 연동 · 혼잡 예측 · 신호등 판정 · 해시 라우터 · 섹터 필터 · 지도 제스처 · 렌더 · 요금비교 |
| `assets/` | 거점 사진 8장(1200×760) + 썸네일 8장(260×260) |
| `deploy/cloudrun/` | 서울 8088 프록시(Cloud Run) 소스·배포 절차·시험 |
| `deploy/pc-runner/` | 노트북 PC 러너(작업 스케줄러) 서울 실시간 5분 동기화 `sync_seoul.py`·설치 안내 — `data/seoul_parking_live.json` 발행 |
| `app.py` | (미니앱 백엔드) 실시간 프록시 + 공공 API 어댑터 |

## 지도는 어떻게 그리나

1. **기본: 카카오맵 JavaScript SDK** — 실제 타일 위에 추천 동선·핀·배지를 얹습니다(`kakaomap.js`).
2. **폴백: 우리 SVG 지도** — 미니앱처럼 외부 호스트가 막힌 곳에서는 **OpenStreetMap 공개 데이터를
   빌드 시점에 받아** 거점 좌표 기준 동/북 미터로 투영·단순화한 `mapdata_geo.js`로 같은 화면을 그립니다
   (© OpenStreetMap contributors, ODbL — 정보 시트에 표기).

1. 거점 본체 좌표를 원점으로 삼아 핀·도로·공원을 같은 미터 좌표계로 변환.
2. 화면 비율에 맞춰 viewBox 창을 계산(잘림 없음)하고, 확대는 창을 좁히는 방식.
3. 도로는 등급 낮은 것부터 그려 간선이 위로 오게 하고, 이름 있는 도로만 방향에 맞춰 라벨을 답니다.
4. 핀·라벨은 서로 겹치면 바깥으로 밀고 지시선을 그립니다.
5. 확대 배율만큼 글자·핀 크기를 나눠 그려 화면에서는 크기가 일정합니다.

핀에서 여는 길안내는 거점 공식 좌표로 보냅니다(`tmap://`, `kakaonavi://`, 카카오맵 웹).

## 거점 (지역 · 종류)

| 거점 | 지역 | 종류 | 주차 | 근거 |
|---|---|---|---|---|
| 올림픽공원 | 서울 송파·강남 | 공연·음악당, 경기장·돔 | 동2문·북2문·남2문 등 / P2 365대·P5 176대 | 한국체육산업개발 |
| 잠실종합운동장 | 서울 송파·강남 | 경기장·돔 | 제2주차장 876대 | 서울시 체육시설관리사업소 |
| 코엑스 | 서울 송파·강남 | 전시·컨벤션 | 북문 2,648대 | 코엑스·스타필드 |
| 예술의전당 | 서울 서초 | 공연·음악당 | 음악당·오페라하우스 지하 | sac.or.kr 주차안내 |
| 여의도(더현대) | 서울 영등포·구로 | 쇼핑·핫플 | 지하 약 1,000대(추정) | 현대백화점 |
| 고척스카이돔 | 서울 영등포·구로 | 경기장·돔, 공연 | 부설 484대 | 서울시설공단 |
| 서울대공원 | 경기·과천 | 공원 | 6,616대 | grandpark.seoul.go.kr |
| 벡스코 | 부산·기타 | 전시·컨벤션 | 제1·2전시장 지하 | bexco.co.kr |

확장 3곳(예술의전당·벡스코·서울대공원)은 **운영기관 공개 요금·좌표만** 썼습니다. 확인되지 않은
우회 주차장·카페·행사는 비워 두고 화면에 "확인 중"이라고 적었습니다(추정치를 만들지 않음).

## 실시간 / 예측 / 추정 구분

| 표기 | 뜻 | 대상 |
|---|---|---|
| **실시간** | 브라우저(또는 미니앱 백엔드)가 실제로 호출한 값 | 거점 날씨(지금 고른 거점 좌표, Open-Meteo), 올림픽공원 주차대수(한국체육산업개발) |
| **예측** | 행사 규모 × 도착·출차 분포 × 시간대 수요 곡선 × 날씨 계수 | 거점별 혼잡도, 24시간 막대, 추천 도착 시각 |
| **추정** | 공개 대수·요금·거리로 계산 | 우회 주차장 빈자리 %, 일부 거점 빈자리 대수 |

실시간 호출이 실패하면 4초 뒤 1회 재시도하고, 그래도 실패하면 상단 칩이 "예측 기준"으로 바뀝니다.

## 요금 계산기

- 운영기관이 적은 **요금 문구만 읽어서** 계산합니다: `10분당 600원` / `최초 10분 무료` /
  `15분 이내 출차 무료` / `기본 2시간 3,000원` / `초과 30분당 1,000원` / `1일 최대 20,000원` 등.
- 공식 주차장과 우회 주차장을 같은 시간으로 비교해 **절약 금액**과 전체 순위를 보여 줍니다.
- 할인·정액권(공연관객 5시간 6,000원 등)은 문구에 있더라도 자동 적용하지 않고 화면에 적어 둡니다.

## 공공 API 어댑터 (app.py) — v4.1 실연동

| 환경변수 / vault | 서비스 | 엔드포인트 | 화면에서 쓰는 곳 |
|---|---|---|---|
| `KOPIS_API_KEY` | KOPIS 공연예술통합전산망 | `https://www.kopis.or.kr/openApi/restful/pblprfr` (XML), `prfplc`, `prfplc/{mt10id}` | 거점별 공연 일정(행사 유입 예측·날짜 칩·행사 카드), 시설 좌표·주차장 유무 |
| `DATA_GO_KR_API_KEY` | 전국주차장정보 표준데이터 | `https://api.data.go.kr/openapi/tn_pubr_prkplce_info_api` (JSON) | 거점 반경 1.5km 공영주차장을 우회·카페 탭에 카드로 표시 |
| `DATA_GO_KR_API_KEY` | 기상청 단기예보 조회서비스 | `https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst` (nx=60, ny=127) | ⓘ 시트 기상청 단기예보 행, Open-Meteo 실패 시 대체 |
| `DATA_GO_KR_API_KEY` | 한국관광공사 KorService2 | `https://apis.data.go.kr/B551011/KorService2/searchFestival2` | 거점 반경 3km 축제·행사를 상세 화면에 표시 |
| `SEOUL_API_KEY` | 서울 열린데이터광장 GetParkingInfo | `http://openapi.seoul.go.kr:8088/{key}/json/GetParkingInfo/1/1000/` (프록시 경유 시 `{SEOUL_PROXY_URL}/seoul-parking?start=1&end=1000`) | 공영주차장 실시간 대수(매칭 시 실시간 빈자리로 대체) — **8088 직접은 차단. 노트북 PC 러너가 5분마다 발행하는 `data/seoul_parking_live.json` 또는 Cloud Run 프록시로 연결** |

- 모든 응답은 `api/live` 하나로 합쳐지고, 소스별 상태는 `sources` 배열로 내려줍니다.
- 키는 환경변수 또는 미니앱 데이터 디렉터리의 `keys.json`(0600, git 밖)에서만 읽고 어떤 응답에도 싣지 않습니다.
- 캐시: 날씨 10분 · KSPONCO 60초 · KMA 10분 · KOPIS 이벤트 1시간 · 축제 3시간 · 전국주차장 12시간(20페이지 1,000건씩 · 페이지별 캐시) · 서울 실시간 3분.
- `GET api/warm?job=national|kopis|quick|all`: 캐시를 미리 채우는 용도(요청당 10초 제한 대응).

### 서울 열린데이터광장 8088 포트 제약 → Cloud Run 프록시

`openapi.seoul.go.kr:8088`은 **미니앱 백엔드와 작업 셸 모두에서 `Connection refused`**로 막힙니다(80·443과 다른 호스트는 정상). Cloudflare Workers의 `fetch`도 표준 포트만 허용해 8088은 불가합니다.

그래서 **8088 아웃바운드가 열려 있는 Google Cloud Run**에 초소형 프록시를 둡니다.

- 소스·절차: `deploy/cloudrun/` (`main.py`, `requirements.txt`, `Procfile`, `DEPLOY.md`)
- 엔드포인트: `GET {URL}/seoul-parking?start=1&end=1000[&compact=1]`, `GET {URL}/healthz`
- 인증키는 **Cloud Run 환경변수 `SEOUL_API_KEY`에만** 있고 응답·로그에 싣지 않습니다. CORS `*`.
- 캐시 3분(인메모리), 상류 장애 시 마지막 정상 응답을 `X-Cache: STALE`로 계속 제공합니다.

연결은 백엔드에 `SEOUL_PROXY_URL`을 주면 됩니다(환경변수 또는 `.mini-apps/<id>/keys.json`).

```
SEOUL_PROXY_URL=https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app/seoul-parking
```

(base 주소 `https://…run.app` 든 엔드포인트 `…/seoul-parking` 이든 둘 다 받습니다 — `app.py`·`app.js` 가 `?start=1&end=1000` 을 알맞게 붙입니다.)

- `app.py`는 `SEOUL_PROXY_URL`이 있으면 그 주소로, 없으면 8088 직접 호출을 시도합니다. 프록시가 있으면 서울 인증키가 없어도 `sources.seoul-parking.status = "on"`입니다. 프록시가 5.8초 안에 응답하지 않거나(캐시 MISS 때 상류 서울 API가 ~5초) 일시 오류면 노트북이 5분마다 갱신하는 `data/seoul_parking_live.json`(raw → Pages)으로 폴백합니다(api/live 병렬 예산 8.4초 · 미니앱 요청 한도 10초 안).
- GitHub Pages는 `data.js`의 `LIVE_ENDPOINTS.seoulProxy`에 같은 주소를 넣으면 브라우저가 프록시를 직접 호출합니다(백엔드 없어도 실시간 대수 표시). **2026-12-16 현재 위 Cloud Run 엔드포인트로 설정돼 있어 24시간 무중단 실시간 대수**를 받고, 프록시가 실패하면 `data/seoul_parking_live.json`(노트북 5분 갱신) → raw 순으로 폴백합니다.
- 프록시가 없거나 응답이 없으면 지금처럼 `blocked`/`error`로 표시되고 빈자리는 추정 %로 나옵니다.
- GitHub Pages(정적)에는 백엔드가 없어 `api/live`가 404 → Open-Meteo·KSPONCO 직접 호출로 동작합니다.

### 노트북 PC 러너 경로 (2026-12-16 구축) — `data/seoul_parking_live.json`

사용자 노트북(`고현석북프로360`, Windows)에서는 8088 아웃바운드가 열려 있습니다(실측 HTTP 200).
노트북의 **Windows 작업 스케줄러 `JuchagakSeoulSync`** 가 5분마다 `sync_seoul.py` 를 돌려
`davidok7/juchagak` 의 **`data/seoul_parking_live.json`** 을 갱신·커밋합니다(Cloud Run·Actions 시크릿 불필요).

- 소스·절차: `deploy/pc-runner/` (`sync_seoul.py`, `README.md`)
- 키 파일: 노트북 `C:\pickle-pc-runner\work\seoul_key.txt` 한 줄(비었거나 20자 미만이면 조용히 대기, exit 0)
- 주소: GitHub Pages `https://davidok7.github.io/juchagak/data/seoul_parking_live.json` · raw `https://raw.githubusercontent.com/davidok7/juchagak/main/data/seoul_parking_live.json`
- 프론트엔드 `app.js` 는 백엔드가 없거나 `blocked`/`key`일 때 ① `LIVE_ENDPOINTS.seoulProxy` → ② `LIVE_ENDPOINTS.seoulLive`(`data/seoul_parking_live.json` 상대 경로, GitHub Pages에서는 위 Pages 주소) → ③ `LIVE_ENDPOINTS.seoulLiveRaw`(raw 폴백) 순서로 읽습니다.
- 미니앱 백엔드는 `.mini-apps/<id>/keys.json` 의 `SEOUL_PROXY_URL` 로 서울 실시간을 받습니다. **2026-12-16 16:50 현재 Cloud Run 프록시 엔드포인트 `https://juchagak-seoul-proxy-848298983341.asia-northeast3.run.app/seoul-parking`** 으로 설정돼 있습니다(키는 Cloud Run 환경변수 `SEOUL_API_KEY`, 노트북 `seoul_key.txt` 는 `sync_seoul.py` 5분 백업용). 프록시가 응답하지 않으면 `.json` 으로 끝나는 정적 파일 주소를 넣어 `data/seoul_parking_live.json` 을 그대로 읽게 할 수도 있습니다.
- 파일 형식은 `deploy/github-actions/fetch_seoul.py`·프록시 `?compact=1` 과 같은 축약 형식입니다(`status`, `code`, `message`, `list_total_count`, `fetched_at`, `rows`).
- 5분마다 커밋하므로 GitHub Pages 빌드가 밀릴 수 있습니다. 그래서 프론트는 Pages 파일이 404·빈 응답이면 raw 폴백을 씁니다.

## 실행

```bash
cd projects/juchagak
python3 -m http.server 8765   # http://localhost:8765 (정적 페이지만 — api/live 없음)
# 미니앱과 동일 환경: pip install flask && python3 app.py   # http://127.0.0.1:8000/api/live
```

미니앱 백엔드는 `DATA_DIR`(= `.mini-apps/<id>/`)에 `keys.json`이 있으면 그것을, 없으면 환경변수 `SEOUL_API_KEY`/`DATA_GO_KR_API_KEY`/`KOPIS_API_KEY`를 읽습니다.

## 알려진 제한

1. **서울 열린데이터광장 실시간 주차대수는 8088 포트 차단 때문에 직접 부를 수 없습니다.** 노트북 PC 러너가 5분마다 커밋하는 `data/seoul_parking_live.json`(2026-12-16 구축, `deploy/pc-runner/`)을 읽거나 Cloud Run 프록시(`deploy/cloudrun/` 배포 후 `SEOUL_PROXY_URL`)를 연결하면 켜지고, 둘 다 없으면 추정 빈자리 %로 표시됩니다. 노트북 PC 러너는 노트북이 켜져 로그온된 동안만 돕니다.
2. 잠실·고척·코엑스·여의도·예술의전당·벡스코·서울대공원은 실시간 주차 데이터를 공개하지 않아 예측으로 표시합니다.
3. 카카오맵 타일은 실시간 지도이지만, **추천 동선은 두 좌표를 잇는 직선**이고 핀 좌표는 공개 지도 기준 근사값입니다(현장 표지 우선). 미니앱에서는 SDK가 막혀 SVG 폴백 지도가 뜹니다.
4. 행사 유입 차량(코엑스 전시·여의도 팝업·예술의전당 공연)은 주최 측 공개 자료가 없어 규모 기반 추정입니다. KOPIS 공연의 차량 수는 좌석 수 × 차량 점유 계수(0.22/2.8)로 추정합니다.
5. 서울시 주차요금 인상안(2026-11-26 입법예고)은 미반영입니다.
6. 거점 사진 8장은 모두 Wikimedia Commons의 자유 이용 라이선스 사진을 변형해 씁니다(저작자·라이선스는 앱 ⓘ 정보 시트에 표기). v6.4.4에서 Google Maps 장소 사진 5장을 Wikimedia Commons 사진으로 교체했습니다.
7. 카카오내비 딥링크는 앱 버전에 따라 열리지 않을 수 있어 카카오맵 웹 버튼을 함께 두었습니다.
8. KOPIS에는 공연 일정만 있고 전시·행사 일정은 없습니다. 관광공사 축제는 반경 3km·기간 겹침 기준입니다.

## 출처 표기 (의무)

- 공연 일정: **공연예술통합전산망(KOPIS) 제공 API 활용**
- 전시 일정: AKEI(한국전시산업진흥회) 국내전시일정 게시판 공개 일정
- 주변 공영주차장: 공공데이터포털 전국주차장정보 표준데이터
- 올림픽공원 실시간 주차대수: 한국체육산업개발 공개 API
- 기상: 기상청 단기예보 조회서비스 / Open-Meteo
- 주변 축제: 한국관광공사 국문 관광정보 서비스(KorService2)
- 서울 실시간 주차: 서울 열린데이터광장(GetParkingInfo)
- 지도: © Kakao (카카오맵 JavaScript SDK) · 폴백 지도 형상: © OpenStreetMap contributors (ODbL)

## 사진 출처

`assets/*.jpg` 8개 거점 사진은 모두 Wikimedia Commons의 자유 이용 라이선스 사진을
크롭(1200×760)·썸네일(260×260)로 변형해 씁니다(v6.4.4에서 Google Maps 사진 5장 교체).
저작자·라이선스는 앱 ⓘ 정보 시트에 표시합니다.

| 거점 | 파일 | 작가 | 라이선스 |
|---|---|---|---|
| 올림픽공원 | `olpark.jpg`, `olpark-t.jpg` | Silas Low | CC BY-SA 4.0 |
| 잠실종합운동장 | `jamsil.jpg`, `jamsil-t.jpg` | Seoul Institute | CC BY 4.0 |
| 고척스카이돔 | `gocheok.jpg`, `gocheok-t.jpg` | redlegsfan21 | CC BY-SA 2.0 |
| 코엑스 | `coex.jpg`, `coex-t.jpg` | — | 퍼블릭 도메인 |
| 더현대 서울 | `yeouido.jpg`, `yeouido-t.jpg` | kallerna | CC BY-SA 4.0 |
| 예술의전당 | `sac.jpg`, `sac-t.jpg` | Piotrus | CC BY-SA 3.0 |
| 벡스코 | `bexco.jpg`, `bexco-t.jpg` | Michiel1972 | CC BY-SA 3.0 |
| 서울대공원 | `seoulgrand.jpg`, `seoulgrand-t.jpg` | 최광모 | CC0 1.0 |

사진이 없거나 막히면 거점별 그라데이션으로 대체됩니다.
