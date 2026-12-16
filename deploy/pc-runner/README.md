# 노트북 PC 러너 — 서울 실시간 주차대수 5분 동기화 (`JuchagakSeoulSync`)

서울 열린데이터광장 `GetParkingInfo`(공영주차장 실시간 주차대수)는 **8088 포트(HTTP)** 로만 열려 있어
미니앱 백엔드·작업 셸에서는 `Connection refused` 로 막힙니다. 그런데 사용자 노트북
(`고현석북프로360`, Windows)에서는 8088 아웃바운드가 열려 있습니다(2026-12-16 실측 HTTP 200).

그래서 노트북의 **Windows 작업 스케줄러**가 5분마다 `sync_seoul.py` 를 돌려
`davidok7/juchagak` 의 `data/seoul_parking_live.json` 을 갱신·커밋하고,
GitHub Pages(`https://davidok7.github.io/juchagak/data/seoul_parking_live.json`)를 통해
프론트엔드가 이 파일을 읽습니다. Cloud Run 프록시·GitHub Actions 시크릿 없이 동작합니다.

```
[노트북 고현석북프로360 · 작업 스케줄러 JuchagakSeoulSync · 5분]
   C:\pickle-pc-runner\work\sync_seoul.py
     ├─ seoul_key.txt 첫 줄(키) 읽기 → 비었거나 20자 미만이면 조용히 종료(exit 0)
     ├─ http://openapi.seoul.go.kr:8088/{key}/json/GetParkingInfo/1/1000/
     ├─ INFO-000 이면 축약 JSON 생성 (실패 시 기존 파일 유지)
     ├─ C:\pickle-pc-runner\work\juchagak\data\seoul_parking_live.json 덮어쓰기
     └─ 바뀌었으면 git commit & push (origin main)  ← 노트북 Git Credential Manager 인증 사용
                                     │
GitHub main ── data/seoul_parking_live.json ──► GitHub Pages https://davidok7.github.io/juchagak/data/seoul_parking_live.json
                                     │
프론트엔드(app.js loadLive) ── ① 미니앱 백엔드 api/live → ② seoulProxy(Cloud Run) → ③ data/seoul_parking_live.json → ④ raw.githubusercontent.com
미니앱 백엔드(app.py)      ── keys.json 의 SEOUL_PROXY_URL = 위 Pages JSON 주소 (`.json` 이면 그 파일을 그대로 읽음)
```

## 노트북에 설치된 것 (2026-12-16)

