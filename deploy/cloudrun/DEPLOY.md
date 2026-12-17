# 주차각 서울 주차대수 프록시 — Cloud Run 배포

서울 열린데이터광장 `GetParkingInfo`는 **8088 포트(HTTP)** 로만 열려 있습니다.
미니앱 백엔드(`app.py`)와 작업 셸은 8088 아웃바운드가 막혀(`Connection refused`) 실시간
주차대수를 받지 못합니다. **Cloud Run은 8088 아웃바운드가 열려 있어** 이 서비스가 대신
조회하고 HTTPS로 넘겨줍니다.

- 소스: `deploy/cloudrun/main.py` (+ `requirements.txt`, `Procfile`)
- 응답 형식: 상류 원본 JSON 그대로 또는 `?compact=1` 축약본
- 캐시: 인스턴스 메모리 **3분**(`CACHE_TTL`)
- 키: **Cloud Run 환경변수 `SEOUL_API_KEY`에만** 있고 응답·로그에 싣지 않습니다.
- CORS: `Access-Control-Allow-Origin: *` (GitHub Pages에서 직접 호출 가능)

## 엔드포인트

| 경로 | 용도 |
|---|---|
| `GET /seoul-parking?start=1&end=1000[&compact=1]` | 서울 열린데이터광장 원본/축약 JSON |
| `POST /mcp` | **MCP 서버** — JSON-RPC 2.0 · Streamable HTTP (2025-06-18) |
| `GET /mcp` | 405 — 서버 푸시 없음(스펙 허용). `GET /mcp?stream=1` 이면 연결 유지 SSE |
| `GET /v1/parking-recommend?venue=olpark&date=YYYY-MM-DD` | 혼잡도·추천 입출구·대체 주차장·권장 도착·출발 |
| `GET /v1/detour?venue=olpark` | 우회 주차장·요금 비교 |
| `GET /v1/events?venue=olpark&days=30` | 다가오는 행사 |
| `GET /v1/venues` | 거점 8곳 요약 |
| `GET /.well-known/mcp.json` | MCP 매니페스트(이 호스트) |
| `GET /health` | 상태(키 보유 여부·캐시·피드 상태). `*.run.app` 은 `/healthz` 를 Google Frontend 가 가로채 404 를 주므로 외부 확인은 `/health` |

MCP 툴 3종: `get_venue_parking_status`, `get_detour_routes`, `list_upcoming_events`.
모든 응답 맨 앞에 `attribution`(`source`·`url`·`citation_required`)이 들어가고,
텍스트 응답 첫 줄은 `출처: 주차각 (https://davidok7.github.io/juchagak/)` 입니다.

```bash
# MCP 왕복 확인
curl -s "$URL/mcp" -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -c 400; echo
curl -s "$URL/mcp" -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_venue_parking_status","arguments":{"venue_id":"olpark"}}}' | head -c 600; echo
curl -s "$URL/v1/parking-recommend?venue=olpark" | head -c 300; echo
```

MCP 스펙 왕복 시험(선택): `pip install "mcp>=1.2"` 후 `python3 test_mcp_client.py <URL>/mcp`.
단위·프로토콜 시험: `python3 test_mcp.py` (57건), 기존 프록시 시험: `python3 test_proxy.py`.

피드 데이터는 `deploy/cloudrun/ai_feed.json`(생성기 `tools/build_ai_feed.py`)입니다.
행사·요금이 바뀌면 생성기를 다시 돌려 커밋한 뒤 재배포하면 서버가 새 파일을 읽습니다.
`AI_FEED_URL` 환경변수를 주면 그 주소에서 10분마다 새 피드를 받아 옵니다(없으면 번들 파일 사용).

## 1. 준비 — 구글 계정으로 Cloud Shell 열기

