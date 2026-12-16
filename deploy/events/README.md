# 행사 일정 자동 갱신 파이프라인 (v6.5.0)

`data.js` 에 손으로 적어 둔 일정은 **2026-12-31** 까지였습니다. 그 너머(2027-01+)를 매일
자동으로 채우는 구조가 이 폴더에 있습니다.

```
[tools/fetch_events.py]  ·  하루 1회  ·  키는 환경변수/keys.json 에서만 읽음
   ├─ KOPIS 공연예술통합전산망  pblprfr + prfplc  → 공연·콘서트·뮤지컬·클래식   [KOPIS_API_KEY]
   ├─ AKEI 한국전시산업진흥회  국내전시일정 게시판 → 전시·박람회 (코엑스·벡스코 등) [키 없음]
   └─ 한국관광공사 KorService2  searchFestival2    → 거점 3km 축제·행사           [DATA_GO_KR_API_KEY]
            │  앞으로 120일치 · 중복 제거
            ▼
   data/events_live.json  (공개 파일 — 키 없음, 이벤트 500건 안팎)
            │  git commit & push → GitHub Pages
            ▼
   https://davidok7.github.io/juchagak/data/events_live.json
            │
   앱(app.js) ─ data/events_live.json → 실패하면 raw.githubusercontent.com
   미니앱     ─ app.py 가 직접 KOPIS(120일)+AKEI(6h 캐시) 수집 → api/live · api/events
```

## 지금 도는 방식

| 항목 | 내용 |
|---|---|
| 실행 | Pickle 예약 작업 `📅 주차각 행사 자동갱신` — 매일 05:40 (Asia/Seoul) |
| 하는 일 | `python3 tools/fetch_events.py` → 파일이 바뀌면 `data: 행사 일정 자동 갱신 (시각, 건수)` 커밋·푸시 |
| 비용 | 0원 (공개 저장소 Pages · 별도 서버 없음) |
| 키 보관 | 저장소에 넣지 않습니다. 실행 환경의 `KOPIS_API_KEY`·`DATA_GO_KR_API_KEY` 또는 미니앱 `.mini-apps/<id>/keys.json` |
| 실패할 때 | 직전 `data/events_live.json` 을 그대로 둡니다(앱은 마지막 정상값 사용). 예약 작업이 사용자에게 알립니다 |

## 직접 돌려 보기

```bash
cd projects/juchagak
python3 tools/fetch_events.py --dry          # 파일 쓰지 않고 요약만
python3 tools/fetch_events.py                # data/events_live.json 갱신
python3 tools/fetch_events.py --days 180     # 범위 조정
python3 tools/fetch_events.py --no-cache     # 캐시 무시(강제 새로 조회)
```

출력 예:

```
[events] 2026-12-17~2027-04-16 · 이벤트 528건 (KOPIS 497 · AKEI 31) · 축제 9건
[events] 거점별: olpark 163, jamsil 0, gocheok 8, coex 38, yeouido 0, sac 292, bexco 27, seoulgrand 0
```

## 발행 파일 형식 (`data/events_live.json`)

```json
{
  "status": "on", "schema": "juchagak-events/1",
  "generated_at": "2026-12-17T05:40:12+0900",
  "horizon": { "from": "2026-12-17", "to": "2027-04-16", "days": 120 },
  "venues": {
    "olpark": [
      { "date": "2027-01-15", "start": "19:00", "end": "21:00",
        "title": "TAEYEON CONCERT: F.L.Y. [서울]", "hall": "KSPO DOME",
        "cars": 1179, "src": "KOPIS", "mt20id": "PF308030", "genre": "대중음악" }
    ]
  },
  "festivals": { "coex": [ { "title": "...", "start": "2026-12-19", "end": "2026-12-20", "dist": 420 } ] },
  "counts": { "events": 528, "by_src": { "KOPIS": 497, "AKEI": 31 }, "by_venue": { "olpark": 163 } },
  "sources": [ { "id": "kopis", "status": "on", "performances": 142, "events": 497 } ],
  "notes": [ "... 출처·추정 표기 ..." ]
}
```

- `src`: `KOPIS`(공연) · `AKEI`(전시) · 수기 `data.js` 는 파일에 없고 앱에서 합칩니다.
- `timeEstimated: true` — 전시 운영시간(10:00~18:00, 주말 19:00)과 유입 차량은 주최 측 공개값이 아닌 **거점 규모 기반 추정**입니다.
- 앱은 같은 날 같은 시각·비슷한 제목을 중복으로 세지 않습니다(`app.js mergeEvents`).

## 아직 자동 수집이 안 되는 것

| 대상 | 이유 | 대안 |
|---|---|---|
| **프로스포츠(야구 등) 경기 일정** | KBO·K리그 공개 API 없음(비공식 엔드포인트 500 오류) | 2027 시즌 일정 공개(통상 1~2월) 후 수기 입력 또는 새 수집원 추가 |
| 더현대·예술의전당 자체 기획전 | 공개 일정 API 없음 | AKEI 에 등록되는 전시는 자동 반영, 나머지는 `data.js` 수기 |

## 대안 경로 (예약 작업을 못 쓰는 상황)

- **GitHub Actions**: `.github/workflows` 는 Pickle 의 GitHub 앱 권한(`workflows`) 밖이라 저장소에 직접 넣을 수 없습니다.
  필요하면 `deploy/github-actions/` 방식대로 사용자가 파일 1개 + Secret 2개(`KOPIS_API_KEY`, `DATA_GO_KR_API_KEY`)를 추가하면
  같은 스크립트를 cron 으로 돌릴 수 있습니다.
- **노트북 PC 러너**: `deploy/pc-runner/README.md` 의 `JuchagakSeoulSync` 방식처럼 Windows 작업 스케줄러에
  `python tools/fetch_events.py` + `git commit/push` 를 하루 1회 걸어도 됩니다(노트북이 켜져 있을 때만).