| 경로 / 이름 | 내용 |
|---|---|
| `C:\pickle-pc-runner\work\sync_seoul.py` | 이 폴더의 `sync_seoul.py` 와 같은 파일(15KB 안팎) |
| `C:\pickle-pc-runner\work\seoul_key.txt` | 서울 열린데이터광장 인증키 **한 줄**. 빈 파일로 만들어 두고 사용자가 메모장에 붙여넣어 저장 |
| `C:\pickle-pc-runner\work\seoul_key_안내.txt` | 입력 안내 |
| `C:\Users\david\OneDrive\Desktop\주차각_서울키_입력.lnk` | `notepad.exe C:\pickle-pc-runner\work\seoul_key.txt` 바로가기 |
| `C:\pickle-pc-runner\work\juchagak\` | `davidok7/juchagak` clone (main) — `data/seoul_parking_live.json` 이 여기서 커밋된다 |
| `C:\pickle-pc-runner\work\sync_seoul.log` | 실행 기록(최근 것부터 아님, append · 256KB 넘으면 `.old` 로 회전). 키 없이 대기할 때는 로그를 남기지 않는다 |
| 작업 스케줄러 `JuchagakSeoulSync` | `/sc minute /mo 5`, 실행:`"C:\Python314\python.exe" "C:\pickle-pc-runner\work\sync_seoul.py"`, 계정 `david`, **로그온 중일 때만(Interactive only)** |

다시 설치·복구할 때(관리자 불필요, david 세션):

```powershell
schtasks /create /tn "JuchagakSeoulSync" /tr "\"C:\Python314\python.exe\" \"C:\pickle-pc-runner\work\sync_seoul.py\"" /sc minute /mo 5 /f
schtasks /query /tn JuchagakSeoulSync /v /fo list
```

## `data/seoul_parking_live.json` 형식

`deploy/github-actions/fetch_seoul.py`·Cloud Run 프록시 `?compact=1` 과 같은 축약 형식입니다.

```json
{
  "status": "on", "code": "INFO-000", "message": "정상 처리되었습니다",
  "source": "서울 열린데이터광장 GetParkingInfo",
  "list_total_count": 122,
  "fetched_at": "2026-12-16T16:10:00+09:00",
  "rows": [
    {"code":"171721","name":"세종로 공영주차장(시)","addr":"종로구 세종로 80-1","type":"노외 주차장",
     "total":1260,"occupied":755,"free":505,"pct":60,"updated":"2026-12-16 16:05:21",
     "sttsYn":"1","nowInfoPvsnYn":"Y","lat":37.57,"lot":126.97,
     "pay":"유료","operDay":"24시간","tel":"02-2290-6566"}
  ]
}
```

원본 API 필드 매핑: `PKLT_CD→code`, `PKLT_NM→name`, `ADDR→addr`, `PRK_TYPE_NM→type`,
`TPKCT→total`, `NOW_PRK_VHCL_CNT→occupied`, `total-occupied→free`, `round(occupied/total*100)→pct`,
`NOW_PRK_VHCL_UPDT_TM→updated`, `PRK_STTS_YN→sttsYn`, `PRK_NOW_INFO_PVSN_YN→nowInfoPvsnYn`,
`LAT→lat`, `LOT→lot`, `PAY_YN_NM/PAY_YN→pay`, `WD_OPER_BGNG_TM·WD_OPER_END_TM→operDay`(`0000~2400`은 `24시간`), `TELNO→tel`.

## 동작 규칙

- **키가 없거나 20자 미만** → 아무것도 안 하고 `exit 0` (로그·출력 없음). 키를 넣기 전까지 매 5분 조용히 쉽니다.
- 상류 응답 `RESULT.CODE` 가 `INFO-000` 이 아니거나 통신 실패 → **기존 파일을 건드리지 않음**(마지막 정상값 유지), `exit 1`, 로그 한 줄.
- 키 값은 표준출력·로그·파일 어디에도 남기지 않음(오류문에서도 `***` 로 지움).
- 잠금 파일(`.sync_seoul.lock`)로 겹침 방지(15분 넘은 잠금은 버려진 것으로 처리).
- 원격이 앞서갔으면 `git pull --rebase --autostash origin main` 후 다시 push (최대 2회).
- 커밋 작성자: `davidok7 <davidok7@users.noreply.github.com>` (노트북에 전역 git 설정이 없어 `-c` 로 지정).

## 환경변수 (시험용)

| 변수 | 기본값 |
|---|---|
| `SEOUL_KEY_FILE` | `<스크립트 폴더>\seoul_key.txt` |
| `JUCHAGAK_DIR` | `<스크립트 폴더>\juchagak` |
| `SEOUL_API_BASE` | `http://openapi.seoul.go.kr:8088` |
| `SEOUL_LOG_FILE` | `<스크립트 폴더>\sync_seoul.log` |
| `SEOUL_NO_GIT=1` | git 단계 생략, `data/seoul_parking_live.json` 만 기록 |

## 확인 방법

```powershell
# 마지막 동기화 기록
Get-Content C:\pickle-pc-runner\work\sync_seoul.log -Tail 5
# 지금 한 번 수동 실행
C:\Python314\python.exe C:\pickle-pc-runner\work\sync_seoul.py
# 예약 작업 이력
schtasks /query /tn JuchagakSeoulSync /v /fo list
```

## 알아둘 제한

- 작업 스케줄러가 **로그온 중일 때만(Interactive only)** 돈다 — 노트북이 절전·종료·로그아웃 상태면 갱신이 멈춥니다(PC가 켜져 있을 때만 도는 구조).
- 5분마다 커밋 → GitHub Pages(legacy 빌드)가 푸시마다 빌드됩니다. Pages 빌드 소프트 한도는 시간당 10회라, 빌드가 밀리면 Pages 파일이 몇 분 늦을 수 있습니다. 프론트엔드는 Pages 파일이 없거나 오래되면 `raw.githubusercontent.com` 의 main 최신 파일로 폴백합니다.
- 서울시 API 호출 제한(일 1,000회 수준)은 5분 주기(하루 288회)로 여유 있음.