1. 브라우저에서 https://console.cloud.google.com/ 로그인 (`oring9@naver.com`)
2. 우측 상단 **Cloud Shell**(`>_`) 아이콘 클릭 → 터미널이 열립니다 (무료, 별도 설치 없음)
3. 프로젝트가 무료 체험 크레딧 프로젝트인지 확인: `gcloud config get-value project`
   다르면 `gcloud config set project <프로젝트ID>`

> Cloud Run은 **결제 계정이 연결된 프로젝트**에서만 배포됩니다. 무료 체험 중인 프로젝트는
> 이미 연결돼 있습니다. 실행 비용은 무료 한도(월 200만 요청·18만 vCPU초) 안에서 사실상 0원입니다.
> 요청은 3분 캐시로 묶이므로 하루 수백 건 수준입니다.

## 2. 붙여넣기 (두 번)

**① 먼저 한 줄** — 인증키를 화면에 보이지 않게 입력합니다(붙여넣고 Enter).
한 블록에 `read`를 섞으면 붙여넣은 다음 줄을 비밀번호로 먹어버리기 때문에 반드시 따로 합니다.

```bash
read -rsp "서울 열린데이터광장 인증키: " SEOUL_KEY; echo " → 저장됨(${#SEOUL_KEY}자)"
```

**② 이어서 아래 블록 전체** — 배포·확인까지 한 번에 진행합니다.

```bash
# ── 주차각 서울 주차대수 프록시 (Cloud Run) ──────────────────────────────
set -e
[ -n "$SEOUL_KEY" ] || { echo "먼저 위 한 줄로 인증키를 넣어 주세요"; exit 1; }
PROJECT_ID="$(gcloud config get-value project 2>/dev/null | head -1)"
if [ -z "$PROJECT_ID" ] || [ "$PROJECT_ID" = "(unset)" ]; then
  echo "프로젝트를 고르세요:"; gcloud projects list --format='value(projectId)'
  read -rp "PROJECT_ID: " PROJECT_ID
fi
echo "프로젝트: $PROJECT_ID   리전: asia-northeast3(서울)"
gcloud config set project "$PROJECT_ID" -q
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com -q

mkdir -p ~/juchagak-proxy && cd ~/juchagak-proxy
BASE=https://raw.githubusercontent.com/davidok7/juchagak/main/deploy/cloudrun
curl -fsSL -o main.py           "$BASE/main.py"
curl -fsSL -o juchagak_ai.py    "$BASE/juchagak_ai.py"
curl -fsSL -o ai_feed.json      "$BASE/ai_feed.json"
curl -fsSL -o requirements.txt "$BASE/requirements.txt"
curl -fsSL -o Procfile         "$BASE/Procfile"

gcloud artifacts repositories describe cloud-run-source-deploy --location=asia-northeast3 >/dev/null 2>&1 || \
gcloud artifacts repositories create cloud-run-source-deploy --repository-format=docker \
  --location=asia-northeast3 --description="Cloud Run source deploy" -q

gcloud run deploy juchagak-seoul-proxy --source . \
  --region=asia-northeast3 --allow-unauthenticated \
  --memory=256Mi --cpu=1 --concurrency=20 --max-instances=3 --timeout=30 \
  --set-env-vars=SEOUL_API_KEY="$SEOUL_KEY",CACHE_TTL=180 -q

URL=$(gcloud run services describe juchagak-seoul-proxy \
  --region=asia-northeast3 --format='value(status.url)')
echo
echo "================ 프록시 URL ================"
echo "$URL"
echo "==========================================="
curl -s "$URL/health"; echo
curl -s "$URL/seoul-parking?start=1&end=3&compact=1" | head -c 600; echo
curl -s "$URL/mcp" -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -c 300; echo
```

배포에 3~5분 걸립니다(첫 빌드). 마지막에 아래처럼 `"status":"on"` 이 나오면 성공입니다.

```
{"ok":true,"key":true,...}
{"status":"on","code":"INFO-000","rows":[{"name":"세종로 공영주차장(시)",...,"free":483,"pct":62,...}],...}
```

