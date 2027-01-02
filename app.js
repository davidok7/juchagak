/* =========================================================================
   주차각 v6.0 · app.js
   - 홈(섹터 필터 · 날짜 · 신호등 결론 + 행사 시간 · 4요소) → 상세 슬라이드 전환
   - 주차지도(도로·공원·동선·핀·범례, 확대/이동/핀치) → 핀 카드
   - 우회·카페, 요금비교 탭
   - ☰ 드로어: 지역별 · 종류별 섹터
   ========================================================================= */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const VERSION = 'v6.6.39';
/* 출원 표기 — '출원'이 정확합니다. 등록 전이므로 '등록'·® 표기를 쓰지 않습니다. */
const IP_LINE = '특허 출원 10-2026-0265567 · 상표 출원 40-2026-0278799';
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const pad = (n) => String(n).padStart(2, '0');

const SHORT = {
  olpark: '올림픽공원', jamsil: '잠실', gocheok: '고척스카이돔', coex: '코엑스',
  yeouido: '더현대 서울', sac: '예술의전당', bexco: '벡스코', seoulgrand: '서울대공원'
};
const shortOf = (v) => SHORT[v.id] || v.name;

const ASSET = {};
function assetOf(id) {
  if (!ASSET[id]) ASSET[id] = { hero: 'assets/' + id + '.jpg', thumb: 'assets/' + id + '-t.jpg', short: '거점' };
  return ASSET[id];
}

/* v6.6 — 우회 분산·익명 제보·일행 공유하기 */
const SHARE_APP_URL = 'https://davidok7.github.io/juchagak/';
const SHARE_DOWNLOAD_URL = SHARE_APP_URL;   /* 스토어 링크가 생기면 이 상수만 교체 */
/* v6.6.19 — 공유 문구: 긴 카카오맵 URL 대신 소개 한 줄 + 주차각 링크 하나만 */
const SHARE_INTRO_LINE = '📍 행사장 입구 제일 가까운 주차장 & 쓰던 내비(티맵·네이버·카카오) 바로 연결';
/* v6.6.20 — Play 공개 전환 스위치.
   false(지금): 공유 딥링크(?v=<venue>&lot=<lot>)로 들어온 모든 사용자가 해당 거점·주차장 화면을 바로 봅니다(테스터 초대 페이지로 보내지 않음).
   true(Play 프로덕션 승인 후 한 줄 전환):
     · Android 일반 브라우저(TWA·PWA standalone 아님) → Play 스토어로 이동해 다운로드 우선 유도
     · iOS(아이폰·아이패드) → 아직 앱이 없어 웹 화면 그대로 열기(추후 IOS_APP_STORE_URL 채우면 App Store로)
     · 이미 설치된 Android TWA/PWA(display-mode: standalone 또는 referrer android-app://com.juchagak.app) → 앱 안에서 그대로 열기 */
const PLAY_PUBLIC_RELEASE = false;
/* ============================================== 정식 출시 기념 · 앱 개선 피드백·설문 이벤트 배너 (v6.6.24 · v6.6.31 문구 정비)
   · 앱 안에서 보내는 의견(피드백·설문)만 받습니다. Google Play 스토어 리뷰·평점과는 무관하며 리뷰를 대가로 한 혜택이 아닙니다.
   · 스위치(기본 OFF): REVIEW_EVENT_ENABLED — 출시 전 테스터 기기에 노출되지 않게 false.
     Play 프로덕션 공개(정식 출시) 때 true 로 한 줄 전환합니다.
   · 기간: REVIEW_EVENT_START ~ REVIEW_EVENT_END (정식 출시일 ~ +30일, KST). 밖이면 자동 숨김.
     출시일이 바뀌면 이 두 상수만 고치면 됩니다.
   · 로컬 미리보기·검증: localhost / 127.0.0.1 에서만 ?reviewEvent=1 로 강제 표시(배포 주소에서는 무시).
   · 대표님 전용 비밀 미리보기: 배포 주소에서도 ?reviewPreview=1 이면 강제 표시(REVIEW_EVENT_ENABLED=false 유지 — 일반·테스터에게는 절대 노출 안 됨).
     '오늘 하루 열지 않기' 저장은 그대로 존중, ?reviewPreview=1&reviewReset=1 이면 그 저장을 지우고 다시 표시.
   · 닫기: ✕만 → 이번 화면(탭)에서만 숨김, 다시 열면 표시. '오늘 하루 열지 않기' 체크 + ✕ →
     localStorage(juchagak.reviewBanner.hideUntil.v1)에 Date.now()+24시간 저장, 그 뒤 다시 표시. */
const REVIEW_EVENT_ENABLED = false;
const REVIEW_EVENT_START = '2027-01-02T00:00:00+09:00';   /* 출시 오픈일(예정) */
const REVIEW_EVENT_END = '2027-02-01T23:59:59+09:00';     /* 출시일 +30일(한 달) */
const REVIEW_BANNER_KEY = 'juchagak.reviewBanner.hideUntil.v1';
const REVIEW_BANNER_HIDE_MS = 24 * 60 * 60 * 1000;        /* '오늘 하루 열지 않기' = 24시간 */
const REVIEW_FORM_URL = '';                                /* 접수 폼(구글폼 등) 주소 — 비면 mailto 폴백 */
const REVIEW_MAIL_TO = 'oring9@naver.com';                 /* 피드백·설문 접수 메일(폼 주소 생기면 위 상수만 교체) */
const PLAY_STORE_URL = 'https://play.google.com/store/apps/details?id=com.juchagak.app';
const IOS_APP_STORE_URL = '';   /* 추후 iOS 앱 공개 시 App Store 주소를 여기에 채웁니다 */
const TWA_REFERRER = 'android-app://com.juchagak.app';
const NAV_GUIDE_SKIP_KEY = 'juchagak.navguide.skip.v1';
const NAV_AWAY_KEY = 'juchagak.navaway.v1';
const RC_DISMISS_KEY = 'juchagak.returncue.dismissed.v1';
const LAST_NAV_KEY = 'juchagak.lastnav.v1';
const DETOUR_KEY = 'juchagak.detour.v1';
const BLOCKED_KEY = 'juchagak.blocked.v1';
const ANON_KEY = 'juchagak.anon.v1';
const ANON_NS = 'juchagak-v66';
const ANON_ABACUS = 'https://abacus.jasoncameron.dev';
const ANON_TIMEOUT = 3500;
/* v6.6.5 — 특허 명세서 v2 [0064]~[0069]·실시예 2의 핵심 제어 규칙(α·β·κ)
   κ(감산 상한) 20점 · γ 2점/건 · α(당일 배분 비율 상한) 0.40 · β(히스테리시스 폭) 4점 · 최소 유지 시간 10분 */
const CONTROL_KEY = 'juchagak.control.v1';
const CONTROL_KAPPA = 20;
const CONTROL_GAMMA = 2;
const CONTROL_ALPHA = 0.40;
const CONTROL_BETA = 4;
const CONTROL_HOLD_MS = 10 * 60 * 1000;
/* v6.6.32 — 홈 v3: 버튼 하나로 동작이 읽히게 '우회 입구 · 주차장 찾기 ›'(홈 막힘 카드·내비 복귀 배너 공용) */
const JAM_BTN_HTML = '우회 입구 · 주차장 찾기 <span class="jnGo" aria-hidden="true">›</span>';

const state = {
  venId: 'olpark',
  date: null,
  live: { weather: null, parking: null, at: null, mode: 'idle' },
  wx: null,
  /* v6.6.13 — 거점별 날씨: 지금 고른 거점(venId)의 좌표로 Open-Meteo를 부르고 10분 캐시 */
  wxVenId: null, wxAppliedAt: 0,
  wxByVen: {}, wxPending: {}, wxTryAt: {},
  hour: new Date().getHours(),
  pickHour: null,
  route: 'home',
  arg: null,
  depth: 0,
  mapFilter: 'all',
  mapPin: null,
  zoom: 1,
  z0: 1,
  mx: null,
  my: null,
  aspect: null,
  mapFresh: true,
  mapFocus: null,        /* v6.6.39 — 우회 모달 '지도에서 보기'로 들어올 때 중심에 둘 핀 */
  mapCardOpen: false,
  mapTools: true,
  region: 'all',
  type: 'all',
  altTab: 'alts',
  calcLot: null,
  calcHours: 2,
  calcFlat: 'none',
  extra: 0,
  kopis: null, pubAlts: null, festivals: null, facilities: null, kma: null, seoul: null, counts: null,
  /* v6.5 — 자동 갱신 행사 일정·팝업 슬롯 */
  eventsLive: null, eventsLiveAt: null, eventsLiveSrc: '', eventsLiveCounts: null,
  promo: null, home: null, travelOverride: null,
  /* v6.6 — 오늘의 우회 전환·막힘 제보·익명 카운트·내비 복귀 안내 */
  detours: {}, blocked: {}, anon: { remote: {}, pending: {} },
  control: { date: null, venues: {} },   /* v6.6.5 — 배분 상태 레코드(특허 표 5): 당일 alloc·최종 전환·유지 종료 */
  anonLoadedAt: {}, justReturned: false, pendingNav: null, shareInfo: null, lastNav: null,
  deepLink: null,  /* v6.6.20 — 공유 딥링크(?v=&lot=)로 들어온 대상 거점·주차장 */
  booted: false    /* v6.6.29 — 첫 화면 page_view 를 보낸 뒤 true(이후 라우트 이동을 screen_view 로 기록) */
};

/* ------------------------------------------------ 2단계 자동 갱신 행사 일정
data.js 의 손으로 적은 일정은 2026-12-31 까지입니다. 그 너머(2027-01+)는
도구(tools/fetch_events.py)가 매일 만들어 커밋하는 data/events_live.json 이
채웁니다. 웹에서는 이 파일을, 미니앱에서는 백엔드 api/live 의 같은 형식을 읽습니다. */
const EVENTS_LIVE = {
  local: 'data/events_live.json',
  raw: 'https://raw.githubusercontent.com/davidok7/juchagak/main/data/events_live.json',
  promo: 'data/promo_config.json'
};

const ROUTES = {
  home:  { title: '주차각', root: true },
  map:   { title: '주차장 지도', root: true },
  alts:  { title: '우회·카페', root: true },
  calc:  { title: '요금비교', root: true },
  venue: { title: '상세' },
  alt:   { title: '우회 주차장' }
};

/* 약관·방침 문의처 */
const BIZ_EMAIL = 'davidok7@naver.com';
/* 홈 맨 아래 Contact Us — 누르면 메일 앱에 제목 '[주차각 문의]'가 채워집니다.
   메일 앱이 없는 환경(미니앱·PC 브라우저)에서는 옆의 '복사'로 주소만 가져갑니다. */
const CONTACT_SUBJECT = '%5B%EC%A3%BC%EC%B0%A8%EA%B0%81%20%EB%AC%B8%EC%9D%98%5D';
const CONTACT_MAILTO = `mailto:${BIZ_EMAIL}?subject=${CONTACT_SUBJECT}`;
const CONTACT_LABEL = 'Contact Us';

/* ===================================================== v6.6.14 주차각 프로 사전예약(가짜 문)
   v6.6.15 — 시점 문구를 '프로 기능 출시 전'으로 정확히 적고 불필요한 표현을 덜어 내고,
   '사전예약'을 카드 제목·혜택 맨 앞에 크게, 가격은 연간 패스 기준(연 12,900원→9,000원 예상).
   v6.6.16 — 테스터 초대 페이지(test/)의 옛 '20명 한정' 문구를 뺄 때 함께 올린 버전.
   v6.6.17 — 동행자 공유 카드('우리 몇 시에 만나?') · 출발 D-1 알림(.ics) 접근성 · 익명 클릭 카운트 추가.
   v6.6.18 — 종료 확인 버튼이 앱 안 이전 화면(#/map 등)을 다시 열던 버그 수정(히스토리 칸 번호 i로 문서 전체를 건너뛰어 나가기).
   v6.6.19 — 제미나이 재검수 TOP 4(심야·개장 전 상태 문구 정합성 · 홈 CTA 위계 · 사전예약 모달 2줄 압축 · 종료 안내 순화) + 공유 문구 카카오맵 긴 URL 제거.
   v6.6.20 — 공유 딥링크(?v=<venue>&lot=<lot> → 해당 거점·주차장 선택/강조 + 내비 3종) + Play 공개 전환 스위치(PLAY_PUBLIC_RELEASE).
   v6.6.21 — '지금 기능은 계속 무료 · 추가 기능만 PRO' 를 PRO 사전예약 카드·모달 첫머리에 명시 + 홈 '막힘 제보·익명' 카드·버튼을 v6.6.18 진한 네이비 + 민트 그라데이션으로 복원(중복 '일행에게 공유하기'는 뺀 상태 유지).
   v6.6.29 — 웹 분석(analytics.js · GA4 + UTM) 연결: page_view·screen_view·venue_select·lot_select·navi_click·share_click·web_to_app_cta·splash_skip·deep_link_open. 개인식별 정보·GPS 좌표는 보내지 않습니다.
   이 모달(카카오·네이버·구글 간편가입으로 회원+사전예약 동시 처리)은 백엔드·OAuth 콘솔 설정 전까지 그대로 둡니다 —
   설정 없는 가짜 간편가입 버튼은 배포하지 않습니다.
   실제 결제·카드 입력은 없습니다. 프로 기능 출시 전 사전예약 접수와 '출시 알림 신청'만 받습니다.
   가격·혜택·기능 문구는 이 PRO_PLAN 한 곳만 고치면 홈 카드·메뉴·모달이 함께 바뀝니다.
   - benefit(혜택)은 과장하지 않습니다: 할인율·최종 가격은 '예상'/'변동될 수 있음'으로만 적습니다.
   - testerNote 로 기존 1기 테스터 무료 혜택과 충돌하지 않음을 분명히 밝힙니다. */
const PRO_PLAN = {
  name: '주차각 프로',
  badge: 'PRO 사전예약',
  noPay: '지금은 결제되지 않아요 · 프로 기능 출시 전',
  /* v6.6.21 — 'PRO'만 보고 지금 기능까지 유료로 바뀐다고 오해하지 않도록 카드·모달 첫머리에 크게 명시 */
  keepFree: '지금 기능은 계속 무료 · 추가 기능만 PRO',
  benefit: '사전예약 · 프로 기능 출시 전 · 첫 1개월 무료 + 평생 30% 할인',
  price: '정가 연 12,900원 예상',
  price2: '얼리버드 연 9,000원 수준',
  benefitFine: '(제휴 혜택 추가에 따라 변동될 수 있음 · 얼리버드 평생 30% 유지)',
  testerNote: '1기 테스터는 별도로 기존 무료 혜택 유지',
  cardTitle: '주차각 프로 사전예약',
  cardCta: '사전예약 (첫 1개월 무료)',
  submitLabel: '사전예약 — 첫 1개월 무료 + 얼리버드',
  /* v6.6.19 — 라이브 사전예약 모달 전용(2줄 압축): 최상단 '지금 0원 · 출시 시 알림' + 가격 요약 + 작은 보조줄 */
  modalHead: '지금 0원 · 출시 시 알림',
  modalFree: '지금 쓰는 기능(지도·입구 추천·내비·요금비교·공유)은 계속 무료예요.',
  modalLead: '프로 기능 출시 전에 필요한 기능을 골라 주세요',
  modalPriceLine: '정가 연 12,900원 예상 → 얼리버드 평생 30% (연 9,000원 수준)',
  modalTiny: '1기 테스터 별도 무료 · 변동 가능',
  doneTitle: '신청 의향이 기록됐어요! 프로 기능 출시 때 알려드릴게요.',
  features: [
    { key: 'vacancy', label: '실시간 빈자리 진입 알림', note: '실시간 대수가 연결된 주차장의 빈자리가 열리면 바로 알려드려요' },
    { key: 'depart', label: '출발 시각 푸시 알림', note: '앱을 닫아 두어도 행사 시작에 맞춰 출발 시각을 미리 알려드려요' },
    { key: 'multi', label: '다중 거점 비교', note: '여러 공연장·행사장의 주차 상황과 요금을 한 화면에서 비교해요' },
    { key: 'discount', label: '제휴 주차 할인', note: '주변 제휴 주차장 할인 정보를 모아 보여 드려요' }
  ]
};
const PRO_KEY = 'juchagak.pro.v1';      /* 이 기기에 남기는 사전예약 의향(이메일 원문은 저장하지 않음) */
const PRO_ANON_KEY = 'pro-preorder';    /* 익명 클릭 카운터 키 — /hit 로만 부릅니다(없는 키 /get 404 방지) */

/* ======================================================= v6.6.10 앱 설정(≡ 메뉴)
   상단 ≡ 메뉴에서 바꾸는 값들입니다. 모두 이 기기(localStorage)에만 남고 서버로 보내지 않습니다.
     · 화면 모드(자동·낮·밤)      THEME_KEY   — <html data-theme> 로 즉시 반영
     · 푸시 알림(출발·만차/우회)  NOTIFY_KEY  — 브라우저 Notification 권한과 연동
     · 자주 쓰는 내비 앱          NAV_PREF_KEY — 길안내 버튼에 '기본' 표시
     · 행사 도착 여유시간          BUFFER_KEY  — 출발 시각 계산(departPlan)에 반영
     · 공영주차장 감면            DISCOUNT_KEY — 요금비교 계산(feeOf)에 반영 */
const THEME_KEY = 'juchagak.theme.v1';
const NOTIFY_KEY = 'juchagak.notify.v1';
const NAV_PREF_KEY = 'juchagak.navpref.v1';
const BUFFER_KEY = 'juchagak.buffer.v1';
const DISCOUNT_KEY = 'juchagak.discount.v1';

const THEME_OPTS = [
  { key: 'auto', label: '자동' },
  { key: 'light', label: '낮' },
  { key: 'dark', label: '밤' }
];
const NAV_OPTS = [
  { key: 'tmap', label: '티맵' },
  { key: 'naver', label: '네이버지도' },
  { key: 'kakao', label: '카카오내비' }
];
const BUFFER_OPTS = [
  { key: 60, label: '1시간 전' },
  { key: 90, label: '1시간 반 전' },
  { key: 120, label: '2시간 전' }
];
const DISCOUNT_OPTS = [
  { key: 'none', label: '일반', rate: 0, note: '운영기관 공개 요금 그대로 계산합니다' },
  { key: 'compact', label: '경차·저공해 50%', rate: 0.5, note: '공영주차장 경차·저공해 차량 50% 감면(현장 기준)' },
  { key: 'family', label: '다자녀 50%', rate: 0.5, note: '다자녀 가정 50% 감면(현장 기준)' }
];

function themeChoice() {
  const v = safeJsonGet(THEME_KEY, 'auto');
  return THEME_OPTS.some((o) => o.key === v) ? v : 'auto';
}
function prefersDark() {
  try { return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches); } catch (e) { return false; }
}
function resolvedTheme() { const c = themeChoice(); return c === 'auto' ? (prefersDark() ? 'dark' : 'light') : c; }
function applyTheme() {
  const t = resolvedTheme();
  try { document.documentElement.setAttribute('data-theme', t); } catch (e) { /* noop */ }
  const m = document.querySelector('meta[name="theme-color"]');
  if (m) m.setAttribute('content', t === 'dark' ? '#0E1621' : '#F5F7F9');
  return t;
}
function setTheme(choice) {
  if (!THEME_OPTS.some((o) => o.key === choice)) return;
  safeJsonSet(THEME_KEY, choice);
  const t = applyTheme();
  renderMenu();
  toast(choice === 'auto' ? `화면 모드: 자동 (${t === 'dark' ? '밤' : '낮'})` : `화면 모드: ${choice === 'dark' ? '밤' : '낮'} 버전`);
}

/* 알림 — 기본값은 출발 알림 켜짐(기존 동작), 만차·우회 알림은 켜야 오는 것으로 둡니다. */
function notifyPrefs() {
  const o = safeJsonGet(NOTIFY_KEY, null) || {};
  return { depart: o.depart !== false, jam: o.jam === true };
}
function setNotifyPrefs(p) { safeJsonSet(NOTIFY_KEY, { depart: !!p.depart, jam: !!p.jam }); }
function notifyEnvNote() {
  const st = notifyState();
  if (st === 'none') return '이 환경(미니앱·일부 브라우저)은 기기 알림을 지원하지 않아요 — 캘린더(.ics)로 안내합니다';
  if (st === 'denied') return '브라우저에서 알림이 차단돼 있어요 — 주소창 자물쇠 › 알림 › 허용';
  if (st === 'granted') return '이 기기 알림이 허용돼 있어요';
  return '켜면 이 기기의 알림 권한을 한 번 여쭤봅니다';
}
async function toggleNotifyPref(kind, want) {
  const p = notifyPrefs();
  const isDepart = kind === 'depart';
  if (!want) {
    p[kind] = false; setNotifyPrefs(p);
    renderMenu();
    toast(isDepart ? '출발 알림을 껐어요' : '만차·우회 알림을 껐어요');
    return false;
  }
  const st = notifyState();
  if (st === 'none') {
    renderMenu();
    toast('이 환경은 기기 알림을 지원하지 않아요 — 캘린더(.ics)와 화면 안내로 알려드릴게요');
    return false;
  }
  if (st === 'denied') {
    renderMenu();
    toast('브라우저에서 알림이 차단돼 있어요 — 주소창 자물쇠 › 알림 › 허용으로 바꿔 주세요');
    return false;
  }
  let got = st;
  if (st !== 'granted') {
    try { got = await askNotify(); } catch (e) { got = 'denied'; }
  }
  if (got !== 'granted') {
    renderMenu();
    toast(got === 'denied' ? '알림 권한이 거부돼 켜지 못했어요 — 브라우저 설정에서 허용해 주세요' : '알림 권한을 받지 못했어요 — 나중에 다시 켤 수 있어요');
    return false;
  }
  p[kind] = true; setNotifyPrefs(p);
  renderMenu();
  toast(isDepart ? '출발 알림을 켰어요 — 화면을 열어 둔 동안 알려드려요' : '만차·우회 알림을 켰어요 — 우회로 바꿀 때 알려드려요');
  return true;
}

/* 자주 쓰는 내비 앱 — 고르면 길안내 3버튼에 '기본' 표시가 붙습니다. */
function navPref() {
  const o = safeJsonGet(NAV_PREF_KEY, null);
  const app = o && o.app;
  return NAV_OPTS.some((x) => x.key === app) ? app : '';
}
function setNavPref(app) {
  if (!NAV_OPTS.some((x) => x.key === app)) return;
  safeJsonSet(NAV_PREF_KEY, { app: app, at: Date.now() });
  renderMenu();
  renderKeepScroll();
  toast(`기본 내비: ${(NAV_OPTS.find((x) => x.key === app) || {}).label}`);
}

/* 행사 도착 여유시간 — departPlan 의 lead(분) 로 그대로 들어갑니다. */
function departBuffer() {
  const v = Number(safeJsonGet(BUFFER_KEY, 120));
  return BUFFER_OPTS.some((o) => o.key === v) ? v : 120;
}
function bufLabel(min) { const o = BUFFER_OPTS.find((x) => x.key === Number(min)); return o ? o.label : '2시간 전'; }
function setDepartBuffer(min) {
  const v = Number(min);
  if (!BUFFER_OPTS.some((o) => o.key === v)) return;
  safeJsonSet(BUFFER_KEY, v);
  renderMenu();
  renderKeepScroll();
  toast(`행사 도착 여유: ${bufLabel(v)}`);
}

/* 공영주차장 감면 — 요금비교 계산(feeOf)에 곱해집니다. */
function discountPref() {
  const k = safeJsonGet(DISCOUNT_KEY, 'none');
  return DISCOUNT_OPTS.find((o) => o.key === k) || DISCOUNT_OPTS[0];
}
function setDiscount(k) {
  const o = DISCOUNT_OPTS.find((x) => x.key === k);
  if (!o) return;
  safeJsonSet(DISCOUNT_KEY, k);
  renderMenu();
  renderKeepScroll();
  toast(`공영주차장 감면: ${o.label}`);
}

/* ------------------------------------------------------- 즐겨찾기(★)
   서버에 저장하지 않습니다. 이 기기의 localStorage 에만 남고,
   브라우저 데이터를 지우면 함께 사라집니다. */
const FAV_KEY = 'juchagak.favs.v1';
function favList() {
  try {
    const raw = JSON.parse(localStorage.getItem(FAV_KEY) || '[]');
    return (Array.isArray(raw) ? raw : []).filter((id) => VENUES.some((v) => v.id === id));
  } catch (e) { return []; }
}
function isFav(id) { return favList().includes(id); }
function toggleFav(id) {
  const list = favList();
  const i = list.indexOf(id);
  if (i >= 0) list.splice(i, 1); else list.push(id);
  try { localStorage.setItem(FAV_KEY, JSON.stringify(list)); } catch (e) { /* 저장소를 못 쓰면 이번 화면에서만 */ }
  paintFav(id);
  return list;
}
/* 별 아이콘만 다시 칠합니다 — 지도 배율·스크롤을 건드리지 않습니다 */
function paintFav(id) {
  const on = isFav(id);
  $$('[data-act="fav"][data-id="' + id + '"]').forEach((b) => {
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', String(on));
    b.setAttribute('aria-label', (on ? '즐겨찾기 해제 — ' : '즐겨찾기 추가 — ') + (b.dataset.name || '거점'));
    const star = b.querySelector('b');
    if (star) star.textContent = on ? '★' : '☆';
    else if (!b.querySelector('svg')) b.textContent = on ? '★' : '☆';
  });
  if (!$('#drawer').hidden) renderDrawer();
}
function favStarBtn(id, cls, name) {
  const on = isFav(id);
  return `<button class="${cls}${on ? ' on' : ''}" type="button" data-act="fav" data-id="${id}"
    data-name="${escH(name)}" aria-pressed="${on}" aria-label="${on ? '즐겨찾기 해제 — ' : '즐겨찾기 추가 — '}${escH(name)}">${on ? '★' : '☆'}</button>`;
}

/* ---------------------------------------------------- 약관·방침 (legal.js) */
function openLegal(doc) {
  const L = (window.LEGAL || {})[doc];
  const title = doc === 'terms' ? '이용약관' : '개인정보처리방침';
  if (!L) return;
  $('#sheetTitle').textContent = title;
  $('#sheetBody').innerHTML = `<div class="legal">${L}</div>
    <p class="sheetFine">문의: <a class="legalLink" href="mailto:${BIZ_EMAIL}">${BIZ_EMAIL}</a>${
      /* 미니앱 안에서는 privacy.html/terms.html 페이지가 함께 배포되지 않아 링크가 막힙니다 —
         앱 시트 자체가 전문을 보여 주므로 웹 링크는 웹 빌드에서만 노출합니다. */
      (typeof window.initialData === 'undefined')
        ? ` · <a class="legalLink" href="${doc}.html" target="_blank" rel="noopener">웹에서 크게 보기</a>` : ''}</p>
    <p class="sheetFine">시행일 ${(window.LEGAL && window.LEGAL.updated) || '2026-12-17'}</p>`;
  showSheetOverlay('legal');
  const body = $('#sheetBody');
  if (body) body.scrollTop = 0;
}

/* 앞으로 추가될 기능 — 담백하게 작은 한 줄 안내만 둡니다 */
function soonBlock(cls) {
  return `<section class="soon ${cls || ''}" aria-label="앞으로 추가될 기능">
    <div class="soonHead"><span class="soonTag">준비 중</span><b>앞으로 추가될 기능</b></div>
    <p class="soonList">실시간 빈자리 변동 알림 · 제휴 주차 할인</p>
  </section>`;
}

/* ---------------------------------------------------- v6.6.14 주차각 프로 사전예약
   - 진입점 2곳: 홈 '지금 막히나요?' 카드 아래 프로 예고 카드 1개 + ≡ 메뉴 1개
   - 모달: 원하는 기능(선택 체크) · 이메일(선택) → '사전예약 — 첫 1개월 무료 + 얼리버드'
   - 이메일을 넣으면 메일 앱(mailto:davidok7@naver.com)에 제목·내용을 채워 여는 것뿐입니다.
     서버 전송·저장 없음 — 이용자가 메일 앱에서 [보내기]를 눌러야 전달됩니다.
   - 이메일 없이도 의향은 이 기기(localStorage) + 익명 클릭 카운터(/hit)에만 기록합니다(개인 식별 정보 0).
   - 실제 결제·카드 입력 UI 없음. */
function proSaved() {
  const r = safeJsonGet(PRO_KEY, null);
  if (!r || typeof r !== 'object') return null;
  const keys = PRO_PLAN.features.map((f) => f.key);
  const picks = Array.isArray(r.picks) ? r.picks.filter((k) => keys.includes(k)) : [];
  return { at: Number(r.at) || 0, picks: picks, email: !!r.email };
}
function proFeatureLabels(picks) {
  return (picks || []).map((k) => (PRO_PLAN.features.find((f) => f.key === k) || {}).label).filter(Boolean);
}
/* 혜택 맨 앞의 '사전예약'을 굵고 크게 — innerText 는 그대로 PRO_PLAN.benefit 과 같습니다 */
function proBenefitHTML() {
  return escH(PRO_PLAN.benefit).replace(/^사전예약/, '<b class="proKey">사전예약</b>');
}
/* v6.6.21 — '지금 기능은 계속 무료'를 굵게, '· 추가 기능만 PRO'는 그대로 이어 붙입니다(innerText = PRO_PLAN.keepFree) */
function proKeepFreeHTML() {
  const parts = PRO_PLAN.keepFree.split(' · ');
  return `<b>${escH(parts[0])}</b>` + (parts.length > 1 ? ' · ' + escH(parts.slice(1).join(' · ')) : '');
}
/* v6.6.21 — 모달 첫 줄 '지금 쓰는 기능(…)은 계속 무료예요.' 끝 구절만 굵게 */
function proModalFreeHTML() {
  return escH(PRO_PLAN.modalFree).replace('계속 무료예요.', '<b>계속 무료예요.</b>');
}
function proCardHTML() {
  return `<section class="proCard" aria-label="${escH(PRO_PLAN.name)} 사전예약 — ${escH(PRO_PLAN.noPay)}">
    <div class="proTop">
      <span class="proTag">${escH(PRO_PLAN.badge)}</span>
      <span class="proNoPay">${escH(PRO_PLAN.noPay)}</span>
    </div>
    <h3 class="proTitle">${escH(PRO_PLAN.cardTitle)}</h3>
    <p class="proFreeNote">${proKeepFreeHTML()}</p>
    <p class="proFeat">${PRO_PLAN.features.map((f) => escH(f.label)).join(' · ')}</p>
    <p class="proBenefit"><span class="proGift" aria-hidden="true">🎁</span> ${proBenefitHTML()}</p>
    <p class="proFine">${escH(PRO_PLAN.price)} → ${escH(PRO_PLAN.price2)} ${escH(PRO_PLAN.benefitFine)}</p>
    <p class="proFine">${escH(PRO_PLAN.testerNote)}</p>
    <button class="cta proCta" type="button" data-act="pro" aria-label="${escH(PRO_PLAN.name)} ${escH(PRO_PLAN.cardCta)} — ${escH(PRO_PLAN.benefit)}">${escH(PRO_PLAN.cardCta)}</button>
  </section>`;
}
function proMailto(picks, email) {
  const labels = proFeatureLabels(picks);
  const subject = '[주차각 프로] 출시 알림 신청 — 첫 1개월 무료 + 얼리버드';
  const body = [
    '주차각 프로 출시 알림을 신청합니다.',
    '',
    '- 관심 기능: ' + (labels.length ? labels.join(', ') : '따로 없음'),
    '- 알림 받을 이메일: ' + email,
    '- 가격: ' + PRO_PLAN.price + ' → ' + PRO_PLAN.price2 + ' ' + PRO_PLAN.benefitFine,
    '- 사전예약 혜택: ' + PRO_PLAN.benefit,
    '- ' + PRO_PLAN.testerNote,
    '',
    '지금은 결제가 없는 사전예약 단계입니다. 이 메일은 ' + BIZ_EMAIL + ' 로 발송됩니다.',
    '(주차각 앱의 프로 사전예약 버튼에서 보냄)'
  ].join('\r\n');
  return `mailto:${BIZ_EMAIL}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
function proModalFormHTML() {
  const saved = proSaved();
  const prev = saved ? saved.picks : [];
  const opt = PRO_PLAN.features.map((f) => {
    const on = prev.includes(f.key);
    return `<label class="proOpt${on ? ' on' : ''}">
        <input type="checkbox" name="proPick" value="${f.key}"${on ? ' checked' : ''}>
        <span class="proOptT"><b>${escH(f.label)}</b><em>${escH(f.note)}</em></span>
      </label>`;
  }).join('');
  return `
    <div class="mdHead"><span class="mdTag">사전예약 · ${escH(PRO_PLAN.name)}</span><h2>${escH(PRO_PLAN.modalHead)}</h2></div>
    <p class="proFreeNow">${proModalFreeHTML()}</p>
    <div class="proBenefitBox proPayBox">
      <p class="proPriceNow">${escH(PRO_PLAN.modalPriceLine)}</p>
      <p class="proTiny">${escH(PRO_PLAN.modalTiny)}</p>
    </div>
    <p class="mdLead">${escH(PRO_PLAN.modalLead)} <em class="proOptMark">(선택)</em>.</p>
    <div class="proOpts" role="group" aria-label="원하는 주차각 프로 기능 (선택)">${opt}</div>
    <label class="proLabel" for="proEmail">출시 알림 받을 이메일 <i>선택</i></label>
    <input class="proInput" id="proEmail" type="email" inputmode="email" autocomplete="email" placeholder="name@example.com" maxlength="120" aria-describedby="proFine">
    <p class="proErr" id="proErr" role="alert" hidden></p>
    <p class="proFine" id="proFine">이메일은 서버에 저장하지 않아요. 아래 버튼을 누르면 입력한 내용이 채워진 <b>메일 앱</b>이 열리고, 메일 앱에서 <b>보내기</b>를 눌러야 주차각(${BIZ_EMAIL})으로 전달돼요. 이메일을 비워 두면 익명으로 의향만 기록됩니다. 카드·결제 정보는 받지 않아요.</p>
    <button class="cta wide proSubmit" type="button" data-mact="pro-submit">
      <span>${escH(PRO_PLAN.submitLabel)}</span><em>출시 알림 신청 · 지금은 결제되지 않아요</em>
    </button>
    <button class="more wide" type="button" data-mclose="1">닫기</button>`;
}
let proDoneInfo = null;   /* 이번 신청 결과 — 완료 화면에만 씁니다 */
function proDoneHTML() {
  const d = proDoneInfo || { picks: [], emailed: false, mailto: '' };
  const labels = proFeatureLabels(d.picks);
  return `
    <div class="mdHead"><span class="mdTag">사전예약 완료</span><h2>${escH(PRO_PLAN.doneTitle)}</h2></div>
    <div class="proDoneBox">
      <p><b>관심 기능</b><span>${labels.length ? escH(labels.join(' · ')) : '따로 고르지 않았어요'}</span></p>
      <p><b>사전예약 혜택</b><span>${escH(PRO_PLAN.benefit)}</span></p>
      <p><b>가격</b><span>${escH(PRO_PLAN.price)} → ${escH(PRO_PLAN.price2)} ${escH(PRO_PLAN.benefitFine)}</span></p>
      <p><b>1기 테스터</b><span>${escH(PRO_PLAN.testerNote)}</span></p>
    </div>
    ${d.emailed ? `
      <p class="mdLead">메일 앱에 신청 메일을 채워 열었어요. <b>보내기</b>를 누르면 ${BIZ_EMAIL}로 접수돼요.</p>
      <a class="cta ghost wide proMailAgain" href="${escH(d.mailto)}">메일 앱이 안 열렸다면 다시 열기</a>`
    : `
      <p class="mdLead">이메일을 남기지 않아 개별 알림을 보내드리기 어려워요. 출시 소식은 주차각 화면에서 먼저 알려드릴게요.</p>
      <button class="cta ghost wide" type="button" data-mact="pro-back">이메일 남기고 알림 받기</button>`}
    <p class="proFine">${escH(PRO_PLAN.noPay)} · 결제 정보는 받지 않았어요.</p>
    <button class="cta wide" type="button" data-mclose="1">닫기</button>`;
}
function openProModal() {
  proDoneInfo = null;
  modalOpen('proModal', proModalFormHTML(), '주차각 프로 사전예약');
}
function renderProForm() {
  const m = $('#modalWrap');
  if (!m) return;
  const box = m.querySelector('.modalBox');
  if (!box) return;
  box.innerHTML = proModalFormHTML();
  box.scrollTop = 0;
}
/* 익명 카운터 — /hit 만 부릅니다. 새 키에 /get 을 먼저 부르면 404가 나므로 쓰지 않습니다. */
function proHitCounter() {
  if (!state.anon) state.anon = { remote: {}, pending: {} };
  const key = PRO_ANON_KEY;
  state.anon.pending[key] = (Number(state.anon.pending[key]) || 0) + 1;
  saveAnon();
  return anonHitRemote(key).then((val) => {
    if (val == null) throw new Error('no value');
    state.anon.remote[key] = Math.max(Number(state.anon.remote[key]) || 0, Number(val) || 0);
    state.anon.pending[key] = Math.max(0, (Number(state.anon.pending[key]) || 0) - 1);
    saveAnon();
    return { ok: true, count: state.anon.remote[key] };
  }).catch(() => ({ ok: false, count: anonCached(key) }));
}
function submitPro() {
  const m = $('#modalWrap');
  if (!m) return;
  const box = m.querySelector('.modalBox') || m;
  const picks = $$('input[name="proPick"]:checked', box).map((x) => x.value);
  const emailEl = $('#proEmail', box);
  const email = String((emailEl && emailEl.value) || '').trim();
  const err = $('#proErr', box);
  if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    if (err) { err.hidden = false; err.textContent = '이메일 주소 형식을 확인해 주세요 (예: name@example.com)'; }
    if (emailEl) emailEl.focus();
    return;
  }
  if (err) err.hidden = true;
  const mailto = email ? proMailto(picks, email) : '';
  safeJsonSet(PRO_KEY, { at: Date.now(), picks: picks, email: !!email });
  proDoneInfo = { picks: picks, emailed: !!email, mailto: mailto };
  box.innerHTML = proDoneHTML();
  box.scrollTop = 0;
  if (mailto) {
    /* 방금 누른 버튼의 연장이라 메일 앱 열기 허용 — 실제 발송은 이용자가 메일 앱에서 [보내기]로 합니다 */
    try {
      const a = document.createElement('a');
      a.href = mailto; a.style.display = 'none'; a.setAttribute('aria-hidden', 'true');
      document.body.appendChild(a);
      a.click();
      setTimeout(() => { try { a.remove(); } catch (e) { /* noop */ } }, 500);
    } catch (e) { /* 메일 앱이 없으면 완료 화면의 '다시 열기' 링크를 씁니다 */ }
  }
  /* 익명 클릭 수는 조용히 기록만 합니다 — 화면에는 숫자를 띄우지 않습니다(공개 카운터 없음) */
  proHitCounter();
}

/* ------------------------------------------------------------------ 시간 */
function isoDate(d = new Date()) { return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }
function dayType(dateStr) {
  const w = new Date(dateStr + 'T00:00:00').getDay();
  if (w === 0) return 'sunday';
  if (w === 6) return 'saturday';
  if (w === 5) return 'friday';
  return 'weekday';
}
const DAY_KO = ['일', '월', '화', '수', '목', '금', '토'];
function hhmm(min) {
  min = ((Math.round(min) % 1440) + 1440) % 1440;
  return `${pad(Math.floor(min / 60))}:${pad(min % 60)}`;
}
const toMin = (s) => { const [h, m] = s.split(':').map(Number); return h * 60 + m; };
const md = (d) => `${new Date(d + 'T00:00:00').getMonth() + 1}/${new Date(d + 'T00:00:00').getDate()}`;
const dayOf = (d) => DAY_KO[new Date(d + 'T00:00:00').getDay()];

/* v6.5.1 — 행사 일정은 앞으로 120일치를 받아 둡니다. 홈 날짜 레일은 7일만 보여 주니
   그 너머(1월 이후)는 '📅 다른 날짜' 시트에서 고릅니다. */
const DATE_SPAN_DAYS = 120;
function dateSpanEnd() { return isoDate(new Date(Date.now() + DATE_SPAN_DAYS * 864e5)); }
const monthOf = (d) => String(d).slice(0, 7);
const monthLabel = (m) => `${Number(String(m).split('-')[1])}월`;
/* 날짜별로 묶은 다가오는 행사(오늘~120일) — 일정이 있는 날만 나옵니다 */
function upcomingDays(v) {
  const today = isoDate(), end = dateSpanEnd();
  const box = new Map();
  allEvents(v).filter((e) => e.date >= today && e.date <= end).forEach((e) => {
    if (!box.has(e.date)) box.set(e.date, []);
    box.get(e.date).push(e);
  });
  return [...box.keys()].sort().map((date) => ({
    date,
    evs: box.get(date).sort((a, b) => String(a.start || '').localeCompare(String(b.start || '')))
  }));
}

/* 우회 주차장 카드의 '운영' 칸 — "09:00~21:00 유료 (그 외 시간 무료)" 처럼 길어
   칸에서 잘리지 않도록 시간 범위와 나머지 설명을 나눕니다(v6.5.1). */
function hoursParts(h) {
  const s = String(h || '').replace(/\s+/g, ' ').trim();
  if (!s) return { main: '정보 없음', rest: '' };
  const RANGE = /(\d{1,2}:\d{2})\s*[~∼\-]\s*(익일\s*)?(\d{1,2}:\d{2})/;
  const m = s.match(RANGE);
  if (m) {
    const range = `${m[1]}~${m[2] ? '익일 ' : ''}${m[3]}`;
    /* 시간 범위가 든 조각이 짧으면 그대로(평일 09:00~19:00), 길면 범위만 (09:00~21:00 유료 (그 외 …)) */
    const clause = s.split(/ · /).find((p) => RANGE.test(p)) || '';
    const main = clause && clause.length <= 16 ? clause : range;
    const rest = (main === clause ? s.replace(clause, '') : s.replace(m[0], ''))
      .replace(/\(\s*/g, ' · ').replace(/\s*\)/g, '')
      .replace(/^[\s·]+|[\s·]+$/g, '').replace(/\s*·\s*(·\s*)+/g, ' · ').trim();
    return { main, rest };
  }
  if (/24시간/.test(s)) {
    const main = /무인/.test(s) ? '24시간 무인' : '24시간';
    const rest = s.replace(/^24시간\s*(무인|연중무휴)?\s*(·\s*)?/, '').trim();
    return { main, rest };
  }
  if (/연중무휴|상시/.test(s)) return { main: '상시', rest: s.replace(/^(상시|연중무휴)\s*/, '') };
  const first = s.split(/ · /)[0];
  return { main: first, rest: s.slice(first.length).replace(/^\s*·\s*/, '') };
}

/* -------------------------------------------------------------- 거리/위치 */
function haversine(a, b) {
  const R = 6371000, r = Math.PI / 180;
  const dLat = (b.lat - a.lat) * r, dLng = (b.lng - a.lng) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
function walkMin(v, p) {
  const m = haversine(v.anchor, p);
  if (m > 1600) return { m: Math.round(m), min: null };
  return { m: Math.round(m), min: Math.max(3, Math.round(m * 1.3 / 75)) };
}

/* -------------------------------------------------------------- 등급 체계 */
const LEVELS = [
  { k: 1, min: 0,  label: '여유', tone: 'ok',    color: 'var(--green)' },
  { k: 2, min: 50, label: '보통', tone: 'ok',    color: 'var(--green)' },
  { k: 3, min: 70, label: '혼잡', tone: 'warn',  color: 'var(--amber)' },
  { k: 4, min: 90, label: '만차', tone: 'bad',   color: 'var(--red)' }
];
function levelOf(pct) {
  let out = LEVELS[0];
  for (const l of LEVELS) if (pct >= l.min) out = l;
  return out;
}
const toneColor = (tone) => (tone === 'ok' ? 'var(--green)' : tone === 'warn' ? 'var(--amber)' : 'var(--red)');

/* --------------------------------------------------------- 예측 모델(결정) */
const ARRIVAL = [[-180, 0], [-180, .05], [-120, .15], [-90, .30], [-60, .55], [-30, .75], [-15, .90], [0, 1], [10, 1]];
const ARRIVAL_WIDE = [[-60, 0], [0, .08], [30, .22], [60, .38], [90, .52], [150, .70], [210, .85], [300, .96], [360, 1]];
const DEPART = [[-1, 0], [0, .10], [15, .35], [30, .60], [45, .80], [60, .92], [90, 1]];

function cdf(table, x) {
  if (x <= table[0][0]) return table[0][1];
  for (let i = 1; i < table.length; i++) {
    if (x < table[i][0]) {
      const [x0, y0] = table[i - 1], [x1, y1] = table[i];
      const t = (x - x0) / Math.max(1, x1 - x0);
      return y0 + (y1 - y0) * t;
    }
  }
  return table[table.length - 1][1];
}
function parkedFraction(e, minute) {
  const table = e.wide ? ARRIVAL_WIDE : ARRIVAL;
  const a = cdf(table, minute - toMin(e.start));
  const d = cdf(DEPART, minute - toMin(e.end));
  return Math.max(0, a - d);
}
/* ------------------------------------------------- 공공 API 데이터 병합 */
function escH(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
function normTitle(s) { return String(s || '').toLowerCase().replace(/[^0-9a-z가-힣ㄱ-ㅎㅏ-ㅣ]/g, ''); }
/* 행사 합치기 — ① data.js 손으로 적은 일정 ② 매일 자동 갱신되는 data/events_live.json
   ③ 미니앱 백엔드 api/live 의 KOPIS 일정. 같은 공연이 여러 곳에 있어도 한 번만 남깁니다. */
function sameEvent(a, b) {
  if (a.date !== b.date) return false;
  const diff = Math.abs(toMin(a.start || '00:00') - toMin(b.start || '00:00'));
  if (diff > 90) return false;
  const an = normTitle(a.title), bn = normTitle(b.title);
  if (an && bn && (an === bn || an.includes(bn.slice(0, 8)) || bn.includes(an.slice(0, 8)))) return true;
  const ah = normTitle(a.hall), bh = normTitle(b.hall);
  return !!(ah && bh && ah === bh);
}
function mergeEvents(base, extra) {
  if (!extra || !extra.length) return base.slice();
  const out = base.slice();
  extra.forEach((e) => {
    if (!e || !e.date) return;
    if (out.some((b) => sameEvent(b, e))) return;
    out.push(e);
  });
  return out;
}
function allEvents(v) {
  let out = (v.events || []).slice();
  out = mergeEvents(out, (state.eventsLive && state.eventsLive[v.id]) || []);
  out = mergeEvents(out, (state.kopis && state.kopis[v.id]) || []);
  return out;
}
function eventsOn(v, date) {
  return allEvents(v).filter((e) => e.date === date).sort((a, b) => String(a.start || '').localeCompare(String(b.start || '')));
}
/* 앞으로 가장 가까운 행사 (오늘 포함) — 당일 출발 알림 카드가 씁니다 */
function nextEvent(v, date) {
  const today = isoDate();
  const from = date && date >= today ? date : today;
  const todays = eventsOn(v, from);
  const nowMin = new Date().getHours() * 60 + new Date().getMinutes();
  if (from === today) {
    const ahead = todays.filter((e) => toMin(e.end || '23:59') >= nowMin - 30);
    if (ahead.length) return { ev: ahead[ahead.length - 1], date: from };
  } else if (todays.length) {
    return { ev: todays[todays.length - 1], date: from };
  }
  const later = allEvents(v).filter((e) => e.date > from).sort((a, b) => (a.date + a.start).localeCompare(b.date + b.start));
  return later.length ? { ev: later[0], date: later[0].date } : null;
}
/* 자동 갱신 일정 불러오기 — 웹은 Pages JSON, 미니앱은 백엔드 응답(state.kopis)을 그대로 씁니다 */
async function loadEventsLive() {
  const tryUrls = [EVENTS_LIVE.local, EVENTS_LIVE.raw];
  for (const src of tryUrls) {
    try {
      const url = src + (src.includes('?') ? '&' : '?') + 't=' + Math.floor(Date.now() / 60000);
      const r = await fetch(url, { cache: 'no-store' });
      if (!r.ok) continue;
      const j = await r.json();
      if (!j || !j.venues || typeof j.venues !== 'object') continue;
      state.eventsLive = j.venues;
      state.eventsLiveAt = j.generated_at || '';
      state.eventsLiveSrc = src === EVENTS_LIVE.local ? 'Pages JSON' : 'raw.githubusercontent';
      if (j.counts && typeof j.counts === 'object') state.eventsLiveCounts = j.counts;
      if (j.festivals && typeof j.festivals === 'object') state.festivals = j.festivals;
      if (j.facilities && typeof j.facilities === 'object' && !state.facilities) state.facilities = j.facilities;
      const p = PUBLIC_SOURCES.find((x) => x.id === 'events-live');
      if (p) p.status = 'on';
      return true;
    } catch (e) { /* 다음 경로로 */ }
  }
  const p = PUBLIC_SOURCES.find((x) => x.id === 'events-live');
  /* 미니앱은 바깥 주소를 못 읽지만 백엔드(api/live)가 직접 수집해 주므로 그때는 연결됨으로 둡니다 */
  if (p && !state.eventsLive) p.status = state.kopis ? 'on' : 'error';
  return false;
}

function weatherFactor(hour, date) {
  const wx = state.wx;
  const today = isoDate();
  const tomorrow = isoDate(new Date(Date.now() + 864e5));
  if (!wx || (date !== today && date !== tomorrow)) return { mult: 1, why: '예보 범위 밖' };
  const key = `${date}T${pad(hour)}:00`;
  const pp = wx.pp[key], rain = wx.rain[key], snow = wx.snow[key];
  if (snow != null && snow > 0) return { mult: 1.26, why: `적설 ${snow}cm` };
  if ((rain != null && rain > 0) || (pp != null && pp >= 60)) return { mult: 1.14, why: `강수확률 ${pp ?? '-'}%` };
  if (pp != null && pp >= 30) return { mult: 1.06, why: `강수확률 ${pp}%` };
  return { mult: 1, why: pp == null ? '예보 없음' : `강수확률 ${pp}%` };
}

function occupancy(v, date, hour) {
  const curve = (v.curve && v.curve[dayType(date)]) || v.curve.weekday;
  const base = v.capacity * curve[hour] / 100;
  const t = hour * 60 + 30;
  let ev = 0;
  eventsOn(v, date).forEach((e) => { ev += e.cars * parkedFraction(e, t); });
  const mult = weatherFactor(hour, date).mult;
  return { pct: clamp(Math.round((base + ev) * mult / v.capacity * 100), 0, 100) };
}
function series(v, date) {
  return Array.from({ length: 24 }, (_, h) => ({ h, ...occupancy(v, date, h) }));
}
function liveNowPct(v, date) {
  if (v.live !== 'ksponco' || state.live.parking == null || date !== isoDate()) return null;
  return clamp(Math.round(state.live.parking / v.capacity * 100), 0, 100);
}

/* 24시간 곡선의 단일 기준.
   오늘 실시간 값이 있으면 그 시간(anchor)에 실측을 앉히고, 이후 시간은 같은 차이(delta)만큼
   평행 이동합니다. 위 '지금 66%·최고 66%'와 아래 24시간 그래프가 서로 다른 숫자를 말하지 않도록
   화면에 쓰는 모든 값은 이 곡선 하나에서 나옵니다. */
function viewSeries(v, date) {
  const base = series(v, date);
  const livePct = liveNowPct(v, date);
  const today = date === isoDate();
  const curH = new Date().getHours();
  const rows = base.map((d) => ({ ...d, live: false }));
  if (livePct == null || !today) return { rows, live: null, curH, today, delta: 0 };
  const delta = livePct - base[curH].pct;
  for (const r of rows) {
    if (r.h === curH) { r.pct = livePct; r.live = true; }
    else if (r.h > curH) r.pct = clamp(Math.round(r.pct + delta), 0, 100);
  }
  return { rows, live: livePct, curH, today, delta };
}
function peakFrom(rows, from) {
  const scoped = rows.slice(Math.max(0, from));
  return scoped.reduce((a, b) => (b.pct > a.pct ? b : a), scoped[0] || rows[0]);
}

function statusNow(v, date) {
  const vs = viewSeries(v, date);
  const rows = vs.rows;
  const curH = vs.curH;
  const today = vs.today;
  const pct = rows[curH].pct;
  const peak = peakFrom(rows, today ? curH : 0);
  const blocked = eventsOn(v, date).find((e) => e.blocksLot) || null;
  return {
    today, curH, pct, live: vs.live != null, peak,
    level: levelOf(pct), peakLevel: levelOf(peak.pct), blocked,
    events: eventsOn(v, date)
  };
}

function levelWord(lv) { return lv && lv.k === 1 ? '한산' : (lv ? lv.label : ''); }
function basisLabel(ver) {
  if (ver.basis === 'pre') return ver.basisNote || '개장 전 · 예측 기준';
  return ver.basis === 'now' ? '지금 실시간 기준' : ver.basis === 'pred' ? '지금 예측 기준' : '도착 기준';
}
/* v6.6.19 — 상태 문구 앞말: 도착 기준은 그대로, 개장 전·심야는 '지금(새벽) 한산' 처럼 시각대를 밝힘 */
function verdictHead(ver) {
  if (ver.basis === 'peak') return ver.word;
  if (ver.basis === 'pre') return ver.head || ('개장 전 · ' + ver.word);
  return '현재 ' + ver.word;
}
/* v6.6.19 — 심야·개장 전 판정.
   지금 시각이 거점 이용 시작(openFrom) 전이거나 00:00~06:00 심야이고 아직 당일 첫 행사 전이면
   '현재 한산 · 지금 실시간 기준' 같은 실시간 단정 표현을 쓰지 않고, 개장·첫 행사 기준으로 안내합니다. */
function preOpenInfo(v, st) {
  const now = new Date();
  const curMin = now.getHours() * 60 + now.getMinutes();
  const openMin = toMin((v && v.openFrom) || '00:00');
  const evs = (st && st.events) || [];
  const firstEv = evs.length
    ? evs.map((e) => toMin(e.start || '23:59')).reduce((a, b) => Math.min(a, b), 1440)
    : null;
  const deepNight = curMin < 6 * 60;
  const beforeOpen = curMin < openMin;
  const beforeEvent = firstEv == null || curMin < firstEv;
  return {
    curMin, openMin, openText: hhmm(openMin),
    firstEvText: firstEv != null ? hhmm(firstEv) : null,
    deepNight, beforeOpen, beforeEvent,
    active: !!(st && st.today) && (beforeOpen || deepNight) && beforeEvent
  };
}
/* 실시간 주차대수가 연결되지 않은 거점에서도 실망하지 않도록 — 이 카드가 어떤 기준으로 안내하는지 한 줄로 밝힙니다. */
function liveFallbackNote(st) {
  if (st.live) return '';
  return '<p class="vFallback">실시간 미제공 구역이지만 행사 시간대 기준 추천 동선을 안내합니다</p>';
}
function liveStampText() {
  const at = state.live && state.live.at;
  if (!at) return '';
  return `${pad(at.getHours())}:${pad(at.getMinutes())}`;
}
/* 주차 '대수'를 빈자리로 오인하지 않도록 주차된 대수 / 전체 대수 · 빈자리 대수를 함께 적습니다.
   빈자리 부분은 굵게 강조하고, 실시간 값이 연결되지 않았으면 같은 형식 뒤에 (예측)을 붙입니다. */
function nowParkingMeta(v, st) {
  const cap = Number(v.capacity) || 0;
  if (!cap) return '';
  if (st.live && state.live.parking != null) {
    const parked = Math.max(0, Number(state.live.parking));
    const pct = clamp(Math.round(parked / cap * 100), 0, 100);
    const remain = Math.max(0, cap - parked);
    const stamp = liveStampText();
    return `현재 주차 ${parked.toLocaleString()} / ${cap.toLocaleString()}대 (${pct}%) · <strong>빈자리 약 ${remain.toLocaleString()}대</strong>${stamp ? ` · ${stamp} 기준` : ''}`;
  }
  const pct = clamp(Math.round(st.pct), 0, 100);
  const parked = Math.round(cap * pct / 100);
  const remain = Math.max(0, cap - parked);
  return `현재 주차 약 ${parked.toLocaleString()} / ${cap.toLocaleString()}대 (${pct}%) · <strong>빈자리 약 ${remain.toLocaleString()}대</strong> <span class="estTag">(예측)</span>`;
}
/* v6.6.32 — 신호등 아래 meta 줄 맨 앞에 요금 한 줄(mapdata.js price.main)을 붙입니다.
   거점마다 mapdata.js의 짧은 요금(price.main)을 쓰고, 없으면 공개 요금 문구의 첫 항목을 쓰며
   확인된 금액이 없으면 아무것도 붙이지 않습니다(다른 거점 값을 빌려오지 않음). */
function feeRateShort(v) {
  const p = (mven(v) || {}).price || {};
  return String(p.main || v.fee || '').split('·')[0].trim();
}
function withFee(v, meta) {
  if (!meta) return '';
  const f = feeRateShort(v);
  return f ? `<b class="vFee">${escH(f)}</b> · ${meta}` : meta;
}

function computeVerdict(v, date) {
  const st = statusNow(v, date);
  const openMin = toMin(v.openFrom || '00:00');
  const arriveFor = (h, lead) => Math.max(openMin - 30, h * 60 - lead);
  const curMin = new Date().getHours() * 60 + new Date().getMinutes();

  if (st.blocked) {
    return { tone: 'blocked', word: '주차 불가', basis: 'now', line: `${st.blocked.start} 공연 · 주차장 전면 통대관`,
      meta: withFee(v, '우회 주차장으로 안내할게요'), arrive: null };
  }

  const pk = st.peak, pkLv = st.peakLevel;
  const arrive = pkLv.k >= 3 ? arriveFor(pk.h, pkLv.k === 4 ? 90 : 60) : null;
  const past = st.today && arrive != null && arrive <= curMin;

  /* v6.6.19 — 개장 전·심야: 실시간 단정 대신 '지금(새벽) 한산' + 개장·첫 행사 기준으로 오늘 일정 안내 */
  const pre = preOpenInfo(v, st);
  if (pre.active) {
    const baseLv = levelOf(series(v, date)[st.curH].pct);
    const word = levelWord(baseLv);
    const head = pre.deepNight ? `지금(새벽) ${word}` : `개장 전 · ${word}`;
    const bits = [`${pre.openText} 개장`, pre.firstEvText ? `첫 행사 ${pre.firstEvText}` : '오늘 행사 없음'];
    if (pkLv.k >= 3) bits.push(`오늘 ${hhmm(pk.h * 60)} 피크 예상(${pk.pct}%${st.live ? '' : ', 예측'})`);
    else if (pkLv.k === 2) bits.push(`오늘 ${hhmm(pk.h * 60)} 피크 예상(${pk.pct}%${st.live ? '' : ', 예측'})`);
    else bits.push(`오늘 최고 ${hhmm(pk.h * 60)} ${pk.pct}%`);
    const mbits = [];
    if (arrive != null) mbits.push(past ? `${hhmm(arrive)} 이전 도착 권장(지남)` : `${hhmm(arrive)} 이전 도착 권장`);
    if (st.live && state.live.parking != null && Number(v.capacity) > 0) {
      const parked = Math.max(0, Number(state.live.parking));
      const cap = Number(v.capacity);
      const stamp = liveStampText();
      mbits.push(`${stamp ? stamp + ' 기준 ' : ''}실시간 집계 ${parked.toLocaleString()} / ${cap.toLocaleString()}대 (${clamp(Math.round(parked / cap * 100), 0, 100)}%)`);
    } else {
      mbits.push('실시간 주차 집계 미제공 · 예측 기준');
    }
    return { tone: baseLv.tone, word, basis: 'pre', head,
      basisNote: `${pre.openText} 개장 전 · 예측 기준`,
      line: bits.join(' · '), meta: withFee(v, mbits.join(' · ')), arrive };
  }

  /* 오늘: 지금 상태(실시간 기준)와 오늘 피크 예측(권고형)을 분리합니다 */
  if (st.today) {
    const curLv = st.level;
    const t = st.live ? '' : ', 예측';
    let line;
    if (pkLv.k >= 3) line = `오늘 ${hhmm(pk.h * 60)} 피크 예상(${pk.pct}%${t}) · ${past ? '지금이 가장 붐벼요' : hhmm(arrive) + ' 이전 도착 권장'}`;
    else if (pkLv.k === 2) line = `오늘 ${hhmm(pk.h * 60)} 피크 예상(${pk.pct}%${t}) · 여유롭게 도착할 수 있어요`;
    else line = `오늘 최고 ${hhmm(pk.h * 60)} ${pk.pct}%${st.live ? '' : ' <span class="estTag">(예측)</span>'} · 하루 종일 여유로워요`;
    return { tone: curLv.tone, word: levelWord(curLv), basis: st.live ? 'now' : 'pred',
      line, meta: withFee(v, nowParkingMeta(v, st)), arrive };
  }

  /* 다른 날짜: 그날의 피크 예측 기준 */
  const metaFuture = withFee(v, `최고 ${pk.pct}% (${hhmm(pk.h * 60)}) · 예상`);
  if (pkLv.k === 4) {
    return { tone: 'bad', word: '만차', basis: 'peak',
      line: `${hhmm(arrive)} 이전 도착 권장 · 이후 만차 예상`, meta: metaFuture, arrive };
  }
  if (pkLv.k === 3) {
    return { tone: 'warn', word: '혼잡', basis: 'peak',
      line: `${hhmm(arrive)} 이전 도착 권장 · 이후 혼잡 예상`, meta: metaFuture, arrive };
  }
  if (pkLv.k === 2) {
    return { tone: 'ok', word: '보통', basis: 'peak',
      line: `${hhmm(pk.h * 60)} ${pk.pct}%까지 올라요`, meta: metaFuture, arrive: arriveFor(pk.h, 30) };
  }
  return { tone: 'ok', word: '여유', basis: 'peak', line: '하루 종일 여유로워요', meta: metaFuture, arrive: null };
}

/* 행사일 결론 줄: 행사명 + 시작~종료 + 추천 도착 */
function eventStrip(v, date, ver) {
  const evs = eventsOn(v, date);
  if (!evs.length) return '';
  const main = evs.slice().sort((a, b) => b.cars - a.cars)[0];
  const extra = evs.length - 1;
  const arrive = ver.arrive;
  const tone = (ver.tone === 'bad' || ver.tone === 'blocked' || ver.tone === 'warn') ? ' warn' : '';
  /* v6.6.37 — 행사일 카드를 누르면 그날 이 거점의 모든 행사를 모달로 봅니다(+5 → 외 5건 표기 통일) */
  const more = extra > 0 ? ` <em>외 ${extra}건</em>` : '';
  return `<button type="button" class="vEvent${tone}" data-mact="day-events" aria-label="${escH(main.title)}${extra > 0 ? ` 외 ${extra}건` : ''} — 이 날 행사 전체 보기 (총 ${evs.length}건)">
    <span class="vE1"><span class="evK">${escH(main.hall)}</span><span class="evT">${escH(main.title)}${more}</span><span class="evAr" aria-hidden="true">›</span></span>
    <span class="vE2"><b>${main.start}~${main.end}</b><span>${arrive ? hhmm(arrive) + '까지 도착 추천' : '우회 주차 권장'}</span></span>
  </button>`;
}

/* ------------------------------------------------------------ 기본빵 4요소 */
const venue = () => VENUES.find((v) => v.id === state.venId) || VENUES[0];

function mven(v) {
  const m = Object.assign({}, v, V3[v.id] || {});
  const st = statusNow(v, state.date);
  m.pins = (m.pins || []).map((p) => Object.assign({}, p, {
    pct: p.kind === 'lot' ? st.pct : null,
    blocked: !!st.blocked
  }));
  return m;
}

function seatsOf(v, date) {
  const st = statusNow(v, date);
  const cap = v.capacity;
  if (st.blocked) return { main: '빈자리 0대', sub: '행사일 통대관 · 일반차 불가', tag: '불가', tone: 'bad' };
  if (st.live) {
    const remain = Math.max(0, cap - state.live.parking);
    return { main: `빈자리 ${remain.toLocaleString()}대`, sub: `전체 ${cap.toLocaleString()}대 중 · 실시간 ${state.live.parking.toLocaleString()}대 주차`, tag: '실시간', tone: levelOf(st.pct).tone };
  }
  /* 실시간 근거가 없으면 구체적인 빈자리 수를 만들지 않습니다 */
  return { main: '실시간 미제공', sub: `전체 ${cap.toLocaleString()}대 · 평시 ${levelOf(st.peak.pct).label} 추정`, tag: '추정', tone: levelOf(st.peak.pct).tone };
}

/* 우회 주차장 빈자리 — 실시간이 없으면 % 대신 '평시 어느 정도'만 말합니다 */
function estWord(freeBase) {
  const b = Number(freeBase || 0);
  if (b >= 45) return { word: '여유', tone: 'ok' };
  if (b >= 28) return { word: '보통', tone: 'ok' };
  if (b >= 18) return { word: '혼잡', tone: 'warn' };
  return { word: '만차 잦음', tone: 'bad' };
}
function altSeatHTML(a) {
  const rt = a && a.realtime && a.realtime.free != null ? a.realtime : null;
  if (rt) {
    const pct = rt.pct != null ? rt.pct : Math.round((rt.occupied / rt.total) * 100);
    const lv = levelOf(pct);
    return {
      label: '실시간', text: `빈자리 ${rt.free.toLocaleString()}대`, live: true,
      color: lv.tone === 'ok' ? '#0E9C68' : toneColor(lv.tone), pct: clamp(100 - pct, 0, 100), tone: lv.tone
    };
  }
  const e = estWord(a && (a.freeBase || 30));
  return { label: '자리', text: '실시간 미제공', live: false, sub: `평시 ${e.word} 추정`, color: 'var(--ink3)', pct: null, tone: e.tone };
}

function breadHTML(v, date, big) {
  const mv = mven(v);
  const p = mv.price || { main: v.fee, sub: '', note: '', short: '' };
  const e = mv.entry || { gate: '–', lot: '–', walk: '', note: '' };
  const s = seatsOf(v, date);
  const st = statusNow(v, date);
  const cls = big ? 'bread4 big4' : 'bread4';
  return `<div class="${cls}">
    <div class="bc bFee"><span class="bk"><i class="n">①</i>금액</span><b>${p.main}</b><i>${p.short || p.sub}</i></div>
    <div class="bc bPath"><span class="bk"><i class="n">②</i>진입 동선</span><b>${e.gate} → ${e.lot}</b><i>${e.walk}</i></div>
    <div class="bc bSeat"><span class="bk"><i class="n">③</i>자리</span><b>${s.main}</b><i>${s.sub}</i></div>
    <div class="bc bBusy"><span class="bk"><i class="n">④</i>혼잡도</span><b>${st.blocked ? '불가' : st.peakLevel.label + ' · ' + hhmm(st.peak.h * 60) + ' 피크'}</b><i>최고 ${st.peak.pct}%${st.live ? '' : ' <span class="estTag">(예측)</span>'}</i></div>
  </div>`;
}

/* STEP 1 → 2 → 3 */
function stepsHTML(v) {
  const mv = mven(v);
  const st = (mv.steps || []).slice(0, 3);
  if (!st.length) return '';
  const arrow = '<span class="sArrow"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4l7 8-7 8" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></span>';
  return `<div class="steps">${st.map((s, i) => `
      <div class="step s${i + 1}">
        <span class="sk">${s.k}</span>
        <span class="sh">${s.h}</span>
        <span class="sv">${s.v}</span>
        <span class="ss">${s.s}</span>
      </div>${i < st.length - 1 ? arrow : ''}`).join('')}</div>`;
}

/* -------------------------------------------------------------- 길안내 URL */
/* 티맵·네이버지도·카카오내비 3대 내비를 같은 좌표로 보냅니다. */
function navUrls(name, lat, lng) {
  const n = encodeURIComponent(name);
  return {
    tmap: `tmap://route?referrer=com.skt.Tmap&goalx=${lng}&goaly=${lat}&goalname=${n}`,
    naver: `nmap://route/car?dlat=${lat}&dlng=${lng}&dname=${n}&appname=com.juchagak.app`,
    kakao: `kakaonavi://navigate?name=${n}&x=${lng}&y=${lat}&coordType=wgs84`,
    web: `https://map.kakao.com/link/to/${n},${lat},${lng}`,
    naverWeb: `https://map.naver.com/p/search/${n}`
  };
}

/* 길안내 목적지 — 상세 화면도 행사장 정문이 아니라 STEP 1 진입 게이트 좌표를 쏩니다.
   주차지도 탭의 '추천 진입' 핀과 같은 좌표라 두 탭이 어긋나지 않습니다.
   v6.6: 오늘 우회 전환한 입출구가 있으면 그곳을 현재 안내 대상으로 씁니다. */
function gatePhrase(label) {
  const s = String(label || '').trim();
  if (!s) return '';
  return /입구|출입구/.test(s) ? s : s + ' 입구';
}
function lotPhrase(label) {
  const s = String(label || '').trim();
  if (!s) return '';
  return /주차장|주차|지하|전시장|그린존|음악당|오페라|동물원|안내소/.test(s) ? s : s + ' 주차장';
}
function baseEntryPlan(v) {
  const mv = mven(v);
  const route = mv.route || {};
  const gate = (mv.pins || []).find((p) => p.id === route.from && p.kind === 'gate');
  const lot = (mv.pins || []).find((p) => p.id === route.to);
  const gateLabel = gate ? gate.label : ((mv.entry || {}).gate || '');
  const lotLabel = lot ? lot.label : ((mv.entry || {}).lot || '');
  const pair = [gatePhrase(gateLabel), lotPhrase(lotLabel)].filter(Boolean).join(' · ') || v.anchor.label;
  if (gate && gate.lat && gate.lng) {
    return {
      key: `main-${route.from || 'g'}-${route.to || 'p'}`, kind: 'main', typeLabel: '기본 추천',
      gateId: gate.id || '', lotId: lot ? lot.id : '', gateLabel, lotLabel, short: `${gate.label} 입구`,
      pair, name: `${v.name} ${gate.label} 주차장 입구`, lat: gate.lat, lng: gate.lng,
      note: gate.note || (lot && lot.note) || ''
    };
  }
  if (lot && lot.lat && lot.lng) {
    return {
      key: `main-${route.from || 'g'}-${route.to || 'p'}`, kind: 'main', typeLabel: '기본 추천',
      gateId: gate ? gate.id : '', lotId: lot.id, gateLabel, lotLabel, short: `${lot.label} 주차장`,
      pair, name: `${v.name} ${lot.label} 주차장`, lat: lot.lat, lng: lot.lng, note: lot.note || ''
    };
  }
  return {
    key: 'main-anchor', kind: 'main', typeLabel: '기본 추천', gateId: '', lotId: '', gateLabel, lotLabel,
    short: v.anchor.label, pair, name: v.name, lat: v.anchor.lat, lng: v.anchor.lng, note: ''
  };
}
function entryTarget(v) { return baseEntryPlan(v); }
function activeEntryPlan(v) { return getActiveDetour(v) || baseEntryPlan(v); }

const NAV_ICOS = {
  tmap: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19c6 0 5-14 11-14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><circle cx="18" cy="5" r="2.6" fill="currentColor"/><circle cx="5" cy="19" r="2.6" fill="currentColor"/></svg>',
  naver: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 19V5h3.6l4.9 7.9V5H18v14h-3.6L9.5 11.1V19Z" fill="currentColor"/></svg>',
  kakao: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 21 12 16.5 4 21Z" fill="currentColor"/></svg>'
};
function navAppKey(label, href) {
  const s = `${label || ''} ${href || ''}`;
  if (/티맵|tmap/i.test(s)) return 'tmap';
  if (/네이버|naver/i.test(s)) return 'naver';
  if (/카카오|kakao/i.test(s)) return 'kakao';
  return '';
}
function lastNavApp() {
  const n = state.lastNav || safeJsonGet(LAST_NAV_KEY, null);
  if (!n || !n.app) return '';
  if (n.date && n.date !== isoDate()) return '';
  return n.app;
}
function navButtons(name, lat, lng, opts) {
  const o = opts || {};
  const u = navUrls(name, lat, lng);
  /* 직전에 내비로 열었던 앱이 있으면 우회 모달의 버튼 위에 '방금 쓴 앱'을 살짝 표시합니다
     (v6.6.10 — ≡ 메뉴에서 고른 '자주 쓰는 내비 앱'은 '기본'으로 표시) */
  const last = o.lastBadge ? lastNavApp() : '';
  const pref = navPref();
  const lb = (k) => (last === k ? '<em class="navLast">방금 쓴 앱</em>'
    : (pref === k ? '<em class="navPref">기본</em>' : ''));
  const pc = (k) => (pref === k ? ' pref' : '');
  /* 카카오내비·티맵·네이버지도는 앱 스킴이라 웹(PC·앱 없는 기기)에서 눌러도 아무 일이 없습니다.
     웹에서는 카카오맵 길찾기 페이지로 열어 주고, 그 외 기기에서는 앱 스킴을 먼저 시도합니다. */
  return `<div class="nav3${o.mini ? ' mini' : ''}${o.home ? ' home' : ''}">
    <a class="navBtn${pc('tmap')}" href="${u.tmap}" data-nav-app="tmap" data-nav-name="${escH(name)}" aria-label="티맵으로 ${escH(name)} 길안내">
      ${lb('tmap')}<span class="ico tmap">${NAV_ICOS.tmap}</span><span>티맵</span></a>
    <a class="navBtn${pc('naver')}" href="${u.naver}" data-nav-app="naver" data-nav-name="${escH(name)}" aria-label="네이버지도로 ${escH(name)} 길안내">
      ${lb('naver')}<span class="ico naver">${NAV_ICOS.naver}</span><span>네이버지도</span></a>
    <a class="navBtn${pc('kakao')}" href="${u.kakao}" data-nav-app="kakao" data-nav-name="${escH(name)}" data-fallback="${u.web}" aria-label="카카오내비로 ${escH(name)} 길안내">
      ${lb('kakao')}<span class="ico kakao">${NAV_ICOS.kakao}</span><span>카카오내비</span></a>
  </div>`;
}

/* ============================================================ v6.6 우회 분산
   - 내비 직전 안내 시트 + 오늘 그만 보기
   - 돌아왔을 때 원탭 [우회 입구 · 주차장 찾기]
   - 거점·입출구 클릭만 익명 집계(개인 식별 정보 0) + localStorage 폴백
   - 일행에게 공유하기(OS 공유창 · 클립보드+텔레그램 폴백) */
function safeJsonGet(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    if (raw == null) return fallback;
    const val = JSON.parse(raw);
    return val == null ? fallback : val;
  } catch (e) { return fallback; }
}
function safeJsonSet(key, val) {
  try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { /* 저장소 차단 시에도 기능 유지 */ }
}

/* --- 오늘의 우회 전환(기기 localStorage) --- */
function getActiveDetour(v) {
  if (!state.detours) state.detours = {};
  return state.detours[v.id] || null;
}
function persistDetours() { safeJsonSet(DETOUR_KEY, { date: isoDate(), venues: state.detours || {} }); }
function setActiveDetour(v, cand) {
  if (!state.detours) state.detours = {};
  state.detours[v.id] = cand;
  persistDetours();
}
function clearActiveDetour(v) {
  if (state.detours) delete state.detours[v.id];
  persistDetours();
}
function loadDetours() {
  const d = safeJsonGet(DETOUR_KEY, null);
  state.detours = (d && d.date === isoDate() && d.venues && typeof d.venues === 'object') ? d.venues : {};
}
function loadBlocked() {
  const b = safeJsonGet(BLOCKED_KEY, null);
  state.blocked = (b && b.date === isoDate() && b.venues && typeof b.venues === 'object') ? b.venues : {};
}
function saveBlocked() { safeJsonSet(BLOCKED_KEY, { date: isoDate(), venues: state.blocked || {} }); }
function blockedSet(v) {
  const arr = (state.blocked && Array.isArray(state.blocked[v.id])) ? state.blocked[v.id] : [];
  return new Set(arr);
}
function markBlocked(v, key) {
  if (!state.blocked) state.blocked = {};
  const arr = Array.isArray(state.blocked[v.id]) ? state.blocked[v.id] : [];
  if (key && !arr.includes(key)) { arr.push(key); state.blocked[v.id] = arr; saveBlocked(); }
}
function clearBlocked(v) {
  if (state.blocked) delete state.blocked[v.id];
  saveBlocked();
}

/* --- 배분 상태 레코드(특허 표 5) — 당일 세그먼트별 배분 건수(alloc_count)·최종 전환(last_switch_at)·유지 종료(hold_until)
   기기 localStorage 에만 당일 하루 동안 남습니다(개인 식별 정보 없음). --- */
function loadControl() {
  const c = safeJsonGet(CONTROL_KEY, null);
  state.control = (c && c.date === isoDate() && c.venues && typeof c.venues === 'object')
    ? { date: c.date, venues: c.venues } : { date: isoDate(), venues: {} };
}
function saveControl() {
  safeJsonSet(CONTROL_KEY, { date: isoDate(), venues: (state.control && state.control.venues) || {} });
}
function controlOf(v) {
  if (!state.control || state.control.date !== isoDate()) state.control = { date: isoDate(), venues: {} };
  if (!state.control.venues) state.control.venues = {};
  const map = state.control.venues;
  if (!map[v.id] || typeof map[v.id] !== 'object') map[v.id] = {};
  const c = map[v.id];
  if (!c.alloc || typeof c.alloc !== 'object') c.alloc = {};
  return c;
}
function recordAllocation(v, key) {
  if (!key) return 0;
  const c = controlOf(v);
  c.alloc[key] = (Number(c.alloc[key]) || 0) + 1;
  saveControl();
  return c.alloc[key];
}
function recordSwitch(v, nowMs) {
  const c = controlOf(v);
  const t = Number(nowMs == null ? Date.now() : nowMs);
  c.last_switch_at = t;
  c.hold_until = t + CONTROL_HOLD_MS;   /* 최소 유지 시간 10분 */
  saveControl();
  return c;
}
function allocTotal(v) {
  const c = controlOf(v);
  let total = 0;
  Object.keys(c.alloc).forEach((k) => { const n = Number(c.alloc[k]) || 0; if (n > 0) total += n; });
  return total;
}
function allocRatio(v, key) {
  const total = allocTotal(v);
  if (total <= 0) return 0;
  return (Number(controlOf(v).alloc[key]) || 0) / total;
}
/* α(배분 상한) — 당일 전체 안내 건수 대비 해당 세그먼트 배분량 비율이 α(0.40)를 넘으면 후보에서 제외 */
function allocCapExceeded(v, key) { return allocRatio(v, key) > CONTROL_ALPHA; }
function seedBaseAllocation(v, key) {
  const c = controlOf(v);
  if (key && !(key in c.alloc)) recordAllocation(v, key);
}

/* --- 익명 카운트(개인 식별 정보 없음): 거점·입출구 키와 숫자만 전송 --- */
function anonChannel() {
  if (/[?&]anon=1(?:&|$)/.test(location.search)) return 'abacus';   /* 검증용 강제 */
  const staticHost = /(^|\.)github\.io$/.test(location.hostname);
  if (!staticHost && location.protocol.startsWith('http')) return 'backend';
  if (location.protocol === 'https:') return 'abacus';
  return 'off';
}
function loadAnon() {
  const a = safeJsonGet(ANON_KEY, null);
  state.anon = {
    remote: (a && a.remote && typeof a.remote === 'object') ? a.remote : {},
    pending: (a && a.pending && typeof a.pending === 'object') ? a.pending : {}
  };
}
function saveAnon() { safeJsonSet(ANON_KEY, state.anon || { remote: {}, pending: {} }); }
function anonCached(key) {
  const a = state.anon || { remote: {}, pending: {} };
  return (Number(a.remote && a.remote[key]) || 0) + (Number(a.pending && a.pending[key]) || 0);
}
function anonFetchJson(url, opts) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => { try { ctrl.abort(); } catch (e) {} }, ANON_TIMEOUT);
  return fetch(url, Object.assign({ cache: 'no-store', signal: ctrl.signal }, opts || {}))
    .then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .finally(() => clearTimeout(timer));
}
function anonPathKey(key) { return encodeURIComponent(String(key)); }
async function anonGetRemote(key) {
  const ch = anonChannel();
  if (ch === 'off') return null;
  if (ch === 'backend') {
    const j = await anonFetchJson('api/anon?key=' + anonPathKey(key));
    return (j && typeof j.value === 'number') ? j.value : null;
  }
  const j = await anonFetchJson(ANON_ABACUS + '/get/' + ANON_NS + '/' + anonPathKey(key));
  return (j && typeof j.value === 'number') ? j.value : null;
}
async function anonHitRemote(key) {
  const ch = anonChannel();
  if (ch === 'off') return null;
  if (ch === 'backend') {
    const j = await anonFetchJson('api/anon', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key: key })
    });
    return (j && typeof j.value === 'number') ? j.value : null;
  }
  const j = await anonFetchJson(ANON_ABACUS + '/hit/' + ANON_NS + '/' + anonPathKey(key));
  return (j && typeof j.value === 'number') ? j.value : null;
}
function anonHold(key) {
  if (!state.anon) state.anon = { remote: {}, pending: {} };
  state.anon.pending[key] = (Number(state.anon.pending[key]) || 0) + 1;
  saveAnon();
  return anonCached(key);
}
function anonCommit(key) {
  return anonHitRemote(key).then((val) => {
    if (val == null) throw new Error('no value');
    if (!state.anon) state.anon = { remote: {}, pending: {} };
    state.anon.remote[key] = Math.max(Number(state.anon.remote[key]) || 0, Number(val) || 0);
    state.anon.pending[key] = Math.max(0, (Number(state.anon.pending[key]) || 0) - 1);
    saveAnon();
    return anonCached(key);
  }).catch(() => anonCached(key));
}
/* v6.6.17 — 기능 클릭 익명 카운트(3월 공공데이터 대회 증빙 지표: 동행자 공유·D-1 알림 저장).
   기존 pro-preorder 와 같은 /hit 패턴(개인 정보 없이 키만 올림)이고, 실패해도 사용자 동작을 막지 않습니다. */
const COMPANION_ANON_KEY = 'share-companion';
const ICS_ANON_KEY = 'save-ics';
function anonBump(key) {
  if (!state.anon) state.anon = { remote: {}, pending: {} };
  state.anon.pending[key] = (Number(state.anon.pending[key]) || 0) + 1;
  saveAnon();
  return anonHitRemote(key).then((val) => {
    if (val == null) throw new Error('no value');
    state.anon.remote[key] = Math.max(Number(state.anon.remote[key]) || 0, Number(val) || 0);
    state.anon.pending[key] = Math.max(0, (Number(state.anon.pending[key]) || 0) - 1);
    saveAnon();
    return { ok: true, count: state.anon.remote[key] };
  }).catch(() => ({ ok: false, count: anonCached(key) }));
}
/* 누적 클릭 수는 시간창·중복 방지가 없는 집계라 사람 수로 읽히는 문구를 쓰지 않습니다.
   우회 전환이 적용된 카드에는 사실 그대로 '입출구 분산 안내가 적용된 대체 주차장입니다'만 보여 줍니다. */
const ANON_APPLIED_TEXT = '입출구 분산 안내가 적용된 대체 주차장입니다';
const ANON_IDLE_TEXT = '익명 클릭 수만 분산 안내에 활용해요';
function anonBadgeText() { return ANON_APPLIED_TEXT; }
function updateAnonBadges(venueId) {
  const list = document.querySelectorAll('[data-anon-venue]');
  list.forEach((el) => {
    const id = el.dataset.anonVenue;
    if (venueId && id !== venueId) return;
    const on = el.dataset.anonApplied === '1';
    el.textContent = on ? `👥 ${ANON_APPLIED_TEXT}` : ANON_IDLE_TEXT;
    el.classList.toggle('on', on);
  });
}
let anonRefreshT = null;
function refreshAnonTotal(v, force) {
  if (!v) return;
  const last = state.anonLoadedAt[v.id] || 0;
  if (!force && Date.now() - last < 60000) return;
  state.anonLoadedAt[v.id] = Date.now();
  clearTimeout(anonRefreshT);
  anonRefreshT = setTimeout(() => {
    const key = 'move-' + v.id;
    anonGetRemote(key).then((val) => {
      if (val == null) return;
      if (!state.anon) state.anon = { remote: {}, pending: {} };
      if (val > (Number(state.anon.remote[key]) || 0)) {
        state.anon.remote[key] = val;
        saveAnon();
      }
      updateAnonBadges(v.id);
    }).catch(() => { /* 서버 실패 → 로컬 폴백 유지 */ });
  }, 260);
}

/* --- 우회 후보: 다른 입출구(공식 핀) + 같은 공원 다른 문 + 공영 우회 --- */
function extractGateLabel(name, mv) {
  const gates = (mv.pins || []).filter((p) => p.kind === 'gate');
  const n = String(name || '');
  const hit = gates.find((g) => g.label && n.includes(g.label));
  return hit ? hit.label : '';
}
function candidateOverlaps(a, b) {
  const na = normTitle(`${a.name || ''} ${a.pair || ''} ${a.lotLabel || ''}`);
  const nb = normTitle(`${b.name || ''} ${b.pair || ''} ${b.lotLabel || ''}`);
  if (na && nb && (na.includes(nb) || nb.includes(na))) return true;
  if (a.gateLabel && b.gateLabel && normTitle(a.gateLabel) === normTitle(b.gateLabel)) {
    const al = normTitle(a.lotLabel), bl = normTitle(b.lotLabel);
    if (al && bl && (al.includes(bl) || bl.includes(al))) return true;
  }
  const sameSpot = Math.abs((a.lat || 0) - (b.lat || 0)) < 0.0008 && Math.abs((a.lng || 0) - (b.lng || 0)) < 0.0008;
  if (sameSpot && normTitle(a.pair || a.name) === normTitle(b.pair || b.name)) return true;
  return false;
}
function candidateNoteAdjust(text) {
  const t = String(text || '');
  let d = 0;
  if (/가장 먼저 참|먼저 참|먼저 마감|빨리 참|조기 만차가 빠|줄이 먼저|대기가 깁|주말엔 대기|좌회전 대기|밀립/.test(t)) d -= 8;
  if (/조기 만차가 늦|덜 참|덜 붐|상대적으로 덜|회전이 빨|가장 크|가장 큽|한 번에 들어|우회하면|막힐 때|다음 후보|바로 들어갈 수|가장 짧/.test(t)) d += 8;
  if (/가장 먼|먼 쪽|산책로로/.test(t)) d += 4;
  return d;
}
function candidateBaseFree(c) {
  if (c.realtime && c.realtime.total && c.realtime.free != null) {
    return 100 * c.realtime.free / c.realtime.total;
  }
  if (c.kind === 'alt' || c.kind === 'pub') return Number(c.freeBase) || 30;
  if (c.cap) return clamp(18 + (Number(c.cap) || 0) / 18, 22, 55);
  return 30;
}
function scoreCandidate(v, c) {
  let s = candidateBaseFree(c) + candidateNoteAdjust(`${c.note || ''} ${c.gateNote || ''} ${c.lotNote || ''}`);
  const n = anonCached(`to-${v.id}-${c.key}`);
  /* 특허 수식 7 — s_j = f_j + δ_j − min{κ, γ·n_j}: 감산 상한 κ 20점, γ 2점/건 */
  s -= Math.min(CONTROL_KAPPA, n * CONTROL_GAMMA);
  return Math.round(s * 10) / 10;
}
function detourCandidates(v) {
  const mv = mven(v);
  const cur = baseEntryPlan(v);
  const raw = [];
  const curGate = cur.gateLabel || '';
  const curLotId = cur.lotId || '';
  const push = (c) => { if (c && c.lat && c.lng) raw.push(c); };

  /* 1) data.js 우회 주차장 */
  (v.alts || []).forEach((a, i) => {
    if (!a || !a.lat || !a.lng) return;
    const gl = extractGateLabel(a.name, mv);
    push({
      key: `alt-${i}`, kind: 'alt', typeLabel: a.inPark ? '다른 입출구 · 우회 주차장' : '우회 주차장',
      gateLabel: gl, lotLabel: a.name, short: a.name,
      pair: a.name,
      name: a.name, lat: a.lat, lng: a.lng, note: a.why || a.addr || '',
      fee: a.fee || '', hours: a.hours || '', cap: a.cap || null,
      freeBase: Number(a.freeBase) || 30, realtime: a.realtime || null,
      walk: walkMin(v, a), altIndex: i
    });
  });

  /* 2) 공공데이터 주변 공영주차장(서버 연결 시) */
  (pubList(v) || []).forEach((a, i) => {
    if (!a || !a.lat || !a.lng) return;
    const rt = a.realtime || null;
    const fb = (rt && rt.total && rt.free != null) ? (100 * rt.free / rt.total) : 30;
    const gl = extractGateLabel(a.name, mv);
    push({
      key: `pub-${i}`, kind: 'pub', typeLabel: '주변 공영 우회 주차장',
      gateLabel: gl, lotLabel: a.name, short: a.name,
      pair: a.name,
      name: a.name, lat: a.lat, lng: a.lng, note: a.addr || '',
      fee: a.fee || '', hours: a.hours || '', cap: a.cap || null,
      freeBase: fb, realtime: rt, walk: walkMin(v, a), pubIndex: i
    });
  });

  const gates = (mv.pins || []).filter((p) => p.kind === 'gate');
  const lots = (mv.pins || []).filter((p) => p.kind === 'lot');

  /* 3) 현재 진입 입구가 아닌 다른 입출구 + 그 문 쪽 주차장 */
  gates.forEach((g) => {
    if (!g.lat || !g.lng) return;
    if (curGate && g.label === curGate) return;
    const glots = lots.filter((p) => p.gate && (p.gate === g.label || String(p.gate).includes(g.label) || g.label.includes(String(p.gate))));
    const best = glots.slice().sort((a, b) => ((b.cap || 0) - (a.cap || 0)) || String(a.id).localeCompare(String(b.id)))[0];
    const lotLabel = best ? best.label : '';
    push({
      key: best ? `gate-${g.id}-${best.id}` : `gate-${g.id}`, kind: 'gate',
      typeLabel: best ? '다른 입출구 · 주차장' : '다른 입출구',
      gateId: g.id, gateLabel: g.label, lotId: best ? best.id : '', lotLabel,
      short: gatePhrase(g.label),
      pair: [gatePhrase(g.label), lotPhrase(lotLabel)].filter(Boolean).join(' · ') || gatePhrase(g.label),
      name: `${v.name} ${g.label} 입구`, lat: g.lat, lng: g.lng,
      note: [g.note, best ? best.note : ''].filter(Boolean).join(' '),
      gateNote: g.note || '', lotNote: best ? best.note : '',
      fee: (mv.price || {}).main || '', hours: '', cap: best ? best.cap : null, freeBase: 0
    });
  });

  /* 4) 다른 공식 주차장(입구 핀이 따로 없는 경우 포함) */
  lots.forEach((p) => {
    if (!p.lat || !p.lng) return;
    if (curLotId && p.id === curLotId) return;
    const gl = p.gate || '';
    if (curGate && gl && (gl === curGate || gl.includes(curGate) || curGate.includes(gl))) return;
    if (raw.some((c) => c.lotId && c.lotId === p.id)) return;
    const gatePin = gates.find((g) => g.label === gl || (g.label && gl.includes(g.label)));
    if (gatePin && curGate && gatePin.label === curGate) return;
    const gLabel = gatePin ? gatePin.label : gl;
    push({
      key: `lot-${p.id}`, kind: 'lot', typeLabel: '다른 주차장',
      gateLabel: gLabel, lotId: p.id, lotLabel: p.label, short: lotPhrase(p.label),
      pair: [gatePhrase(gLabel), lotPhrase(p.label)].filter(Boolean).join(' · ') || lotPhrase(p.label),
      name: gatePin ? `${v.name} ${gLabel} 입구` : `${v.name} ${p.name}`,
      lat: gatePin ? gatePin.lat : p.lat, lng: gatePin ? gatePin.lng : p.lng,
      note: [p.note, gatePin ? gatePin.note : ''].filter(Boolean).join(' '),
      gateNote: gatePin ? gatePin.note || '' : '', lotNote: p.note || '',
      fee: (mv.price || {}).main || '', hours: '', cap: p.cap || null, freeBase: 0
    });
  });

  /* 5) 다른 문·다른 주차장이 하나도 없으면 같은 문 안의 다른 주차장이라도 제안 */
  if (!raw.length) {
    lots.forEach((p) => {
      if (!p.lat || !p.lng || (curLotId && p.id === curLotId)) return;
      const gatePin = gates.find((g) => g.label === p.gate || (g.label && String(p.gate || '').includes(g.label)));
      push({
        key: `lot-${p.id}`, kind: 'lot', typeLabel: '다른 주차장',
        gateLabel: p.gate || curGate, lotId: p.id, lotLabel: p.label, short: lotPhrase(p.label),
        pair: [gatePhrase(p.gate || curGate), lotPhrase(p.label)].filter(Boolean).join(' · '),
        name: `${v.name} ${p.name}`, lat: p.lat, lng: p.lng, note: p.note || '',
        fee: (mv.price || {}).main || '', hours: '', cap: p.cap || null, freeBase: 0
      });
    });
  }

  const out = [];
  raw.forEach((c) => {
    if (out.some((o) => candidateOverlaps(o, c))) return;
    c.score = scoreCandidate(v, c);
    out.push(c);
  });
  out.sort((a, b) => (b.score - a.score) || String(a.key).localeCompare(String(b.key)));
  return out;
}
function sortedDetourCandidates(v) {
  return detourCandidates(v).slice().sort((a, b) => (b.score - a.score) || String(a.key).localeCompare(String(b.key)));
}
/* 특허 수식 8(α 배분 상한) — 당일 전체 안내 건수 대비 해당 세그먼트 배분량 비율이 α(0.40)를
   넘으면 후보에서 제외하고 차순위 여유 세그먼트로 분산합니다. 모두 상한을 넘으면 안내가 끊기지
   않도록 원래 점수 순위로 폴백합니다. */
function detourPool(v, cur) {
  const blocked = blockedSet(v);
  const all = sortedDetourCandidates(v);
  let pool = all.filter((c) => c.key !== cur.key && !blocked.has(c.key));
  let relaxedBlocked = false;
  if (!pool.length) {
    relaxedBlocked = true;
    pool = all.filter((c) => c.key !== cur.key);
  }
  const spread = pool.filter((c) => !allocCapExceeded(v, c.key));
  if (spread.length) pool = spread;
  return { pool: pool, all: all, relaxedBlocked: relaxedBlocked };
}
function pickDetourCandidate(v, opts) {
  const o = opts || {};
  const cur = o.current || activeEntryPlan(v);
  const r = detourPool(v, cur);
  if (r.relaxedBlocked && !o.noClear) clearBlocked(v);
  return r.pool.length ? r.pool[0] : null;
}
function previewDetour(v, excludeKeys) {
  const ex = new Set(excludeKeys || []);
  return sortedDetourCandidates(v).filter((c) => !ex.has(c.key))[0] || null;
}

/* --- 내비 열기 전 안내 시트 --- */
function navGuideSkippedToday() { return safeJsonGet(NAV_GUIDE_SKIP_KEY, '') === isoDate(); }
function setNavGuideSkippedToday() { safeJsonSet(NAV_GUIDE_SKIP_KEY, isoDate()); }
function openNavGuide(a) {
  const name = a.dataset.navName || a.getAttribute('aria-label') || '내비 목적지';
  state.pendingNav = {
    href: a.getAttribute('href') || '', fallback: a.dataset.fallback || '',
    app: a.dataset.navApp || '',
    name: name, label: (a.querySelector('span:last-child')?.innerText || a.innerText || '').trim() || '내비',
    via: 'guide'   /* v6.6.29 — 내비 열기 전 안내 시트를 거쳐 열림(분석용) */
  };
  modalOpen('navGuideModal', `
    <div class="ngTop"><span class="ngTag">내비 열기 전에</span></div>
    <h2 class="ngTitle">도착 전, 이것만 기억해 주세요</h2>
    <p class="ngBody">도착 전이나 도착해서 입구가 막히면 주차각을 다시 열어 <b>[우회 입구 · 주차장 찾기]</b>를 눌러 주세요.<br>덜 붐비는 후보 주차장 우선으로 안내해 드려요.</p>
    <label class="ngSkip"><input type="checkbox" id="ngSkipToday" /> <span>오늘 그만 보기</span></label>
    <div class="ngAct">
      <button class="cta wide" type="button" data-mact="nav-go" data-nav-provider="${escH(state.pendingNav.label)}">확인 · 내비 열기</button>
      <button class="cta ghost wide" type="button" data-mclose="1">취소</button>
    </div>
    <p class="ngFoot">목적지: ${escH(name)}</p>
  `, '내비 열기 전 안내');
}
function launchNav(info) {
  if (!info || !info.href) return;
  const v = venue();
  const cur = activeEntryPlan(v);
  const rec = { venueId: v.id, venueName: v.name, entry: cur.pair, at: Date.now(), date: isoDate() };
  safeJsonSet(NAV_AWAY_KEY, rec);
  state.navAway = rec;
  state.justReturned = false;
  try { sessionStorage.removeItem(RC_DISMISS_KEY); } catch (e) { /* noop */ }
  const appKey = info.app || navAppKey(info.label, info.href);
  /* v6.6.29 웹 분석 — 내비 클릭(티맵·네이버·카카오). 바로 화면을 떠나므로 beacon 전송 */
  if (window.JGA) {
    window.JGA.track('navi_click', {
      navi_app: appKey || 'other', venue_id: v.id, entry_id: String(cur.key || ''),
      via: info.via || 'direct', transport_type: 'beacon'
    });
  }
  if (appKey) {
    state.lastNav = { app: appKey, at: Date.now(), date: isoDate() };
    safeJsonSet(LAST_NAV_KEY, state.lastNav);
  }
  updateReturnCue();
  window.__navLaunched = window.__navLaunched || [];
  window.__navLaunched.push({ href: info.href, fallback: info.fallback || '', name: info.name || '', app: appKey, at: Date.now() });
  if (window.__navTestNoJump) return;
  try { window.location.href = info.href; } catch (e) { /* 앱 스킴 미지원 기기 */ }
  if (info.fallback) {
    const url = info.fallback;
    const timer = setTimeout(() => { try { window.location.href = url; } catch (e) {} }, 450);
    const cancel = () => { clearTimeout(timer); document.removeEventListener('visibilitychange', onVis); };
    const onVis = () => { if (document.visibilityState === 'hidden' || document.visibilityState === 'visible') cancel(); };
    document.addEventListener('visibilitychange', onVis, { once: true });
    window.addEventListener('pagehide', cancel, { once: true });
    window.addEventListener('blur', cancel, { once: true });
  }
}

/* --- 돌아왔을 때 복귀 배너 --- */
function currentNavAway() {
  const n = safeJsonGet(NAV_AWAY_KEY, null);
  if (!n || !n.at) return null;
  if (n.date && n.date !== isoDate()) return null;
  if (Date.now() - Number(n.at) > 45 * 60 * 1000) return null;
  return n;
}
function clearNavAway() {
  try { localStorage.removeItem(NAV_AWAY_KEY); } catch (e) { /* noop */ }
  state.navAway = null;
  state.justReturned = false;
  updateReturnCue();
}
/* 복귀 배너는 1회성 — ×로 닫은 그 내비 건은 이 세션 동안 다시 띄우지 않습니다. */
function isRcDismissed(na) {
  if (!na) return false;
  try {
    const d = JSON.parse(sessionStorage.getItem(RC_DISMISS_KEY) || 'null');
    return !!(d && d.venueId === na.venueId && Number(d.at) === Number(na.at));
  } catch (e) { return false; }
}
function markRcDismissed(na) {
  if (!na) return;
  try { sessionStorage.setItem(RC_DISMISS_KEY, JSON.stringify({ venueId: na.venueId, at: na.at })); } catch (e) { /* noop */ }
}
function updateReturnCue() {
  const box = $('#returnCue');
  if (!box) return;
  const na = currentNavAway();
  const v = venue();
  const show = !!(na && !isRcDismissed(na) && state.justReturned && na.venueId === v.id && (state.route === 'home' || state.route === 'venue'));
  if (!show) {
    box.hidden = true; box.innerHTML = ''; document.body.classList.remove('hasReturnCue');
    return;
  }
  box.hidden = false;
  document.body.classList.add('hasReturnCue');
  box.innerHTML = `<div class="rcCard" role="region" aria-label="내비에서 돌아오셨나요">
    <button class="rcX" type="button" data-rcc="dismiss" aria-label="복귀 안내 닫기 — 다시 띄우지 않아요" title="닫기 (다시 띄우지 않아요)">×</button>
    <p class="rcKicker">🚘 내비에서 돌아오셨나요? <em class="rcOnce">1회성 안내 · 닫으면 다시 안 떠요</em></p>
    <p class="rcSub">현재 안내: ${escH(na.entry || '')}</p>
    <button class="jamBig" type="button" data-rcc="now">${JAM_BTN_HTML}</button>
  </div>`;
}

/* --- 홈 첫 화면: 내비 3종 바로 연결 (v6.6.8)
   주차각의 두 장점을 그대로 목적지로 만듭니다.
     ① 행사장 입구에서 제일 가까운 주차장  ② 덜 막히는 추천 입출구(게이트)
   목적지 좌표는 상세·지도와 같은 '지금 안내 중인 진입 입구'(우회 전환했으면 그 입구)입니다.
   상세 페이지의 길안내 카드(navButtons)는 그대로 두고, 첫 화면에서 한 번 더 꺼내 놓습니다. */
function quickNavDest(v, plan) {
  const s = String(plan.short || plan.pair || '').trim();
  if (/입구$/.test(s)) return s;                 /* 게이트 기준이면 '동2문 입구' 그대로 */
  return String(plan.pair || s).replace(v.name, '').replace(/\s*\([^)]*\)\s*/g, ' ').trim();
}
function quickNavHTML(v) {
  const nav = activeEntryPlan(v);
  const det = getActiveDetour(v);
  /* 한 줄에 들어가야 해서 목적지는 '거점 이름·괄호 설명'을 떼고 짧게 씁니다(전체 이름은 title·안내 시트에) */
  const shortTo = quickNavDest(v, nav);
  return `<section class="quickNav${det ? ' switched' : ''}" aria-label="내비 바로 연결 — 지금 안내 중인 진입 입구">
    <div class="qnHead">
      <span class="qnKick"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19c6 0 5-14 11-14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><circle cx="18" cy="5" r="2.6" fill="currentColor"/><circle cx="5" cy="19" r="2.6" fill="currentColor"/></svg>내비 바로 연결</span>
      <em class="qnTo" title="${escH(nav.pair)}">${det ? '우회 전환 · ' : ''}${escH(shortTo)}</em>
    </div>
    <p class="qnWhy">혼잡 분산 기준 입구 연결</p>
    ${navButtons(nav.name, nav.lat, nav.lng, { home: true })}
  </section>`;
}

/* v6.6.32 — 우회 카드 아래 기준 줄: 지금 안내 중인 "입구 · 주차장"을 '동2문 · P2'처럼 짧게 */
function jamBaseShort(v, plan) {
  const g = String(plan.gateLabel || '').trim();
  const l = String(plan.lotLabel || '').replace(v.name, ' ').replace(/\s*\([^)]*\)\s*/g, ' ').replace(/\s+/g, ' ').trim();
  if (l && (!g || l.includes(g))) return l;   /* '남3문 주차장'처럼 입구 이름이 이미 들어 있으면 한 번만 */
  return [g, l].filter(Boolean).join(' · ') || String(plan.short || plan.pair || '').trim();
}
/* --- 홈·상세의 상시 버튼 (v6.6.19 — 홈에서는 한 단계 낮은 보조 액션) --- */
function blockedNowHTML(v, inHero) {
  const det = getActiveDetour(v);
  const cur = activeEntryPlan(v);
  const base = jamBaseShort(v, cur);
  return `<section class="jamNowCard${inHero ? ' inHero' : ''}${det ? ' switched' : ''}" aria-label="입구가 막힐 때 우회 찾기">
    <button class="jamBig" type="button" data-act="blockednow">${JAM_BTN_HTML}</button>
    <div class="jamMeta">
      <span class="jamCur"><span class="jamBase">${det ? '지금 안내' : '기준'}: <b>${escH(base)}</b></span><span class="jamAnon"> · 익명 분산 집계</span></span>
      ${det ? '<button class="jamReset" type="button" data-act="resetdetour">원래 추천으로</button>' : ''}
    </div>
  </section>`;
}

/* --- 우회 전환 실행 + 결과 시트
   특허 수식 9(β 히스테리시스) — 이미 안내 중인 우회 세그먼트(로컬 저장)가 있으면
   ① 최소 유지 시간(10분, hold_until) 안에는 재지정하지 않고,
   ② 차순위 후보가 지금 안내보다 β(4점) 초과로 앞설 때만 재지정합니다.
   유지되는 경우 막힘 제보(익명 카운트)만 집계하고 안내는 그대로 둡니다. --- */
function reportJamOnly(v, jamKey) {
  anonHold(jamKey);
  anonCommit(jamKey).then(() => updateAnonBadges(v.id));
}
function doBlockedNow() {
  const v = venue();
  const prev = activeEntryPlan(v);
  const now = Date.now();
  const jamKey = `jam-${v.id}-${prev.key}`;

  if (prev.kind !== 'main') {
    /* ① 최소 유지 시간 — 전환 직후 hold_until 까지는 안내를 유지 */
    const ctrl = controlOf(v);
    if (ctrl.hold_until && now < ctrl.hold_until) {
      const left = Math.max(1, Math.ceil((ctrl.hold_until - now) / 60000));
      reportJamOnly(v, jamKey);
      toast(`방금 바꾼 안내를 ${left}분 더 유지할게요 · 곧 다시 확인할 수 있어요`);
      return;
    }
    /* ② β 히스테리시스 — 차순위 후보가 지금 안내보다 β(4점) 초과로 앞설 때만 전환 */
    const probe = detourPool(v, prev);
    const next = probe.pool.length ? probe.pool[0] : null;
    if (next) {
      const curRow = probe.all.find((c) => c.key === prev.key);
      const curScore = curRow ? curRow.score : scoreCandidate(v, prev);
      const gap = Math.round((next.score - curScore) * 10) / 10;
      if (gap <= CONTROL_BETA) {
        reportJamOnly(v, jamKey);
        toast('지금 안내를 유지할게요 · 더 나은 대안이 아직 뚜렷하지 않아요');
        return;
      }
    }
  } else {
    /* 기본 추천도 당일 배분 건수(Σ alloc)에 포함 — 처음 한 번만 */
    seedBaseAllocation(v, prev.key);
  }

  const cand = pickDetourCandidate(v, { current: prev });
  if (!cand) { toast('이 거점은 등록된 다른 입출구·우회 주차장이 없어요'); return; }
  markBlocked(v, prev.key);
  clearNavAway();
  setActiveDetour(v, cand);
  recordAllocation(v, cand.key);
  recordSwitch(v, now);
  notifyJamSwitch(v, cand);
  const moveKey = `move-${v.id}`;
  const toKey = `to-${v.id}-${cand.key}`;
  anonHold(jamKey);
  anonHold(toKey);
  const total = anonHold(moveKey);
  render(null);
  openDetourModal(v, prev, cand, total);
  Promise.all([anonCommit(jamKey), anonCommit(moveKey), anonCommit(toKey)]).then(() => {
    updateAnonBadges(v.id);
    const box = $('#modalWrap .detourCount');
    if (box) {
      box.textContent = `👥 ${ANON_APPLIED_TEXT}`;
      box.classList.add('on');
    }
  });
}
/* v6.6.39 — 우회 후보 → 주차지도에서 중심에 두고 강조할 핀.
   지도에 실제로 그려지는 핀(입구·주차장·우회 주차장)만 돌려주고, 지도에 없는 주변 공영 주차장(pub)은 빈 값입니다. */
function candMapPin(v, cand) {
  if (!v || !cand) return '';
  const mv = mven(v);
  const pins = mv.pins || [];
  if (cand.kind === 'alt' && cand.altIndex != null && (v.alts || [])[cand.altIndex]) {
    const a = v.alts[cand.altIndex];
    /* 지도(map.js)는 우회 주차장과 같은 자리(80m 안)에 공식 주차장 핀이 있으면 그 핀만 그립니다 — 같은 규칙으로 고릅니다 */
    const m = metersFrom(mv.core, a.lat, a.lng);
    const near = pins.filter((p) => p.kind === 'lot').find((p) => {
      const q2 = metersFrom(mv.core, p.lat, p.lng);
      return Math.hypot(q2.x - m.x, q2.y - m.y) < 80;
    });
    return near ? near.id : 'alt' + cand.altIndex;
  }
  if (cand.gateId && pins.some((p) => p.id === cand.gateId)) return cand.gateId;
  if (cand.gateLabel) {
    const g = pins.find((p) => p.kind === 'gate' && p.label === cand.gateLabel);
    if (g) return g.id;
  }
  if (cand.lotId && pins.some((p) => p.id === cand.lotId)) return cand.lotId;
  return '';
}

/* v6.6.39 — 우회 모달의 '다른 입출구 · 주차장' 카드 → 모달을 닫고 주차지도에서 그 입구를 중심으로 강조.
   기존 핀 선택(state.mapPin → 지도 강조 + 핀 카드)과 같은 상태만 씁니다. */
function openCandOnMap(pin) {
  const v = venue();
  if (!v || !pin) return;
  const onMap = state.route === 'map';
  state.mapPin = pin;
  state.mapCardOpen = true;
  state.mapFilter = 'all';                 /* 어떤 필터에서도 그 입구·주차장 핀이 보이도록 */
  modalClose();
  if (onMap) { focusMapOnPin(v, pin); return; }
  state.mapFocus = pin;                    /* render 가 이 핀 중심 뷰(mapPinView)로 맞춥니다 */
  state.mapFresh = true;
  go('map');
}

/* 이미 주차지도 위일 때 — 화면 전환 없이 그 핀으로 뷰·카드·강조를 갱신 */
function focusMapOnPin(v, pin) {
  const st = $('#mapStage');
  if (!st) return;
  if (st.clientHeight > 40) state.aspect = st.clientWidth / st.clientHeight;
  const card = $('#pinCard');
  if (card) { card.innerHTML = cardHTML(v); card.classList.add('open'); }
  $$('.mapPage .filter[data-f]').forEach((b) => {
    const on = b.dataset.f === state.mapFilter;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', String(on));
  });
  syncMapInsets();
  const dv = mapPinView(mven(v), pin, mapHeight(), state.aspect || stageAspect(), { top: mapTopPx(), bottom: mapPinPx(), Hpx: st.clientHeight }) || defaultViewNow();
  state.z0 = dv.z; state.zoom = dv.z; state.mx = dv.cx; state.my = dv.cy;
  renderMapOnly();
  KM.centerPin(st, pin);
}

function openDetourModal(v, prev, cand, total) {
  const badge = `👥 ${ANON_APPLIED_TEXT}`;
  const w = cand.walk && cand.walk.min != null ? `도보 ${cand.walk.min}분` : '';
  const meta = [cand.fee ? String(cand.fee).split('·')[0].trim() : '', cand.cap ? `총 ${Number(cand.cap).toLocaleString()}대` : '', w].filter(Boolean).join(' · ');
  const mapPin = candMapPin(v, cand);
  const dtInner = `
      <span class="dtKind">${escH(cand.typeLabel || '우회')}</span>
      <b>${escH(cand.pair)}</b>
      ${cand.note ? `<span class="dtNote">${escH(cand.note)}</span>` : ''}
      ${meta ? `<em>${escH(meta)}</em>` : ''}
      ${mapPin ? '<span class="dtGo">지도에서 보기<i aria-hidden="true">›</i></span>' : ''}`;
  const dtTo = mapPin
    ? `<button class="dtTo dtToBtn" type="button" data-mact="detour-map" data-pin="${escH(mapPin)}">${dtInner}</button>`
    : `<div class="dtTo">${dtInner}</div>`;
  modalOpen('detourModal', `
    <div class="dtTop"><span class="dtTag">우회 전환 완료</span></div>
    <h2 class="dtTitle">🔄 방향을 바꿨어요</h2>
    <div class="detourCount on" data-anon-venue="${v.id}" data-anon-applied="1">${escH(badge)}</div>
    <div class="dtFrom"><span>지금 막힌 안내</span><b>${escH(prev.pair)}</b></div>
    <div class="dtArrow" aria-hidden="true">↓</div>
    ${dtTo}
    <div class="dtNav">${navButtons(cand.name, cand.lat, cand.lng, { mini: true, lastBadge: true })}</div>
    <div class="dtAct">
      <button class="cta wide" type="button" data-mact="detour-share">우회 전환 공유하기</button>
      <button class="cta ghost wide" type="button" data-mclose="1">닫기</button>
    </div>
    <div class="dtFoot">
      <button type="button" class="linkBtn" data-mact="detour-reset">원래 추천으로 되돌리기</button>
    </div>
  `, '우회 전환 안내');
}

/* --- v6.6.20 공유 딥링크(?v=<venue>&lot=<lot>) + Play 공개 전환 분기 ---
   짧은 링크 하나(예 https://davidok7.github.io/juchagak/?v=olpark&lot=P2)로
   받는 사람 화면에 보낸 사람이 고른 거점·주차장을 선택/강조 상태로 바로 열고
   그 주차장 기준 내비 3종(티맵·네이버·카카오)을 연결합니다. */
function venueByParam(id) {
  const k = String(id == null ? '' : id).trim().toLowerCase();
  if (!k) return null;
  return VENUES.find((x) => String(x.id).toLowerCase() === k) || null;
}
function lotPinsOf(v) {
  return (mven(v).pins || []).filter((p) => p.kind === 'lot');
}
/* lot 파라미터(주차장 코드/ID/이름 또는 alt0 같은 우회 주차장 토큰) → 거점의 주차장. 없거나 잘못되면 null */
function resolveDeepLinkLot(v, lot) {
  const s = String(lot == null ? '' : lot).trim();
  if (!s) return null;
  const low = s.toLowerCase();
  const pins = lotPinsOf(v);
  let hit = pins.find((p) => String(p.id).toLowerCase() === low);
  if (hit) return hit;
  hit = pins.find((p) => String(p.label || '').trim().toLowerCase() === low);
  if (hit) return hit;
  hit = pins.find((p) => String(p.name || '').trim().toLowerCase() === low);
  if (hit) return hit;
  const am = /^alt-?(\d+)$/i.exec(s);
  if (am) {
    const i = Number(am[1]);
    if ((v.alts || [])[i]) return { id: 'alt' + i, kind: 'alt', altIndex: i, label: v.alts[i].name || ('우회 ' + (i + 1)) };
  }
  return null;
}
/* ?v= 또는 ?lot= 가 있으면 딥링크 진입 — 잘못된 값이어도 오류 없이 기본 거점(olpark)·기본 추천 주차장으로 폴백 */
function deepLinkTarget(search) {
  let q;
  try { q = new URLSearchParams(search || ''); } catch (e) { return null; }
  if (!q.has('v') && !q.has('lot')) return null;
  const v = venueByParam(q.get('v')) || venueByParam('olpark') || VENUES[0];
  const mv = mven(v);
  const pins = (mv.pins || []).filter((p) => p.kind === 'lot');
  const rec = pins.find((p) => p.id === (mv.route || {}).to) || pins[0] || null;
  const hit = resolveDeepLinkLot(v, q.get('lot'));
  const chosen = hit || rec;
  const pin = chosen ? chosen.id : null;
  return {
    venueId: v.id, pin: pin, lotId: chosen ? chosen.id : '', lotLabel: chosen ? (chosen.label || chosen.name || '') : '',
    requestedLot: q.get('lot') || '', fallback: !hit
  };
}
function deepLinkUrlOf(v, plan) {
  if (!v) return SHARE_APP_URL;
  let lot = '';
  const pins = lotPinsOf(v);
  if (plan) {
    const p = pins.find((x) => x.id === plan.lotId)
      || pins.find((x) => String(x.label || '').trim() === String(plan.lotLabel || '').trim());
    if (p) lot = String(p.label || p.id);
    else if (plan.kind === 'alt' && plan.altIndex != null) lot = 'alt' + plan.altIndex;
  }
  if (!lot) {
    const mv = mven(v);
    const rec = pins.find((p) => p.id === (mv.route || {}).to) || pins[0];
    lot = rec ? String(rec.label || rec.id) : '';
  }
  return `${SHARE_APP_URL}?v=${encodeURIComponent(v.id)}${lot ? '&lot=' + encodeURIComponent(lot) : ''}`;
}
function isIOSDevice(ua, platform, maxTouch) {
  const s = String(ua || '');
  if (/iPhone|iPad|iPod/i.test(s)) return true;
  /* iPadOS 13+ 는 데스크톱 UA(Macintosh)로 오지만 터치가 여러 개입니다 */
  return String(platform || '') === 'MacIntel' && Number(maxTouch || 0) > 1;
}
function isAndroidDevice(ua) { return /Android/i.test(String(ua || '')); }
function isStandaloneNow() {
  try {
    if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) return true;
    if (window.navigator && window.navigator.standalone === true) return true;
  } catch (e) { /* noop */ }
  return false;
}
/* Play 공개 전환 분기 — 'store'면 Play 스토어로, 'web'이면 웹 화면을 그대로 엽니다.
   설치된 TWA/PWA는 standalone 표시 모드이거나 referrer가 android-app://com.juchagak.app 입니다. */
function playPublicGate(env) {
  if (!PLAY_PUBLIC_RELEASE) return 'web';
  const e = env || {};
  const ua = e.ua != null ? e.ua : (navigator.userAgent || '');
  const platform = e.platform != null ? e.platform : (navigator.platform || '');
  const maxTouch = e.maxTouch != null ? e.maxTouch : (navigator.maxTouchPoints || 0);
  const ref = e.referrer != null ? e.referrer : (document.referrer || '');
  const standalone = e.standalone != null ? e.standalone : isStandaloneNow();
  if (isIOSDevice(ua, platform, maxTouch)) return 'web';     /* iOS 는 앱 전까지 웹 예외 — IOS_APP_STORE_URL 준비되면 App Store 분기 추가 */
  if (!isAndroidDevice(ua)) return 'web';
  if (standalone || String(ref || '').indexOf(TWA_REFERRER) === 0) return 'web';
  return 'store';
}
function applyPublicReleaseGate() {
  if (playPublicGate() !== 'store') return false;
  /* v6.6.29 웹 분석 — 웹→앱(Play 스토어) 전환 CTA. 바로 이동하므로 beacon */
  if (window.JGA) window.JGA.track('web_to_app_cta', { method: 'gate_redirect', target: 'play_store', transport_type: 'beacon' });
  try { location.replace(PLAY_STORE_URL); } catch (e) { location.href = PLAY_STORE_URL; }
  return true;
}

/* --- 일행에게 공유하기 --- */
function shareUrlOf(v) {
  /* v6.6.20 — 해시 대신 짧은 딥링크(?v=&lot=)로 거점·추천 주차장을 그대로 엽니다. */
  return deepLinkUrlOf(v, baseEntryPlan(v));
}
function sharePeakText(v) {
  const st = statusNow(v, state.date);
  const p = st.peak || { h: 18, pct: 50 };
  return `${pad(p.h)}시 전후 · 최고 ${p.pct}% (예측)`;
}
function buildShareData(v, mode, candKey) {
  const base = baseEntryPlan(v);
  let chosen = base;
  let alt = null;
  if (mode === 'detour') {
    const det = getActiveDetour(v);
    if (det && (!candKey || det.key === candKey)) chosen = det;
    else if (candKey) chosen = sortedDetourCandidates(v).find((c) => c.key === candKey) || det || base;
    else chosen = det || base;
    const ex = new Set([base.key, chosen.key]);
    alt = previewDetour(v, Array.from(ex));
  } else {
    chosen = base;
    alt = previewDetour(v, [base.key]);
  }
  const url = deepLinkUrlOf(v, chosen);   /* v6.6.20 — 거점·선택/추천 주차장이 담긴 짧은 딥링크 하나만 */
  const first = mode === 'detour'
    ? `🔄 입구가 막혀서 ${chosen.pair}으로 방향을 바꿨어요!`
    : `👋 오늘 ${v.name} 주차는 ${chosen.pair}으로 정했어요!`;
  const lines = [first, '', `📍 거점: ${v.name}`];
  if (mode === 'detour') {
    lines.push(`🚗 바뀐 추천: ${chosen.pair}`);
    lines.push(`📍 원래 추천: ${base.pair}`);
  } else {
    lines.push(`🚗 추천 입구·주차장: ${chosen.pair}`);
  }
  lines.push(`↪️ 막힐 때 우회: ${alt ? alt.pair : '주차지도에서 다른 입출구·우회 확인'}`);
  lines.push(`⏰ 혼잡 시간대: ${sharePeakText(v)}`);
  const ev = eventsOn(v, state.date)[0];
  if (ev) lines.push(`🎤 오늘 행사: ${ev.title} ${ev.start}~${ev.end}`);
  lines.push('');
  lines.push(SHARE_INTRO_LINE);
  lines.push(`👉 ${url}`);
  return { text: lines.join('\n'), url: url, mode: mode, venue: v };
}
function copyTextFallback(text) {
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
    document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, text.length);
    const ok = document.execCommand('copy');
    ta.remove(); return ok;
  } catch (e) { return false; }
}
async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch (e) { /* 아래 폴백 */ }
  return copyTextFallback(text);
}
function fitSharePreview() {
  const ta = $('#sharePreview');
  if (!ta) return;
  ta.style.height = 'auto';
  const h = Math.min(290, Math.max(80, ta.scrollHeight + 2));
  ta.style.height = h + 'px';
}
function openShareFallback(info) {
  state.shareInfo = info;
  modalOpen('shareModal', `
    <div class="shTop"><span class="shTag">일행에게 공유하기</span></div>
    <h2 class="shTitle">${info.mode === 'detour' ? '우회 전환 내용을 그대로 보내세요' : '오늘 주차 계획을 그대로 보내세요'}</h2>
    <p class="shSub">보낼 내용을 준비했어요. <b>본문 복사</b>를 누른 뒤 보내실 곳에 붙여넣어 주세요.<br><span class="shGuide">카카오톡은 본문 복사 후 채팅방에 붙여넣기 해 주세요.</span></p>
    <textarea class="shPreview" id="sharePreview" readonly aria-label="공유할 내용">${escH(info.text)}</textarea>
    <div class="shAct">
      <button class="cta wide" type="button" data-mact="share-copy">본문 복사</button>
      <button class="cta ghost wide" type="button" data-mact="share-retry">다른 앱으로 공유하기</button>
      <a class="cta ghost wide shLink" href="https://t.me/share/url?url=${encodeURIComponent(info.url)}&text=${encodeURIComponent(info.text)}" target="_blank" rel="noopener">텔레그램으로 공유</a>
      <a class="cta ghost wide shLink" href="sms:?&body=${encodeURIComponent(info.text)}">문자로 공유</a>
      <button class="cta ghost wide" type="button" data-mclose="1">닫기</button>
    </div>
  `, '일행에게 공유하기');
  setTimeout(fitSharePreview, 0);
}
function doShare(mode, candKey) {
  const v = venue();
  /* v6.6.29 웹 분석 — 공유 버튼 클릭(오늘 주차 계획·우회 전환) */
  if (window.JGA) window.JGA.track('share_click', { venue_id: v.id, share_type: mode === 'detour' ? 'detour' : 'plan' });
  const info = buildShareData(v, mode || 'default', candKey);
  state.shareInfo = info;
  if (navigator.share) {
    try {
      navigator.share({ title: `주차각 — ${v.name}`, text: info.text }).catch((err) => {
        if (err && err.name === 'AbortError') return;
        openShareFallback(info);
      });
      return;
    } catch (e) { /* 미지원 → 폴백 */ }
  }
  openShareFallback(info);
}
function retrySystemShare() {
  const info = state.shareInfo || buildShareData(venue(), 'default');
  if (!navigator.share) {
    toast('이 기기에서는 시스템 공유를 지원하지 않아요 · 본문을 복사해 주세요');
    return;
  }
  try {
    const p = navigator.share({ title: `주차각 — ${venue().name}`, text: info.text });
    if (p && p.then) p.then(() => { modalClose(); }).catch((err) => {
      if (err && err.name === 'AbortError') return;
      toast('공유창을 열지 못했어요 · 본문을 복사해 주세요');
    });
  } catch (e) { toast('공유창을 열지 못했어요 · 본문을 복사해 주세요'); }
}
function copyShareText() {
  const ta = $('#sharePreview');
  const text = ta && ta.value ? ta.value : ((state.shareInfo && state.shareInfo.text) || '');
  copyText(text).then((ok) => toast(ok ? '복사 완료! 카톡·문자에 붙여넣기 하세요' : '본문을 길게 눌러 복사해 주세요'));
}

/* --- v6.6.17 동행자 공유 카드 — "우리 몇 시에 만나?" ----------------------
   지금 고른 거점·행사(있으면)·추천 주차(입구·주차장)·입차 목표 시각·내비 링크를
   카톡·문자에 바로 붙여넣을 수 있는 한 장 요약으로 만듭니다.
   Web Share API 를 쓰고, 지원하지 않는 기기에서는 클립보드 복사 + 토스트로 안내합니다. */
function walkTextOf(v) {
  const mv = mven(v);
  const s3 = String((((mv.steps || [])[2]) || {}).s || '');
  const wm = s3.match(/도보\s*\d+\s*분/);
  return wm ? wm[0].replace(/\s+/g, ' ') : '';
}
function mainEventOf(v, date) {
  const evs = eventsOn(v, date);
  return evs.length ? evs.slice().sort((a, b) => (Number(b.cars) || 0) - (Number(a.cars) || 0))[0] : null;
}
function buildCompanionShare(v) {
  const date = state.date || isoDate();
  const ev = mainEventOf(v, date);
  const entry = activeEntryPlan(v);
  const shareUrl = deepLinkUrlOf(v, entry);
  const plan = ev ? departPlan(v, date, ev) : null;
  const ver = ev ? null : computeVerdict(v, date);
  const target = plan ? plan.arriveBy : (ver ? ver.arrive : null);
  const leave = plan ? plan.leave : null;
  const walk = walkTextOf(v);
  const when = `${md(date)} ${dayOf(date)}요일`;
  const lines = [`🗓 우리 몇 시에 만나? — ${v.name}`, ''];
  lines.push(`🚗 추천 주차: ${entry.pair}${walk ? ' · ' + walk : ''}`);
  if (target != null) {
    lines.push(`⏰ 입차 목표: ${hhmm(target)}${leave != null ? ' (출발 ' + hhmm(leave) + ')' : ''}${plan ? ' · 행사 ' + Math.round((plan.start - target) / 30) / 2 + '시간 전' : ''}`);
  } else {
    lines.push('⏰ 입차 목표: 하루 종일 여유로워요 — 편한 시간에 입차하세요');
  }
  if (ev) lines.push(`🎤 행사: ${ev.title} (${when} ${ev.start}~${ev.end || ''}${ev.hall ? ' · ' + ev.hall : ''})`);
  else lines.push(`📅 날짜: ${when} · 잡힌 행사 없음`);
  lines.push('');
  lines.push(SHARE_INTRO_LINE);
  lines.push(`👉 ${shareUrl}`);
  return { title: `주차각 — 우리 몇 시에 만나? (${v.name})`, text: lines.join('\n'), url: shareUrl, venue: v };
}
function copyCompanionShare(info) {
  copyText(info.text).then((ok) => toast(ok
    ? '동행자 공유 카드 복사 완료! 카톡·문자에 붙여넣기 하세요'
    : '복사가 막혔어요 — 화면에서 길게 눌러 복사해 주세요'));
  return info;
}
function shareCompanion() {
  const v = venue();
  const info = buildCompanionShare(v);
  state.companionInfo = info;
  /* v6.6.29 웹 분석 — 동행자 공유('우리 몇 시에 만나?') 클릭 */
  if (window.JGA) window.JGA.track('share_click', { venue_id: v.id, share_type: 'companion' });
  anonBump(COMPANION_ANON_KEY);          /* 익명 클릭 카운트 — 실패해도 공유는 그대로 진행 */
  if (navigator.share) {
    try {
      const p = navigator.share({ title: info.title, text: info.text });
      if (p && p.catch) p.catch((err) => {
        if (err && err.name === 'AbortError') return;
        copyCompanionShare(info);
      });
      return info;
    } catch (e) { /* 미지원 → 복사 폴백 */ }
  }
  return copyCompanionShare(info);
}

/* --------------------------------------------------------------- 실시간 */
function normalizeKmaWeather(kma) {
  if (!kma || !kma.hours) return null;
  const keys = Object.keys(kma.hours).sort();
  if (!keys.length) return null;
  const cur = kma.hours[kma.now_key] || kma.hours[keys[0]];
  const code = cur.pty ? ((cur.pty === 2 || cur.pty === 6) ? 73 : (cur.pty === 3 ? 80 : 63)) : ({ 1: 0, 3: 2, 4: 3 }[cur.sky] ?? 2);
  const wx = { temp: cur.tmp, code, precip: cur.pty ? 1 : 0, wind: cur.wsd || 0, pp: {}, rain: {}, snow: {}, kma: true };
  keys.forEach((k) => {
    const h = kma.hours[k];
    wx.pp[k] = h.pop;
    wx.rain[k] = (h.pty === 1 || h.pty === 3 || h.pty === 4 || h.pty === 5) ? 1 : 0;
    wx.snow[k] = (h.pty === 2 || h.pty === 6 || h.pty === 7) ? 1 : 0;
  });
  return wx;
}
const SKY_KO = { 1: '맑음', 2: '구름 조금', 3: '구름 많음', 4: '흐림' };
const PTY_KO = { 0: '', 1: '비', 2: '비/눈', 3: '눈', 4: '소나기', 5: '빗방울', 6: '빗방울눈날림', 7: '눈날림' };
function kmaLabel(now) {
  if (!now) return '–';
  if (now.pty) return PTY_KO[now.pty] || '강수';
  return SKY_KO[now.sky] || '–';
}

function normalizeWeather(raw) {
  if (!raw || !raw.current) return null;
  const wx = {
    temp: raw.current.temperature_2m,
    code: raw.current.weather_code,
    precip: raw.current.precipitation,
    wind: raw.current.wind_speed_10m,
    pp: {}, rain: {}, snow: {}
  };
  (raw.hourly?.time || []).forEach((t, i) => {
    wx.pp[t] = raw.hourly.precipitation_probability?.[i];
    wx.rain[t] = raw.hourly.precipitation?.[i];
    wx.snow[t] = raw.hourly.snowfall?.[i];
  });
  return wx;
}

/* ---------------------------------------------- v6.6.13 거점별 날씨 (Open-Meteo)
   기존에는 data.js의 고정 좌표(서울 신사동 37.5219, 127.0286)로만 받아 어느 거점을 봐도
   같은 온도가 떴습니다. 이제 지금 고른 거점(VENUES[].anchor)의 좌표로 Open-Meteo를 부르고,
   거점별 결과를 10분간 메모리(state.wxByVen)에 캐시해 거점을 오가도 다시 부르지 않습니다. */
const WX_TTL = 10 * 60 * 1000;      /* 거점별 날씨 캐시 유효 10분 */
const WX_RETRY_MS = 30 * 1000;      /* 실패 뒤 자동 재시도 간격 30초 */
const isStaticHost = () => /(^|\.)github\.io$/.test(location.hostname);

function wxCoords(v) {
  const a = v && v.anchor;
  if (a && a.lat != null && a.lng != null && isFinite(Number(a.lat)) && isFinite(Number(a.lng))) {
    return { lat: Number(a.lat), lng: Number(a.lng) };
  }
  /* 좌표가 없는 예외에만 쓰는 기본 좌표(기존 서울 신사동 값) */
  const fb = (typeof LIVE_ENDPOINTS !== 'undefined' && LIVE_ENDPOINTS.weatherFallback) || { lat: 37.5219, lng: 127.0286 };
  return { lat: Number(fb.lat), lng: Number(fb.lng) };
}
function weatherUrlFor(v) {
  const c = wxCoords(v);
  return String(LIVE_ENDPOINTS.weather).replace('{lat}', c.lat.toFixed(4)).replace('{lng}', c.lng.toFixed(4));
}

/* 지금 보고 있는 거점의 날씨를 화면(온도 칩 · state.wx · 정보 시트)에 반영 */
function applyVenueWeather(venId) {
  const v = VENUES.find((x) => x.id === venId) || VENUES[0];
  const e = state.wxByVen[v.id];
  state.wxVenId = v.id;
  state.wxAppliedAt = e ? e.at : 0;
  state.live.weather = e ? e.raw : null;
  state.wx = (e && e.wx) || normalizeKmaWeather(state.kma);
  renderLiveChips();
  syncSheetWeather();
}

/* 거점별 Open-Meteo 호출. 응답이 늦게 와도 지금 보고 있는 거점이 맞을 때만 화면에 반영합니다. */
function fetchVenueWeather(venId) {
  if (state.wxPending[venId]) return state.wxPending[venId];
  const v = VENUES.find((x) => x.id === venId);
  if (!v) return Promise.resolve(null);
  state.wxTryAt[venId] = Date.now();
  const direct = () => fetch(weatherUrlFor(v), { cache: 'no-store' })
    .then((r) => (r.ok ? r.json() : null)).catch(() => null);
  /* 미니앱·로컬 백엔드가 있으면 같은 거점 좌표로 받아 주는 api/weather 를 먼저 묻고,
     없으면(깃허브 페이지 등 정적 호스팅) Open-Meteo 를 직접 부릅니다. */
  const req = (!isStaticHost() && location.protocol.startsWith('http'))
    ? fetch('api/weather?v=' + encodeURIComponent(v.id), { cache: 'no-store' })
        .then((r) => (r.ok ? r.json() : null))
        .then((j) => (j && j.weather && j.weather.current ? j.weather : null))
        .catch(() => null)
        .then((w) => w || direct())
    : direct();
  const p = req
    .then((raw) => {
      if (!raw || !raw.current || raw.current.temperature_2m == null) return null;
      state.wxByVen[venId] = { raw, wx: normalizeWeather(raw), at: Date.now() };
      delete state.wxTryAt[venId];   /* 성공 → TTL 만료 시 바로 다시 부를 수 있게 */
      /* 응답이 늦게 돌아온 이전 거점 날씨가 현재 거점을 덮어쓰지 않도록 venId 가드 */
      if (state.venId === venId) { applyVenueWeather(venId); render(null); }
      return raw;
    })
    .then((res) => { delete state.wxPending[venId]; return res; },
          () => { delete state.wxPending[venId]; return null; });
  state.wxPending[venId] = p;
  return p;
}

/* 지금 거점의 캐시를 확인하고, 없거나 만료됐으면 백그라운드로 불러옵니다.
   opts.force = true 면 캐시가 있어도 새로 받습니다(● 방금 확인 칩 클릭 등). */
function syncVenueWeather(opts = {}) {
  const v = venue();
  if (!v) return Promise.resolve(null);
  const e = state.wxByVen[v.id];
  if (state.wxVenId !== v.id || state.wxAppliedAt !== (e ? e.at : 0)) applyVenueWeather(v.id);
  const fresh = !!e && (Date.now() - e.at) <= WX_TTL;
  if (fresh && !opts.force) return Promise.resolve(e.raw);
  if (state.wxPending[v.id]) return state.wxPending[v.id];
  if (!opts.force && Date.now() - (state.wxTryAt[v.id] || 0) < WX_RETRY_MS) return Promise.resolve(e ? e.raw : null);
  return fetchVenueWeather(v.id);
}

let retryTimer = null;

/* 서울 실시간 주차대수 결과를 상태에 반영 (via: 'proxy' | 'static' | 'backend') */
function applySeoulLive(j, via) {
  state.seoul = { status: 'on', rows: j.rows, count: j.rows.length, fetched_at: j.fetched_at || '', via };
  const p = PUBLIC_SOURCES.find((x) => x.id === 'seoul-parking');
  if (p) p.status = 'on';
}

async function loadLive(isRetry = false, opts = {}) {
  const chip = $('#liveChip');
  if (chip) chip.classList.add('spin');
  state.hour = new Date().getHours();
  let parking = null, mode = 'fail';

  /* 백엔드(api/live)는 정적 호스팅(GitHub Pages)에서는 애초에 없는 길이라 —
     부르자마자 404가 콘솔에 찍히므로 github.io 에서는 건너뛰고 공개 API 직접 호출로 갑니다.
     미니앱·로컬 서버 등 그 밖의 http 환경에서는 백엔드를 먼저 물어봅니다. */
  const staticHost = isStaticHost();
  if (!staticHost && location.protocol.startsWith('http')) {
    try {
      const r = await fetch('api/live', { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        parking = (j.parking && typeof j.parking.olpark === 'number') ? j.parking.olpark : null;
        if (parking != null) mode = 'backend';
        if (Array.isArray(j.sources)) {
          j.sources.forEach((s) => {
            const p = PUBLIC_SOURCES.find((x) => x.id === s.id);
            if (p) p.status = s.status;
          });
        }
        state.kopis = j.events_kopis || null;
        state.pubAlts = j.alt_parking || null;
        state.festivals = j.festivals || null;
        state.facilities = j.kopis_facilities || null;
        state.kma = j.kma || null;
        state.seoul = j.seoul_parking || null;
        state.counts = j.counts || null;
        state.extra = j.counts ? (j.counts.national_lots || 0) : (Array.isArray(j.venues_extra) ? j.venues_extra.length : 0);
      }
    } catch (e) { /* 백엔드 없음 — 직접 호출 */ }
  }

  /* v6.6.13 — 날씨는 서울 고정 좌표가 아니라 지금 고른 거점(VENUES[].anchor)의 좌표로 받습니다.
     거점별 캐시(state.wxByVen)가 10분 유효하면 다시 부르지 않습니다.
     isRetry(4초 뒤 1회 재시도)면 캐시가 없을 때만 강제로 다시 부릅니다. */
  const wxForce = !!opts.forceWx || (isRetry && !state.wxByVen[venue().id]);
  const wxP = syncVenueWeather({ force: wxForce });

  if (parking == null) {
    try {
      const r = await fetch(LIVE_ENDPOINTS.ksponco, { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        const n = Array.isArray(j) ? j[0]?.parking_sum : j?.parking_sum;
        if (typeof n === 'number') parking = n;
      }
    } catch (e) { /* 실패 → 예측치로 */ }
  }

  /* 서울 실시간 주차대수 — 백엔드가 없거나(GitHub Pages) 백엔드가 'blocked'/'key'면
     ① data.js 의 프록시 주소(Cloud Run 등) → ② 노트북 PC 러너(JuchagakSeoulSync)가 5분마다 커밋하는
     data/seoul_parking_live.json(GitHub Pages 에서는 https://davidok7.github.io/juchagak/data/seoul_parking_live.json)
     → ③ raw.githubusercontent.com 순서로 시도합니다. 모두 없으면 추정치로 표시됩니다. */
  if (!state.seoul || state.seoul.status !== 'on') {
    let seoulGot = false;
    if (LIVE_ENDPOINTS.seoulProxy) {
      try {
        const base = String(LIVE_ENDPOINTS.seoulProxy).replace(/\/+$/, '');
        const url = /\.json$/.test(base) ? base
          : /\/seoul-parking$/.test(base) ? base + '?start=1&end=1000&compact=1'
          : base + '/seoul-parking?start=1&end=1000&compact=1';
        const r = await fetch(url, { cache: 'no-store' });
        if (r.ok) {
          const j = await r.json();
          if (j && j.status === 'on' && Array.isArray(j.rows) && j.rows.length) {
            applySeoulLive(j, 'proxy');
            seoulGot = true;
          } else if (j && !state.seoul) {
            state.seoul = { status: j.status || 'error', error: j.error || j.code || '', via: 'proxy' };
          }
        }
      } catch (e) { /* 프록시 미설정·차단 — 다음 소스로 */ }
    }
    if (!seoulGot) {
      const statics = [LIVE_ENDPOINTS.seoulLive, LIVE_ENDPOINTS.seoulLiveRaw].filter(Boolean);
      for (const src of statics) {
        try {
          const s = String(src);
          const url = s + (s.includes('?') ? '&' : '?') + 't=' + Date.now();
          const r = await fetch(url, { cache: 'no-store' });
          if (!r.ok) continue;
          const j = await r.json();
          if (j && j.status === 'on' && Array.isArray(j.rows) && j.rows.length) {
            applySeoulLive(j, 'static');
            seoulGot = true;
            break;
          }
        } catch (e) { /* 이 소스 없음·차단 — 다음 소스로 */ }
      }
    }
  }

  if (wxP && wxP.then) await wxP;
  const vNow = venue();
  const eNow = state.wxByVen[vNow.id];
  const gotWx = !!(eNow && eNow.raw) || !!(state.kma && state.kma.hours), gotPark = parking != null;
  if (parking == null && state.live.parking != null) parking = state.live.parking;
  if (mode === 'fail' && eNow && eNow.raw) mode = 'direct';

  state.live = { weather: (eNow && eNow.raw) || null, parking,
                 at: (gotWx || gotPark) ? new Date() : (state.live.at || new Date()), mode };
  state.wx = (eNow && eNow.wx) || normalizeKmaWeather(state.kma);
  state.wxVenId = vNow.id;
  state.wxAppliedAt = eNow ? eNow.at : 0;
  if (chip) chip.classList.remove('spin');
  renderLiveChips();
  syncSheetWeather();
  render(null);

  const failed = !gotWx || !gotPark;
  if (failed && !isRetry) {
    clearTimeout(retryTimer);
    retryTimer = setTimeout(() => loadLive(true), 4000);
  }
  if (!failed) { clearTimeout(retryTimer); retryTimer = null; }
}

function renderLiveChips() {
  const chip = $('#liveChip'), txt = $('#liveTxt'), wxChip = $('#wxChip');
  if (!chip) return;
  const { weather, at } = state.live;
  const hasWx = !!(weather || state.wx);
  const v = venue();
  /* 실시간 주차대수가 지금 연결된 거점(올림픽공원)만 '방금 확인 HH:MM'(초록 점).
     예측 거점(그 외 7곳)은 홈·상세 모두 '예측 기준'(주황 점)으로 통일합니다. */
  const liveVenue = !!(v && state.date === isoDate() && statusNow(v, state.date).live);
  chip.classList.remove('on', 'fail');
  if (liveVenue && hasWx && at) {
    chip.classList.add('on');
    txt.textContent = `방금 확인 ${pad(at.getHours())}:${pad(at.getMinutes())}`;
  } else {
    chip.classList.add('fail');
    txt.textContent = '예측 기준';
  }
  wxChip.textContent = weather ? `${Math.round(weather.current.temperature_2m)}°` : (state.wx && state.wx.temp != null ? `${Math.round(state.wx.temp)}°` : '–');
  /* v6.6.19 — 헤더 온도 배지가 '어느 거점 · 언제 갱신한 Open-Meteo 응답'인지 툴팁·ⓘ 시트와 같은 문장으로 밝힙니다 */
  const tempNow = weather && weather.current && weather.current.temperature_2m != null
    ? Math.round(weather.current.temperature_2m)
    : (state.wx && state.wx.temp != null ? Math.round(state.wx.temp) : null);
  const wxAtMs = state.wxAppliedAt || (at ? at.getTime() : 0);
  const wxAtTxt = wxAtMs ? hhmm(new Date(wxAtMs).getHours() * 60 + new Date(wxAtMs).getMinutes()) : '';
  const wxSrc = weather ? 'Open-Meteo' : ((state.wx && state.wx.kma) ? '기상청 단기예보' : 'Open-Meteo');
  const wxBadgeNote = tempNow != null
    ? `${v.name} 기준 ${tempNow}° · ${wxSrc} 실시간 응답${wxAtTxt ? ' · ' + wxAtTxt + ' 갱신' : ''}`
    : '날씨 확인 중';
  wxChip.setAttribute('aria-label', `현재 날씨 — ${wxBadgeNote}`);
  wxChip.title = wxBadgeNote;
}

/* ------------------------------------------------------------------ 라우터 */
const navStack = [];
/* v6.6.22 — 글래스모피즘·마이크로 인터랙션 도우미
   · syncBarScroll: #view 스크롤 > 6px 이면 .bar 에 .is-scrolled (헤더 유리 깊이 변화)
   · prefersReduced: 모션 최소화 설정이면 닫힘 애니메이션 없이 즉시 닫기
   · releaseBodyScroll: 닫힘 애니메이션이 끝난 뒤에만 뒤 배경 스크롤 잠금 해제 */
let staggerT = null;
function prefersReduced() {
  try { return !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { return false; }
}
function syncBarScroll() {
  const v = $('#view');
  const b = document.querySelector('.bar');
  if (v && b) b.classList.toggle('is-scrolled', v.scrollTop > 6);
}
function releaseBodyScroll() {
  const mw = $('#menuWrap');
  const m = $('#modalWrap');
  const modalBusy = !!(m && !m.classList.contains('closing'));
  if ($('#sheetWrap').hidden && $('#drawer').hidden && (!mw || mw.hidden) && !modalBusy) document.body.style.overflow = '';
}
function go(route) { location.hash = '#/' + route; }
function parseHash() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, '')) || 'home';
  const [route, arg] = h.split('/');
  return { route: ROUTES[route] ? route : 'home', arg };
}
function onRoute() {
  if (exitSuppressRoute) {
    /* v6.6.33 — 종료 창 시작 때 내부 히스토리 칸을 접으며 생긴 hashchange 1회는 화면 그대로 무시 */
    exitSuppressRoute = false;
    if (parseHash().route === state.route) return;
  }
  const prev = state.depth;
  const prevRoute = state.route;
  const { route, arg } = parseHash();
  /* v6.6.33 — 다른 화면으로 이동하면 종료 창을 닫고 홈 가드가 정상 동작하게 합니다 */
  cancelExitWindow();
  if (route === 'venue' && arg) {
    const vid = decodeURIComponent(arg);
    if (VENUES.some((x) => x.id === vid)) state.venId = vid;
  }
  state.route = route;
  state.arg = arg;
  state.depth = ROUTES[route].root ? 0 : 1;
  /* v6.6.29 웹 분석 — 화면(라우트) 이동 기록. 부팅 직후 첫 화면은 page_view 가 담당 */
  if (state.booted && route !== prevRoute && window.JGA) window.JGA.screenView(route, { venue_id: state.venId });
  const dir = state.depth > prev ? 'push' : state.depth < prev ? 'pop' : 'fade';
  if (route === 'alt') state.mapPin = null;
  if (route !== 'map') { state.zoom = 1; state.mx = null; state.my = null; }
  else if (prevRoute !== 'map') {
    state.mapFresh = true;
    state.mapCardOpen = true;   /* v6.6.31 — 지도 탭·거점 진입 시 대표 핀 카드를 기본 펼침(내비 버튼 바로 노출) */
  }
  if (state.depth > prev && ROUTES[prevRoute] && ROUTES[prevRoute].root) navStack.push(prevRoute);
  window.scrollTo(0, 0);
  render(dir);
  const view = $('#view');
  if (view) view.scrollTop = 0;
  syncBarScroll();
  markRouteEntry();
  maybeArmHomeGuard();   /* v6.6.34 — 제스처(activation) 안일 때만 실제로 쌓음 */
}

/* ------------------------------------------------------------------- 렌더 */
function render(dir) {
  const view = $('#view');
  if (!view) return;
  /* 우리 거점이 바뀌면 그 거점 캐시는 즉시 반영하고, 없거나 만료됐으면 백그라운드로 받아옵니다 */
  syncVenueWeather();
  renderLiveChips();
  const v = venue();
  let html = '';
  if (state.route === 'home') html = homeHTML(v);
  else if (state.route === 'map') html = mapPageHTML(v);
  else if (state.route === 'alts') html = altsHTML(v);
  else if (state.route === 'calc') html = calcHTML(v);
  else if (state.route === 'venue') html = venueHTML(v);
  else if (state.route === 'alt') html = altDetailHTML(v, Number(state.arg || 0));

  view.innerHTML = html;
  /* v6.6.22 — 화면(라우트)을 새로 그릴 때만 카드 스태거 등장(#view.v-enter).
     같은 화면 재렌더(render(null))에는 붙이지 않아 깜빡이지 않습니다. */
  clearTimeout(staggerT);
  if (dir) {
    view.classList.remove('v-enter');
    $$('.heroCard, .proCard, .mapPreview, .listCard, .altCard, .cafeCard, .calcCard, .card, .subHero', view)
      .forEach((el, i) => { if (!el.closest('.mapPage')) el.style.setProperty('--i', String(Math.min(i, 4))); });
    void view.offsetWidth;
    view.classList.add('v-enter');
    staggerT = setTimeout(() => view.classList.remove('v-enter'), 420);
  } else {
    view.classList.remove('v-enter');
  }
  syncBarScroll();
  view.classList.toggle('noscroll', state.route === 'map');
  document.getElementById('app').classList.toggle('sub', state.depth > 0);
  /* v6.6.8 — 첫 화면 한 화면 압축 규칙은 홈에만 겁니다(상세·지도·요금비교는 그대로). */
  document.getElementById('app').classList.toggle('home', state.route === 'home');
  document.getElementById('app').classList.toggle('mapfull', state.route === 'map');
  document.getElementById('app').classList.toggle('mapmode', state.route === 'map');
  $('#backBtn').hidden = state.depth === 0;
  $('#menuBtn').hidden = state.depth > 0;
  const t = ROUTES[state.route].title;
  $('#barTitle').textContent = state.depth === 0 ? '주차각'
    : (state.route === 'venue' ? v.name : (state.route === 'alt' ? '우회 주차장' : t));

  let tabActive = 0;
  $$('#tabbar .tab').forEach((b, i) => {
    const on = (state.route === 'map' && b.dataset.tab === 'map')
      || (state.route === 'alts' && b.dataset.tab === 'alts')
      || (state.route === 'calc' && b.dataset.tab === 'calc')
      || (['home', 'venue', 'alt'].includes(state.route) && b.dataset.tab === 'home');
    b.classList.toggle('on', on);
    b.setAttribute('aria-selected', String(on));
    if (on) tabActive = i;
  });
  /* v6.6.22 — 하단 4탭 활성 인디케이터(.tabInd)가 부드럽게 이동 */
  const tabbarEl = $('#tabbar');
  if (tabbarEl) tabbarEl.style.setProperty('--tabi', String(tabActive));

  if (dir && dir !== 'fade') {
    view.classList.remove('anim-push', 'anim-pop');
    void view.offsetWidth;
    view.classList.add(dir === 'push' ? 'anim-push' : 'anim-pop');
  } else {
    view.classList.remove('anim-push', 'anim-pop');
  }
  bindPage();
  KM.mountAll(view);
  $$('.mapStage', view).forEach((st) => bindSvgPan(st));
  if (state.route === 'map') {
    bindMapGestures();
    syncMapInsets();
    /* 실제 화면 비율을 재고, 새로 들어왔으면 추천 동선 기본 뷰로 맞춥니다 */
    const st = $('#mapStage');
    if (st && st.clientHeight > 40) state.aspect = st.clientWidth / st.clientHeight;
    const focusPin0 = state.mapFocus;   /* v6.6.39 — 우회 모달 '지도에서 보기'로 들어온 핀 */
    if (state.mapFresh) {
      state.mapFresh = false;
      const altView = state.mapFilter === 'alt' ? mapAltView(mven(v), mapHeight(), state.aspect) : null;
      /* v6.6.39 — 우회 모달 '지도에서 보기': 그 입구·주차장을 중심으로 당겨 보여 줍니다 */
      const focusV = focusPin0
        ? mapPinView(mven(v), focusPin0, mapHeight(), state.aspect, { top: mapTopPx(), bottom: mapPinPx(), Hpx: st ? st.clientHeight : 0 })
        : null;
      state.mapFocus = null;
      const dv = focusV || altView || mapDefaultView(mven(v), mapHeight(), state.aspect);
      state.z0 = dv.z; state.zoom = dv.z; state.mx = dv.cx; state.my = dv.cy;
    }
    renderMapOnly();
    /* v6.6.39 — 우회 모달 '지도에서 보기': 카카오맵이면 그 핀을 화면 가운데로 옮겨 강조합니다 */
    if (st && focusPin0 && state.mapPin) KM.centerPin(st, state.mapPin);
  }
  updateReturnCue();
  updateAnonBadges(v.id);
  refreshAnonTotal(v);
}

/* 미니 지도에는 추천 입구와 추천 주차장만 */
function miniVenue(mv) {
  const keep = new Set([(mv.route || {}).from, (mv.route || {}).to].filter(Boolean));
  return Object.assign({}, mv, { pins: (mv.pins || []).filter((p) => keep.has(p.id)), alts: [] });
}

/* ----------------------------------------------------------- 섹터(지역·종류) */
const regionsOf = (v) => v.regions || [];
const typesOf = (v) => v.types || [];
function filteredVenues() {
  return VENUES.filter((v) => (state.region === 'all' || regionsOf(v).includes(state.region))
    && (state.type === 'all' || typesOf(v).includes(state.type)));
}
function regionName(id) { const r = REGIONS.find((x) => x.id === id); return r ? r.name : '전체'; }
function typeName(id) { const t = TYPES.find((x) => x.id === id); return t ? t.name : '전체'; }
function typeLabels(v) { return typesOf(v).map(typeName).join(' · '); }

/* 홈 상단 필터 — ☰ 드로어와 같은 지역·종류 필터를 두 줄 더 늘어놓지 않고 한 줄 요약 칩으로 줄였습니다.
   필터는 드로어에서 그대로 쓸 수 있어 첫 화면에 핵심 CTA가 바로 보입니다. */
function filterBar(list) {
  const custom = state.region !== 'all' || state.type !== 'all';
  return `<div class="filterBar">
    <button class="fbBtn${custom ? ' on' : ''}" type="button" data-act="drawer" aria-label="지역·종류 필터 열기">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.6 5.4h16.8l-6.5 7.7v5.3l-3.8 2.2v-7.5z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>
      <span>지역·종류</span><i class="fbCar" aria-hidden="true">▾</i>
    </button>
    <span class="fbNow">${regionName(state.region)} · ${typeName(state.type)}</span>
    <span class="fbN">${list.length}곳</span>
    ${custom ? '<button class="fbReset" type="button" data-act="resetfilter">초기화</button>' : ''}
  </div>`;
}

/* v6.6.17 — 동행자 공유 버튼: "우리 몇 시에 만나?" 요약 카드를 한 번에 보냅니다. */
function meetShareHTML(v) {
  return `<button class="meetShare" type="button" data-act="companion" aria-label="${escH(v.name)} 만날 시간 동행자에게 공유 — 우리 몇 시에 만나? 요약 카드 보내기">
    <span class="msIco" aria-hidden="true">📤</span>
    <span class="msT"><b>만날 시간 공유</b><em>우리 몇 시에 만나? · 추천 주차·입차 시각</em></span>
    <span class="ar">›</span>
  </button>`;
}

/* --------------------------------------------------------------- 홈 화면 */
function homeHTML(v) {
  const st = statusNow(v, state.date);
  const ver = computeVerdict(v, state.date);
  const a = assetOf(v.id);
  const mv = mven(v);
  const list = filteredVenues();
  const nextAlt = (v.alts || [])[0];
  const w = nextAlt ? walkMin(v, nextAlt) : null;
  const cafe = (v.cafes || [])[0];
  const cw = cafe ? walkMin(v, cafe) : null;

  return `
  ${filterBar(list)}

  <section class="pick" style="margin-top:0">
    <div class="secHead"><h2>어디 가나요?</h2></div>
    <div class="rail" id="venueRail" role="group" aria-label="거점 선택 — 좌우로 넘겨 고르세요">${venueChips(list, v)}</div>
    ${list.length ? '' : `<div class="emptyBox" style="margin:8px 0 4px">이 조합에 해당하는 거점이 없습니다. <b>${v.name}</b> 화면을 그대로 보여드릴게요.<br>
      <button class="more wide" type="button" data-act="resetfilter" style="margin-top:8px">전체 거점 보기</button></div>`}
  </section>

  <section class="when">
    <div class="secHead"><h2>언제 가나요?</h2>
      <span class="whenTools">
        <span class="secTag">${md(state.date)} ${dayOf(state.date)}요일${eventsOn(v, state.date).length ? ' · 행사 ' + eventsOn(v, state.date).length : ''}</span>
        <button class="dateJump" type="button" data-act="datepick" aria-label="다른 날짜 고르기 — 달력과 다가오는 행사에서 선택">
          <span aria-hidden="true">📅</span> 다른 날짜
        </button>
      </span></div>
    <div class="rail dates" id="dateRail" role="group" aria-label="날짜 선택">${dateChips(v)}</div>
  </section>

  <article class="heroCard${st.live ? '' : ' noLive'}" data-tone="${ver.tone}">
    <div class="heroPhoto" style="background:linear-gradient(140deg,#9fb4c6,#dbe6ee)">
      <img src="${a.hero}" alt="${v.name} 사진" onerror="this.remove()" />
      <div class="shade"></div>
      ${favStarBtn(v.id, 'heroFav', v.name)}
      <div class="heroTitle">
        <h1>${v.name}</h1>
        <p>${typeLabels(v)} · ${v.sub}</p>
      </div>
    </div>
    <div class="heroBody">
      <div class="verdict2">
        <div class="light" aria-hidden="true"><span class="lamp l1"></span><span class="lamp l2"></span><span class="lamp l3"></span></div>
        <div class="vTxt">
          <p class="vWord">${verdictHead(ver)}<em class="vBasis">${basisLabel(ver)}</em></p>
          <p class="vLine">${ver.line}</p>
          <p class="vMeta">${ver.meta}</p>
        </div>
      </div>
      ${liveFallbackNote(st)}
      ${quickNavHTML(v)}
      ${blockedNowHTML(v, true)}
      ${eventStrip(v, state.date, ver)}
      ${meetShareHTML(v)}
      <div class="heroCta">
        <button class="cta" type="button" data-act="page" data-route="venue">상세 동선·요금 보기</button>
        <button class="cta ghost" type="button" data-act="page" data-route="map">지도로 보기</button>
      </div>
      ${breadHTML(v, state.date)}
    </div>
  </article>

  ${proCardHTML()}

  <div class="mapPreview" data-act="page" data-route="map" role="button" tabindex="0" aria-label="${v.name} 주차장 안내 지도 열기">
    <div class="miniMap">
      <span class="mapBadge">${regionName(regionsOf(v)[0])}</span>
      ${mapWidget(miniVenue(mv), { H: 210, mini: true, filter: 'lot', active: (mv.route || {}).to || null, aspect: 360 / 210, wpx: viewWpx() - 40 })}
    </div>
    <div class="mpFoot">
      <div><b>주차장 안내 지도</b><span>도로·공원 위에 입구 → 추천 주차장 동선</span></div>
      <span class="mpGo">열기</span>
    </div>
  </div>

  ${nextAlt ? `<article class="listCard">
    <div class="cardTop"><b>만차일 때 여기</b><span>도보 ${w.min != null ? w.min + '분' : '10분+'}${nextAlt.cap ? ' · 총 ' + nextAlt.cap.toLocaleString() + '대' : ''}</span></div>
    <button class="rowBtn" type="button" data-act="alt" data-i="0" aria-label="${nextAlt.name} 상세 보기">
      <span class="rank">1</span>
      <span class="rowMain"><b>${nextAlt.name}</b>
        <em>${nextAlt.fee.replace(/\([^)]*\)/g, '').split('·')[0].trim()} · ${hoursParts(nextAlt.hours).main}</em></span>
      <span class="ar">›</span>
    </button>
    <button class="more" type="button" data-act="page" data-route="alts">우회 주차장 ${v.alts.length}곳 전체 보기</button>
  </article>` : `<article class="listCard">
    <div class="cardTop"><b>만차일 때 여기</b><span>확인 중</span></div>
    <p class="evNone" style="padding:4px 0 8px">${v.altPending || '이 거점은 우회 주차장을 아직 확인하지 못했습니다.'}</p>
  </article>`}

  ${cafe ? `<article class="listCard">
    <div class="cardTop"><b>일찍 왔다면</b><span>도보 ${cw.min != null ? cw.min + '분' : '10분+'}</span></div>
    <button class="rowBtn" type="button" data-act="page" data-route="alts" aria-label="주변 카페 보기">
      <span class="rank cafe">☕</span>
      <span class="rowMain"><b>${cafe.name}</b><em>${cafe.addr}</em></span>
      <span class="ar">›</span>
    </button>
    <button class="more" type="button" data-act="page" data-route="alts">주변 카페 ${v.cafes.length}곳</button>
  </article>` : ''}

  <p class="footNote">금액·대수는 운영기관 공개 안내 기준(2026-12) · 혼잡도와 빈자리는 예측/추정입니다.</p>
  <p class="footNote">지도 © Kakao · 폴백 지도 형상 © OpenStreetMap contributors (ODbL)</p>
  ${departCardHTML(v)}
  ${soonBlock('')}
  <footer class="homeFoot">
    <button type="button" data-act="legal" data-doc="terms">이용약관</button><span>·</span><button type="button" data-act="legal" data-doc="privacy">개인정보처리방침</button>
  </footer>
  <p class="footNote ipNote">${IP_LINE}</p>
  <div class="contactUs">
    <a class="cuLink" href="${CONTACT_MAILTO}" aria-label="주차각 문의 메일 보내기 — ${BIZ_EMAIL}">
      <span class="cuName">${CONTACT_LABEL}</span><span class="cuDot">·</span><span class="cuAddr">${BIZ_EMAIL}</span>
    </a>
    <button class="cuCopy" type="button" data-act="copyemail" aria-label="문의 메일 주소 복사">복사</button>
  </div>
  `;
}

function venueChips(list, v) {
  return list.map((x) => {
    const a = assetOf(x.id);
    const on = x.id === v.id;
    const st = statusNow(x, state.date);
    const dot = st.blocked ? '#8B9AA8' : toneColor(st.level.tone);
    return `<button class="venue ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}"
      aria-pressed="${on}" aria-label="${x.name} 주차각 보기">
      <span class="th" style="background:linear-gradient(140deg,#9fb4c6,#dbe6ee)">
        <img src="${a.thumb}" alt="${x.name} 사진" onerror="this.remove()" />
        <i class="vdot" style="background:${dot}"></i>
      </span>
      <b>${shortOf(x)}</b>
    </button>`;
  }).join('');
}

function dateChips(v) {
  const today = isoDate();
  const tomorrow = isoDate(new Date(Date.now() + 864e5));
  const base = Array.from({ length: 7 }, (_, i) => isoDate(new Date(Date.now() + i * 864e5)));
  const extra = [...new Set(allEvents(v).map((e) => e.date))]
    .filter((d) => !base.includes(d) && d > base[base.length - 1]).sort().slice(0, 3);
  /* '📅 다른 날짜'로 7일 너머를 골랐으면 그 칩도 레일에 끼워 넣어 지금 어디인지 보이게 */
  const days = [...new Set([...base, ...extra, state.date])]
    .filter((d) => d && d >= today).sort();
  return days.map((d) => {
    const hasEv = allEvents(v).some((e) => e.date === d);
    const dn = d === today ? '오늘·' + dayOf(d) : d === tomorrow ? '내일·' + dayOf(d) : dayOf(d);
    const on = d === state.date;
    return `<button class="date ${on ? 'on' : ''} ${hasEv ? 'ev' : ''}" type="button"
      data-act="date" data-d="${d}" aria-pressed="${on}"
      aria-label="${md(d)} ${dayOf(d)}요일${hasEv ? ' 행사 있음' : ''}">
      <b>${md(d)}</b>
      <span class="drow"><span class="dn">${dn}</span>${hasEv ? '<i class="evb">행사</i>' : ''}</span>
    </button>`;
  }).join('');
}

/* ----------------------------------------------------------- 거점 상세 페이지 */
function venueHTML(v) {
  const mv = mven(v);
  const st = statusNow(v, state.date);
  const s = seatsOf(v, state.date);
  const p = mv.price || { main: v.fee, sub: '', note: '' };
  const e = mv.entry || { gate: '–', lot: '–', walk: '', note: '' };
  const ver = computeVerdict(v, state.date);
  const nav = activeEntryPlan(v);

  return `
  <div class="subHero" style="background:linear-gradient(140deg,#9fb4c6,#dbe6ee)">
    <img src="${assetOf(v.id).hero}" alt="${v.name} 사진" onerror="this.remove()" />
    <div class="shade"></div>
    <span class="lvlBadge"><i style="background:${toneColor(ver.tone)}"></i><b>${verdictHead(ver)}</b></span>
    ${favStarBtn(v.id, 'heroFav', v.name)}
    <div class="heroTitle"><h1>${v.name}</h1><p>${typeLabels(v)} · ${v.sub}</p></div>
  </div>

  <section class="card" style="margin-top:0">
    <div class="verdict2">
      <div class="light" aria-hidden="true"><span class="lamp l1"></span><span class="lamp l2"></span><span class="lamp l3"></span></div>
      <div class="vTxt">
        <p class="vWord">${verdictHead(ver)}<em class="vBasis">${basisLabel(ver)}</em></p>
        <p class="vLine">${ver.line}</p>
        <p class="vMeta">${ver.meta}</p>
      </div>
    </div>
    ${liveFallbackNote(st)}
    ${eventStrip(v, state.date, ver)}
    ${meetShareHTML(v)}
  </section>

  ${blockedNowHTML(v)}

  <section class="big4Wrap">
    <div class="b4" data-kind="fee">
      <div class="b4h"><i class="n">①</i>금액</div>
      <div class="b4m">${p.main}</div>
      <p class="b4s">${p.sub}</p>
      <p class="b4n">${p.note}</p>
    </div>
    <div class="b4" data-kind="path">
      <div class="b4h"><i class="n">②</i>위치 & 진입 동선</div>
      <div class="b4m">${e.gate} → ${e.lot}</div>
      <p class="b4s">${e.walk}</p>
      <p class="b4n">${e.note}</p>
    </div>
    <div class="b4" data-kind="seat">
      <div class="b4h"><i class="n">③</i>자리</div>
      <div class="b4m" style="${st.live ? '' : 'font-size:15px;color:var(--ink2)'}">${s.main}</div>
      <p class="b4s">${s.sub}</p>
      ${st.live ? `<div class="seatBar"><i style="width:${Math.max(4, 100 - st.pct)}%;--c:${toneColor(s.tone)}"></i></div>` : ''}
    </div>
    <div class="b4" data-kind="busy">
      <div class="b4h"><i class="n">④</i>혼잡도<em class="b4basis">지금</em></div>
      <div class="b4m" style="color:${st.blocked ? 'var(--ink2)' : toneColor(st.level.tone)}">${st.blocked ? '주차 불가' : levelWord(st.level) + ' ' + st.pct + '%'}</div>
      <p class="b4s">${st.blocked ? '행사일 통대관' : `${hhmm(st.peak.h * 60)} 최고 ${st.peak.pct}%`}${st.live ? '' : ' · 예측'}</p>
      <div class="light big" aria-hidden="true"><span class="lamp l1"></span><span class="lamp l2"></span><span class="lamp l3"></span></div>
    </div>
  </section>

  <section class="card stepsWrap">
    <div class="cardTop"><b>진입 동선 3단계</b><span>입구 → 주차 → 도보</span></div>
    ${stepsHTML(v)}
  </section>

  <section class="card mapBox">
    <div class="cardTop"><b>주차장 안내 지도</b><span>핀을 눌러보세요</span></div>
    <div class="mapStage short" id="mapStage" data-map-h="300">
      ${mapWidget(mv, { H: 300, active: (mv.route || {}).to || null, filter: 'lot', onlyGate: (mv.route || {}).from, aspect: 360 / 300, wpx: viewWpx() - 56 })}
    </div>
    <p class="mapNote">${mv.mapNote || ''}</p>
    <button class="more wide" type="button" data-act="page" data-route="map">지도 크게 보기</button>
  </section>

  <section class="card">
    <div class="cardTop"><b>24시간 예측</b><span>예측</span></div>
    ${stripHTML(v)}
  </section>

  <section class="card">
    <div class="cardTop"><b>행사</b><span>${st.events.length ? st.events.length + '건' : '없음'}</span></div>
    ${eventsHTML(v)}
  </section>

  ${(state.festivals && (state.festivals[v.id] || []).length) ? `<section class="card">
    <div class="cardTop"><b>주변 축제·행사</b><span>한국관광공사 KorService2</span></div>
    ${state.festivals[v.id].slice(0, 4).map((f) => `<div class="fest">
      <div class="festT"><b>${escH(f.title)}</b><span>${f.start === f.end ? md(f.start) : md(f.start) + '~' + md(f.end)}</span></div>
      <p class="festA">${(f.dist / 1000).toFixed(1)}km · ${escH(f.addr)}${f.tel ? ' · ' + escH(f.tel) : ''}</p>
    </div>`).join('')}
    <p class="b4n" style="margin-top:8px">출처: 한국관광공사 국문 관광정보 서비스(KorService2) · 거점 반경 3km</p>
  </section>` : ''}

  ${(mv.check || []).length ? `<section class="card">
    <div class="cardTop"><b>입·출차 실전 체크</b><span>${v.name}</span></div>
    <ul class="checkList">${mv.check.map((c) => `<li><span class="ck">✓</span><span>${c}</span></li>`).join('')}</ul>
  </section>` : '' }

  <section class="card">
    <div class="cardTop"><b>길안내</b><span>${nav.short}</span></div>
    ${navButtons(nav.name, nav.lat, nav.lng)}
    <p class="b4n" style="margin-top:8px">목적지는 행사장 정문이 아니라 <b>STEP 1 진입 게이트 · 주차장 입구</b> 좌표입니다. 주차지도 탭의 '추천 진입' 핀과 같은 곳이에요.</p>
  </section>

  <p class="footNote">${v.capNote} · ${v.hours}</p>
  ${departCardHTML(v)}
  `;
}

function stripHTML(v) {
  const vs = viewSeries(v, state.date);
  const s = vs.rows;
  const today = vs.today;
  const blocked = eventsOn(v, state.date).some((e) => e.blocksLot);
  if (blocked) {
    return `<div class="blockedNote">공연 준비로 주차장을 일반 차량에 열지 않는 날이에요 · 우회주차를 보세요</div>`;
  }
  const peak = peakFrom(s, today ? vs.curH : 0);
  const sel = state.pickHour;
  const head = sel != null
    ? `${pad(sel)}시 ${levelOf(s[sel].pct).label} ${s[sel].pct}%`
    : vs.live != null
      ? `실측 ${vs.live}% 반영 · 이후 최고 ${peak.pct}% (${hhmm(peak.h * 60)})`
      : `${hhmm(peak.h * 60)} 최고 ${peak.pct}%`;
  const bars = s.map((d) => {
    const lv = levelOf(d.pct);
    const past = today && d.h < vs.curH;
    const on = sel === d.h;
    return `<button class="b ${past ? 'past' : ''} ${on ? 'on' : ''} ${d.live ? 'live' : ''}" type="button" data-act="hour" data-h="${d.h}"
      style="height:${Math.max(5, d.pct)}%;--c:${lv.color}"
      aria-label="${pad(d.h)}시 ${lv.label} ${d.pct}%${d.live ? ' 실시간' : ''}"></button>`;
  }).join('');
  const note = vs.live != null
    ? `진한 막대가 지금 실측(${pad(vs.curH)}시 ${vs.live}%${state.live.parking != null ? ' · ' + state.live.parking.toLocaleString() + '대' : ''})이고, 그 뒤 시간은 실측에 맞춰 보정한 예상입니다.`
    : today ? '예측 곡선입니다 · 실시간 주차대수가 연결된 거점만 실측으로 바뀝니다.' : '예측 곡선입니다.';
  return `<div class="barsBody">
    <div class="bars" role="img" aria-label="${v.name} ${md(state.date)} 시간대별 혼잡 예측">${bars}</div>
    <div class="axis"><span>0시</span><span>6시</span><span>12시</span><span>18시</span><span>23시</span></div>
    <p class="barHead" id="peakTxt2">${head}</p>
    <p class="barNote">${note}</p>
  </div>`;
}

/* 행사 줄 — 공연명이 'TAEYEON CO…' 처럼 잘리지 않게 두 줄까지 보여 주고,
   [알림] 버튼은 폭을 고정해 둘째 줄(운영·회관)과 겹치지 않게 따로 앉힙니다. */
function eventsHTML(v) {
  const evs = eventsOn(v, state.date);
  const anyK = allEvents(v).some((e) => e.src === 'KOPIS');
  const kNote = anyK ? ' · 공연 일정 출처: 공연예술통합전산망(KOPIS) 제공 API 활용' : '';
  const tag = (s) => (s === 'KOPIS' ? ' · KOPIS' : s === 'AKEI' ? ' · 전시일정' : '');
  if (!evs.length) {
    const next = allEvents(v).filter((e) => e.date > state.date).sort((a, b) => (a.date < b.date ? -1 : 1))[0];
    if (next) {
      return `<button class="evNext" type="button" data-act="date" data-d="${next.date}">
           <span class="tag2">다음 행사</span>
           <span class="t">${md(next.date)} ${dayOf(next.date)}</span>
           <span class="n" title="${escH(next.title)}">${escH(next.title)}</span><span class="ar">›</span>
         </button>
         <p class="evNone">이 날짜엔 행사가 없습니다 — <b>평시 혼잡 기준</b>으로 계산했어요.</p>
         <p class="b4n">${(mven(v).evNote) || ''}${kNote}</p>`;
    }
    /* 거점에 행사가 아예 없는 날 — 숫자가 '행사 없음' 때문에 빈 게 아님을 분명히 */
    if (!allEvents(v).length) {
      return `<p class="evNone"><b>현재 등록된 행사 없음</b> · 평시 혼잡 기준으로 계산했습니다.</p>
        <p class="b4n">공연·전시·축제 일정이 아직 수집되지 않은 거점입니다. 행사가 잡히면 이 카드에 바로 표시됩니다.${kNote}</p>`;
    }
    return `<p class="evNone"><b>현재 등록된 행사 없음</b> · 평시 혼잡 기준으로 계산했습니다.</p>
      <p class="b4n">앞으로 120일 안에 이 거점에서 잡힌 일정이 없어요. 새 일정이 올라오면 하루 두 번 자동으로 받아 반영합니다.${kNote}</p>`;
  }
  return evs.slice(0, 6).map((e, i) => `<div class="ev">
      <span class="t">${e.start}~${e.end}</span>
      <span class="n" title="${escH(e.title)}">${escH(e.title)}</span>
      <button class="evAl" type="button" data-act="alarm" data-d="${e.date}" data-i="${i}"
        aria-label="${escH(e.title)} 출발 D-1 알림(.ics) 저장">D-1 알림</button>
      <span class="h">${escH(e.hall)}${tag(e.src)}${e.timeEstimated ? ' · 운영시간 추정' : ''}</span>
    </div>`).join('') + `<p class="b4n" style="margin-top:8px">${(mven(v).evNote) || ''}${kNote}</p>
    <p class="evHint">행사마다 [D-1 알림]을 누르면 <b>캘린더(.ics) 파일</b>이 저장됩니다 — 티켓 예매 직후 저장해 두면 폰 캘린더가 하루 전(D-1)·1시간 전·출발 시각에 알려 줍니다.</p>`;
}

/* ============================================================== 2단계 기능
  ③ 우리 집(출발지) 등록 · ② 행사 전 출발 알림(.ics) · 첫 실행 권한 안내 · ④ 팝업 슬롯
   모두 이 기기의 localStorage 에만 남깁니다(서버 전송 없음). */
const HOME_KEY = 'juchagak.home.v1';
const INTRO_KEY = 'juchagak.intro.v1';
const ALARM_KEY = 'juchagak.alarms.v1';
const PROMO_KEY = 'juchagak.promo.v1';
const APP_URL = 'https://davidok7.github.io/juchagak/';

function homeInfo() {
  try {
    const j = JSON.parse(localStorage.getItem(HOME_KEY) || 'null');
    if (j && typeof j.lat === 'number' && typeof j.lng === 'number') return j;
  } catch (e) { /* 저장소를 못 쓰면 등록 안 한 것으로 */ }
  return null;
}
function setHome(o) {
  try { localStorage.setItem(HOME_KEY, JSON.stringify(o)); } catch (e) { /* noop */ }
  state.home = o;
  state.travelOverride = null;
}
function clearHome() {
  try { localStorage.removeItem(HOME_KEY); } catch (e) { /* noop */ }
  state.home = null; state.travelOverride = null;
}
const HOME_PRESETS = [
  { id: 'sinsa', name: '신사·압구정', lat: 37.5224, lng: 127.0309 },
  { id: 'gangnam', name: '강남역', lat: 37.4979, lng: 127.0276 },
  { id: 'jamsil', name: '잠실', lat: 37.5133, lng: 127.1000 },
  { id: 'songpa', name: '송파·가락동', lat: 37.4954, lng: 127.1180 },
  { id: 'gangdong', name: '강동·천호동', lat: 37.5385, lng: 127.1230 },
  { id: 'yeouido', name: '여의도', lat: 37.5219, lng: 126.9245 },
  { id: 'mapo', name: '마포·홍대', lat: 37.5563, lng: 126.9236 },
  { id: 'yongsan', name: '용산', lat: 37.5299, lng: 126.9648 },
  { id: 'jongno', name: '종로·광화문', lat: 37.5716, lng: 126.9769 },
  { id: 'guro', name: '구로·영등포', lat: 37.4954, lng: 126.8874 },
  { id: 'nowon', name: '노원', lat: 37.6542, lng: 127.0568 },
  { id: 'bundang', name: '성남·분당', lat: 37.3595, lng: 127.1052 },
  { id: 'suwon', name: '수원', lat: 37.2636, lng: 127.0286 },
  { id: 'ilsan', name: '고양·일산', lat: 37.6584, lng: 126.7700 },
  { id: 'gwacheon', name: '과천', lat: 37.4292, lng: 126.9876 },
  { id: 'busan', name: '부산 해운대', lat: 35.1631, lng: 129.1636 }
];

/* 직선거리 → 차량 소요시간 추정 (실주행 안내가 아닙니다. 화면에도 '추정'으로 적습니다) */
function driveMin(from, v) {
  const km = haversine({ lat: from.lat, lng: from.lng }, v.anchor) / 1000;
  /* 서울 도심 평균 속도(막히는 시간대 포함)를 넉넉히 잡습니다 — 주차는 일찍 도착하는 쪽이 이득입니다.
     실주행 안내가 아니라 '출발 시각을 정하기 위한 추정'이므로 화면에도 추정으로 적습니다. */
  let m = km <= 3 ? 6 + km * 2.2 : km <= 10 ? 8 + km * 2.4 : km <= 30 ? 10 + km * 2.3 : 15 + km * 1.9;
  return { min: clamp(Math.round(m), 5, 240), km: Math.round(km * 10) / 10 };
}

/* ② 당일 출발 알림 — 혼잡 곡선을 거꾸로 굴려 "몇 시에 출발"을 냅니다.
   혼잡이 덜한 날은 행사 2시간 전, 70% 이상으로 일찍 차는 날은 2시간 반~3시간 전 도착을
   목표로 잡고, 거기서 이동 시간을 빼 출발 시각을 정합니다. */
function departPlan(v, date, ev) {
  if (!ev) return null;
  const rows = series(v, date);
  const start = toMin(ev.start || '19:00');
  const end = toMin(ev.end || ev.start || '21:00');
  const window0 = start - 300;
  const onset = rows.find((r) => r.h * 60 + 30 >= window0 && r.h * 60 <= start && r.pct >= 70) || null;
  const full = rows.find((r) => r.h * 60 + 30 >= window0 && r.h * 60 <= end && r.pct >= 90) || null;
  /* v6.6.10 — 도착 여유는 ≡ 메뉴 › 행사 도착 여유시간(1시간/1시간 반/2시간 전)이 정합니다. */
  const lead = departBuffer();
  const openMin = toMin(v.openFrom || '00:00');
  const arriveBy = Math.max(openMin - 30, start - lead);
  const home = state.home || homeInfo();
  const tr = state.travelOverride
    ? { min: state.travelOverride, km: null, assumed: true }
    : home ? Object.assign({ assumed: false }, driveMin(home, v)) : null;
  const leave = tr ? arriveBy - tr.min : null;
  const peak = peakFrom(rows, Math.max(0, Math.floor(window0 / 60)));
  return {
    lead, arriveBy, leave, tr, start, end, buf: lead,
    onsetHour: onset ? onset.h : null, fullHour: full ? full.h : null,
    peakHour: peak ? peak.h : null, peakPct: peak ? peak.pct : null,
    gate: ((mven(v).entry || {}).gate) || '–',
    alt: ((v.alts || [])[0] || {}).name || ''
  };
}

/* .ics — 폰 캘린더에 들어가면 화면을 닫아도 행사 전날/당일 알림이 옵니다.
   v6.6.17 — '티켓 예매 직후' 흐름: 행사 날짜·도착 목표(추천 입차 시각)·출발 시각을 담고,
   알림을 하루 전(D-1) · 1시간 전 · 출발 시각 3번 울리게 합니다. */
function icsStamp(d, min) {
  const dt = new Date(d + 'T00:00:00');
  dt.setMinutes(min);
  return `${dt.getFullYear()}${pad(dt.getMonth() + 1)}${pad(dt.getDate())}T${pad(dt.getHours())}${pad(dt.getMinutes())}00`;
}
function icsEscape(s) {
  return String(s == null ? '' : s).replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;');
}
function icsText(v, date, ev, plan) {
  const dep = plan.leave != null ? plan.leave : plan.arriveBy;
  const endMin = dep + 30;
  const when = `${date} (${dayOf(date)})`;
  const leadH = Math.round((plan.start - plan.arriveBy) / 60 * 10) / 10;
  const desc = [
    `행사: ${ev.title} (${ev.hall || v.name})`,
    `행사 날짜: ${when} ${ev.start}~${ev.end || ''}`,
    `목표 입차: ${hhmm(plan.arriveBy)} (행사 ${leadH}시간 전)`,
    plan.leave != null ? `출발 시각: ${hhmm(plan.leave)}` : '',
    plan.tr ? `이동: 약 ${plan.tr.min}분${plan.tr.assumed ? ' (선택한 거리 기준)' : ' (등록한 출발지 · 직선거리 기반 추정)'}` : '이동 시간: 미등록 — 앱에서 출발지를 등록하면 시각이 자동으로 맞춰집니다',
    `예상 만차: ${plan.fullHour != null ? hhmm(plan.fullHour * 60 + 30) : plan.peakHour != null ? hhmm(plan.peakHour * 60 + 30) + ' 최고 ' + plan.peakPct + '%' : '–'}`,
    `추천 진입: ${plan.gate}`,
    plan.alt ? `우회 주차장: ${plan.alt}` : '',
    '출발 D-1 알림: 하루 전(D-1) · 1시간 전 · 출발 시각에 캘린더가 알려 줍니다',
    `주차각 바로 열기: ${APP_URL}`
  ].filter(Boolean).join('\n');
  const uid = `juchagak-${v.id}-${date.replace(/-/g, '')}-${String(ev.start || '0000').replace(':', '')}@juchagak`;
  const alarmD1 = `내일 ${ev.title} — ${v.name} · ${hhmm(dep)} 출발 · ${hhmm(plan.arriveBy)} 입차 목표 · ${plan.gate}`;
  const alarm1h = plan.leave != null
    ? `1시간 뒤 ${hhmm(dep)} 출발 — ${v.name} ${ev.title} · ${plan.gate}`
    : `1시간 뒤 입차 목표 ${hhmm(plan.arriveBy)} — ${v.name} · ${plan.gate}`;
  const alarmNow = `지금 출발할 시간이에요 — ${v.name} ${ev.title}`;
  return [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//juchagak//v6.6.39//KO', 'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH', 'X-WR-CALNAME:주차각 출발 알림',
    'BEGIN:VTIMEZONE', 'TZID:Asia/Seoul', 'BEGIN:STANDARD', 'DTSTART:19700101T000000',
    'TZOFFSETFROM:+0900', 'TZOFFSETTO:+0900', 'TZNAME:KST', 'END:STANDARD', 'END:VTIMEZONE',
    'BEGIN:VEVENT',
    `UID:${uid}`,
    `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').split('.')[0]}Z`,
    `DTSTART;TZID=Asia/Seoul:${icsStamp(date, dep)}`,
    `DTEND;TZID=Asia/Seoul:${icsStamp(date, endMin)}`,
    `SUMMARY:${icsEscape('🚗 ' + hhmm(dep) + ' 출발 — ' + v.name + ' ' + ev.title)}`,
    `LOCATION:${icsEscape(v.name + ' ' + (ev.hall || '') + ' · ' + plan.gate)}`,
    `DESCRIPTION:${icsEscape(desc)}`,
    `URL:${APP_URL}`,
    'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:-P1D',
    `DESCRIPTION:${icsEscape(alarmD1)}`, 'END:VALARM',
    'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:-PT60M',
    `DESCRIPTION:${icsEscape(alarm1h)}`, 'END:VALARM',
    'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:PT0M',
    `DESCRIPTION:${icsEscape(alarmNow)}`, 'END:VALARM',
    'END:VEVENT', 'END:VCALENDAR', ''
  ].join('\r\n');
}
function saveIcs(name, text) {
  try {
    const blob = new Blob([text], { type: 'text/calendar;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 4000);
    return true;
  } catch (e) {
    return false;
  }
}
function rememberAlarm(v, date, ev, plan) {
  try {
    const list = JSON.parse(localStorage.getItem(ALARM_KEY) || '[]');
    const rec = { venue: v.id, name: v.name, date, title: ev.title, start: ev.start, leave: plan.leave, at: Date.now() };
    localStorage.setItem(ALARM_KEY, JSON.stringify(list.filter((x) => !(x.venue === rec.venue && x.date === rec.date && x.start === rec.start)).concat([rec]).slice(-20)));
  } catch (e) { /* noop */ }
}
function alarmList() {
  try { return JSON.parse(localStorage.getItem(ALARM_KEY) || '[]'); } catch (e) { return []; }
}
/* 화면을 닫아도 오는 알림이 필요하면 캘린더(.ics)를 씁니다. 알림 목록은 예약 알림을
   만들었는지 기억하는 용도로만 남고, 서버로 나가지 않습니다. */

/* 브라우저 알림 — 화면이 열려 있을 때만 울립니다. 켰을 때만 권한을 묻습니다. */
function notifyState() {
  if (typeof Notification === 'undefined') return 'none';
  return Notification.permission;
}
function askNotify() {
  if (typeof Notification === 'undefined') return Promise.resolve('none');
  if (Notification.permission !== 'default') return Promise.resolve(Notification.permission);
  try {
    const p = Notification.requestPermission();
    return p && p.then ? p : Promise.resolve(Notification.permission);
  } catch (e) { return Promise.resolve('denied'); }
}
function scheduleNotify(title, body, atMs) {
  if (notifyState() !== 'granted') return false;
  const wait = atMs - Date.now();
  if (wait <= 0 || wait > 6 * 3600 * 1000) return false;
  setTimeout(() => { try { new Notification(title, { body, icon: 'assets/icon-gak-192.png', tag: 'juchagak-alarm' }); } catch (e) { /* noop */ } }, wait);
  return true;
}
/* 만차·우회 알림 — ≡ 메뉴에서 켰고 권한이 있을 때만, 우회로 바꾼 순간 한 번 보냅니다.
   미지원(미니앱)·차단 환경에서는 조용히 건너뜁니다(오류 없이). */
function notifyJamSwitch(v, cand) {
  try {
    if (!notifyPrefs().jam) return false;
    if (notifyState() !== 'granted') return false;
    new Notification('🔄 입구가 막혀 우회로 바꿨어요', {
      body: `${v.name} · ${cand.pair}`,
      icon: 'assets/icon-gak-192.png', tag: 'juchagak-jam'
    });
    return true;
  } catch (e) { return false; }
}

/* ------------------------------------------- 오버레이 히스토리 (폰 뒤로가기 대응)
   모달·바텀시트·드로어를 열 때 history.pushState 로 1칸 쌓고, popstate 가 오면
   가장 위에 열린 오버레이 하나만 닫습니다. UI(×·닫기)로 닫을 때는 history.back() 으로
   그 칸을 조용히 되돌려(popstate 무시) 히스토리가 꼬이지 않게 합니다. */
const overlayStack = [];   /* [{ key: 'modal'|'sheet'|'drawer', id }] — 열린 순서 */
let overlaySilentPops = 0; /* UI 닫기로 생긴 history.back() — popstate에서 1회 무시 */
let leftDocument = false;  /* pagehide 발생 = 이전 페이지로 실제 이탈 */
/* v6.6.33 — 홈 뒤로가기: 차단형 종료 확인 모달 대신 비차단 토스트 + 2.5초 종료 창.
   · 1번째 뒤로가기: 홈 가드를 풀고(exitReleased) 기준 칸(i:0)으로 내려와 토스트를 띄웁니다.
   · 2.5초 안의 2번째 뒤로가기: 가로채지 않고 OS/브라우저가 앱을 닫거나 이전 페이지로 나갑니다.
   · 2.5초가 지나면(홈·오버레이 없음·문서 활성 상태일 때만) 홈 가드를 조용히 다시 겁니다. */
const EXIT_TOAST_MSG = '뒤로가기를 한 번 더 누르면 종료됩니다';
const EXIT_WINDOW_MS = 2500;
let exitReleased = false;      /* 종료 창 열림 — 홈 가드 풀림(다음 뒤로가기는 OS로) */
let exitWindowUntil = 0;       /* 종료 창 마감 시각(ms) */
let exitWindowT = 0;           /* 재무장 타이머 */
let exitWindowToken = 0;       /* 늦게 깨어난 타이머 무시용 토큰 */
let exitNormalizing = false;   /* 종료 창 시작 시 내부 히스토리 칸을 기준 칸(i:0)으로 접는 중 */
let exitCollapseHash = '';     /* 접기 직전 해시 — 접기 뒤 hashchange 발생 여부 판정 */
let exitSuppressRoute = false; /* 접기로 생긴 hashchange 1회 무시 */
/* v6.6.18 — 이 문서 안에서 쌓은 히스토리 칸 번호(0-기준). 모든 항목 state 에 i 로 심습니다.
   종료 확인 때 같은 문서의 이전 화면(#/map 등)·가드·오버레이를 모두 건너뛰어
   '앱 진입 전 페이지'로만 나가도록, 닫을 때 이 문서의 칸 수(i+1)를 한 번에 되돌립니다.
   (같은 문서 안 해시 이동은 popstate 로 조용히 되돌아가므로 앱 화면이 다시 열리지 않습니다.) */
let docIdx = 0;
function histIdxOf(st) {
  return st && typeof st.i === 'number' ? st.i : null;
}
function histPush(obj) {
  const cur = histIdxOf(history.state);
  const i = (cur == null ? docIdx : cur) + 1;
  obj.i = i;
  try { history.pushState(obj, ''); } catch (e) { /* 히스토리 막힌 환경 */ }
  docIdx = i;
  return i;
}
function histReplace(obj, url) {
  const cur = histIdxOf(history.state);
  const i = cur == null ? docIdx : cur;
  obj.i = i;
  try { history.replaceState(obj, url == null ? '' : url); } catch (e) { /* noop */ }
  docIdx = i;
  return i;
}

/* v6.6.34 — '진짜 사용자 제스처의 activation' 이 살아 있을 때만 true.
   armHomeGuardFromGesture 가 기록한 마지막 제스처 시각(performance.now)이 transient activation 수명(5초) 안인지 보고,
   브라우저가 userActivation 을 알려 주면 isActive 도 함께 확인합니다(다른 API 가 activation 을 소비한 경우 제외).
   back/forward(popstate 로 state 항목 복귀) 뒤에는 이전 activation 이 효력을 잃으므로(Chromium) 새 제스처 전까지 false. */
let gestureAt = -1e9;               /* 마지막 진짜 사용자 제스처 시각(performance.now) */
let backFwdSinceGesture = false;    /* 마지막 제스처 뒤 back/forward 가 있었는지 */
const GESTURE_ACTIVE_MS = 5000;
function gestureActivationActive() {
  if (performance.now() - gestureAt >= GESTURE_ACTIVE_MS) return false;
  const ua = (typeof navigator !== 'undefined') ? navigator.userActivation : null;
  if (ua && !ua.isActive) return false;
  return !backFwdSinceGesture;
}
function historyPushOverlay(key, id) {
  /* v6.6.34 — 제스처 없이 자동으로 열리는 오버레이(첫 실행 안내 700ms 타이머 등)는 히스토리 칸을 쌓지 않습니다.
     user activation 없이 pushState 하면 Chromium History Manipulation Intervention 이 이 문서의 모든
     same-document 항목을 skippable 로 만들어, 안드로이드 뒤로가기가 가드를 건너뛰고 앱을 바로 닫습니다.
     (닫을 때는 historyPopOverlay 가 nohist 기록을 보고 history.back() 없이 기록만 지웁니다.) */
  if (!gestureActivationActive()) { overlayStack.push({ key: key, id: id, nohist: true }); return; }
  overlayStack.push({ key: key, id: id });
  histPush({ hg: 'overlay', key: key, id: id });
}
function historyReplaceOverlay(key, id) {
  const top = overlayStack[overlayStack.length - 1];
  if (!top || top.key !== key) return false;
  top.id = id;
  if (top.nohist) return true;   /* v6.6.34 — 히스토리 칸 없이 연 오버레이는 replaceState 도 하지 않음 */
  histReplace({ hg: 'overlay', key: key, id: id });
  return true;
}
function historyPopOverlay(key) {
  let idx = -1;
  for (let i = overlayStack.length - 1; i >= 0; i--) {
    if (overlayStack[i].key === key) { idx = i; break; }
  }
  if (idx < 0) return;
  const rec = overlayStack[idx];
  const wasTop = idx === overlayStack.length - 1;
  overlayStack.splice(idx, 1);
  if (!wasTop) return;
  if (rec.nohist) { maybeArmHomeGuard(); return; }   /* v6.6.34 — 히스토리 칸이 없는 오버레이(자동 안내): 되돌릴 칸 없음 · 닫은 제스처 창 안이면 홈 가드 장전 */
  overlaySilentPops++;
  try { history.back(); } catch (e) { overlaySilentPops = Math.max(0, overlaySilentPops - 1); }
}
function dropOverlayRecord(key) {
  for (let i = overlayStack.length - 1; i >= 0; i--) {
    if (overlayStack[i].key === key) { overlayStack.splice(i, 1); break; }
  }
}
/* DOM만 닫기 — popstate 가 이미 히스토리를 되돌린 경우 */
function closeOverlayDom(key) {
  if (key === 'modal') removeModalDom();
  else if (key === 'sheet') hideSheetDom();
  else if (key === 'drawer') hideDrawerDom();
  else if (key === 'menu') hideMenuDom();
}

/* 홈 기본 화면 가드 — 뒤로가기 1회는 앱 밖으로 나가지 않고 비차단 토스트('뒤로가기를 한 번 더…')를 띄웁니다 */
function pushHomeGuard() {
  histPush({ hg: 'guard' });
}
function markRouteEntry() {
  try {
    const st = history.state;
    if (st && histIdxOf(st) != null && st.hg) { docIdx = st.i; return; }
    /* 해시 이동으로 방금 새로 생긴 항목(state=null) — 이 문서의 다음 칸 번호를 붙입니다 */
    const i = docIdx + 1;
    history.replaceState({ hg: 'route', i: i }, '', location.href);
    docIdx = i;
  } catch (e) { /* noop */ }
}
/* v6.6.34 — Chromium History Manipulation Intervention 대응.
   user activation 없이 pushState 로 쌓은 same-document 항목은 Chrome 뒤로가기(하드웨어 back·TWA)가
   통째로 건너뛰어 앱을 바로 닫습니다(부팅·타이머·popstate 뒤 pushState 가 그랬습니다).
   그래서 홈 가드는 '진짜 사용자 제스처 직후(transient activation 이 살아 있고, 그 뒤 back/forward 가 없을 때)'에만 쌓습니다. */
function maybeArmHomeGuard() {
  if (state.route !== 'home' || overlayStack.length || exitNormalizing) return;
  if (exitReleased) return;   /* v6.6.34 — 종료 창 동안에는 가드를 다시 걸지 않음(2번째 뒤로가기는 OS로) */
  if (history.state && history.state.hg === 'guard') return;
  if (!gestureActivationActive()) return;   /* v6.6.34 — 부팅·타이머·popstate 뒤에는 쌓지 않음(다음 제스처에서 장전) */
  pushHomeGuard();
}
/* v6.6.34 — pointerup·touchend·click·keydown 캡처: activation 이 막 붙은 '진짜 제스처' 안에서 가드를 장전합니다 */
function armHomeGuardFromGesture(ev) {
  if (ev && ev.isTrusted === false) return;   /* 코드가 부른 합성 이벤트(.click())는 제외 */
  gestureAt = performance.now();
  backFwdSinceGesture = false;
  if (!gestureActivationActive()) return;
  if (state.route !== 'home' || overlayStack.length || exitNormalizing) return;
  if (exitReleased) cancelExitWindow();   /* 토스트 창(2.5초) 안에 화면을 만지면 종료 대기 취소 */
  if (history.state && history.state.hg === 'guard') return;
  pushHomeGuard();
}
/* v6.6.33 — 홈에서 뒤로가기 1회: 가드 대신 2.5초 종료 창 + 토스트.
   이 문서 안에 내부 칸(예: 홈→지도→홈)이 남아 있으면 기준 칸(i:0)으로 조용히 접어
   2번째 뒤로가기가 #/map 같은 내부 화면을 다시 열지 않고 문서 밖으로 나가게 합니다. */
function beginExitWindow() {
  exitWindowToken++;
  exitReleased = true;
  exitWindowUntil = Date.now() + EXIT_WINDOW_MS;
  if (exitWindowT) clearTimeout(exitWindowT);
  const token = exitWindowToken;
  exitWindowT = setTimeout(() => {
    exitWindowT = 0;
    if (token !== exitWindowToken) return;
    maybeRearmHomeGuard();
  }, EXIT_WINDOW_MS);
  toast(EXIT_TOAST_MSG, EXIT_WINDOW_MS + 150);
  collapseHistoryToBase();
}
function collapseHistoryToBase() {
  const cur = histIdxOf(history.state);
  const steps = cur == null ? docIdx : cur;
  if (steps <= 0) return;           /* 이미 기준 칸(i:0) — 다음 뒤로가기가 곧장 문서 밖으로 */
  exitCollapseHash = location.hash;
  exitNormalizing = true;
  try { history.go(-steps); } catch (e) { exitNormalizing = false; exitCollapseHash = ''; }
}
/* 종료 창이 끝났을 때만 — 홈·오버레이 없음·문서 활성 상태를 모두 확인하고 홈 가드를 다시 겁니다 */
function maybeRearmHomeGuard() {
  if (!exitReleased || exitNormalizing) return;
  if (Date.now() < exitWindowUntil) return;      /* 아직 창 안 — 마감 타이머가 다시 확인 */
  if (state.route !== 'home' || overlayStack.length) return;
  if (leftDocument) return;
  if (document.visibilityState && document.visibilityState !== 'visible') return;
  exitReleased = false;
  exitWindowUntil = 0;
  exitWindowToken++;
  if (exitWindowT) { clearTimeout(exitWindowT); exitWindowT = 0; }
  /* v6.6.34 — 여기서 pushHomeGuard() 하지 않습니다(제스처 없이 쌓으면 Chromium 이 뒤로가기에서 건너뜀).
     가드는 다음 제스처(armHomeGuardFromGesture)에서 다시 장전됩니다. */
}
function cancelExitWindow() {
  exitWindowToken++;
  if (exitWindowT) { clearTimeout(exitWindowT); exitWindowT = 0; }
  exitWindowUntil = 0;
  exitNormalizing = false;
  exitCollapseHash = '';
  exitSuppressRoute = false;
  exitReleased = false;
}
function onOverlayPopState() {
  const hi = histIdxOf(history.state);
  if (hi != null) { docIdx = hi; backFwdSinceGesture = true; }   /* v6.6.18 — 되돌아온 칸 번호에 맞춥니다 · v6.6.34 back/forward 표시 */
  if (overlaySilentPops > 0) {
    overlaySilentPops--;
    maybeRearmHomeGuard();       /* v6.6.33 — 오버레이를 UI로 닫았을 때 창이 이미 지났으면 재무장 */
    return;
  }
  if (exitNormalizing) {         /* v6.6.33 — 종료 창: 내부 칸을 건너뛰어 기준 칸(i:0)에 도착 */
    exitNormalizing = false;
    const hashChanged = location.hash !== exitCollapseHash;
    exitCollapseHash = '';
    docIdx = 0;
    try { history.replaceState({ hg: 'route', i: 0 }, '', '#/home'); } catch (e) { /* noop */ }
    if (hashChanged) exitSuppressRoute = true;
    return;
  }
  if (overlayStack.length) {
    /* 가장 위에 열린 오버레이 하나만 닫고 현재 화면·라우트는 그대로 둡니다 */
    const rec = overlayStack.pop();
    closeOverlayDom(rec.key);
    maybeRearmHomeGuard();       /* v6.6.33 — 오버레이가 닫혔으니 창이 이미 지났으면 재무장 */
    return;
  }
  if (exitReleased) return;      /* v6.6.33 — 종료 창 안의 2번째 뒤로가기는 가로채지 않고 OS/브라우저에 맡깁니다 */
  /* location.hash 변경(라우트 이동)도 popstate 를 함께 발생시킵니다 — 이때 새 항목 state 는 null.
     우리가 state(hg)를 심어 둔 항목(가드·오버레이·라우트)으로 돌아온 경우만 처리합니다. */
  if (!history.state || !history.state.hg) return;
  /* 홈에서 가드가 소비되면 = 홈 화면에서 뒤로가기 1회 → 종료 창 + 토스트.
     (다른 화면에서 가드 항목으로 되돌아온 경우는 history.state.hg==='guard' 이므로 제외) */
  if (state.route === 'home' && history.state.hg !== 'guard') {
    beginExitWindow();
  }
}

/* 초대형 모달 한 벌 — 첫 실행 안내와 팝업 슬롯이 같은 틀을 쏩니다 */
let modalHideT = null;
/* v6.6.22 — immediate=true(다른 모달로 교체)면 즉시 제거, 기본은 닫힘 슬라이드(.closing 160ms) 뒤 제거 */
function removeModalDom(immediate) {
  const w = $('#modalWrap');
  const mw = $('#menuWrap');
  if ($('#sheetWrap').hidden && $('#drawer').hidden && (!mw || mw.hidden)) document.body.style.overflow = '';
  if (modalHideT) { clearTimeout(modalHideT); modalHideT = null; }
  if (!w) return;
  if (immediate || prefersReduced() || w.classList.contains('closing')) { w.remove(); releaseBodyScroll(); return; }
  w.classList.add('closing');
  modalHideT = setTimeout(() => {
    const cur = document.querySelector('#modalWrap.closing');
    if (cur) cur.remove();
    modalHideT = null;
    releaseBodyScroll();
  }, 170);
}
function modalOpen(cls, inner, label) {
  const had = !!$('#modalWrap');
  if (had) removeModalDom(true);   /* 다른 모달로 교체 — 히스토리 칸은 그대로 재사용 */
  const w = document.createElement('div');
  w.className = 'modalWrap';
  w.id = 'modalWrap';
  w.innerHTML = `<div class="modalBack" data-mclose="1"></div>
    <section class="modalBox ${cls || ''}" role="dialog" aria-modal="true" aria-label="${escH(label || '안내')}">${inner}</section>`;
  document.body.appendChild(w);
  document.body.style.overflow = 'hidden';
  if (had && historyReplaceOverlay('modal', cls || 'modal')) return w;
  historyPushOverlay('modal', cls || 'modal');
  return w;
}
function modalClose() {
  const w = $('#modalWrap');
  if (!w) return;
  removeModalDom();
  historyPopOverlay('modal');
}

/* 아주 짧은 안내 — 시스템 팝업이 없는 화면(미니앱)에서도 보이도록 화면 안 토스트로 알립니다.
   v6.6.33 — 이전 토스트가 겹치지 않게 치우고, 표시 시간(ms)을 지정할 수 있게 합니다. */
function toast(msg, ms) {
  $$('.toast').forEach((old) => old.remove());
  const t = document.createElement('div');
  t.className = 'toast';
  t.setAttribute('role', 'status');
  t.setAttribute('aria-live', 'polite');
  t.textContent = msg;
  document.body.appendChild(t);
  const hold = ms > 0 ? ms : 2400;
  setTimeout(() => t.classList.add('on'), 20);
  setTimeout(() => { t.classList.remove('on'); setTimeout(() => t.remove(), 300); }, hold);
}

/* ③ 출발지 — 우리 집 등록 카드와 거리 원탭 */
function travelOf(v) {
  if (state.travelOverride) return { min: state.travelOverride, km: null, assumed: true };
  const home = state.home || homeInfo();
  return home ? Object.assign({ assumed: false }, driveMin(home, v)) : null;
}
function homeLabelText() {
  const h = state.home || homeInfo();
  if (!h) return '출발지 미등록';
  return h.label || '우리 집';
}

/* ② 행사 전 출발 알림 카드 — 홈과 상세에 같은 카드를 쌓니다 */
function departCardHTML(v) {
  const next = nextEvent(v, state.date);
  const tr = travelOf(v);
  const home = state.home || homeInfo();
  const homeRow = `<button class="dHome${home ? ' on' : ''}" type="button" data-act="sethome" aria-label="출발지 등록하거나 바꾸기">
      <span class="dHomeI">🏠</span>
      <span class="dHomeT"><b>${escH(homeLabelText())}</b><em>${home ? '탭해서 바꾸기 · 기기에만 저장' : '등록하면 이동 시간·출발 시각이 자동으로 맞춰져요'}</em></span>
      <span class="ar">›</span>
    </button>`;
  const opts = `<div class="dOpts" role="group" aria-label="출발 거리 선택">
      <span class="dOptsT">출발 거리</span>
      ${[30, 60, 90].map((m) => `<button class="dOpt${state.travelOverride === m ? ' on' : ''}" type="button" data-act="travel" data-m="${m}" aria-pressed="${state.travelOverride === m}">${m === 90 ? '1시간 반+' : m === 60 ? '1시간' : '30분 이내'}</button>`).join('')}
    </div>`;
  if (!next) {
    return `<section class="card depart">
      <div class="cardTop"><b>행사 당일 출발</b><span>${md(state.date)} ${dayOf(state.date)}</span></div>
      ${homeRow}
      <p class="dEmpty">이 날짜엔 잡힌 행사가 없어요. 날짜를 바꾸거나 아래 '행사' 카드에서 골라 주세요.</p>
    </section>`;
  }
  const plan = departPlan(v, next.date, next.ev);
  const when = next.date === isoDate() ? '오늘' : `${md(next.date)} ${dayOf(next.date)}`;
  const leaveTxt = plan.leave != null ? hhmm(plan.leave) : hhmm(plan.arriveBy);
  const travelTxt = tr ? `약 ${tr.min}분` : '미등록';
  const travelSub = tr && tr.km != null ? `${tr.km}km` : '';
  const fullTxt = plan.fullHour != null ? hhmm(plan.fullHour * 60 + 30) : plan.peakHour != null ? hhmm(plan.peakHour * 60 + 30) + ' 무렵' : '–';
  return `<section class="card depart">
    <div class="cardTop"><b>행사 당일 출발</b><span>${when} · ${next.ev.start} ${escH(next.ev.hall || '')}</span></div>
    ${homeRow}
    <div class="dGrid">
      <div><span>출발</span><b>${leaveTxt}</b></div>
      <div><span>도착 목표</span><b>${hhmm(plan.arriveBy)}</b></div>
      <div><span>이동</span><b>${travelTxt}</b>${travelSub ? `<i class="dSub">${travelSub}</i>` : ''}</div>
    </div>
    <p class="dLine"><b>${escH(next.ev.title)}</b> ${next.ev.start}~${next.ev.end || ''}</p>
    <p class="dMeta">행사 ${Math.round((plan.start - plan.arriveBy) / 30) / 2}시간 전 도착 기준 · 예상 만차 ${fullTxt} · 추천 진입 ${escH(plan.gate)}${plan.alt ? ' · 우회 ' + escH(plan.alt) : ''}</p>
    ${opts}
    <div class="dCta">
      <button class="cta wide" type="button" data-act="ics" data-d="${next.date}" data-i="${eventsOn(v, next.date).indexOf(next.ev)}">📅 출발 D-1 알림 저장</button>
      <button class="cta ghost" type="button" data-act="notify" data-d="${next.date}" data-i="${eventsOn(v, next.date).indexOf(next.ev)}">🔔 이 기기 알림</button>
      <button class="cta ghost" type="button" data-act="companion">📤 만날 시간 공유</button>
    </div>
    <p class="dNote">출발 D-1 알림(.ics)에는 행사 날짜·도착 목표·출발 시각·예상 만차·추천 진입·우회 주차장·주차각 링크가 들어가고, 폰 캘린더에 넣으면 하루 전(D-1)·1시간 전·출발 시각에 알려 줍니다. 이동 시간은 ${tr && !tr.assumed ? '등록한 출발지에서 직선거리로 추정' : '선택한 거리 기준'}이고 실주행 안내가 아닙니다.</p>
  </section>`;
}

/* ③ 출발지 등록 모달 */
function openHomeSheet() {
  const home = state.home || homeInfo();
  const inner = `
    <div class="mdHead"><span class="mdTag">출발지</span><h2>어디서 출발하세요?</h2></div>
    <p class="mdLead">출발지를 정해 두면 어느 거점을 열어도 <b>예상 이동 시간·출발 시각·당일 알림 시각</b>이 자동으로 계산됩니다. 이 기기(localStorage)에만 저장하고 서버로 보내지 않습니다.</p>
    <div class="mdTwo">
      <button class="cta" type="button" data-mact="home-geo">📍 현 위치로 설정</button>
      ${home ? '<button class="cta ghost" type="button" data-mact="home-clear">등록 해제</button>' : ''}
    </div>
    <p class="mdFine">현 위치는 이 버튼을 누를 때만, 앱을 쓰는 동안에만 확인합니다.</p>
    <div class="homeGrid">${HOME_PRESETS.map((p) => `<button class="homePin" type="button" data-mact="home-set" data-p="${p.id}">${p.name}</button>`).join('')}</div>
    <p class="mdFine">지역을 고르면 그 동네 중심 좌표로 계산합니다.</p>
    <button class="more wide" type="button" data-mclose="1">닫기</button>`;
  modalOpen('sheetish', inner, '출발지 등록');
}
function setHomeFromPreset(id) {
  const p = HOME_PRESETS.find((x) => x.id === id);
  if (!p) return;
  setHome({ label: p.name, lat: p.lat, lng: p.lng, mode: 'preset', at: Date.now() });
  modalClose();
  render(null);
  toast(`출발지: ${p.name}`);
}
function setHomeFromGeo(btn) {
  if (!navigator.geolocation) { toast('이 기기에서는 위치를 쓸 수 없어요'); return; }
  if (btn) { btn.disabled = true; btn.textContent = '위치 확인 중…'; }
  navigator.geolocation.getCurrentPosition((pos) => {
    setHome({ label: '현 위치', lat: pos.coords.latitude, lng: pos.coords.longitude, mode: 'geo', at: Date.now() });
    modalClose();
    render(null);
    toast('현 위치를 출발지로 저장했어요');
  }, (err) => {
    if (btn) { btn.disabled = false; btn.textContent = '📍 현 위치로 설정'; }
    toast(err && err.code === 1 ? '위치 권한이 거부됐어요 — 지역을 골라 주세요' : '위치를 받지 못했어요 — 지역을 골라 주세요');
  }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 });
}

/* v6.5.1 — '📅 다른 날짜' 시트: 달력(date input) + 다음 행사·월 바로가기 + 다가오는 행사 목록 */
function openDatePick() {
  const v = venue();
  const today = isoDate();
  const end = dateSpanEnd();
  const days = upcomingDays(v);
  const next = days.find((d) => d.date >= state.date) || days[0] || null;
  const months = [];
  days.forEach((d) => {
    const m = monthOf(d.date);
    let row = months.find((x) => x.m === m);
    if (!row) months.push((row = { m, n: 0, first: d.date, dates: 0 }));
    row.n += d.evs.length;
    row.dates += 1;
  });
  const all = upcomingDaysCount(v);
  const rows = days.slice(0, 28);
  const inner = `
    <div class="mdHead"><span class="mdTag">날짜</span><h2>언제 가세요?</h2></div>
    <p class="mdLead"><b>${escH(v.name)}</b>의 행사 일정은 앞으로 <b>120일치(${md(end)}까지)</b>를 미리 받아 둡니다. 달력에서 직접 고르거나, 아래에서 다가오는 행사를 누르세요.</p>
    <div class="dpRow">
      <input class="dpDate" type="date" id="dpDate" value="${state.date}" min="${today}" max="${end}" aria-label="날짜 직접 선택">
      <button class="cta dpGo" type="button" data-mact="date-go">이 날짜 보기</button>
    </div>
    <div class="dpQuick" role="group" aria-label="빠른 이동">
      ${next ? `<button class="dpChip on" type="button" data-mact="date-jump" data-d="${next.date}">다음 행사 ${md(next.date)} ${dayOf(next.date)}</button>` : ''}
      ${months.map((x) => `<button class="dpChip" type="button" data-mact="date-jump" data-d="${x.first}">${monthLabel(x.m)} <i>${x.n}건</i></button>`).join('')}
    </div>
    <div class="dpStat">${all ? `행사가 있는 날 <b>${days.length}일</b> · 일정 <b>${all}건</b> (오늘부터 ${DATE_SPAN_DAYS}일)` : `앞으로 ${DATE_SPAN_DAYS}일 안에 잡힌 행사가 없어요 — 평시 혼잡 기준으로 보여 드립니다.`}</div>
    ${rows.length ? `<h3 class="dpH">다가오는 행사</h3>
    <p class="dpIcsNote">티켓 예매 직후 — 오른쪽 <b>📅 D-1 저장</b>을 누르면 그 행사의 출발 D-1 알림(.ics)을 바로 캘린더에 저장합니다.</p>
    <div class="dpList" role="list">${rows.map((d) => {
    const e0 = d.evs[0];
    const more = d.evs.length > 1 ? `외 ${d.evs.length - 1}건` : '';
    const on = d.date === state.date;
    return `<div class="dpRowItem${on ? ' on' : ''}" role="listitem">
      <button class="dpItem" type="button" data-mact="date-jump" data-d="${d.date}" aria-label="${md(d.date)} ${dayOf(d.date)}요일 ${escH(e0.title)} 보기">
        <span class="dpD"><b>${md(d.date)}</b><em>${dayOf(d.date)}</em></span>
        <span class="dpT"><b>${escH(e0.title)}</b><em>${e0.start}${e0.end ? '~' + e0.end : ''}${e0.hall ? ' · ' + escH(e0.hall) : ''}${more ? ' · ' + more : ''}</em></span>
        <span class="ar">›</span>
      </button>
      <button class="dpIcs" type="button" data-mact="date-ics" data-d="${d.date}" data-i="0" aria-label="${md(d.date)} ${dayOf(d.date)}요일 ${escH(e0.title)} 출발 D-1 알림 저장">📅 D-1 저장</button>
    </div>`;
  }).join('')}</div>
    ${days.length > rows.length ? `<p class="mdFine">아래로 더 있습니다 — 달력에서 직접 고르거나 ${monthLabel(monthOf(days[rows.length].date))} 바로가기를 눌러 주세요.</p>` : ''}`
    : `<p class="mdFine">이 거점은 공연·전시·축제 일정이 아직 수집되지 않았습니다. 행사가 잡히면 하루 두 번 자동으로 받아 반영합니다.</p>`}
    <button class="more wide" type="button" data-mclose="1">닫기</button>`;
  modalOpen('sheetish', inner, '다른 날짜 고르기');
}
function upcomingDaysCount(v) {
  return upcomingDays(v).reduce((n, d) => n + d.evs.length, 0);
}
function jumpToDate(d) {
  if (!d) return;
  const today = isoDate(), end = dateSpanEnd();
  if (d < today) { toast('지난 날짜예요 — 오늘 이후로 골라 주세요'); return; }
  if (d > end) { toast(`일정은 앞으로 ${DATE_SPAN_DAYS}일치만 받아요`); return; }
  state.date = d;
  state.pickHour = null;
  modalClose();
  render(null);
  const vw = $('#view');
  if (vw) vw.scrollTop = 0;
  /* 고른 날짜 칩이 레일 끝에 있어도 보이도록 가로로만 맞춥니다 */
  const chip = document.querySelector(`#dateRail .date[data-d="${d}"]`);
  if (chip) chip.scrollIntoView({ block: 'nearest', inline: 'center' });
  toast(`${md(d)} ${dayOf(d)}요일로 이동 — ${eventsOn(venue(), d).length ? '행사 ' + eventsOn(venue(), d).length + '건' : '행사 없음'}`);
}

/* v6.6.37 — 행사일 카드(.vEvent) 탭: 그날 그 거점의 모든 행사를 모달로 보여 줍니다.
   순서는 규모(예상 관람 차량) 큰 순 → 시작 시각 순. 헷갈리던 '+5'는 '외 5건'으로 바꾸고, 누르면 전체 목록이 열립니다. */
function openDayEvents() {
  const v = venue();
  const date = state.date;
  const evs = eventsOn(v, date).slice().sort((a, b) => (Number(b.cars) || 0) - (Number(a.cars) || 0) || String(a.start || '').localeCompare(String(b.start || '')));
  if (!evs.length) { toast('이 날짜엔 잡힌 행사가 없어요'); return; }
  const today = isoDate();
  const when = date === today ? '오늘' : `${md(date)} ${dayOf(date)}요일`;
  const hasEst = evs.some((e) => e.timeEstimated);
  const kNote = evs.some((e) => e.src === 'KOPIS') ? '공연 일정 출처: 공연예술통합전산망(KOPIS) 제공 API 활용.' : '';
  const rows = evs.map((e) => `<div class="ev evDay">
      <span class="t">${e.start}${e.end ? '~' + e.end : ''}</span>
      <span class="n" title="${escH(e.title)}">${escH(e.title)}</span>
      <span class="h"><em class="evHall">${escH(e.hall || '공연장')}</em>${e.timeEstimated ? '운영시간 추정' : ''}</span>
    </div>`).join('');
  const inner = `
    <div class="mdHead"><span class="mdTag">행사 전체</span><h2>${when} 행사 전체 (총 ${evs.length}건)</h2></div>
    <p class="mdLead"><b>${escH(v.name)}</b> · ${md(date)} ${dayOf(date)}요일 · 행사 <b>${evs.length}건</b> — 규모가 큰 행사부터 보여 드려요. 행사가 많은 날일수록 주차장이 더 빨리 막힙니다.</p>
    <div class="evDayList">${rows}</div>
    <p class="mdFine">${kNote ? kNote + ' ' : ''}${hasEst ? '운영시간 추정 표시는 공연장이 시간을 따로 공지하지 않아 시작·종료 시각으로 추정한 행사입니다. ' : ''}규모는 행사별 예상 관람 차량으로 추정했습니다.</p>
    <button class="more wide" type="button" data-mclose="1">닫기</button>`;
  modalOpen('sheetish', inner, `${when} 행사 전체 보기`);
}

/* ② 알림 만들기 — 목록에서 고른 그 행사로 .ics 를 만듭니다 */
function makeAlarm(dayStr, idx, wantNotify) {
  const v = venue();
  const date = dayStr || state.date;
  const evs = eventsOn(v, date);
  const ev = evs[Number(idx) || 0] || evs[0];
  if (!ev) { toast('이 날짜엔 행사가 없어요'); return; }
  const plan = departPlan(v, date, ev);
  const text = icsText(v, date, ev, plan);
  const fname = `juchagak-${v.id}-${date.replace(/-/g, '')}-${String(ev.start || '').replace(':', '')}.ics`;
  rememberAlarm(v, date, ev, plan);
  anonBump(ICS_ANON_KEY);   /* 출발 D-1 알림(.ics) 저장 클릭 — 익명 카운트(실패해도 저장은 계속) */
  if (wantNotify) {
    /* ≡ 메뉴 › 푸시 알림 › 출발 알림이 꺼져 있으면 권한을 묻지 않고 캘린더 파일만 저장합니다. */
    if (!notifyPrefs().depart) {
      const okIcs = saveIcs(fname, text);
      toast(okIcs ? '출발 알림이 꺼져 있어 캘린더로 저장했어요 — ≡ 메뉴에서 켜면 기기 알림도 옵니다' : '저장이 막혔어요. 브라우저에서 다시 시도해 주세요');
      return;
    }
    askNotify().then((st) => {
      if (st !== 'granted') { toast('알림 권한이 없어 캘린더로 안내할게요'); saveIcs(fname, text); return; }
      const at = new Date(date + 'T00:00:00');
      at.setMinutes(plan.leave != null ? plan.leave : plan.arriveBy);
      const ok = scheduleNotify('🚗 지금 출발할 시간이에요', `${v.name} ${ev.title} · ${hhmm(plan.leave != null ? plan.leave : plan.arriveBy)} 출발`, at.getTime());
      toast(ok ? `${hhmm(plan.leave != null ? plan.leave : plan.arriveBy)}에 이 기기로 알려드릴게요 (화면을 열어 둔 동안)` : '이 시간대는 예약 알림을 걸 수 없어 캘린더로 저장했어요');
      saveIcs(fname, text);
    });
    return;
  }
  const ok = saveIcs(fname, text);
  toast(ok ? '출발 D-1 알림 파일을 저장했어요 — 캘린더에 추가해 주세요' : '저장이 막혔어요. 브라우저에서 다시 시도해 주세요');
}

/* 공식 슬로건 한 벌 — 첫 실행 안내 카드·ⓘ 정보 시트 상단·설명 문구가 같은 모양을 씁니다.
   위 줄은 힘을 빼되 읽히는 중간 슬레이트(#56687A), 아래 메인은 검정에 가깝게 굵게. */
const SLOGAN_EYE = '도착할 때 막히면 짜증 나니까';
const SLOGAN_MAIN = '공연·핫플 갈 때, 주차장 뺑뺑이 3초 컷';
function sloganHTML(cls) {
  return `<div class="slogan ${cls || ''}">
    <p class="sloganEye">${escH(SLOGAN_EYE)}</p>
    <p class="sloganMain">${escH(SLOGAN_MAIN)}</p>
  </div>`;
}

/* ① 첫 실행 1회 권한 안내 */
function introSeen() {
  try { return !!localStorage.getItem(INTRO_KEY); } catch (e) { return true; }
}
function markIntro() {
  try { localStorage.setItem(INTRO_KEY, isoDate()); } catch (e) { /* noop */ }
}
function maybeIntro() {
  if (introSeen()) return false;
  const inner = `
    ${sloganHTML()}
    <div class="mdHead"><span class="mdTag">처음 오셨네요</span><h2>알림 권한 1가지만 여쭤볼게요</h2></div>
    <ul class="mdList">
      <li><b>알림</b> — <span>행사 전 출발 팁</span>을 보내는 데만 씁니다. ‘허용하고 시작’을 누르면 이 알림 권한만 요청합니다. 캘린더(.ics) 저장은 권한 없이도 됩니다.</li>
    </ul>
    <p class="mdLead"><b>위치</b>는 ‘현 위치로 설정’을 누를 때 길안내(이동 시간·출발 시각 계산)를 위해 따로 여쭙니다. 앱을 쓰는 동안에만 확인하고, 이동 시간·출발 시각 계산에만 쓰고, 출발지로 이 기기에만 저장합니다(서버 전송 없음).</p>
    <p class="mdLead">회원가입은 없고, 즐겨찾기·출발지·알림 설정은 이 기기에만 남습니다.</p>
    <div class="mdTwo">
      <button class="cta" type="button" data-mact="intro-yes">허용하고 시작</button>
      <button class="cta ghost" type="button" data-mact="intro-later">나중에</button>
    </div>
    <p class="mdFine">거절해도 실시간 조회·지도·요금비교·출발 알림 파일은 그대로 동작합니다.</p>`;
  modalOpen('', inner, '시작 안내');
  return true;
}

/* ④ 팝업형 광고·프로모션 슬롯 — data/promo_config.json 의 enabled 가 false 면
   아무것도 뜨지 않습니다. 스폰서가 생기면 JSON 한 줄만 true 로 바꿉니다. */
async function loadPromo() {
  const urls = [];
  if (!/(^|\.)github\.io$/.test(location.hostname) && location.protocol.indexOf('http') === 0) urls.push('api/promo');
  urls.push(EVENTS_LIVE.promo);
  for (const u of urls) {
    try {
      const r = await fetch(u + (u.indexOf('?') >= 0 ? '&' : '?') + 't=' + Math.floor(Date.now() / 60000), { cache: 'no-store' });
      if (!r.ok) continue;
      const j = await r.json();
      if (j && typeof j === 'object') { state.promo = j; return j; }
    } catch (e) { /* 다음 경로 */ }
  }
  return null;
}
function promoVisible(p) {
  if (!p || p.enabled !== true) return false;
  if (!p.title) return false;
  const today = isoDate();
  if (p.starts && today < p.starts) return false;
  if (p.ends && today > p.ends) return false;
  if (Array.isArray(p.venues) && p.venues.length && !p.venues.includes(state.venId)) return false;
  let box = {};
  try { box = JSON.parse(localStorage.getItem(PROMO_KEY) || '{}') || {}; } catch (e) { box = {}; }
  if (box.hide === today) return false;
  const perDay = Math.max(1, Number(p.per_day) || 1);
  if (box.date === today && (box.count || 0) >= perDay) return false;
  return true;
}
function markPromo(shown, hideToday) {
  const today = isoDate();
  let box = {};
  try { box = JSON.parse(localStorage.getItem(PROMO_KEY) || '{}') || {}; } catch (e) { box = {}; }
  if (hideToday) box.hide = today;
  else { box.date = today; box.count = (box.date === today ? (box.count || 0) : 0) + 1; }
  try { localStorage.setItem(PROMO_KEY, JSON.stringify(box)); } catch (e) { /* noop */ }
}
function maybeShowPromo() {
  const p = state.promo;
  if (!promoVisible(p)) return false;
  const cta = p.cta_url
    ? `<a class="cta" href="${escH(p.cta_url)}" target="_blank" rel="noopener">${escH(p.cta_label || '자세히 보기')}</a>`
    : '';
  const img = p.image && !/^https?:/i.test(p.image) ? `<img class="promoImg" src="${escH(p.image)}" alt="" onerror="this.remove()">` : '';
  const inner = `
    <div class="promoHead"><span class="promoTag">${p.kind === 'ad' ? '광고' : '프로모션'}</span>${p.sponsor ? `<span class="promoSponsor">${escH(p.sponsor)}</span>` : ''}</div>
    ${img}
    <h2 class="promoTitle">${escH(p.title)}</h2>
    ${p.body ? `<p class="promoBody">${escH(p.body)}</p>` : ''}
    <div class="mdTwo">${cta}<button class="cta ghost" type="button" data-mclose="1">닫기</button></div>
    <button class="promoHide" type="button" data-mact="promo-hide">오늘 하루 보지 않기</button>`;
  modalOpen('promo', inner, p.title);
  markPromo(true, false);
  return true;
}
/* ============================================== 정식 출시 기념 · 앱 개선 피드백·설문 이벤트 배너 (v6.6.24 · v6.6.31 문구 정비)
   상수는 파일 위 PLAY_PUBLIC_RELEASE 아래(REVIEW_EVENT_ENABLED·REVIEW_EVENT_START/END).
   · reviewBannerClosed: 이번 화면(탭)에서만 닫힘 — 새로 열면 초기화되어 다시 표시.
   · 24시간 숨김은 localStorage 의 만료 시각(epoch ms)으로만 판정합니다(서버 전송 없음). */
let reviewBannerClosed = false;

function reviewEventWindow(now) {
  const t = (now instanceof Date ? now : new Date(now == null ? Date.now() : now)).getTime();
  return t >= Date.parse(REVIEW_EVENT_START) && t <= Date.parse(REVIEW_EVENT_END);
}
/* 로컬(localhost·127.0.0.1)에서만 ?reviewEvent=1 로 출시 전 미리보기. 배포 주소에서는 항상 false. */
function reviewBannerDevForce() {
  try {
    return /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)
      && /(?:\?|&)reviewEvent=1(?:&|$)/.test(location.search);
  } catch (e) { return false; }
}
/* 대표님 전용 비밀 미리보기 — 배포 주소에서도 ?reviewPreview=1 이면 강제 표시(호스트 검사 없음).
   REVIEW_EVENT_ENABLED 는 false 그대로라 일반·테스터는 이 파라미터를 모르면 절대 못 봅니다.
   ?reviewPreview=1&reviewReset=1 이면 '오늘 하루 열지 않기' 저장만 지우고 다시 표시합니다. */
function reviewBannerPreviewForce() {
  try { return /(?:\?|&)reviewPreview=1(?:&|$)/.test(location.search); } catch (e) { return false; }
}
function reviewBannerResetParam() {
  try { return /(?:\?|&)reviewReset=1(?:&|$)/.test(location.search); } catch (e) { return false; }
}
let reviewBannerResetApplied = false;
function reviewBannerApplyReset() {
  if (reviewBannerResetApplied) return;
  reviewBannerResetApplied = true;
  if (!reviewBannerResetParam()) return;
  try { localStorage.removeItem(REVIEW_BANNER_KEY); } catch (e) { /* noop */ }
}
function reviewBannerHideUntil() {
  try {
    const n = Number(localStorage.getItem(REVIEW_BANNER_KEY) || 0);
    return Number.isFinite(n) && n > 0 ? n : 0;
  } catch (e) { return 0; }
}
function reviewBannerVisible(now) {
  if (reviewBannerClosed) return false;
  reviewBannerApplyReset();
  const forced = reviewBannerDevForce() || reviewBannerPreviewForce();
  if (!REVIEW_EVENT_ENABLED && !forced) return false;
  if (!forced && !reviewEventWindow(now)) return false;
  const until = reviewBannerHideUntil();
  if (until && Date.now() < until) return false;      /* '오늘 하루 열지 않기' 24시간 안 */
  if (until) { try { localStorage.removeItem(REVIEW_BANNER_KEY); } catch (e) { /* noop */ } }
  return true;
}
function syncReviewBanner(now) {
  const el = $('#reviewBar');
  if (!el) return;
  const on = reviewBannerVisible(now);
  const wasHidden = el.hidden;
  el.hidden = !on;
  /* 숨김 → 다시 표시될 때는 '오늘 하루 열지 않기' 선택을 초기화(이전 선택이 남지 않게) */
  if (on && wasHidden) {
    const hb = $('#reviewBarHide');
    if (hb) hb.setAttribute('aria-checked', 'false');
  }
  document.body.classList.toggle('hasReviewBar', on);
}
function toggleReviewHideChoice() {
  const b = $('#reviewBarHide');
  if (!b) return;
  b.setAttribute('aria-checked', b.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
}
/* ✕ — '오늘 하루 열지 않기'를 체크해 두었으면 24시간 숨김 저장, 아니면 이번 화면에서만 닫기 */
function closeReviewBanner() {
  const b = $('#reviewBarHide');
  if (b && b.getAttribute('aria-checked') === 'true') {
    try { localStorage.setItem(REVIEW_BANNER_KEY, String(Date.now() + REVIEW_BANNER_HIDE_MS)); } catch (e) { /* noop */ }
    toast('오늘 하루 이 배너를 다시 띄우지 않을게요');
  }
  reviewBannerClosed = true;
  syncReviewBanner();
}
function reviewMailto() {
  const subject = '[주차각] 정식 출시 기념 앱 개선 피드백 설문 참여';
  const body = [
    '주차각 앱 개선 피드백 설문에 참여합니다. (앱 내 의견 접수 · 스토어 리뷰 아님)',
    '',
    '1) 다녀온 공연·행사장: ',
    '2) 기존 내비 대신 도움 된 점 한 줄: ',
    '3) (선택) 추첨 안내 받을 이메일: ',
    '',
    '추첨 10명 · 주차각 프로 1년 무료(정가 12,900원 → 0원) · 지금 있는 기능은 계속 무료',
    '(주차각 앱 하단 피드백 이벤트 배너에서 보냄)'
  ].join('\r\n');
  return `mailto:${REVIEW_MAIL_TO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
function openReviewModal() {
  const isForm = !!REVIEW_FORM_URL;
  const href = isForm ? REVIEW_FORM_URL : reviewMailto();
  const inner = `
    <div class="mdHead"><span class="mdTag">정식 출시 기념</span><h2>앱 개선 피드백 설문 이벤트</h2></div>
    <p class="mdLead">주차각을 실제로 써 보시고 <b>다녀온 공연·행사장</b>과 <b>기존 내비 대신 도움 된 점 한 줄</b>을 앱 안에서 보내 주세요. <b>Google Play 스토어 리뷰·평점과는 무관한 앱 내 의견 접수</b>이며, 보내 주신 분 중 추첨으로 <b>10분께 주차각 프로 1년 무료</b>(정가 12,900원 → 0원)를 드립니다. 지금 있는 기능은 계속 무료이고, 프로는 추가 기능입니다.</p>
    <ul class="mdList">
      <li><b>①</b> 다녀온 공연·행사장 — 예: 올림픽공원, 잠실종합운동장</li>
      <li><b>②</b> 기존 내비 대신 도움 된 점 한 줄 — 예: 입구가 덜 막히는 쪽으로 바로 안내돼서 편했어요</li>
      <li><b>③</b> (선택) 추첨 안내 받을 이메일 — 추첨 결과 안내에만 씁니다</li>
    </ul>
    <p class="mdFine">기간: 정식 출시일부터 30일간 · 추첨 10명 · 당첨 발표는 남겨 주신 이메일로 안내합니다.</p>
    <div class="ngAct">
      <a class="cta wide" id="reviewGo" href="${escH(href)}" ${isForm ? 'target="_blank" rel="noopener"' : ''}>${isForm ? '설문 참여하러 가기' : '메일로 피드백 보내기'}</a>
      <button class="cta ghost wide" type="button" data-mclose="1">닫기</button>
    </div>
    <p class="mdFine">${isForm
      ? '접수 폼에서 위 3가지를 적어 주세요. 이메일은 추첨 안내 목적으로만 사용합니다. 스토어 리뷰는 남기지 않아도 이벤트와 무관합니다.'
      : `이 버튼을 누르면 메일 앱에 제목과 양식이 채워져 열립니다. <b>보내기</b>를 눌러야 ${escH(REVIEW_MAIL_TO)}로 접수되며, 이메일은 추첨 안내 목적으로만 사용합니다. 스토어 리뷰는 남기지 않아도 이벤트와 무관합니다.`}</p>`;
  modalOpen('', inner, '앱 개선 피드백 설문 이벤트');
}

/* 1초 인지 — 추천 동선을 한 줄 배너로: 1 입구 ➔ 2 추천 주차 ➔ 3 도보 */
function routeBannerHTML(v) {
  const mv = mven(v);
  const route = mv.route || {};
  const g = (mv.pins || []).find((p) => p.id === route.from);
  const l = (mv.pins || []).find((p) => p.id === route.to);
  if (!g || !l) return '';
  const s3 = String((((mv.steps || [])[2]) || {}).s || '');
  const wm = s3.match(/도보\s*\d+\s*분/);
  const wTxt = wm ? wm[0].replace(/\s+/g, ' ') : '도보';
  /* 배너는 한 줄에 3단계가 다 들어가야 해서 글자를 짧게 씁니다(도착지 이름은 상단 제목에 있음) */
  return `<div class="routeBar" id="routeBar" role="group" aria-label="추천 동선 3단계">
    <button class="rb" type="button" data-act="pin" data-pin="${g.id}" aria-label="1단계 ${escH(g.name)} 선택">
      <i class="rbN">1</i><b>${escH(g.label)}</b><em>진입</em>
    </button>
    <span class="rbAr" aria-hidden="true"></span>
    <button class="rb" type="button" data-act="pin" data-pin="${l.id}" aria-label="2단계 ${escH(l.name)} 선택">
      <i class="rbN">2</i><b>${escH(l.label)}</b><em>추천</em>
    </button>
    <span class="rbAr" aria-hidden="true"></span>
    <button class="rb" type="button" data-act="pin" data-pin="" aria-label="3단계 ${escH(mv.core.label)} ${escH(wTxt)}">
      <i class="rbN">3</i><b>${escH(wTxt)}</b>
    </button>
  </div>`;
}

/* 하단 카드: 접힌 한 줄(요약) + 펼친 상세. 지도는 그대로 화면을 다 쓰고 카드만 겹쳐 뜨는 구조입니다. */
function cardSlimHTML(v, pin) {
  const mv = mven(v);
  const rec = (mv.route || {}).to;
  const st = statusNow(v, state.date);
  const price = (mv.price || {}).main || v.fee;
  let tag = '', name = '', meta = '';
  if (pin && pin.kind === 'alt') {
    const a = pin.data;
    const w = walkMin(v, a);
    const seat = altSeatHTML(a);
    tag = '<span class="pcTag alt">우회</span>';
    name = a.name;
    meta = `${a.fee.split('·')[0].trim()} · ${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'} · ${seat.text}`;
  } else if (pin && pin.kind === 'pin' && pin.data.kind === 'gate') {
    tag = '<span class="pcTag gate">입구</span>';
    name = pin.data.name;
    meta = pin.data.note;
  } else {
    const p = (pin && pin.data && pin.data.kind === 'lot') ? pin.data
      : ((mv.pins || []).find((x) => x.id === rec) || (mv.pins || [])[0]);
    if (!p) return '';
    tag = p.id === rec ? '<span class="pcTag rec">추천</span>' : '<span class="pcTag lot">주차장</span>';
    name = p.name;
    meta = `${price} · ${st.blocked ? '주차 불가' : st.level.label + ' ' + st.pct + '%' + (st.live ? '' : ' (예측)')}${p.cap ? ' · 총 ' + p.cap.toLocaleString() + '대' : ''}`;
  }
  return `<button class="pcSlim" type="button" data-act="cardtoggle" aria-expanded="${state.mapCardOpen ? 'true' : 'false'}" aria-label="${escH(name)} 상세 ${state.mapCardOpen ? '접기' : '펼치기'}">
    <span class="sTop">${tag}<b>${escH(name)}</b></span>
    <span class="sMeta">${escH(meta)}</span>
    <i class="sChev" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6 15l6-6 6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></i>
  </button>`;
}
function cardHTML(v) {
  const pin = currentPin(v);
  return `${cardSlimHTML(v, pin)}<div class="pcBody">${pinCardHTML(v, pin)}</div>`;
}

function mapPageHTML(v) {
  const mv = mven(v);
  return `
  <div class="mapPage">
    <div class="mapTop mapFloat${state.mapTools ? '' : ' toolsOff'}">
      <div class="mfBar">
        <button class="mfBtn mfClose" type="button" data-act="mapclose" aria-label="지도 닫기">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>
        </button>
        <button class="mfTitle" type="button" data-act="drawer" aria-label="거점 바꾸기 — 지역·종류 메뉴 열기">
          <b>${escH(v.name)}</b><span>주차장 지도</span>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        </button>
        ${favStarBtn(v.id, 'mfBtn mfStar', v.name)}
        <button class="mfBtn" type="button" data-act="infosheet" aria-label="주차각 정보와 데이터 출처">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.9"/><circle cx="12" cy="8" r="1.2" fill="currentColor"/><path d="M12 11.2v5.6" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>
        </button>
      </div>
      <div class="mfTools">
        <div class="filters">
          ${[['all', '전체'], ['lot', '주차장'], ['gate', '입구'], ['alt', '우회']].map(([k, t]) =>
            `<button class="filter ${state.mapFilter === k ? 'on' : ''}" type="button" data-act="filter" data-f="${k}" aria-pressed="${state.mapFilter === k}">${t}</button>`).join('')}
          <button class="filter mfFold" type="button" data-act="mapfold" aria-label="상단 메뉴를 접고 지도만 크게 보기">지도만</button>
        </div>
        ${routeBannerHTML(v)}
      </div>
      <button class="mfReopen" type="button" data-act="mapfold" aria-label="상단 메뉴 펼치기">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>메뉴
      </button>
    </div>

    <div class="mapStage tall" id="mapStage" data-map-h="430">
      ${mapWidget(mv, { H: 430, active: state.mapPin, filter: state.mapFilter, wpx: stageWpx(), z: state.zoom, cx: state.mx, cy: state.my, aspect: state.aspect, safeTop: mapTopPx(), safeBottom: mapPinPx() })}
      <div class="zoomPct" id="zoomPct">100%</div>
      <div class="mapHint" id="mapHint">두 손가락으로 확대 · 끌어서 이동</div>
      <div class="legendBar" aria-hidden="true">
        <span><i class="lgDot" style="background:#16C47F"></i>여유</span>
        <span><i class="lgDot" style="background:#FFB020"></i>혼잡</span>
        <span><i class="lgDot" style="background:#FF4D4F"></i>만차</span>
        <span><i class="lgDash"></i>우회</span>
        <span><i class="lgRoute"></i>추천 동선</span>
        <span class="attr">${KM.available() ? '© Kakao' : '© OpenStreetMap'}</span>
      </div>
      <div class="zoomCtl">
        <button type="button" data-act="zoom" data-z="in" aria-label="지도 확대">＋</button>
        <button type="button" data-act="zoom" data-z="out" aria-label="지도 축소">−</button>
        <button type="button" data-act="zoom" data-z="reset" aria-label="지도 원래대로">⌖</button>
      </div>
      <div class="mapAttr"></div>
    </div>

    <div class="pinCard${state.mapCardOpen ? ' open' : ''}" id="pinCard">${cardHTML(v)}</div>
  </div>`;
}

function currentPin(v) {
  if (!state.mapPin) return null;
  if (state.mapPin.startsWith('alt')) {
    const i = Number(state.mapPin.slice(3));
    return (v.alts || [])[i] ? { kind: 'alt', i, data: v.alts[i] } : null;
  }
  const p = (mven(v).pins || []).find((x) => x.id === state.mapPin);
  return p ? { kind: 'pin', data: p } : null;
}

function pinCardHTML(v, pin) {
  const mv = mven(v);
  const rec = (mv.route || {}).to;
  if (!pin) {
    const p = (mv.pins || []).find((x) => x.id === rec) || (mv.pins || [])[0];
    return p ? pinBodyHTML(v, p, true) : '<p class="evNone">이 거점은 등록된 주차장 핀이 없습니다.</p>';
  }
  if (pin.kind === 'alt') {
    const a = pin.data;
    const w = walkMin(v, a);
    const seat = altSeatHTML(a);
    const shared = !!(state.deepLink && state.deepLink.lotId === 'alt' + pin.i);
    return `<div class="pcHead">
        <span class="pcTag alt">우회</span>${shared ? '<span class="pcTag shared">공유</span>' : ''}<b>${a.name}</b>
        <button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>
      </div>
      <div class="pc4">
        <div><span>금액</span><b>${a.fee.split('·')[0].trim()}</b></div>
        <div><span>거리</span><b>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</b></div>
        <div><span>${seat.label}</span><b style="color:${seat.color}">${seat.text}</b></div>
        <div><span>운영</span><b>${a.hours.split('·')[0].trim()}</b></div>
      </div>
      <p class="pcNote">${a.why}${seat.live ? '' : ' · ' + (seat.sub || '평시 추정') + '(실시간 미연결)'}</p>
      <div class="pcAct">
        <button class="cta" type="button" data-act="alt" data-i="${pin.i}">상세 보기</button>
      </div>
      ${navButtons(a.name, a.lat, a.lng, { mini: true })}`;
  }
  return pinBodyHTML(v, pin.data, false);
}

function pinBodyHTML(v, p, isDefault) {
  const mv = mven(v);
  const rec = (mv.route || {}).to;
  const st = statusNow(v, state.date);
  const s = seatsOf(v, state.date);
  const isRec = p.id === rec;
  const navName = `${v.name} ${p.label}`;
  const mvSteps = (mv.steps || []);

  if (p.kind === 'gate') {
    const gateName = `${v.name} ${p.label} 입구`;
    return `<div class="pcHead">
        ${isDefault ? '<span class="pcTag rec">추천 진입</span>' : '<span class="pcTag gate">입구</span>'}<b>${p.name}</b>
        ${isDefault ? '' : '<button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>'}
      </div>
      <p class="pcNote">${p.note}</p>
      ${mvSteps.length ? `<div class="pcSteps"><b>${mvSteps[0].v}</b><span class="ar2">→</span><b>${mvSteps[1] ? mvSteps[1].v : ''}</b><span class="ar2">→</span><span>${mvSteps[2] ? mvSteps[2].s : ''}</span></div>` : ''}
      ${navButtons(gateName, p.lat, p.lng, { mini: true })}`;
  }

  const seatCell = st.live && isRec ? s.main : '실시간 미제공';
  const shared = !!(state.deepLink && state.deepLink.lotId === p.id);
  return `<div class="pcHead">
      ${isRec ? '<span class="pcTag rec">추천</span>' : '<span class="pcTag lot">주차장</span>'}${shared ? '<span class="pcTag shared">공유</span>' : ''}<b>${p.name}</b>
      <span class="pcCap">${p.cap ? '총 ' + p.cap.toLocaleString() + '대' : '규모 미공개'}</span>
      ${isDefault ? '' : '<button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>'}
    </div>
    <div class="pc4">
      <div><span>금액</span><b>${(mv.price || {}).main || v.fee}</b></div>
      <div><span>진입</span><b>${p.gate === p.label ? p.label + ' 진입' : p.gate + ' → ' + p.label}</b></div>
      <div><span>자리</span><b style="${st.live && isRec ? '' : 'font-size:11px;color:var(--ink3)'}">${seatCell}</b></div>
      <div><span>혼잡도</span><b>${st.blocked ? '불가' : st.level.label + ' · ' + st.pct + '%' + (st.live && isRec ? '' : ' <span class="estTag">(예측)</span>')}</b></div>
    </div>
    ${mvSteps.length ? `<div class="pcSteps"><b>${mvSteps[0].v}</b><span class="ar2">→</span><b>${mvSteps[1] ? mvSteps[1].v : ''}</b><span class="ar2">→</span><span>${mvSteps[2] ? mvSteps[2].s : ''}</span></div>` : ''}
    <p class="pcNote">${p.note}${st.live ? '' : ' · 빈자리는 실시간 미제공이라 혼잡도 예측으로만 보여드립니다.'}</p>
    ${navButtons(navName, p.lat, p.lng, { mini: true })}`;
}

/* ---------------------------------------------------- 지도 확대·이동·핀치 */
/* v6.1: 배율·중심은 오직 state(zoom·mx·my)에만 있습니다.
   - 화면은 viewBox만 즉시 바꿔 손가락을 따라오게 하고, SVG 재생성은
     제스처가 끝난 뒤 한 번만 합니다. (두 손가락을 떼도 배율이 초기화되지 않음)
   - 핀치 중 손가락 하나를 떼면 남은 손가락으로 팬이 이어집니다.
   - 제스처 직후의 합성 click·더블탭이 핀 선택/배율을 건드리지 않게 차단합니다. */
const MAPZ_MIN = 1, MAPZ_MAX = 3.5;

function mapHeight() {
  const stage = $('#mapStage');
  return Number(stage && stage.dataset.mapH) || 430;
}
/* 지도 위에 떠 있는 상단 컨트롤과 하단 핀 카드가 가리는 높이(px) — 라벨 배치가 이 자리를 비워 둡니다 */
function mapTopPx() {
  const t = document.querySelector('.mapTop');
  const h = t ? Math.round(t.getBoundingClientRect().height) : 0;
  return h > 20 ? h : 112;
}
function mapPinPx() {
  const c = $('#pinCard');
  const h = c ? Math.round(c.getBoundingClientRect().height) : 0;
  return (h > 20 ? h : 165) + 12;
}
function syncMapInsets() {
  const page = document.querySelector('.mapPage');
  if (!page) return;
  const top = page.querySelector('.mapTop');
  const card = $('#pinCard');
  page.style.setProperty('--topH', (top ? top.offsetHeight : 0) + 'px');
  page.style.setProperty('--pinH', (card ? card.offsetHeight : 0) + 'px');
}
/* 지도 SVG가 실제로 그려지는 화면 폭(px) — 라벨을 화면 크기로 유지하는 기준 */
function stageWpx() {
  const st = $('#mapStage');
  return (st && st.clientWidth) || (($('#view') || {}).clientWidth) || 390;
}
function viewWpx() {
  return (($('#view') || {}).clientWidth) || 390;
}
function stageAspect() {
  const st = $('#mapStage');
  if (!st) return state.aspect;
  return st.clientHeight > 40 ? st.clientWidth / st.clientHeight : state.aspect;
}
/* 거점·화면 비율로 추천 동선이 가운데 크게 보이는 기본 배율 */
function defaultViewNow() {
  const v = mven(venue());
  return mapDefaultView(v, mapHeight(), stageAspect() || state.aspect || (390 / 430));
}
function renderMapOnly() {
  const stage = $('#mapStage');
  if (!stage) return;
  const v = mven(venue());
  const opts = {
    H: mapHeight(), active: state.mapPin, filter: state.mapFilter, wpx: stageWpx(),
    z: state.zoom, cx: state.mx, cy: state.my, aspect: stageAspect() || state.aspect,
    safeTop: mapTopPx(), safeBottom: mapPinPx()
  };
  /* 카카오맵이 이미 떠 있으면 지도는 그대로 두고 핀·동선만 다시 그립니다 */
  if (!KM.update(stage, v, opts) && !stage.querySelector('[data-kmap]')) {
    stage.querySelectorAll(':scope > svg').forEach((s) => s.remove());
    stage.insertAdjacentHTML('afterbegin', mapWidget(v, opts));
    KM.mountAll(stage);
  }
  stage.dataset.rz = String(state.zoom);
  updateZoomBadge();
}
function updateZoomBadge() {
  const el = $('#zoomPct');
  if (!el) return;
  if (KM.live($('#mapStage'))) return;          /* 카카오맵이 배율 표기를 직접 갱신합니다 */
  const base = state.z0 && state.z0 > 0 ? state.z0 : 1;
  el.textContent = Math.round((state.zoom || 1) / base * 100) + '%';
}

function bindMapGestures() {
  const stage = $('#mapStage');
  if (!stage || stage.dataset.bound === '1') return;
  stage.dataset.bound = '1';

  const pts = new Map();          /* 지금 눌려 있는 손가락 */
  let mode = null;                /* 'pan' | 'pinch' */
  let g0 = null;                  /* 제스처 시작 기준값 */
  let moved = false;
  let multiAt = 0;                /* 마지막 멀티터치 시각 */
  let lastTap = 0;

  const svgNow = () => stage.querySelector(':scope > svg');
  /* 카카오 타일이 실제로 그려진 뒤에는 한 손가락 드래그·핀치를 카카오맵이 가져야 합니다.
     우리 핸들러가 pointer 를 붙잡으면(setPointerCapture) 지도가 손가락을 따라오지 않습니다. */
  const kmLive = () => {
    const k = stage.querySelector('.kmap');
    if (!k) return false;
    if (k.dataset.live === '1') return true;
    const c = k.querySelector('.kmapCanvas');
    return !!(c && c.querySelector('img'));
  };
  const box = () => stage.getBoundingClientRect();
  const worldW = () => { const s = svgNow(); return (s && Number(s.dataset.ww)) || MAPW; };
  const worldH = () => { const s = svgNow(); return (s && Number(s.dataset.wh)) || mapHeight(); };
  const scaleAt = (zz) => {
    const r = box();
    return Math.max(r.width / (worldW() / zz), r.height / (worldH() / zz));
  };
  const centre = () => ({
    x: state.mx == null ? MAPW / 2 : state.mx,
    y: state.my == null ? mapHeight() / 2 : state.my
  });

  /* state 값을 viewBox에 그대로 반영 (SVG를 다시 만들지 않음) */
  const paint = () => {
    const svg = svgNow();
    if (!svg) return;
    const zz = clamp(state.zoom || 1, MAPZ_MIN, MAPZ_MAX);
    const vw = worldW() / zz, vh = worldH() / zz;
    const cx = clampCenter(state.mx == null ? MAPW / 2 : state.mx, vw, MAPW);
    const cy = clampCenter(state.my == null ? mapHeight() / 2 : state.my, vh, mapHeight());
    state.zoom = zz; state.mx = cx; state.my = cy;
    svg.setAttribute('viewBox',
      `${(cx - vw / 2).toFixed(2)} ${(cy - vh / 2).toFixed(2)} ${vw.toFixed(2)} ${vh.toFixed(2)}`);
    updateZoomBadge();
  };

  const startPan = (p) => {
    const c = centre();
    mode = 'pan';
    g0 = { x: p.x, y: p.y, z: state.zoom, cx: c.x, cy: c.y, sc: scaleAt(state.zoom) };
  };
  const startPinch = () => {
    const [a, b] = [...pts.values()];
    const r = box();
    const sc = scaleAt(state.zoom);
    const c = centre();
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    g0 = {
      d: Math.hypot(a.x - b.x, a.y - b.y) || 1, z: state.zoom,
      /* 두 손가락 중간점이 가리키는 월드 좌표 — 확대해도 그 점이 손가락 아래에 머뭅니다 */
      wx: c.x + (mx - (r.left + r.width / 2)) / sc,
      wy: c.y + (my - (r.top + r.height / 2)) / sc
    };
    mode = 'pinch'; moved = true; multiAt = Date.now();
    pts.forEach((_, id) => { try { stage.setPointerCapture(id); } catch (err) { /* noop */ } });
  };

  stage.addEventListener('pointerdown', (e) => {
    if (e.target.closest && e.target.closest('.zoomCtl')) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    if (kmLive()) return;          /* 카카오맵이 살아 있으면 이동·확대는 카카오맵 몫 */
    if (!svgNow()) return;
    /* 포인터 캡처는 '끌기'가 시작된 뒤에만 겁니다.
       (탭 즉시 캡처하면 지도 안의 버튼(지도 밖 칩 등)에 click이 닿지 않습니다) */
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    stage.classList.add('grabbing');
    if (pts.size === 1) startPan(e);
    else if (pts.size === 2) startPinch();
  });

  stage.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId) || !mode || !g0) return;
    if (kmLive()) { pts.clear(); mode = null; g0 = null; stage.classList.remove('grabbing'); return; }
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const r = box();
    if (mode === 'pan') {
      const dx = e.clientX - g0.x, dy = e.clientY - g0.y;
      if (!moved && Math.hypot(dx, dy) > 4) {
        moved = true;
        try { stage.setPointerCapture(e.pointerId); } catch (err) { /* noop */ }
      }
      if (!moved) return;
      state.zoom = g0.z;
      state.mx = g0.cx - dx / g0.sc;
      state.my = g0.cy - dy / g0.sc;
      paint();
      return;
    }
    const [a, b] = [...pts.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
    const zz = clamp(g0.z * (d / g0.d), MAPZ_MIN, MAPZ_MAX);
    const sc = scaleAt(zz);
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    state.zoom = zz;
    state.mx = g0.wx - (mx - (r.left + r.width / 2)) / sc;
    state.my = g0.wy - (my - (r.top + r.height / 2)) / sc;
    paint();
  });

  const finish = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    try { stage.releasePointerCapture(e.pointerId); } catch (err) { /* noop */ }
    if (pts.size >= 2) return;

    if (pts.size === 1) {
      /* 핀치 → 한 손가락: 남은 손가락으로 계속 끌 수 있게 팬으로 전환 */
      const p = [...pts.values()][0];
      multiAt = Date.now();
      startPan(p);
      moved = true;
      return;
    }

    /* 손가락을 모두 뗐습니다 — 배율은 state에 있으므로 여기서 되돌리지 않습니다 */
    const wasMulti = mode === 'pinch' || Date.now() - multiAt < 450;
    const wasMoved = moved || wasMulti;
    const px = e.clientX, py = e.clientY;
    mode = null; g0 = null; moved = false;
    stage.classList.remove('grabbing');
    stage.dataset.tapped = String(Date.now());
    if (Math.abs((state.zoom || 1) - Number(stage.dataset.rz || 0)) > 0.01) renderMapOnly();
    if (wasMoved) { lastTap = 0; return; }

    /* 단순 탭 — 핀 선택 / 두 번 탭 확대 */
    const now = Date.now();
    const hit = document.elementFromPoint(px, py);
    const pinEl = hit && hit.closest ? hit.closest('.mp[data-pin]') : null;
    if (pinEl && pinEl.dataset.pin) { lastTap = 0; selectPin(pinEl.dataset.pin); return; }
    if (now - lastTap < 320) {
      lastTap = 0;
      const base = state.z0 || 1;
      state.zoom = state.zoom > base + 0.2 ? base : Math.min(MAPZ_MAX, base * 1.7);
      renderMapOnly();
      return;
    }
    lastTap = now;
  };
  stage.addEventListener('pointerup', finish);
  stage.addEventListener('pointercancel', finish);
  stage.addEventListener('lostpointercapture', (e) => { if (pts.has(e.pointerId)) finish(e); });
  stage.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') finish(e); });
  stage.addEventListener('dblclick', (e) => e.preventDefault());

  setTimeout(() => {
    const h = $('#mapHint');
    if (h) { h.classList.add('show'); setTimeout(() => h.classList.remove('show'), 2600); }
  }, 300);
}

/* ====================================================== 지도 한 손가락 드래그(SVG)
   지도 페이지는 bindMapGestures 가 정밀하게 다룹니다. 그 밖의 작은 지도(홈 미리보기·
   상세 300px·우회 상세)에서도 폴백 SVG 를 손가락으로 끌 수 있게 viewBox 만 직접 옮깁니다.
   (미니앱처럼 카카오 SDK 가 막히는 화면에서는 이 길밖에 없습니다) */
function bindSvgPan(stage) {
  if (!stage || stage.dataset.panbound === '1') return;
  stage.dataset.panbound = '1';
  const svgNow2 = () => stage.querySelector(':scope > svg');
  const ptrs = new Map();
  let drag = null;          /* {id, x0, y0, vb, moved} */
  let pinch = null;         /* {d, vb} */
  const vbOf = (s) => {
    const b = String(s.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number);
    return b.length === 4 && b.every((n) => isFinite(n)) ? { x: b[0], y: b[1], w: b[2], h: b[3] } : null;
  };
  stage.addEventListener('pointerdown', (e) => {
    if (state.route === 'map') return;                    /* 지도 페이지 전용 핸들러가 있음 */
    if (e.target.closest && e.target.closest('.zoomCtl')) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    const s = svgNow2();
    if (!s) return;
    const vb = vbOf(s);
    if (!vb) return;
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size === 1) {
      drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, vb, moved: false };
      pinch = null;
    } else if (ptrs.size === 2) {
      const [a, b] = [...ptrs.values()];
      pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, vb };
      drag = null;
    }
  });
  stage.addEventListener('pointermove', (e) => {
    if (state.route === 'map' || !ptrs.has(e.pointerId)) return;
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const s = svgNow2();
    if (!s) return;
    if (pinch && ptrs.size >= 2) {
      const [a, b] = [...ptrs.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
      const k = clamp(pinch.d / d, 0.4, 2.6);
      const w = clamp(pinch.vb.w * k, 80, (Number(s.dataset.ww) || 1200) * 1.2);
      const h = w * (pinch.vb.h / pinch.vb.w);
      const cx = pinch.vb.x + pinch.vb.w / 2, cy = pinch.vb.y + pinch.vb.h / 2;
      s.setAttribute('viewBox', `${(cx - w / 2).toFixed(2)} ${(cy - h / 2).toFixed(2)} ${w.toFixed(2)} ${h.toFixed(2)}`);
      e.preventDefault();
      return;
    }
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x0, dy = e.clientY - drag.y0;
    if (!drag.moved && Math.hypot(dx, dy) > 4) {
      drag.moved = true;
      stage.classList.add('grabbing');
      try { stage.setPointerCapture(e.pointerId); } catch (err) { /* noop */ }
    }
    if (!drag.moved) return;
    const k = drag.vb.w / (s.clientWidth || stage.clientWidth || 360);
    s.setAttribute('viewBox', `${(drag.vb.x - dx * k).toFixed(2)} ${(drag.vb.y - dy * k).toFixed(2)} ${drag.vb.w.toFixed(2)} ${drag.vb.h.toFixed(2)}`);
    e.preventDefault();
  });
  const end = (e) => {
    const wasMoved = (drag && drag.moved) || !!pinch;
    ptrs.delete(e.pointerId);
    if (ptrs.size === 0) { drag = null; pinch = null; stage.classList.remove('grabbing'); }
    else { pinch = null; drag = null; }
    if (wasMoved) {
      /* 끌고 난 뒤의 클릭이 미리보기 버튼(지도로 보기)을 잘못 열지 않게 한 번만 막습니다 */
      const stop = (ev) => { ev.stopPropagation(); ev.preventDefault(); };
      stage.addEventListener('click', stop, { capture: true, once: true });
      setTimeout(() => stage.removeEventListener('click', stop, { capture: true }), 350);
    }
  };
  stage.addEventListener('pointerup', end);
  stage.addEventListener('pointercancel', end);
}

function zoomAction(kind) {
  if (KM.zoom(kind, $('#mapStage'))) return;     /* 카카오맵: 네이티브 레벨·바운즈로 처리 */
  if (kind === 'reset') {
    const dv = defaultViewNow();
    state.z0 = dv.z; state.zoom = dv.z; state.mx = dv.cx; state.my = dv.cy;
  } else if (kind === 'all') {
    state.zoom = MAPZ_MIN; state.mx = null; state.my = null;
  } else if (kind === 'in') {
    state.zoom = Math.min(MAPZ_MAX, (state.zoom || 1) * 1.5);
  } else {
    state.zoom = Math.max(MAPZ_MIN, (state.zoom || 1) / 1.5);
    if (state.zoom <= MAPZ_MIN + 0.001) { state.mx = null; state.my = null; }
  }
  renderMapOnly();
}

/* ------------------------------------------------------------- 우회 주차장 */
/* v6.0: 실시간 근거 없는 빈자리 퍼센트 계산은 없앴습니다.
   미연결 주차장은 altSeatHTML() 이 '실시간 미제공 · 평시 추정'만 돌려줍니다. */

/* 거점 주변 공영주차장 (공공데이터포털 전국주차장정보 표준데이터 + 서울 실시간 매칭) */
function pubList(v) {
  const raw = (state.pubAlts && state.pubAlts[v.id]) || [];
  if (!raw.length) return [];
  const names = (v.alts || []).map((a) => normTitle(a.name)).filter(Boolean);
  return raw.filter((p) => {
    const n = normTitle(p.name);
    if (!n) return false;
    return !names.some((x) => x.includes(n) || n.includes(x));
  });
}

/* 서울 열린데이터광장 실시간 대수 → 거점별 매칭 (이름·주소 키워드) */
const SEOUL_MATCH = {
  olpark: ['올림픽공원', '방이동', '오륜동'],
  jamsil: ['잠실'],
  coex: ['코엑스', '삼성동'],
  sac: ['예술의전당', '서초동'],
  yeouido: ['여의도'],
  gocheok: ['고척'],
  seoulgrand: ['서울대공원', '과천'],
  bexco: []
};

function seoulLiveRows(v) {
  const s = state.seoul;
  if (!s || s.status !== 'on' || !Array.isArray(s.rows)) return [];
  const keys = SEOUL_MATCH[v.id] || [];
  if (!keys.length) return [];
  return s.rows
    .filter((r) => r && r.name && r.total != null && r.free != null)
    .filter((r) => {
      const t = `${r.name} ${r.addr || ''}`;
      return keys.some((k) => t.includes(k));
    })
    .sort((a, b) => b.free - a.free)
    .slice(0, 5);
}

function seoulUpdatedLabel(rows) {
  const up = rows.map((r) => r.updated).filter(Boolean).sort().pop() || '';
  return up ? `${up.slice(5, 10)} ${up.slice(11, 16)}` : '';
}

function seoulLiveHTML(v) {
  const rows = seoulLiveRows(v);
  if (!rows.length) return '';
  const upd = seoulUpdatedLabel(rows);
  const viaNote = '';
  return `<div class="seoulLive">
    <div class="slHead"><b>서울 실시간 주차대수 ${rows.length}곳</b><span>${upd ? upd + ' 갱신 · ' : ''}서울 열린데이터광장${viaNote}</span></div>
    <div class="slList">${rows.map((r) => {
      const pct = r.pct != null ? r.pct : Math.round((r.occupied / r.total) * 100);
      const lv = pct <= 60 ? LEVELS[0] : pct <= 80 ? LEVELS[1] : pct <= 92 ? LEVELS[2] : LEVELS[3];
      const col = lv.color === 'var(--green)' ? '#0E9C68' : lv.color;
      return `<div class="slRow">
        <span class="slName">${escH(r.name)}</span>
        <span class="slFree" style="color:${col}"><i>빈자리</i> ${r.free.toLocaleString()}대</span>
        <span class="slBar"><i style="width:${clamp(pct, 0, 100)}%;--c:${lv.color}"></i></span>
        <span class="slCap">/ 전체 ${r.total.toLocaleString()}대</span>
      </div>`;
    }).join('')}</div>
    <p class="slNote">서울시 공영주차장 연계 데이터에서 이름·주소가 맞는 곳만 골랐어요 · 빈자리는 실시간 값</p>
  </div>`;
}

function pubAltsHTML(v) {
  const pubs = pubList(v);
  if (!pubs.length) return '';
  const seoulOn = state.seoul && state.seoul.status === 'on';
  const seoulSt2 = (state.seoul && state.seoul.status) || 'loading';
  const seoulNote = seoulOn ? '서울 실시간 주차대수 연결'
    : seoulSt2 === 'blocked' ? '실시간 대수 미연결 · 자리는 평시 추정만'
    : seoulSt2 === 'error' ? '실시간 대수 일시 오류 · 자리는 평시 추정만'
    : '실시간 대수 확인 중 · 자리는 평시 추정만';
  return `<div class="pubHead"><b>주변 공영주차장 ${pubs.length}곳</b><span>공공데이터포털 전국주차장정보 표준데이터 · ${seoulNote}</span></div>
  ${pubs.map((a) => {
    const w = walkMin(v, a);
    const seat = altSeatHTML(a);
    const feeShort = String(a.fee || '').split('·')[0].trim() || '유료';
    const hp = hoursParts(a.hours);
    return `<article class="altCard pubCard">
      <div class="altTop">
        <span class="rank">P</span>
        <span class="altName">${escH(a.name)}</span>
        <span class="altWalk">${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span>
      </div>
      <div class="alt4">
        <div><span>금액</span><b>${escH(feeShort)}</b></div>
        <div><span>총 대수</span><b>${a.cap ? a.cap.toLocaleString() + '대' : '미공개'}</b></div>
        <div><span>${seat.label}</span><b style="color:${seat.color}">${seat.text}</b></div>
        <div><span>운영</span><b title="${escH(a.hours || '')}">${escH(hp.main)}</b></div>
      </div>
      ${hp.rest ? `<p class="altHours">${escH(hp.rest)}</p>` : ''}
      ${seat.live
        ? `<div class="altBarWrap"><span class="altBar"><i style="width:${seat.pct}%;--c:${toneColor(seat.tone)}"></i></span><em>공영 · 서울 실시간</em></div>`
        : `<div class="altBarWrap"><span class="altEst">${seat.sub || '평시 추정'} · 실시간 미연결</span><em>공영 · 공공데이터</em></div>`}
      ${navButtons(a.name, a.lat, a.lng, { mini: true })}
    </article>`;
  }).join('')}`;
}

function altsHTML(v) {
  const alts = v.alts || [];
  const cafes = v.cafes || [];
  const isAlt = state.altTab !== 'cafe';
  const pubs = pubList(v);
  const chips = filteredVenues();
  return `
  <div class="altsHead">
    <div class="rail mini" role="group" aria-label="거점 선택" style="margin:0 -16px; padding:2px 16px 6px">
      ${chips.map((x) => {
        const a = assetOf(x.id);
        const on = x.id === v.id;
        return `<button class="mchip ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}" aria-pressed="${on}">
          <span class="mth"><img src="${a.thumb}" alt="" onerror="this.remove()" /></span>${shortOf(x)}</button>`;
      }).join('')}
    </div>
    <div class="segTabs" role="tablist" aria-label="우회 주차장과 주변 카페 전환">
      <button class="segT ${isAlt ? 'on' : ''}" type="button" role="tab" aria-selected="${isAlt}"
        data-act="alttab" data-t="alts">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 21V5h6.5a4.2 4.2 0 0 1 0 8.4H7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <span>우회 주차장</span><i class="segN">${alts.length + pubs.length}</i>
      </button>
      <button class="segT ${!isAlt ? 'on' : ''}" type="button" role="tab" aria-selected="${!isAlt}"
        data-act="alttab" data-t="cafe">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h12v6.5A3.5 3.5 0 0 1 12.5 18h-5A3.5 3.5 0 0 1 4 14.5V8Z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M16 9h1.6a2.4 2.4 0 0 1 0 4.8H16" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M4 21h13" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>
        <span>주변 카페</span><i class="segN">${cafes.length}</i>
      </button>
    </div>
    <p class="altsLine">${v.name} · ${md(state.date)} ${dayOf(state.date)}요일 기준</p>
  </div>

  ${isAlt ? seoulLiveHTML(v) : ''}
  ${isAlt ? ((alts.length || pubs.length) ? (alts.length ? alts.map((a, i) => {
    const w = walkMin(v, a);
    const seat = altSeatHTML(a);
    const fee = a.fee.replace(/\([^)]*\)/g, '').split('·')[0].trim();
    const hp = hoursParts(a.hours);
    return `<article class="altCard">
      <button class="altTop" type="button" data-act="alt" data-i="${i}" aria-label="${a.name} 상세 보기">
        <span class="rank">${i + 1}</span>
        <span class="altName">${a.name}</span>
        <span class="altWalk">${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span>
      </button>
      <div class="alt4">
        <div><span>금액</span><b>${fee}</b></div>
        <div><span>총 대수</span><b>${a.cap ? a.cap.toLocaleString() + '대' : '미공개'}</b></div>
        <div><span>${seat.label}</span><b style="color:${seat.color}">${seat.text}</b></div>
        <div><span>운영</span><b title="${escH(a.hours)}">${escH(hp.main)}</b></div>
      </div>
      ${hp.rest ? `<p class="altHours">${escH(hp.rest)}</p>` : ''}
      ${seat.live
        ? `<div class="altBarWrap"><span class="altBar"><i style="width:${seat.pct}%;--c:${toneColor(seat.tone)}"></i></span><em>${a.kind}</em></div>`
        : `<div class="altBarWrap"><span class="altEst">${seat.sub || '평시 추정'} · 실시간 미연결</span><em>${a.kind}</em></div>`}
      <div class="altAct2">
        <button class="cta ghost wide" type="button" data-act="alt" data-i="${i}">상세 동선·지도 보기</button>
      </div>
      ${navButtons(a.name, a.lat, a.lng, { mini: true })}
    </article>`;
  }).join('') : '') + pubAltsHTML(v) : `<div class="emptyBox">${v.altPending || '이 거점의 우회 주차장은 아직 확인하지 못했습니다.'}</div>`) : (cafes.length ? cafes.map((c) => {
    const w = walkMin(v, c);
    return `<article class="cafeCard">
      <div class="cafeTop"><b>${c.name}</b><span>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span></div>
      <p class="cafeAddr">${c.addr}</p>
      <p class="cafeNote">${c.note}</p>
      ${navButtons(c.name, c.lat, c.lng, { mini: true })}
    </article>`;
  }).join('') : '<div class="emptyBox">이 거점 주변 카페는 아직 확인하지 못했습니다.</div>')}


  <p class="footNote">서울 열린데이터광장 실시간 대수가 연결된 곳은 <b>빈자리 대수</b>로, 그 외는 <b>실시간 미제공 · 평시 추정</b>으로만 표기합니다(퍼센트 추정치를 띄우지 않습니다).</p>
  <p class="footNote">공영주차장 목록: 공공데이터포털 전국주차장정보 표준데이터(2026-12 조회) · 실시간 대수: 서울 열린데이터광장</p>
  <p class="footNote">출처: ${v.sources}</p>
  `;
}

function altDetailHTML(v, i) {
  const a = (v.alts || [])[i] || (v.alts || [])[0];
  if (!a) return '<div class="emptyBox">우회 주차장 정보가 없습니다.</div>';
  const w = walkMin(v, a);
  const seat = altSeatHTML(a);
  const mv = mven(v);
  return `
  <div class="subHero small" style="background:linear-gradient(140deg,#2F6BFF,#86D8FF)">
    <div class="heroTitle"><h1>${a.name}</h1><p>${a.kind} · ${a.addr}</p></div>
  </div>

  <section class="card mapBox">
    <div class="cardTop"><b>${v.name}에서 걷는 길</b><span>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span></div>
    <div class="mapStage short" data-map-h="300">${mapWidget(mv, { H: 300, active: 'alt' + i, filter: 'alt', walkTo: a, onlyAlt: i, aspect: 360 / 300 })}</div>
    <p class="mapNote">파란 점선이 도보 동선, 청록 영역이 거점 본체입니다. 핀 위치는 실제 좌표 기준이에요.</p>
  </section>

  <section class="big4Wrap">
    <div class="b4" data-kind="fee">
      <div class="b4h"><i class="n">①</i>금액</div>
      <div class="b4m">${a.fee.split('·')[0].trim()}</div>
      <p class="b4s">${a.fee.split('·').slice(1).join('·').trim() || '추가 요금 없음'}</p>
      <p class="b4n">${a.hours}</p>
    </div>
    <div class="b4" data-kind="path">
      <div class="b4h"><i class="n">②</i>위치 & 동선</div>
      <div class="b4m">${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</div>
      <p class="b4s">${v.anchor.label} 기준 직선 ${w.m}m</p>
      <p class="b4n">${a.addr}</p>
    </div>
    <div class="b4" data-kind="seat">
      <div class="b4h"><i class="n">③</i>자리</div>
      <div class="b4m" style="font-size:15px;color:var(--ink2)">${seat.text}</div>
      <p class="b4s">${a.cap ? '총 ' + a.cap.toLocaleString() + '대' : '규모 미공개'}${a.capEst ? ' (추정)' : ''}${seat.sub ? ' · ' + seat.sub : ''}</p>
    </div>
    <div class="b4" data-kind="busy">
      <div class="b4h"><i class="n">④</i>이럴 때 씀</div>
      <div class="b4m">${a.kind}</div>
      <p class="b4s">${v.name} 만차·통대관일</p>
    </div>
  </section>

  <section class="card">
    <div class="cardTop"><b>왜 여기인가</b><span>${a.name}</span></div>
    <p class="altWhy">${a.why}</p>
  </section>

  <section class="card">
    <div class="cardTop"><b>길안내</b><span>${a.addr}</span></div>
    ${navButtons(a.name, a.lat, a.lng)}
    <p class="b4n" style="margin-top:8px">세 내비 모두 <b>${a.name}</b> 좌표(주차장 입구)로 보냅니다.</p>
  </section>
  `;
}

/* ------------------------------------------------------------- 요금비교 */
/* 같은 공원(거점) 안 주차장은 같은 요금·같은 무료 시간을 씁니다.
   올림픽공원처럼 "공원 모든 문 공통 최초 10분 무료"인 곳은 P2·P3·P4·남3문 모두 같게 적용됩니다. */
function parkFreeMinutes(v) {
  if (v.freeMin != null) return v.freeMin;
  const mv = mven(v);
  if (mv.price && mv.price.freeMin != null) return mv.price.freeMin;
  const t = [mv.price?.main, mv.price?.sub, v.fee].filter(Boolean).join(' ');
  const m = t.match(/최초\s*(\d+)\s*분\s*무료/);
  return m ? Number(m[1]) : 0;
}

function lotOptions(v) {
  const mv = mven(v);
  const opts = [];
  const parkFee = [mv.price?.main, mv.price?.sub].filter(Boolean).join(' · ') || v.fee;
  const parkFree = parkFreeMinutes(v);
  const lots = (mv.pins || []).filter((p) => p.kind === 'lot');
  const recId = (mv.route || {}).to;
  lots.sort((a, b) => (b.id === recId) - (a.id === recId));
  const alts = v.alts || [];
  const used = new Set();
  const norm = (s) => normTitle(s);
  lots.forEach((p) => {
    const i = alts.findIndex((a, j) => !used.has(j) && a.inPark
      && (norm(a.name).includes(norm(p.label)) || norm(a.name).includes(norm(p.name))));
    if (i >= 0) used.add(i);
    opts.push({
      id: 'lot:' + p.id, type: 'official', name: p.name,
      short: /^P\d/.test(p.label) ? p.label : (p.gate && /문$/.test(p.gate) && p.gate.length <= 5 ? `${p.gate} ${p.label}` : p.label),
      fee: parkFee, freeMin: parkFree, cap: p.cap, inPark: true
    });
  });
  alts.forEach((a, i) => {
    if (used.has(i)) return;
    opts.push({
      id: 'alt:' + i, type: a.inPark ? 'samepark' : 'alt', name: a.name,
      short: a.name.replace(/\([^)]*\)/g, '').replace(/^올림픽공원\s*/, '').trim(),
      fee: a.fee, freeMin: a.inPark ? parkFree : (a.freeMin || 0), cap: a.cap, inPark: !!a.inPark
    });
  });
  return opts;
}

const isWeekendDate = (date) => ['saturday', 'sunday'].includes(dayType(date));
const LOT_TYPE = { official: '공식 주차', samepark: '같은 공원', alt: '우회 주차' };
const lotType = (o) => LOT_TYPE[o.type] || '공식 주차';

function feeOf(v, o, minutes) {
  const weekend = isWeekendDate(state.date);
  const r = parseFee(o.fee);
  const free = Math.max(r.free || 0, o.freeMin || 0);
  if (free > (r.free || 0)) { r.free = free; r.freeDeduct = true; }
  const mult = (v.weekendMult && weekend) ? v.weekendMult : 1;
  /* v6.6.10 — ≡ 메뉴 › 공영주차장 감면(일반·경차/저공해 50%·다자녀 50%) */
  const disc = discountPref();
  return { rule: r, won: Math.round(feeFor(r, minutes) * mult * (1 - disc.rate)), mult, free, disc };
}

/* 관람객 정액 할인권 — 공식 확인된 정액만 계산합니다(추측 금액 없음). */
function flatFee(v, o, minutes, flat) {
  const weekend = isWeekendDate(state.date);
  const base = (weekend && flat.weekendWon != null) ? flat.weekendWon : flat.won;
  const limit = flat.hours * 60;
  if (minutes <= limit) return { won: base, extra: 0, base, limit, weekend };
  const r = parseFee(o.fee);
  r.free = 0; r.freeDeduct = false; r.cap = null;
  const mult = (v.weekendMult && weekend) ? v.weekendMult : 1;
  const extra = Math.round(feeFor(r, minutes - limit) * mult);
  return { won: base + extra, extra, base, limit, weekend };
}

/* 요금비교 — 본 주차장 + 주변 우회 2~3곳을 같은 시간으로 한 표에서 비교합니다.
   요금은 운영기관 공개 문구(parseFee·feeFor)만 읽어 계산하고, 확인되지 않은 금액은 만들지 않습니다. */
function calcRows(v) {
  const mv = mven(v);
  const recId = (mv.route || {}).to;
  const lots = (mv.pins || []).filter((p) => p.kind === 'lot');
  const mainPin = lots.find((p) => p.id === recId) || lots[0] || null;
  const parkFee = [mv.price?.main, mv.price?.sub].filter(Boolean).join(' · ') || v.fee;
  const parkFree = parkFreeMinutes(v);
  const rows = [];
  if (mainPin) {
    rows.push({
      key: 'lot:' + mainPin.id, kind: 'main', pin: mainPin.id, altIdx: null, data: mainPin,
      name: mainPin.name, short: /^P\d/.test(mainPin.label) ? mainPin.label : mainPin.label,
      type: 'official', fee: parkFee, freeMin: parkFree, inPark: true, cap: mainPin.cap
    });
  }
  const alts = v.alts || [];
  const outer = alts.map((a, i) => ({ a, i })).filter((x) => !x.a.inPark);
  const inner = alts.map((a, i) => ({ a, i })).filter((x) => x.a.inPark);
  const push = (x, type) => rows.push({
    key: 'alt:' + x.i, kind: 'alt', altIdx: x.i, pin: 'alt' + x.i, data: x.a,
    name: x.a.name, short: x.a.name.replace(/\([^)]*\)/g, '').trim(),
    type, fee: x.a.fee, freeMin: x.a.freeMin || 0, inPark: !!x.a.inPark, cap: x.a.cap
  });
  outer.slice(0, 3).forEach((x) => push(x, 'alt'));
  if (outer.length < 2) inner.slice(0, 2 - outer.length).forEach((x) => push(x, 'samepark'));
  return rows;
}

function calcHTML(v) {
  const rows0 = calcRows(v);
  const minutes = Math.round(state.calcHours * 60);
  const disc = v.discount || null;
  const flatOn = !!(disc && disc.status === 'flat' && state.calcFlat !== 'none');
  const flat = flatOn ? disc.options.find((x) => x.key === state.calcFlat) : null;

  const rows = rows0.map((r) => {
    const f = feeOf(v, r, minutes);
    let won = f.won, rule = f.rule, free = f.free, isFlat = false, flatInfo = null;
    if (flat && r.kind === 'main') {
      flatInfo = flatFee(v, r, minutes, flat);
      won = flatInfo.won; isFlat = true;
    }
    return { ...r, won, rule, free, mult: f.mult, disc: f.disc, isFlat, flatInfo };
  });

  const byPrice = rows.slice().sort((a, b) => a.won - b.won);
  const mainRow = rows.find((r) => r.kind === 'main') || rows[0];
  const best = byPrice[0];
  const mainWon = mainRow ? mainRow.won : 0;
  const save = Math.max(0, mainWon - best.won);
  const hoursLabel = minutes < 60 ? minutes + '분' : (minutes % 60 === 0 ? (minutes / 60) + '시간' : Math.floor(minutes / 60) + '시간 ' + (minutes % 60) + '분');
  const quick = [1, 2, 3, 5];
  const wm = (r) => (r.kind === 'alt' && r.data ? walkMin(v, r.data) : null);
  /* 1행은 항상 본 주차장, 그 뒤는 '가까운 순 → 싼 순'.
     도보 15분짜리 우회가 최저가 1등으로 올라와 본 주차장을 밀어내지 않게 합니다. */
  const walkOf = (r) => { const w = wm(r); return w && w.min != null ? w.min : 999; };
  const others = rows.filter((r) => r !== mainRow).sort((a, b) => {
    const ma = walkOf(a), mb = walkOf(b);
    if (ma !== mb) return ma - mb;
    return a.won - b.won;
  });
  const view = mainRow ? [mainRow, ...others] : others;

  const conditionsOf = (r) => {
    const bits = [];
    const raw = String(r.rule.raw || '').trim();
    bits.push(raw);
    if (r.free && r.rule.freeDeduct && !/무료/.test(raw)) bits.push('최초 ' + r.free + '분 무료');
    if (r.isFlat && r.flatInfo) bits.push(r.flatInfo.extra ? '정액 초과 ' + fmtWon(r.flatInfo.extra) : '정액권 적용');
    if (r.mult > 1) bits.push('주말 1.5배');
    if (r.disc && r.disc.rate > 0) bits.push(r.disc.label + ' 적용');
    if (!r.isFlat && r.rule.cap != null && r.won >= r.rule.cap) bits.push('1일 상한 적용');
    return bits.filter(Boolean).join(' · ');
  };

  const flatRow = disc && disc.status === 'flat' ? `
    <div class="calcLabel" style="margin-top:14px">관람객 정액 할인권</div>
    <div class="flatRow">
      <button class="flatBtn ${!flatOn ? 'on' : ''}" type="button" data-act="calcflat" data-k="none">일반 시간제</button>
      ${disc.options.map((o) => `<button class="flatBtn ${flatOn && state.calcFlat === o.key ? 'on' : ''}" type="button" data-act="calcflat" data-k="${o.key}">${o.label} ${o.hours}시간 ${((isWeekendDate(state.date) && o.weekendWon != null) ? o.weekendWon : o.won).toLocaleString()}원</button>`).join('')}
    </div>
    <p class="calcHint">${disc.note}</p>` : `
    <div class="calcLabel" style="margin-top:14px">관람객 정액 할인권</div>
    <div class="flatNone"><b>${disc ? disc.title : '공연·매장 할인 별도 확인'}</b><span>${disc ? disc.note : '이 거점은 공식 정액권이 확인되지 않아 금액을 계산하지 않습니다. 현장 안내를 확인하세요.'}</span></div>`;

  return `
  <div class="calcTop">
    <div class="rail mini" role="group" aria-label="거점 선택" style="margin:0 -16px; padding:2px 16px 6px">
      ${filteredVenues().map((x) => {
        const on = x.id === v.id;
        return `<button class="mchip ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}" aria-pressed="${on}">
          <span class="mth"><img src="${assetOf(x.id).thumb}" alt="" onerror="this.remove()" /></span>${shortOf(x)}</button>`;
      }).join('')}
    </div>
  </div>

  <div class="calcCard">
    <div class="cardTop" style="margin-bottom:9px"><b>머무는 시간</b><span>${v.name} · ${md(state.date)} ${dayOf(state.date)}</span></div>
    <div class="timeRow">
      ${quick.map((h) => `<button class="tQuick ${minutes === h * 60 ? 'on' : ''}" type="button" data-act="calch" data-h="${h}">${h}시간</button>`).join('')}
      <div class="tStep">
        <button type="button" data-act="calcstep" data-d="-0.5" aria-label="30분 줄이기">−</button>
        <b>${hoursLabel}</b>
        <button type="button" data-act="calcstep" data-d="0.5" aria-label="30분 늘리기">＋</button>
      </div>
    </div>
    ${flatRow}
  </div>

  <div class="calcCard cmpCard">
    <div class="cardTop" style="margin-bottom:6px"><b>주차장별 요금 비교</b><span>${minutes < 60 ? minutes + '분' : hoursLabel} 기준 · ${rows.length}곳</span></div>
    <p class="cmpLead">${best ? (save > 0
      ? `본 주차장 <b>${fmtWon(mainWon)}</b> · 우회 최저 <b>${escH(best.short)}</b> ${fmtWon(best.won)}${walkOf(best) < 900 ? ` (도보 ${walkOf(best)}분)` : ''} → <b>${fmtWon(save)}</b> 절약`
      : `지금은 <b>본 주차장</b>이 가장 쌉니다 (${fmtWon(mainWon)})`) : '비교할 주차장이 없습니다.'}</p>
    <p class="calcHint">공영 감면: <b>${escH(discountPref().label)}</b>${discountPref().rate > 0 ? ' (50% 반영)' : ''} · ≡ 메뉴 › 앱 설정에서 바꿀 수 있어요</p>
    <div class="cmpList">
      ${view.map((r, i) => {
        const walk = wm(r);
        const isMain = r.kind === 'main';
        const isBest = r === best && !isMain;
        const far = walkOf(r) >= 12;
        const diff = r.won - mainWon;
        const act = r.kind === 'alt' ? `data-act="alt" data-i="${r.altIdx}"` : `data-act="calcpin" data-pin="${r.pin || ''}"`;
        return `<button class="cmpRow${isBest && !far ? ' best' : ''}${isMain ? ' main' : ''}" type="button" ${act}
          aria-label="${escH(r.name)} ${hoursLabel} ${fmtWon(r.won)}${isMain ? ' 본 주차장 기준' : ''}">
          <span class="cmRank${isMain ? ' main' : ''}">${isMain ? '기준' : i}</span>
          <span class="cmBody">
            <span class="cmTop"><b>${escH(r.short)}</b><i class="cmTag ${isMain ? 'main' : ''}">${isMain ? '본 주차장' : lotType(r)}</i></span>
            <span class="cmSub">${escH(conditionsOf(r))}</span>
            <span class="cmNote">${walk && walk.min != null ? '도보 ' + walk.min + '분 · ' : ''}${r.cap ? '총 ' + r.cap.toLocaleString() + '대' : '규모 미공개'}${!isMain ? ' · ' + escH(r.type === 'samepark' ? '같은 공원' : '주변 우회') : ''}</span>
          </span>
          <span class="cmRight">
            <b>${fmtWon(r.won)}</b>
            ${isMain ? '<em class="cmBase">기준</em>' : ''}
            ${isBest && !far ? '<em class="cmBadge">최저가</em>' : ''}
            ${isBest && far && save > 0 ? `<em class="cmSave">${fmtWon(save)} 절약</em>` : ''}
            ${!isMain && !isBest && diff < 0 ? `<em class="cmSave">${fmtWon(-diff)} 절약</em>` : ''}
            ${!isMain && diff > 0 ? `<em class="cmDiff">+${fmtWon(diff)}</em>` : ''}
          </span>
        </button>`;
      }).join('')}
    </div>
    <p class="b4n" style="margin-top:10px">행을 누르면 그 주차장의 지도·길안내로 넘어갑니다. 요금은 운영기관 공개 문구(무료 시간·1일 상한·주말 할증)만 읽어 계산하며, 확인되지 않은 금액은 만들지 않습니다.</p>
  </div>

  ${(mven(v).check || []).length ? `<div class="calcCard">
    <div class="cardTop" style="margin-bottom:8px"><b>출차 공략</b><span>${v.name}</span></div>
    <ul class="checkList">${mven(v).check.map((c) => `<li><span class="ck">✓</span><span>${c}</span></li>`).join('')}</ul>
  </div>` : ''}

  <p class="footNote">출처: ${v.sources}</p>
  `;
}

/* ------------------------------------------------------------------ 드로어 */
function renderDrawer() {
  const body = $('#drBody');
  if (!body) return;
  const regs = [{ id: 'all', name: '전체 지역' }].concat(REGIONS);
  const tys = [{ id: 'all', name: '전체 종류' }].concat(TYPES);
  const cntR = (id) => (id === 'all' ? VENUES.length : VENUES.filter((v) => regionsOf(v).includes(id)).length);
  const cntT = (id) => (id === 'all' ? VENUES.length : VENUES.filter((v) => typesOf(v).includes(id)).length);
  const list = filteredVenues();
  const favs = favList().map((id) => VENUES.find((x) => x.id === id)).filter(Boolean);
  const row = (x) => `<div class="drV${x.id === state.venId ? ' on' : ''}">
      <button class="drVmain" type="button" data-act="pickvenue" data-id="${x.id}" aria-label="${escH(x.name)} 열기">
        <span class="th"><img src="${assetOf(x.id).thumb}" alt="" onerror="this.remove()" /></span>
        <span class="vm"><b>${escH(x.name)}</b><span>${regionName(regionsOf(x)[0])} · ${typeLabels(x)}</span></span>
      </button>
      ${favStarBtn(x.id, 'drFav', x.name)}
    </div>`;
  body.innerHTML = `
    ${favs.length ? `<h3>★ 자주 가는 거점</h3>
    <div class="drVenues">${favs.map(row).join('')}</div>` : ''}
    <h3>지역</h3>
    ${regs.map((r) => `<button class="drItem ${state.region === r.id ? 'on' : ''}" type="button" data-act="region" data-r="${r.id}">
      <span class="di">${r.id === 'all' ? '◎' : '⌖'}</span>
      <span class="dt">${r.name}</span><span class="dc">${cntR(r.id)}곳</span></button>`).join('')}
    <h3>종류</h3>
    ${tys.map((t) => `<button class="drItem ${state.type === t.id ? 'on' : ''}" type="button" data-act="type" data-t="${t.id}">
      <span class="di">${({ all: '◇', arena: '▲', show: '♪', expo: '▦', shop: '▣', park: '❋' })[t.id]}</span>
      <span class="dt">${t.name}</span><span class="dc">${cntT(t.id)}곳</span></button>`).join('')}
    <h3>${regionName(state.region)} · ${typeName(state.type)} (${list.length})</h3>
    <div class="drVenues">
      ${list.map(row).join('') || '<p class="drNote">이 조합에 해당하는 거점이 없습니다. 지역이나 종류를 바꿔 보세요.</p>'}
    </div>
    <p class="drNote">거점 정보는 운영기관 공개 안내(2026-12) 기준입니다. KOPIS 공연목록·전국 공영주차장(표준데이터)·기상청 단기예보·관광공사 축제·서울 실시간 주차대수가 연동되어 있습니다. 서울 실시간은 연결된 주차장만 빈자리 대수로 보여 주고, 미연결은 '실시간 미제공'으로 표시합니다.</p>
    <div class="drLegal">
      <button type="button" data-act="legal" data-doc="privacy">개인정보처리방침</button>
      <span>·</span>
      <button type="button" data-act="legal" data-doc="terms">이용약관</button>
    </div>
  `;
}
function openDrawer() {
  const d = $('#drawer');
  if (!d) return;
  const was = !d.hidden;
  renderDrawer();
  d.hidden = false;
  syncDrawerBtns(true);
  if (was) historyReplaceOverlay('drawer', 'drawer');
  else historyPushOverlay('drawer', 'drawer');
}
/* [지역·종류 ▾]·지도 '거점 바꾸기' 버튼의 aria 상태를 드로어에 맞춥니다.
   (v6.6.10 — 상단 ≡ 는 더 이상 이 드로어를 열지 않습니다) */
function syncDrawerBtns(on) {
  $$('[data-act="drawer"]').forEach((b) => b.setAttribute('aria-expanded', String(!!on)));
}
function hideDrawerDom() {
  const d = $('#drawer');
  if (!d) return;
  d.hidden = true;
  syncDrawerBtns(false);
}
function closeDrawer() {
  const d = $('#drawer');
  if (!d || d.hidden) return;
  hideDrawerDom();
  historyPopOverlay('drawer');
}

/* ----------------------------------------------------------- ≡ 메뉴 시트 (v6.6.10)
   상단 ≡ 는 지역·종류 드로어와 역할을 나눕니다.
     · [지역·종류 ▾] · 지도 '거점 바꾸기' → openDrawer()  (어디로 갈까요? 지역·종류·거점)
     · ≡  → 이 메뉴: 앱 설정(화면 모드·알림·내비·출발지·도착 여유·공영 감면·초기화)
             + 안내·문의(Contact Us·약관·방침·출원번호·버전) */
function segHTML(kind, opts, current, label) {
  return `<div class="mSeg" role="group" aria-label="${escH(label)}">${opts.map((o) => {
    const on = String(o.key) === String(current);
    return `<button type="button" class="mSegBtn${on ? ' on' : ''}" data-mnact="${kind}" data-k="${o.key}" aria-pressed="${on}">${escH(o.label)}</button>`;
  }).join('')}</div>`;
}
function menuHTML() {
  const home = state.home || homeInfo();
  const favs = favList();
  const nave = navPref();
  const np = notifyPrefs();
  const disc = discountPref();
  const sw = (kind, on, label, sub) => `<div class="mSwiRow">
      <span class="mT"><b>${escH(label)}</b><em>${escH(sub)}</em></span>
      <button class="mSwitch${on ? ' on' : ''}" type="button" role="switch" aria-checked="${on}"
        data-mnact="notify" data-k="${kind}" data-on="${on ? '1' : '0'}"
        aria-label="${escH(label)} ${on ? '끄기' : '켜기'}"><i></i><span class="mSwT">${on ? '켜짐' : '꺼짐'}</span></button>
    </div>`;
  return `
    <h3>주차각 프로</h3>
    <button class="mRow proMenuRow" type="button" data-mnact="pro" aria-label="${escH(PRO_PLAN.name)} 사전예약 — ${escH(PRO_PLAN.benefit)}">
      <span class="mIco">🎁</span>
      <span class="mT"><b>${escH(PRO_PLAN.name)} 사전예약</b><em>${escH(PRO_PLAN.noPay)}</em></span>
      <span class="mAr">›</span>
    </button>
    <h3>앱 설정</h3>
    <button class="mRow" type="button" data-mnact="sethome" aria-label="출발지 등록하거나 바꾸기">
      <span class="mIco">🏠</span>
      <span class="mT"><b>출발지</b><em>${home ? '탭해서 바꾸기 · 기기에만 저장' : '등록하면 이동 시간·출발 시각이 자동으로 맞춰져요'}</em></span>
      <span class="mV">${escH(homeLabelText())}</span><span class="mAr">›</span>
    </button>
    <button class="mRow" type="button" data-mnact="favs" aria-label="자주 가는 거점 — 지역·종류 드로어 열기">
      <span class="mIco">★</span>
      <span class="mT"><b>자주 가는 거점</b><em>${favs.length ? '지역·종류 드로어에서 바로 열 수 있어요' : '거점 카드의 ★를 누르면 여기에 모여요'}</em></span>
      <span class="mV">${favs.length ? favs.length + '곳' : '없음'}</span><span class="mAr">›</span>
    </button>

    <div class="mBlock">
      <div class="mLabel"><b>자주 쓰는 내비 앱</b><em>${nave ? '길안내 버튼에 <b>기본</b>으로 표시됩니다' : '고르면 길안내 3버튼에 기본으로 표시됩니다'}</em></div>
      ${segHTML('navapp', NAV_OPTS, nave, '자주 쓰는 내비 앱')}
    </div>

    <div class="mBlock">
      <div class="mLabel"><b>화면 모드</b><em>지금: ${resolvedTheme() === 'dark' ? '밤' : '낮'} 버전 · 기기에 저장</em></div>
      ${segHTML('theme', THEME_OPTS, themeChoice(), '화면 모드')}
    </div>

    <div class="mBlock">
      <div class="mLabel"><b>푸시 알림</b><em>${escH(notifyEnvNote())}</em></div>
      ${sw('depart', np.depart, '출발 알림', '행사 전 출발 시각에 알려드려요')}
      ${sw('jam', np.jam, '만차·우회 알림', '입구가 막혀 우회로 바꿀 때 알려드려요')}
    </div>

    <div class="mBlock">
      <div class="mLabel"><b>행사 도착 여유시간</b><em>행사 시작 몇 분 전에 도착할지 · 출발 시각 계산에 반영</em></div>
      ${segHTML('buffer', BUFFER_OPTS, String(departBuffer()), '행사 도착 여유시간')}
    </div>

    <div class="mBlock">
      <div class="mLabel"><b>공영주차장 감면</b><em>${escH(disc.note)}</em></div>
      ${segHTML('discount', DISCOUNT_OPTS, disc.key, '공영주차장 감면')}
    </div>

    <button class="mRow quiet" type="button" data-mnact="reset" aria-label="저장 데이터 초기화">
      <span class="mIco">🧹</span>
      <span class="mT"><b>저장 데이터 초기화</b><em>즐겨찾기·출발지·설정을 이 기기에서 지웁니다</em></span>
      <span class="mAr">›</span>
    </button>

    <h3>안내·문의</h3>
    <div class="contactUs menuCu">
      <a class="cuLink" href="${CONTACT_MAILTO}" aria-label="주차각 문의 메일 보내기 — ${BIZ_EMAIL}">
        <span class="cuName">${CONTACT_LABEL}</span><span class="cuDot">·</span><span class="cuAddr">${BIZ_EMAIL}</span>
      </a>
      <button class="cuCopy" type="button" data-act="copyemail" aria-label="문의 메일 주소 복사">복사</button>
    </div>
    <div class="mLegal">
      <button type="button" data-mnact="legal" data-doc="terms">이용약관</button><span>·</span>
      <button type="button" data-mnact="legal" data-doc="privacy">개인정보처리방침</button>
    </div>
    <p class="ipNote mIp">${IP_LINE}</p>
    <p class="mVer">주차각 ${VERSION} · 회원가입 없이 이 기기에만 저장</p>
  `;
}
function renderMenu() {
  const w = $('#menuWrap');
  if (!w || w.hidden) return;
  const body = $('#menuBody');
  if (!body) return;
  const top = body.scrollTop;
  body.innerHTML = menuHTML();
  body.scrollTop = top;
}
let menuHideT = null;
function openMenu() {
  const w = $('#menuWrap');
  if (!w) return;
  if (menuHideT) { clearTimeout(menuHideT); menuHideT = null; }
  const was = !w.hidden && !w.classList.contains('closing');   /* 닫힘 중 다시 열면 새 오버레이로 */
  const body = $('#menuBody');
  if (body) { body.innerHTML = menuHTML(); body.scrollTop = 0; }
  w.classList.remove('closing');
  w.hidden = false;
  document.body.style.overflow = 'hidden';
  const b = $('#menuBtn');
  if (b) b.setAttribute('aria-expanded', 'true');
  if (was) historyReplaceOverlay('menu', 'menu');
  else historyPushOverlay('menu', 'menu');
}
function hideMenuDom() {
  const w = $('#menuWrap');
  if (!w || w.hidden) return;
  const b = $('#menuBtn');
  if (b) b.setAttribute('aria-expanded', 'false');
  if ($('#sheetWrap').hidden && $('#drawer').hidden && !$('#modalWrap')) document.body.style.overflow = '';
  if (prefersReduced() || w.classList.contains('closing')) { w.hidden = true; w.classList.remove('closing'); return; }
  w.classList.add('closing');
  clearTimeout(menuHideT);
  menuHideT = setTimeout(() => {
    if (w.classList.contains('closing')) { w.hidden = true; w.classList.remove('closing'); }
    menuHideT = null;
    releaseBodyScroll();
  }, 190);
}
function closeMenu() {
  const w = $('#menuWrap');
  if (!w || w.hidden) return;
  hideMenuDom();
  historyPopOverlay('menu');
}

/* 저장 데이터 초기화 — 지우는 범위를 먼저 보여 주고, 확인 뒤에 한 번에 지웁니다. */
const RESET_LABELS = '즐겨찾기 · 출발지 · 알림 예약 · 오늘의 우회 전환 · 화면 모드 · 내비 기본값 · 도착 여유 · 공영 감면 · 프로 사전예약 의향 · 피드백 이벤트 배너 숨김';
function resetKeys() {
  return [FAV_KEY, HOME_KEY, ALARM_KEY, PROMO_KEY, NAV_GUIDE_SKIP_KEY, NAV_AWAY_KEY, LAST_NAV_KEY,
    DETOUR_KEY, BLOCKED_KEY, ANON_KEY, CONTROL_KEY, THEME_KEY, NOTIFY_KEY, NAV_PREF_KEY, BUFFER_KEY, DISCOUNT_KEY, PRO_KEY, REVIEW_BANNER_KEY];
}
function openResetConfirm() {
  modalOpen('exitModal', `
    <div class="mdHead"><span class="mdTag">초기화</span><h2>저장 데이터를 지울까요?</h2></div>
    <p class="mdLead">이 기기에 저장된 <b>${RESET_LABELS}</b> 값을 지웁니다. 되돌릴 수 없고, 서버에는 아무것도 없습니다.</p>
    <div class="ngAct">
      <button class="cta wide" type="button" data-mact="reset-yes">모두 지우기</button>
      <button class="cta ghost wide" type="button" data-mclose="1">취소</button>
    </div>
  `, '저장 데이터 초기화');
}
function resetSavedData() {
  resetKeys().forEach((k) => { try { localStorage.removeItem(k); } catch (e) { /* noop */ } });
  state.home = null; state.travelOverride = null;
  state.detours = {}; state.blocked = {}; state.lastNav = null;
  state.calcFlat = 'none';
  try { sessionStorage.removeItem(RC_DISMISS_KEY); } catch (e) { /* noop */ }
  modalClose();
  applyTheme();
  reviewBannerClosed = false;   /* ✕로 이번 화면에서 닫았어도 초기화 뒤에는 조건을 다시 봅니다 */
  syncReviewBanner();
  renderMenu();
  render(null);
  toast('저장 데이터를 초기화했어요');
}

/* ------------------------------------------------------------- 정보 시트 */
const WMO_SHORT = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '안개', 51: '이슬비', 53: '이슬비', 55: '이슬비', 61: '약한 비', 63: '비', 65: '강한 비', 71: '약한 눈', 73: '눈', 75: '많은 눈', 80: '소나기', 81: '소나기', 82: '강한 소나기', 95: '천둥번개', 96: '천둥번개' };

let sheetHideT = null;
function showSheetOverlay(id) {
  const wrap = $('#sheetWrap');
  if (sheetHideT) { clearTimeout(sheetHideT); sheetHideT = null; }
  const was = !!(wrap && !wrap.hidden && !wrap.classList.contains('closing'));   /* 닫힘 중 다시 열면 새 오버레이로 */
  if (wrap) { wrap.classList.remove('closing'); wrap.hidden = false; }
  document.body.style.overflow = 'hidden';
  if (was) historyReplaceOverlay('sheet', id || 'sheet');
  else historyPushOverlay('sheet', id || 'sheet');
}
function hideSheetDom() {
  const wrap = $('#sheetWrap');
  if (!wrap || wrap.hidden) return;
  const mw = $('#menuWrap');
  if (!$('#modalWrap') && (!mw || mw.hidden)) document.body.style.overflow = '';
  if (prefersReduced() || wrap.classList.contains('closing')) { wrap.hidden = true; wrap.classList.remove('closing'); return; }
  wrap.classList.add('closing');
  clearTimeout(sheetHideT);
  sheetHideT = setTimeout(() => {
    if (wrap.classList.contains('closing')) { wrap.hidden = true; wrap.classList.remove('closing'); }
    sheetHideT = null;
    releaseBodyScroll();
  }, 190);
}

/* 정보 시트 — 공공 API 연동 현황을 사용자 문장으로 요약 (0건/대기 같은 디버그 표기 대신) */
function publicApiSummary(pubs, seoulSt) {
  const c = state.counts;
  if (c) {
    const bits = [];
    const nl = Number(c.national_lots || 0);
    const ke = Number(c.kopis_events || 0);
    const kp = Number(c.kopis_performances || 0);
    const fe = Number(c.festivals || 0);
    if (nl > 0) bits.push(`주변 공영주차장 ${nl}곳`);
    if (ke > 0) bits.push(`예정된 공연 ${ke}건${kp > 0 ? `(공연 ${kp}개)` : ''}`);
    if (fe > 0) bits.push(`주변 축제 ${fe}건`);
    if (seoulSt === 'on' && Number(c.seoul_live || 0) > 0) bits.push(`서울 실시간 주차장 ${c.seoul_live}곳`);
    return bits.length ? bits.join(' · ') : '예정된 공연·축제 없음';
  }
  const ec = state.eventsLiveCounts;
  const sumOf = (o) => (o && typeof o === 'object')
    ? Object.values(o).reduce((n, a) => n + (Array.isArray(a) ? a.length : 0), 0) : null;
  const bits = [];
  if (pubs && pubs.length) bits.push(`주변 공영주차장 ${pubs.length}곳`);
  const evN = ec && ec.events != null ? Number(ec.events) : sumOf(state.eventsLive);
  const feN = ec && ec.festivals != null ? Number(ec.festivals) : sumOf(state.festivals);
  if (evN != null && evN > 0) bits.push(`예정된 공연·전시 ${evN.toLocaleString()}건${ec && ec.performances ? `(공연 ${ec.performances}개)` : ''}`);
  if (feN != null && feN > 0) bits.push(`축제 ${feN}건`);
  if (bits.length) return bits.join(' · ');
  return (evN == null && feN == null) ? '연동 정보 준비 중' : '예정된 공연·축제 없음';
}

/* v6.6.13 — 정보 시트 '지금 연결 > 날씨' 는 지금 고른 거점 기준임을 함께 적습니다 */
function sheetWxLine() {
  const w = state.wx;
  if (!w) return '날씨 정보 불러오는 중 · 가중 없이 예측';
  const v = venue();
  const pp = w.pp[`${state.date}T${pad(state.hour)}:00`];
  const atMs = state.wxAppliedAt || (state.live && state.live.at ? state.live.at.getTime() : 0);
  const atTxt = atMs ? hhmm(new Date(atMs).getHours() * 60 + new Date(atMs).getMinutes()) : '';
  const wxSrc = (state.live && state.live.weather) ? 'Open-Meteo' : (w.kma ? '기상청 단기예보' : 'Open-Meteo');
  return `${Math.round(w.temp)}° ${WMO_SHORT[w.code] || '–'} · 바람 ${Math.round(w.wind)}km/h${pp != null ? ` · 강수확률 ${pp}%` : ''} · ${escH(v.name)} 기준${atTxt ? ' · ' + atTxt + ' 갱신' : ''} · ${wxSrc}`;
}
function sheetWxFactorLine() {
  const f = weatherFactor(state.hour, state.date);
  return `${f.mult === 1 ? '없음' : '+' + Math.round((f.mult - 1) * 100) + '%'} · ${f.why}`;
}
function syncSheetWeather() {
  const wrap = $('#sheetWrap');
  if (!wrap || wrap.hidden) return;
  const a = $('#sheetWx'); if (a) a.innerHTML = sheetWxLine();
  const b = $('#sheetWxFactor'); if (b) b.innerHTML = sheetWxFactorLine();
}

function openSheet() {
  const v = venue();
  const { parking, at } = state.live;
  const evs = eventsOn(v, state.date);
  const mv = mven(v);
  const kma = state.kma;
  const counts = state.counts || {};
  const seoulSt = (state.seoul && state.seoul.status) || 'loading';
  const facs = (state.facilities && state.facilities[v.id]) || [];
  const kopisEv = (state.kopis && state.kopis[v.id]) || [];
  const pubs = pubList(v);
  const stLabel = { on: '연결됨', key: '연동 준비 중', blocked: '일시 지연', error: '일시 오류', loading: '확인 중' };

  $('#sheetBody').innerHTML = `
    ${sloganHTML('inSheet')}
    <h3>이 화면의 숫자</h3>
    <p><span class="tag live">실시간</span>지금 이 화면에서 받아온 값 — 거점 날씨 Open-Meteo(지금 고른 거점 좌표)·기상청 단기예보, 올림픽공원 주차대수 한국체육산업개발, 주변 공영주차장 공공데이터포털, 공연 일정 KOPIS, 주변 축제 한국관광공사. 헤더의 온도 배지(°)도 지금 고른 거점 좌표로 Open-Meteo에서 받은 응답이며, 거점·갱신 시각은 배지를 누르면 이 시트의 '지금 연결 › 날씨'에서 확인할 수 있습니다.</p>
    <p><span class="tag est">예측</span>행사 규모 × 도착·출차 분포 × 시간대 수요 곡선 × 날씨 계수로 계산한 값. 현장과 다를 수 있습니다.</p>
    <p><span class="tag guess">추정</span>실시간 대수가 연결되지 않은 주차장은 빈자리·퍼센트를 찍지 않고 <b>실시간 미제공 · 평시 보통/혼잡 추정</b>으로만 적습니다. 혼잡도(%)는 예측 모델 값입니다.</p>

    <h3>지도</h3>
    <p>지도 타일·도로·건물·지하철역은 <b>카카오맵(JavaScript SDK)</b>이 그립니다. 그 위에 우리 추천 동선(청록 실선: 입구→추천 주차장, 파란 점선: 주차장→도착지)과 핀(여유 초록·혼잡 노랑·만차 빨강·우회 파랑)을 얹었습니다. 확대(＋)·축소(−)·⌖(추천 동선으로 돌아오기)와 손가락 확대·이동을 쓸 수 있습니다.</p>
    <p>지도를 불러올 수 없는 환경에서는 간이 지도(OpenStreetMap 형상)로 자동 전환해 같은 동선·핀을 보여 줍니다.</p>

    <h3>지금 연결</h3>
    <div class="kv"><span>날씨</span><span id="sheetWx">${sheetWxLine()}</span></div>
    <div class="kv"><span>기상청 단기예보</span><span>${kma && kma.now ? `${kma.now.tmp != null ? Math.round(kma.now.tmp) + '°' : '–'} ${kmaLabel(kma.now)} · 강수확률 ${kma.now.pop != null ? kma.now.pop + '%' : '–'} · ${kma.base} 발표` : '연동 준비 중 (Open-Meteo 사용)'}</span></div>
    <div class="kv"><span>혼잡 가중</span><span id="sheetWxFactor">${sheetWxFactorLine()}</span></div>
    <div class="kv"><span>주차 실시간</span><span>${parking != null ? `올림픽공원 ${parking.toLocaleString()}대 · 동2문·남2문·북2문 합계` : '실시간 주차 정보 불러오는 중 · 예측으로 표시'}</span></div>
    <div class="kv"><span>공연·축제 정보</span><span>${publicApiSummary(pubs, seoulSt)}</span></div>
    <div class="kv"><span>서울 실시간 주차대수</span><span>${seoulSt === 'on'
      ? `${(state.seoul.rows || []).length}곳 수신${state.seoul.rows && state.seoul.rows.length ? ` · 최근 갱신 ${seoulUpdatedLabel(state.seoul.rows) || '–'}` : ''}`
      : stLabel[seoulSt] || seoulSt}</span></div>
    <div class="kv"><span>갱신</span><span>${at ? `${pad(at.getHours())}:${pad(at.getMinutes())} · 실시간 갱신` : '–'}</span></div>

    <h3>데이터 연동 현황</h3>
    <div>
      ${PUBLIC_SOURCES.map((s) => {
        /* KOPIS·관광공사 일정은 실시간 API 키 없이도 매일 자동 갱신되는 data/events_live.json 으로
           이미 반영 중이라 '연동 준비 중' 대신 '매일 반영 중'으로 정직하게 적습니다. */
        const viaDaily = (s.id === 'kopis' || s.id === 'kor-service2') && s.status !== 'on' && !!state.eventsLive;
        const cls = viaDaily ? 'on' : s.status;
        const label = viaDaily ? '매일 반영 중' : (stLabel[s.status] || s.status);
        return `<div class="apiRow">
        <span class="an">${s.name}<span>${s.scope} · ${s.feeds}</span></span>
        <span class="apiSt ${cls}">${label}</span>
      </div>`;
      }).join('')}
    </div>
    <p style="margin-top:8px">${seoulSt === 'blocked'
      ? '서울 열린데이터광장 실시간 주차대수가 지금은 연결되지 않아, 연결된 주차장만 빈자리 대수로 보여 드립니다. 연결되지 않은 주차장은 실시간 미제공 · 평시 추정으로 표시합니다.'
      : seoulSt === 'on' ? '서울 열린데이터광장 실시간 주차대수가 연결됐습니다. 이름·주소가 맞는 공영주차장은 카드의 빈자리가 <b>실시간 대수</b>로 바뀝니다.'
      : '연결된 데이터는 같은 화면의 행사·우회 주차장 카드에 자동으로 합쳐집니다.'}${kopisEv.length ? ` <b>이 거점 KOPIS 공연 ${kopisEv.length}건.</b>` : ''}${pubs.length ? ` <b>주변 공영주차장 ${pubs.length}곳.</b>` : ''}</p>
    <p style="margin-top:6px;color:var(--ink3);font-size:11.5px">'매일 반영 중'은 실시간 API 대신 매일 1회 자동 갱신되는 일정 데이터(data/events_live.json)로 반영된다는 뜻이고, '연동 준비 중' 항목은 실시간 API 인증키 연동 전입니다. 날씨는 지금 고른 거점의 좌표로 Open-Meteo에서 표시합니다.</p>

    <h3>${v.name}</h3>
    <div class="kv"><span>총 대수</span><span>${v.capNote}</span></div>
    <div class="kv"><span>요금</span><span>${v.fee}</span></div>
    <div class="kv"><span>운영</span><span>${v.hours}</span></div>
    ${facs.length ? `<div class="kv"><span>KOPIS 시설</span><span>${facs.map((x) => `${escH(x.name)} · 주차장 ${x.parking === 'Y' ? '있음' : '없음/미표기'}${x.lat ? ` · 좌표 ${Number(x.lat).toFixed(4)}, ${Number(x.lng).toFixed(4)}` : ''}`).join(' / ')}</span></div>` : ''}
    <div class="kv"><span>행사</span><span>${evs.length ? evs.map((e) => `${e.start}~${e.end} ${escH(e.title)} (${escH(e.hall)})`).join(' / ') : '이 날짜에 확인된 행사 없음'}</span></div>
    <div class="kv"><span>메모</span><span>${mv.evNote || '–'}</span></div>

    <h3>주차장 구역</h3>
    <ul>${(mv.pins || []).filter((p) => p.kind === 'lot').map((p) => `<li><b>${p.label}</b> ${p.name} — ${p.cap ? p.cap.toLocaleString() + '대' : '대수 미공개'} · ${p.gate} 진입</li>`).join('')}</ul>

    ${(v.alts || []).length ? `<h3>우회 주차장</h3>
    <ul>${v.alts.map((a) => `<li><b>${a.name}</b> — ${a.cap ? a.cap.toLocaleString() + '대' : '대수 미공개'} · ${a.fee} · ${a.hours}<br>${a.why}</li>`).join('')}</ul>` : ''}

    <h3>출처</h3>
    <p>${v.sources}</p>
    <p>공연 일정: 공연예술통합전산망(KOPIS) 제공 API 활용 · 전시 일정: AKEI(한국전시산업진흥회) 국내전시일정 게시판 · 주변 공영주차장: 공공데이터포털 전국주차장정보 표준데이터 · 올림픽공원 실시간 주차대수: 한국체육산업개발 공개 API · 기상: 기상청 단기예보 조회서비스 / Open-Meteo · 주변 축제: 한국관광공사 국문 관광정보 서비스(KorService2) · 서울 실시간 주차: 서울 열린데이터광장(GetParkingInfo).</p>
    <p>지도 © Kakao · 폴백 지도 형상 © OpenStreetMap contributors (ODbL) · 혼잡도 곡선과 행사 유입 차량은 예측 모델 입력값(실측 아님).</p>
    <p>거점 사진(모두 Wikimedia Commons, 재사용 허용 라이선스): 올림픽공원 © Silas Low (CC BY-SA 4.0) · 잠실종합운동장 © Seoul Institute (CC BY 4.0) · 고척스카이돔 © redlegsfan21 (CC BY-SA 2.0) · 코엑스 퍼블릭 도메인 · 더현대 서울 © kallerna (CC BY-SA 4.0) · 예술의전당 © Piotrus (CC BY-SA 3.0) · 벡스코 © Michiel1972 (CC BY-SA 3.0) · 서울대공원 © 최광모 (CC0).</p>

    <h3>알려진 제한</h3>
    <p>서울 공영주차장 실시간 대수는 연결된 주차장만 빈자리 대수로 표시하고, 연결되지 않은 주차장은 <b>'실시간 미제공 · 평시 추정'</b>으로 표시합니다. 올림픽공원은 한국체육산업개발 공개 API로 실시간 대수를 받고, 그 시간만 실측으로 앉혀 24시간 그래프를 보정합니다. <b>행사 일정은 공연(KOPIS)·전시(AKEI)·축제(관광공사)를 매일 새로 받아 앞으로 120일치를 보여 줍니다.</b> 프로스포츠 경기 일정과 서울시 주차요금 인상안은 아직 반영되지 않았습니다.</p>

    <h3>약관 · 정책</h3>
    <p><button class="legalBtn" type="button" data-act="legal" data-doc="privacy">개인정보처리방침</button>
       <button class="legalBtn" type="button" data-act="legal" data-doc="terms">이용약관</button></p>
    <p>주차각은 회원가입이 없고, 위치는 ‘현 위치로 설정’을 누를 때만 확인해 출발지로 이 기기에만 저장하며 서버로 보내지 않습니다. 즐겨찾기·설정도 이 기기의 저장소(localStorage)에만 남습니다. 주차 요금·혼잡도는 <b>참고용</b>이며 현장 안내가 우선합니다.</p>

    <p style="margin-top:14px;color:var(--ink3);font-size:11px">주차각 ${VERSION} · 데이터 기준 ${isoDate()}${at ? ' ' + hhmm(at.getHours() * 60 + at.getMinutes()) : ''}</p>
    <p class="ipNote" style="margin-top:6px;color:var(--ink3);font-size:11px">${IP_LINE}</p>
  `;
  showSheetOverlay('info');
}
function closeSheet() {
  const w = $('#sheetWrap');
  if (!w || w.hidden) return;
  hideSheetDom();
  historyPopOverlay('sheet');
}

/* ------------------------------------------------------------- 이벤트 바인딩 */
/* 공통 액션 — 화면(#view)과 드로어 어느 쪽에서 눌러도 같게 동작 */
function runAction(act, el) {
  if (act === 'venue' || act === 'pickvenue') {
    const id = el.dataset.id;
    /* v6.6.29 웹 분석 — 거점 선택(바뀔 때만) */
    if (window.JGA && id && id !== state.venId) window.JGA.track('venue_select', { venue_id: String(id), source: act === 'pickvenue' ? 'drawer' : 'chip' });
    state.venId = id;
    if (act === 'pickvenue') closeDrawer();
    if (state.route === 'venue' || state.route === 'alt') { state.pickHour = null; render(null); return; }
    state.pickHour = null; state.mapPin = null; state.zoom = 1; state.mx = null; state.my = null;
    state.calcLot = null; state.calcFlat = 'none'; state.mapFresh = true;
    render(null);
    const vw = $('#view'); if (vw) vw.scrollTop = 0;
    return;
  }
  if (act === 'region') {
    state.region = el.dataset.r;
    const list = filteredVenues();
    if (list.length && !list.some((x) => x.id === state.venId)) state.venId = list[0].id;
    closeDrawer(); render(null); return;
  }
  if (act === 'type') {
    state.type = el.dataset.t;
    const list = filteredVenues();
    if (list.length && !list.some((x) => x.id === state.venId)) state.venId = list[0].id;
    closeDrawer(); render(null); return;
  }
  if (act === 'date') { state.date = el.dataset.d; state.pickHour = null; render(null); return; }
  if (act === 'datepick') { openDatePick(); return; }
  if (act === 'page') { go(el.dataset.route); return; }
  if (act === 'resetfilter') { state.region = 'all'; state.type = 'all'; render(null); return; }
  if (act === 'alt') {
    /* v6.6.29 웹 분석 — 우회 주차장 상세(선택) */
    if (window.JGA) window.JGA.track('lot_select', { venue_id: venue().id, lot_id: 'alt' + String(el.dataset.i || ''), lot_kind: 'alt', source: 'alts' });
    go('alt/' + el.dataset.i); return;
  }
  if (act === 'alttab') { state.altTab = el.dataset.t; render(null); return; }
  if (act === 'hour') {
    const h = Number(el.dataset.h);
    state.pickHour = state.pickHour === h ? null : h;
    const box = el.closest('.barsBody');
    if (box) {
      const tmp = document.createElement('div');
      tmp.innerHTML = stripHTML(venue());
      box.replaceWith(tmp.firstElementChild);
    }
    return;
  }
  if (act === 'filter') {
    state.mapFilter = el.dataset.f; state.mapPin = null; state.mapFresh = true;
    render(null); return;
  }
  if (act === 'infosheet') { openSheet(); return; }
  if (act === 'legal') { openLegal(el.dataset.doc === 'terms' ? 'terms' : 'privacy'); return; }
  if (act === 'fav') { toggleFav(el.dataset.id); return; }
  if (act === 'mapclose') {
    if (navStack.length) go(navStack.pop()); else go('home');
    return;
  }
  if (act === 'mapfold') {
    state.mapTools = !state.mapTools;
    const t = $('.mapTop');
    if (t) t.classList.toggle('toolsOff', !state.mapTools);
    syncMapInsets();
    return;
  }
  if (act === 'cardtoggle') {
    state.mapCardOpen = !state.mapCardOpen;
    const c = $('#pinCard');
    if (c) {
      c.classList.toggle('open', state.mapCardOpen);
      const b = $('.pcSlim', c);
      if (b) b.setAttribute('aria-expanded', String(state.mapCardOpen));
    }
    syncMapInsets();
    return;
  }
  if (act === 'drawer') { openDrawer(); return; }
  if (act === 'pin') { selectPin(el.dataset.pin || null); return; }
  if (act === 'zoom') { zoomAction(el.dataset.z); return; }
  if (act === 'calclot') {
    state.calcLot = el.dataset.lot;
    /* v6.6.29 웹 분석 — 요금비교에서 주차장 선택 */
    if (window.JGA && el.dataset.lot) window.JGA.track('lot_select', { venue_id: venue().id, lot_id: String(el.dataset.lot), lot_kind: 'calc', source: 'calc' });
    renderKeepScroll(); return;
  }
  if (act === 'calch') { state.calcHours = Number(el.dataset.h); renderKeepScroll(); return; }
  if (act === 'calcstep') {
    const d = Number(el.dataset.d) || 0;
    state.calcHours = Math.min(12, Math.max(0.5, Math.round(((state.calcHours || 1) + d) * 2) / 2));
    renderKeepScroll(); return;
  }
  if (act === 'calcflat') { state.calcFlat = el.dataset.k; renderKeepScroll(); return; }
  if (act === 'calcpin') {
    /* v6.6.29 웹 분석 — 요금비교 행을 눌러 그 주차장 지도로 이동(선택) */
    trackLotSelect(el.dataset.pin || null, 'calc');
    state.mapPin = el.dataset.pin || null; go('map'); return;
  }
  if (act === 'sethome') { openHomeSheet(); return; }
  if (act === 'travel') {
    const m = Number(el.dataset.m) || 0;
    state.travelOverride = state.travelOverride === m ? null : m;
    renderKeepScroll(); return;
  }
  if (act === 'ics') { makeAlarm(el.dataset.d, el.dataset.i, false); return; }
  if (act === 'notify' || act === 'alarm') { makeAlarm(el.dataset.d, el.dataset.i, true); return; }
  if (act === 'blockednow') { doBlockedNow(); return; }
  if (act === 'resetdetour') {
    clearActiveDetour(venue()); clearBlocked(venue()); render(null); toast('원래 추천으로 되돌렸어요'); return;
  }
  if (act === 'share') { doShare(el.dataset.mode || 'default'); return; }
  if (act === 'companion') { shareCompanion(); return; }
  if (act === 'pro') { openProModal(); return; }
}

function bindPage() {
  const view = $('#view');

  view.onclick = (e) => {
    const mp = e.target.closest('.mp[data-pin]');
    if (mp) {
      if (state.route === 'map') {
        const stage = $('#mapStage');
        if (stage && Date.now() - Number(stage.dataset.tapped || 0) < 400) return;
        selectPin(mp.dataset.pin); return;
      }
      state.mapPin = mp.dataset.pin;
      go('map');
      return;
    }
    const el = e.target.closest('[data-act]');
    if (!el) return;
    runAction(el.dataset.act, el);
  };

  view.onkeydown = (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const mp = e.target.closest('.mp[data-pin]');
    if (mp && state.route === 'map') { e.preventDefault(); selectPin(mp.dataset.pin); return; }
    const el = e.target.closest('[role="button"][data-act], [data-act][tabindex]');
    if (!el) return;
    e.preventDefault();
    el.click();
  };
}

/* 요금비교에서 시간·옵션만 바꿀 때 스크롤 위치를 지킵니다 */
function renderKeepScroll() {
  const view = $('#view');
  const top = view ? view.scrollTop : 0;
  render(null);
  if (view) view.scrollTop = top;
}

/* v6.6.29 웹 분석 — 주차장·입구 선택 이벤트(지도 핀·미니 지도·홈 단계 버튼·요금비교) */
function trackLotSelect(pin, source) {
  try {
    if (!window.JGA || !pin) return;   /* 핀 닫기(pin='')는 선택이 아니므로 보내지 않음 */
    const v = venue();
    const s = String(pin);
    let kind = 'lot';
    if (s.indexOf('alt') === 0) kind = 'alt';
    else {
      const p = (mven(v).pins || []).find((x) => x.id === s);
      kind = (p && p.kind) ? p.kind : 'pin';
    }
    window.JGA.track('lot_select', { venue_id: v.id, lot_id: s, lot_kind: kind, source: source || 'map' });
  } catch (e) { /* 분석은 앱을 방해하지 않습니다 */ }
}

/* 지도 핀 선택 — 지도와 아래 카드만 다시 그립니다 */
function selectPin(pin) {
  trackLotSelect(pin, state.route === 'map' ? 'map_pin' : 'mini_map');
  state.mapPin = pin || null;
  state.mapCardOpen = !!pin;          /* 핀을 고르면 그 주차장 상세를 펼칩니다 */
  const card = $('#pinCard');
  if (card) {
    card.innerHTML = cardHTML(venue());
    card.classList.toggle('open', state.mapCardOpen);
  }
  syncMapInsets();
  renderMapOnly();
  KM.focusPin($('#mapStage'), pin || null);
}

/* ============================================== v6.6.28 브랜드 스플래시(인트로)
   index.html 맨 앞의 정적 #splash 오버레이를 여기서 제어합니다.
   · 로딩을 막지 않는 오버레이 — 뒤에서 앱 첫 렌더·데이터 요청은 그대로 병렬로 진행됩니다.
   · 같은 세션 1회: sessionStorage(juchagak.splash.v1). 앱을 새로 열면(새 세션) 한 번,
     새로고침·뒤로가기 반복에는 안 뜹니다(첫 페인트 전 html.splashSeen 로 숨김 — 깜빡임 0).
   · 표시 1.8초(첫 페인트 기준) → 페이드아웃 0.25초 → DOM 제거(총 약 2.05초). 탭·클릭·키 입력 시 즉시 스킵.
   · prefers-reduced-motion: reduce → 움직임 없이 정지 화면 후 바로 닫힘.
   반환값: 지금부터 스플래시가 완전히 사라질 때까지 남은 ms(안 떴으면 0) — 첫 실행 안내 타이밍용. */
const SPLASH_KEY = 'juchagak.splash.v1';
const SPLASH_HOLD_MS = 2200;    /* 첫 페인트부터 페이드아웃 시작까지(v6.6.38 — 완성 ~1.50s 뒤 약 0.7초 정지 감상 + 페이드아웃 250ms = 총 약 2.45초) */
const SPLASH_OUT_MS = 250;      /* 페이드아웃 길이(style.css .splash transition) */
const SPLASH_SKIP_MS = 120;     /* 탭/클릭 즉시 스킵 페이드(.is-skip) */
function initSplash() {
  const el = document.getElementById('splash');
  if (!el) return 0;
  let seen = false;
  try { seen = sessionStorage.getItem(SPLASH_KEY) === '1'; } catch (e) { /* 저장소 불가 → 이번 열림 1회만 표시 */ }
  if (seen) { el.remove(); return 0; }
  try { sessionStorage.setItem(SPLASH_KEY, '1'); } catch (e) { /* noop */ }
  const reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const t0 = Number(window.__splashT0) || 0;
  const elapsed = t0 ? Math.max(0, performance.now() - t0) : 0;
  /* 늦게 떴으면 최소 0.22초는 보여 주고(깜빡임 방지), 빠르면 1.8초를 채웁니다 */
  const hold = Math.max(220, SPLASH_HOLD_MS - elapsed);
  const out = reduced ? 0 : SPLASH_OUT_MS;
  let done = false;
  let outTimer = null;
  function onKey(e) { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') finish(true); }
  function onTap() { finish(true); }
  function finish(skip) {
    if (done) return;
    done = true;
    clearTimeout(outTimer);
    document.removeEventListener('keydown', onKey, true);
    el.removeEventListener('pointerdown', onTap);
    el.removeEventListener('click', onTap);
    window.__splashDone = true;
    /* v6.6.29 웹 분석 — 사용자가 스플래시를 건너뛴 경우만 기록(자동 종료는 기록 안 함) */
    if (skip && window.JGA) window.JGA.track('splash_skip', { elapsed_ms: Math.round(t0 ? performance.now() - t0 : 0) });
    if (skip && !reduced) el.classList.add('is-skip');
    el.classList.add('is-out');
    const wait = reduced ? 0 : (skip ? SPLASH_SKIP_MS : SPLASH_OUT_MS);
    setTimeout(() => { el.remove(); }, wait + 30);
  }
  el.addEventListener('pointerdown', onTap);
  el.addEventListener('click', onTap);
  document.addEventListener('keydown', onKey, true);
  outTimer = setTimeout(() => finish(false), hold);
  return hold + out + 30;
}

/* --------------------------------------------------------------------- 시작 */
function boot() {
  const view = $('#view');
  if (!view) return;
  /* v6.6.20 — Play 공개 스위치가 켜지면 Android 일반 브라우저는 Play 스토어로 이동(다운로드 우선) */
  if (applyPublicReleaseGate()) return;
  const splashMs = initSplash();   /* v6.6.28 — 브랜드 스플래시(오버레이). 뒤에서 앱 부팅은 그대로 병렬 진행 */
  state.date = isoDate();
  loadDetours(); loadBlocked(); loadAnon(); loadControl();
  const q = new URLSearchParams(location.search);
  /* v6.6.20 — 공유 딥링크(?v=<venue>&lot=<lot>): 해당 거점·주차장을 선택/강조 상태로 지도 화면에 바로 열기 */
  const deep = deepLinkTarget(location.search);
  if (deep) {
    state.deepLink = deep;
    state.venId = deep.venueId;
    state.mapPin = deep.pin || null;
    state.mapCardOpen = !!deep.pin;
  } else {
    const qv = q.get('v');
    if (qv && VENUES.some((x) => x.id === qv)) state.venId = qv;
  }
  const qd = q.get('d');
  if (qd && /^\d{4}-\d{2}-\d{2}$/.test(qd)) state.date = qd;
  state.navAway = currentNavAway();
  if (state.navAway) state.justReturned = true;
  const list = filteredVenues();
  if (list.length && !list.some((x) => x.id === state.venId)) state.venId = list[0].id;

  $('#menuBtn').addEventListener('click', openMenu);
  $('#menuWrap').addEventListener('click', (e) => {
    if (e.target.closest('[data-mnclose]')) { closeMenu(); return; }
    const el = e.target.closest('[data-mnact]');
    if (!el) return;
    const k = el.dataset.mnact;
    if (k === 'sethome') { openHomeSheet(); return; }
    if (k === 'favs') { closeMenu(); setTimeout(openDrawer, 40); return; }
    if (k === 'theme') { setTheme(el.dataset.k); return; }
    if (k === 'navapp') { setNavPref(el.dataset.k); return; }
    if (k === 'notify') { toggleNotifyPref(el.dataset.k, el.dataset.on !== '1'); return; }
    if (k === 'buffer') { setDepartBuffer(el.dataset.k); return; }
    if (k === 'discount') { setDiscount(el.dataset.k); return; }
    if (k === 'reset') { openResetConfirm(); return; }
    if (k === 'pro') { openProModal(); return; }
    if (k === 'legal') {
      /* 약관·방침은 정보 시트(과 메뉴 위) — 닫으면 이 메뉴로 돌아옵니다. */
      openLegal(el.dataset.doc === 'terms' ? 'terms' : 'privacy');
      return;
    }
  });
  $('#backBtn').addEventListener('click', () => { go(navStack.pop() || 'home'); });
  /* v6.6.24 — 하단 피드백·설문 이벤트 배너: ✕(오늘 하루 열지 않기 체크 시 24시간 숨김) · 본문 → 안내 모달 */
  const rvBar = $('#reviewBar');
  if (rvBar) rvBar.addEventListener('click', (e) => {
    if (e.target.closest('#reviewBarClose')) { closeReviewBanner(); return; }
    if (e.target.closest('#reviewBarHide')) { toggleReviewHideChoice(); return; }
    if (e.target.closest('#reviewBarOpen')) { openReviewModal(); return; }
  });
  $('#liveChip').addEventListener('click', () => loadLive(false, { forceWx: true }));
  $('#infoBtn').addEventListener('click', openSheet);
  const wxChipEl = $('#wxChip');
  if (wxChipEl) wxChipEl.addEventListener('click', openSheet);   /* v6.6.19 — 온도 배지 탭 → 거점 기준·갱신 시각이 있는 ⓘ 시트 */
  const rcBox = $('#returnCue');
  if (rcBox) rcBox.addEventListener('click', (e) => {
    const b = e.target.closest('[data-rcc]');
    if (!b) return;
    if (b.dataset.rcc === 'dismiss') { markRcDismissed(currentNavAway()); clearNavAway(); return; }
    if (b.dataset.rcc === 'now') { markRcDismissed(currentNavAway()); clearNavAway(); doBlockedNow(); return; }
  });
  $('#sheetWrap').addEventListener('click', (e) => {
    if (e.target.closest('[data-close]')) { closeSheet(); return; }
    const act = e.target.closest('[data-act]');
    if (act) { runAction(act.dataset.act, act); return; }
  });
  $('#drawer').addEventListener('click', (e) => {
    if (e.target.closest('[data-dclose]')) { closeDrawer(); return; }
    const el = e.target.closest('[data-act]');
    if (!el) return;
    runAction(el.dataset.act, el);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const mw = $('#menuWrap');
      if (!$('#modalWrap')) {
        if (!$('#sheetWrap').hidden) { closeSheet(); return; }
        if (mw && !mw.hidden) { closeMenu(); return; }
      }
      if (!$('#sheetWrap').hidden) closeSheet();
      if (!$('#drawer').hidden) closeDrawer();
      if (state.route === 'map' && $('#sheetWrap').hidden && $('#drawer').hidden && (!mw || mw.hidden)) {
        if (navStack.length) go(navStack.pop()); else go('home');
      }
    }
  });

  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-mclose]')) { modalClose(); return; }
    const a = e.target.closest('[data-mact]');
    if (!a) return;
    const k = a.dataset.mact;
    if (k === 'day-events') { openDayEvents(); return; }
    if (k === 'home-set') { setHomeFromPreset(a.dataset.p); return; }
    if (k === 'home-geo') { setHomeFromGeo(a); return; }
    if (k === 'home-clear') { clearHome(); modalClose(); render(null); toast('출발지를 지웠어요'); return; }
    if (k === 'intro-yes') {
      markIntro(); modalClose();
      askNotify().then((st) => toast(st === 'granted' ? '알림을 켰어요 — 행사 전에 알려드릴게요' : '알림 없이도 출발 시각은 계산해 드려요'));
      return;
    }
    if (k === 'intro-later') { markIntro(); modalClose(); return; }
    if (k === 'reset-yes') { resetSavedData(); return; }
    if (k === 'date-go') { jumpToDate(($('#dpDate') || {}).value); return; }
    if (k === 'date-jump') { jumpToDate(a.dataset.d); return; }
    if (k === 'date-ics') { makeAlarm(a.dataset.d, a.dataset.i, false); return; }
    if (k === 'promo-hide') { markPromo(false, true); modalClose(); return; }
    if (k === 'nav-go') {
      const info = state.pendingNav;
      const skip = $('#ngSkipToday');
      if (skip && skip.checked) setNavGuideSkippedToday();
      state.pendingNav = null;
      modalClose();
      if (info) launchNav(info);
      return;
    }
    if (k === 'detour-map') { openCandOnMap(a.dataset.pin || ''); return; }
    if (k === 'detour-share') { doShare('detour'); return; }
    if (k === 'detour-reset') {
      clearActiveDetour(venue()); clearBlocked(venue()); modalClose(); render(null);
      toast('원래 추천으로 되돌렸어요'); return;
    }
    if (k === 'share-copy') { copyShareText(); return; }
    if (k === 'share-retry') { retrySystemShare(); return; }
    if (k === 'pro-submit') { submitPro(); return; }
    if (k === 'pro-back') { renderProForm(); return; }
  });

  /* 프로 사전예약 기능 체크박스 — 고른 항목을 초록 테두리로 표시합니다(:has 를 못 쓰는 환경용) */
  document.addEventListener('change', (e) => {
    const t = e.target;
    if (t && t.matches && t.matches('input[name="proPick"]')) {
      const l = t.closest('.proOpt');
      if (l) l.classList.toggle('on', t.checked);
    }
  });

  /* 가로 탭·칩 류는 문서 레벨에서 한 번만 위임 — 내비 직전 안내 시트를 거칩니다. */
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a.navBtn');
    if (!a) return;
    e.preventDefault();
    const info = {
      href: a.getAttribute('href') || '', fallback: a.dataset.fallback || '',
      app: a.dataset.navApp || '',
      name: a.dataset.navName || '', label: (a.querySelector('span:last-child')?.innerText || a.innerText || '').trim() || '내비',
      via: 'direct'   /* v6.6.29 — 안내 시트를 건너뛰고 바로 염(분석용) */
    };
    if (navGuideSkippedToday()) { launchNav(info); return; }
    openNavGuide(a);
  });

  /* 문의 이메일 복사 — 미니앱·https 어디서나 동작하도록 대체 경로 포함 */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act="copyemail"]');
    if (!b) return;
    e.preventDefault();
    const done = () => {
      const t = b.textContent;
      b.textContent = '복사됨';
      b.classList.add('ok');
      toast(`${BIZ_EMAIL} 복사됨`);
      setTimeout(() => { b.textContent = t; b.classList.remove('ok'); }, 1500);
    };
    const fail = () => {
      const t = b.textContent;
      b.textContent = '길게 눌러 복사';
      setTimeout(() => { b.textContent = t; }, 2200);
    };
    const fallback = () => {
      try {
        const ta = document.createElement('textarea');
        ta.value = BIZ_EMAIL;
        ta.style.position = 'fixed'; ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        const ok = document.execCommand('copy');
        ta.remove();
        if (ok) done(); else fail();
      } catch (err) { fail(); }
    };
    /* 미니앱 화면에는 클립보드 API가 없어, 모든 환경에서 같은 방식(선택 후 복사)으로 처리합니다.
       그래도 안 되면 주소를 길게 눌러 복사하라고 안내합니다. */
    fallback();
  });
  $$('#tabbar .tab').forEach((b) => b.addEventListener('click', () => {
    const t = b.dataset.tab;
    if (state.route === t) { $('#view').scrollTop = 0; return; }
    state.zoom = 1; state.mx = null; state.my = null;
    go(t === 'home' ? 'home' : t);
  }));

  /* v6.6.18 — 문서의 첫 칸은 i=0. 새로 열면(state=null) 여기서 번호를 심고,
     다시 불러오기(리로드)면 기존 state.i 를 이어받아 앱 진입 전 페이지까지의 칸 수를 맞춥니다. */
  try {
    const st0 = history.state;
    if (st0 && typeof st0.i === 'number') docIdx = st0.i;
    else {
      docIdx = 0;
      /* v6.6.20 — 딥링크로 들어왔고 해시가 없으면 해당 주차장이 선택된 지도 화면(#/map)으로 시작 */
      const startHash = (deep && !location.hash) ? '#/map' : '#/home';
      history.replaceState({ hg: 'route', i: 0 }, '', location.hash ? location.href : startHash);
    }
  } catch (e) { /* noop */ }
  window.addEventListener('hashchange', onRoute);
  window.addEventListener('popstate', onOverlayPopState);
  /* v6.6.34 — 홈 가드 장전은 진짜 사용자 제스처 안에서만 (Chromium History Manipulation Intervention 회피) */
  ['pointerup', 'touchend', 'click', 'keydown'].forEach((ev) => window.addEventListener(ev, armHomeGuardFromGesture, { capture: true, passive: true }));
  /* v6.6.23 — 이전 페이지로 실제 이탈했는지(pagehide)·bfcache 복원(pageshow) 감지 */
  window.addEventListener('pagehide', () => { leftDocument = true; });
  window.addEventListener('pageshow', (e) => {
    leftDocument = false;
    /* v6.6.33 — bfcache 복원: 종료 창을 닫고, 홈이면 가드를 다시 걸어 다음 뒤로가기에 토스트 */
    if (e && e.persisted) {
      cancelExitWindow();
      if (state.route === 'home' && !overlayStack.length) maybeArmHomeGuard();
    }
  });
  /* v6.6.22 — 스크롤 상태에 따른 헤더 유리 깊이(.is-scrolled) */
  const viewScrollEl = $('#view');
  if (viewScrollEl) viewScrollEl.addEventListener('scroll', syncBarScroll, { passive: true });
  /* v6.6.10 — 화면 모드(자동/낮/밤). '자동'일 때는 기기 설정이 바뀌면 바로 따라갑니다. */
  applyTheme();
  try {
    const mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
    if (mq) {
      const onScheme = () => { if (themeChoice() === 'auto') { applyTheme(); renderMenu(); } };
      if (mq.addEventListener) mq.addEventListener('change', onScheme);
      else if (mq.addListener) mq.addListener(onScheme);
    }
  } catch (e) { /* noop */ }
  /* 창 크기·회전이 바뀌면 지도 비율과 라벨 자리를 다시 잡습니다 */
  let rzT = null;
  window.addEventListener('resize', () => {
    clearTimeout(rzT);
    rzT = setTimeout(() => {
      if (state.route !== 'map') return;
      const st = $('#mapStage');
      if (!st) return;
      if (st.clientHeight > 40) state.aspect = st.clientWidth / st.clientHeight;
      syncMapInsets();
      renderMapOnly();
    }, 120);
  });
  onRoute();
  /* v6.6.29 웹 분석 — 첫 화면 page_view(UTM 포함) + 공유 딥링크로 들어온 경우 기록 */
  if (window.JGA) {
    window.JGA.pageView({ venue_id: state.venId, deep_link: !!state.deepLink });
    if (state.deepLink) {
      window.JGA.track('deep_link_open', {
        venue_id: state.deepLink.venueId, lot_id: String(state.deepLink.lotId || ''), fallback: !!state.deepLink.fallback
      });
    }
  }
  state.booted = true;
  syncReviewBanner();   /* v6.6.24 — 정식 출시 기념 피드백·설문 이벤트 배너 (기본 OFF · 출시일~+30일 · 24시간 숨김) */
  renderLiveChips();
  loadLive();

  /* v6.5 — 자동 갱신 행사 일정 → 2단계 출발 알림의 기준이 됩니다 */
  loadEventsLive().then((ok) => { if (ok) render(null); });
  /* ③ 출발지(기기에 저장) · ① 첫 실행 안내 · ④ 팝업 슬롯 */
  state.home = homeInfo();
  /* v6.6.20 — 공유 딥링크로 들어온 사람은 첫 안내·팝업 없이 해당 주차장·내비 3종을 바로 봅니다 */
  if (!state.deepLink) {
    /* v6.6.28 — 첫 실행 안내는 스플래시가 완전히 사라진 뒤에 띄웁니다(스플래시 뒤에 가려지지 않게) */
    setTimeout(maybeIntro, Math.max(700, splashMs + 300));
    loadPromo().then(() => { setTimeout(maybeShowPromo, 2600); });
  }

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      maybeRearmHomeGuard();   /* v6.6.33 — 숨은 동안 종료 창이 지났으면 홈 가드를 다시 겁니다 */
      syncReviewBanner();   /* 24시간 숨김 만료·기간 종료를 다시 확인 */
      const na = currentNavAway();
      if (na && na.venueId === venue().id && (state.route === 'home' || state.route === 'venue')) {
        state.justReturned = true;
        updateReturnCue();
      }
      const at = state.live.at;
      if (!at || Date.now() - at.getTime() > 5 * 60 * 1000) {
        state.hour = new Date().getHours();
        loadLive();
      }
    }
  });
}

boot();
