# 대체 경로 — GitHub Actions로 5~10분마다 JSON 발행 (계정·결제 없음)

Cloud Run(구글) 배포가 어려울 때 쓰는 무료 대안입니다. 진짜 프록시는 아니고
**러너가 10분마다 조회해 정적 JSON으로 발행**하는 방식이라 최대 10~20분 지연이 있습니다.

| 항목 | 내용 |
|---|---|
| 실행 | GitHub Actions 러너(8088 아웃바운드 열림) |
| 주기 | 10분(`*/10 * * * *`) · 공개 리포지토리는 cron이 늦게 도는 경우가 있음 |
| 결과물 | `live` 브랜치의 `seoul-parking.json` (항상 1개 커밋) |
| 앱이 읽는 주소 | `https://raw.githubusercontent.com/davidok7/juchagak/live/seoul-parking.json` |
| 비용 | 0원 (공개 리포지토리 Actions 무료) |
| 키 보관 | 리포지토리 Secret `SEOUL_API_KEY` (공개 파일에 키를 적지 않음) |

## 사용자가 직접 해야 하는 두 가지

Pickle의 GitHub 앱에는 `workflows`·`secrets` 권한이 없어 대신 등록할 수 없습니다.

1. **워크플로 파일 추가** — GitHub에서 `davidok7/juchagak` → `Add file` → `Create new file`
   → 파일 이름 `.github/workflows/seoul-parking.yml` → `deploy/github-actions/seoul-parking.yml`
   내용을 그대로 붙여넣고 Commit.
2. **시크릿 추가** — Settings → Secrets and variables → Actions → `New repository secret`
   → 이름 `SEOUL_API_KEY`, 값은 서울 열린데이터광장 인증키.

## 그다음 (Pickle이 처리)

- `data.js`의 `LIVE_ENDPOINTS.seoulProxy` 를 위 raw 주소로 바꿉니다(`.json` 으로 끝나면
  프론트가 그 파일을 그대로 읽습니다).
- 미니앱 백엔드는 `.mini-apps/<id>/keys.json` 의 `SEOUL_PROXY_URL` 에 같은 주소를 넣습니다
  (`app.py`는 `.json` 주소도 그대로 받습니다).
- Actions → `seoul-parking` → `Run workflow` 로 한 번 돌려 `live` 브랜치 생성 확인.

## 손으로 한 번 시험

```bash
SEOUL_API_KEY=<키> python3 deploy/github-actions/fetch_seoul.py   # seoul-parking.json 생성
python3 -c "import json;d=json.load(open('seoul-parking.json'));print(d['status'], len(d['rows']), d['fetched_at'])"
```