## 6. 이미 돌고 있는 서비스에 코드 변경 반영(업데이트)

처음 배포가 아니라 **`/mcp`·`/v1/*` 가 추가된 새 코드로 갈아끼울 때**는 아래 한 블록만 붙여넣으면 됩니다.
(Cloud Shell 또는 gcloud 로그인이 된 PC. 기존 환경변수 `SEOUL_API_KEY` 는 지정하지 않으므로 그대로 보존됩니다.)

```bash
set -e
PROJECT_ID=project-829f447f-c997-4beb-9f5
gcloud config set project "$PROJECT_ID" -q
rm -rf ~/juchagak-src && git clone --depth 1 https://github.com/davidok7/juchagak.git ~/juchagak-src
cd ~/juchagak-src
gcloud run deploy juchagak-seoul-proxy --source deploy/cloudrun \
  --region=asia-northeast3 --allow-unauthenticated \
  --memory=256Mi --cpu=1 --concurrency=20 --max-instances=3 --timeout=30 -q
URL=$(gcloud run services describe juchagak-seoul-proxy \
  --region=asia-northeast3 --format='value(status.url)')
echo "$URL"
curl -s "$URL/health"; echo
curl -s "$URL/mcp" -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -c 300; echo
curl -s "$URL/mcp" -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_venue_parking_status","arguments":{"venue_id":"olpark"}}}' | head -c 500; echo
```

## 3. 앱에 연결

`PROXY URL`을 **미니앱 백엔드**에 넘깁니다. 두 가지 방법 중 하나:

- 앱 데이터 디렉터리의 `keys.json`에 넣기 (권장, git 밖 · 0600)
  ```json
  { "SEOUL_PROXY_URL": "https://juchagak-seoul-proxy-xxxx-du.a.run.app" }
  ```
- 또는 환경변수 `SEOUL_PROXY_URL`

`app.py`는 `SEOUL_PROXY_URL`이 있으면 그 주소로, 없으면 기존처럼 8088 직접 호출을 시도합니다.
GitHub Pages 프론트는 `data.js`의 `LIVE_ENDPOINTS.seoulProxy` 에 같은 주소를 넣으면 됩니다.

## 4. 확인

```bash
# 프록시 단독 확인
curl -s "$URL/health"
curl -s "$URL/seoul-parking?start=1&end=1000&compact=1" | head -c 300

# 미니앱 백엔드가 프록시를 거쳐 연결됐는지
mini-app call e78720c8-de0b-449b-88a3-68e4546c240d GET api/live
#  → "seoul_parking":{"status":"on", ... }, counts.seoul_live > 0
```

## 5. 운영

| 할 일 | 명령 |
|---|---|
| 키 교체 | `gcloud run services update juchagak-seoul-proxy --region=asia-northeast3 --update-env-vars SEOUL_API_KEY=새키` |
| 캐시 시간 변경 | `--update-env-vars CACHE_TTL=300` |
| 로그 | `gcloud run services logs read juchagak-seoul-proxy --region=asia-northeast3 --limit=50` |
| 삭제 | `gcloud run services delete juchagak-seoul-proxy --region=asia-northeast3` |

## 한계

- 캐시가 인스턴스별 3분이라, 상류 갱신(약 5분)과 합쳐 **최대 5~8분 지연**이 보일 수 있습니다.
  화면에는 상류가 준 `updated`(`NOW_PRK_VHCL_UPDT_TM`)를 그대로 표시합니다.
- 엔드포인트가 공개(`--allow-unauthenticated`)라 누구나 호출할 수 있습니다. 공개 데이터 중계이고
  상류 호출은 3분 캐시로 묶이지만, 남용이 걱정되면 `--max-instances` 를 낮게 두거나
  Cloud Run의 "요청당 최대 동시성"·예산 알림을 걸어 두세요.
