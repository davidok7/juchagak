/* =========================================================================
   주차각 웹 분석 레이어 — analytics.js (v6.6.30, 2026-12-30)
   · 방문(page_view) · 화면 이동(screen_view) · 핵심 행동 이벤트 · 채널 유입(UTM)을
     한 곳에서 관리하는 얇은 추상화 레이어입니다.
   · LIVE 조건: 아래 GA4_MEASUREMENT_ID 한 줄에 'G-XXXXXXXXXX' 가 들어 있을 때만
     Google Analytics 4(gtag.js)로 전송합니다. 비어 있으면 외부 전송 0(로컬 기록만).
     ※ 절대 가짜 ID를 넣지 않습니다. 주차각 웹 스트림 https://davidok7.github.io/juchagak/
   · 프라이버시: 이름·전화번호·이메일 같은 개인식별 정보(PII)와 현재 위치 좌표(GPS)·
     등록한 출발지는 보내지 않습니다. 보내는 값은 공개 장소 ID(거점·주차장·입구 키),
     내비 앱 이름, 화면 이름, 캠페인 표시(utm_*)뿐입니다.
     GA4 는 IP 주소를 기록·저장하지 않습니다(Google 자동 익명 처리). 광고 시그널·개인화는 끕니다.
   · UTM(채널 유입): 주소의 utm_source·utm_medium·utm_campaign·utm_term·utm_content 를
     읽어 이 탭(세션) 동안 sessionStorage('juchagak.utm.v1')에 보존하고, 그 세션의 모든
     이벤트에 함께 실어 보냅니다. 새 UTM 링크로 다시 들어오면 그 값으로 갱신됩니다.
   · 차단·오프라인 안전: gtag.js 가 차단(광고 차단기 등)되거나 로드되지 않아도
     이 파일은 아무 예외도 던지지 않습니다(앱 에러 0). 모든 호출은 try/catch 로 감쌉니다.
   · 디버그: localhost·127.0.0.1 이거나 주소에 ?jga_debug=1 을 붙이면 콘솔에 찍고,
     최근 이벤트는 window.__jgaEvents (JGA.events()) 에 남습니다(메모리, 외부 전송 아님).
   · 내비 열기·앱 전환처럼 바로 화면을 떠나는 이벤트는 transport_type: 'beacon'
     (gtag.js 가 navigator.sendBeacon 사용)으로 보내 이탈 중에도 전달되게 합니다.

   API (app.js 에서 사용)
     JGA.pageView(extra?)            첫 화면 page_view 1회 (page_path·page_location·page_title + utm)
     JGA.screenView(route, extra?)   화면(라우트) 이동 시 screen_view
     JGA.track(name, params?)        이벤트 1건 (utm_* 자동 첨부, 절대 throw 안 함)
     JGA.utm()                       이 세션의 UTM {source, medium, campaign, term, content} 또는 null
     JGA.isLive()                    GA4 측정 ID가 유효한지(true=실제 전송)
     JGA.events()                    최근 이벤트 복사본 (디버그·검증용)
   ========================================================================= */
(function () {
  'use strict';

  /* ── 1. 설정 ─────────────────────────────────────────────────────────── */
  /* GA4 측정 ID — 주차각 웹(주차각 웹앱 속성 · 스트림 '주차각 웹' · 2026-12-30 생성).
     비우면 외부 전송이 완전히 꺼집니다. */
  var GA4_MEASUREMENT_ID = 'G-CG581YNZ52';

  var UTM_KEY = 'juchagak.utm.v1';     /* sessionStorage — 이 세션의 유입 채널 표시값 */
  var UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content'];
  var UTM_MAX = 100;                   /* GA4 이벤트 매개변수 문자열 권장 상한 */
  var EVENTS_MAX = 200;                /* window.__jgaEvents 에 남기는 최근 이벤트 수 */
  var GA_SRC = 'https://www.googletagmanager.com/gtag/js?id=';

  /* ── 2. 작은 도우미 (저장소가 막혀 있어도 절대 던지지 않음) ─────────── */
  function safeGet(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function safeSet(k, v) { try { sessionStorage.setItem(k, v); } catch (e) { /* 저장소 불가 → 이번 페이지에서만 */ } }
  function clip(v) { v = String(v == null ? '' : v); return v.length > UTM_MAX ? v.slice(0, UTM_MAX) : v; }
  function isLocalHost() {
    try { return location.hostname === 'localhost' || location.hostname === '127.0.0.1' || location.hostname === '[::1]'; }
    catch (e) { return false; }
  }
  function debugOn() {
    try {
      if (isLocalHost()) return true;
      var q = new URLSearchParams(location.search || '');
      return q.get('jga_debug') === '1';
    } catch (e) { return false; }
  }
  function hasUtmQuery() {
    try {
      var q = new URLSearchParams(location.search || '');
      for (var i = 0; i < UTM_KEYS.length; i++) if (q.get(UTM_KEYS[i])) return true;
    } catch (e) { /* noop */ }
    return false;
  }
  var MEM_UTM = null;   /* sessionStorage 가 막힌 환경(사생활 보호 모드 등)용 메모리 보관 */

  /* ── 3. UTM(채널 유입) — 읽기·보존 ───────────────────────────────────── */
  function readUtmQuery() {
    var out = null;
    try {
      var q = new URLSearchParams(location.search || '');
      UTM_KEYS.forEach(function (k) {
        var v = q.get(k);
        if (v) {
          if (!out) out = { source: '', medium: '', campaign: '', term: '', content: '' };
          out[k.slice(4)] = clip(v);
        }
      });
    } catch (e) { /* noop */ }
    return out;
  }
  function readUtmStore() {
    var raw = safeGet(UTM_KEY);
    if (raw) {
      try {
        var o = JSON.parse(raw);
        if (o && typeof o === 'object') {
          return { source: clip(o.source), medium: clip(o.medium), campaign: clip(o.campaign), term: clip(o.term), content: clip(o.content) };
        }
      } catch (e) { /* 깨진 값 → 무시하고 새로 */ }
    }
    return MEM_UTM ? {
      source: MEM_UTM.source, medium: MEM_UTM.medium, campaign: MEM_UTM.campaign,
      term: MEM_UTM.term, content: MEM_UTM.content
    } : null;
  }
  /* 페이지 열림 시 1회: 주소에 UTM 이 있으면 이 세션 값으로 저장(새 캠페인 링크로 들어오면 갱신) */
  function captureUtm() {
    try {
      var fresh = readUtmQuery();
      if (!fresh) return;
      MEM_UTM = fresh;
      safeSet(UTM_KEY, JSON.stringify(fresh));
    } catch (e) { /* noop */ }
  }
  /* 이 세션의 유입 채널 — 없으면 null. 모든 이벤트 매개변수에 utm_* 로 붙습니다. */
  function utm() {
    var u = readUtmStore();
    if (!u) return null;
    if (!u.source && !u.medium && !u.campaign && !u.term && !u.content) return null;
    return u;
  }
  function withUtm(params) {
    var p = {};
    if (params) {
      for (var k in params) {
        if (Object.prototype.hasOwnProperty.call(params, k) && params[k] != null) p[k] = params[k];
      }
    }
    var u = utm();
    if (u) {
      if (!('utm_source' in p) && u.source) p.utm_source = u.source;
      if (!('utm_medium' in p) && u.medium) p.utm_medium = u.medium;
      if (!('utm_campaign' in p) && u.campaign) p.utm_campaign = u.campaign;
      if (!('utm_term' in p) && u.term) p.utm_term = u.term;
      if (!('utm_content' in p) && u.content) p.utm_content = u.content;
    }
    return p;
  }

  /* ── 4. GA4 (gtag.js) 연결 — 측정 ID가 유효할 때만 ──────────────────── */
  function gaIdValid() { return /^G-[A-Z0-9]{4,20}$/.test(String(GA4_MEASUREMENT_ID || '')); }
  function initGa() {
    if (!gaIdValid()) return;
    try {
      window.dataLayer = window.dataLayer || [];
      window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
      if (!document.querySelector('script[data-jga-ga]')) {
        var s = document.createElement('script');
        s.async = true;
        s.setAttribute('data-jga-ga', '1');
        s.src = GA_SRC + encodeURIComponent(GA4_MEASUREMENT_ID);
        (document.head || document.documentElement).appendChild(s);
      }
      /* page_view 는 JGA.pageView() 가 app.js 부팅 직후 한 번만 직접 보냅니다(중복 방지).
         · v6.6.30 — 최신 gtag.js 는 config 옵션의 send_page_view:false 만으로는 자동 page_view 를
           막지 않아(실측: 시트 로드 직후 page_view 가 한 번 더 더해짐) gtag('set','send_page_view', false)
           를 gtag('js') 보다 먼저 호출합니다(공식 문서: set 은 js 보다 먼저). config 옵션도 함께 남깁니다.
         · allow_google_signals / allow_ad_personalization_signals = false : 광고·시그널 수집 끔
         · GA4 는 IP 주소를 저장하지 않습니다(자동). 구 UA의 anonymize_ip 플래그는 쓰지 않습니다. */
      window.gtag('set', 'send_page_view', false);
      window.gtag('js', new Date());
      window.gtag('config', GA4_MEASUREMENT_ID, {
        send_page_view: false,
        allow_google_signals: false,
        allow_ad_personalization_signals: false
      });
    } catch (e) { /* gtag 초기화 실패 → 로컬 기록만 */ }
  }

  /* ── 5. 이벤트 전송 ──────────────────────────────────────────────────── */
  window.__jgaEvents = window.__jgaEvents || [];
  function record(name, params, sent) {
    try {
      var arr = window.__jgaEvents;
      arr.push({ name: name, params: params, sent: !!sent, t: Date.now() });
      if (arr.length > EVENTS_MAX) arr.splice(0, arr.length - EVENTS_MAX);
    } catch (e) { /* noop */ }
  }
  function track(name, params) {
    try {
      if (!name || typeof name !== 'string') return;
      var p = withUtm(params);
      var sent = false;
      if (gaIdValid() && typeof window.gtag === 'function') {
        window.gtag('event', name, p);
        sent = true;
      }
      record(name, p, sent);
      if (debugOn() && window.console && console.info) console.info('[JGA]', name, p);
    } catch (e) { /* 분석은 앱을 절대 방해하지 않습니다 */ }
  }
  function pathNow() {
    try { return location.pathname + (location.hash || ''); } catch (e) { return ''; }
  }
  /* 첫 화면 page_view — page_location 에 utm 쿼리가 남아 있어 GA4 가 유입 채널을 자동 귀속합니다. */
  function pageView(extra) {
    var p = { page_path: pathNow(), page_location: (function () { try { return location.href; } catch (e) { return ''; } })(), page_title: (function () { try { return document.title; } catch (e) { return ''; } })() };
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k) && extra[k] != null) p[k] = extra[k];
    track('page_view', p);
  }
  /* 화면(라우트) 이동 — SPA 해시 라우팅(home·map·alts·calc·venue·alt) */
  function screenView(route, extra) {
    var p = { screen_name: String(route || ''), page_path: pathNow() };
    if (extra) for (var k in extra) if (Object.prototype.hasOwnProperty.call(extra, k) && extra[k] != null) p[k] = extra[k];
    track('screen_view', p);
  }
  function events() {
    try { return (window.__jgaEvents || []).slice(); } catch (e) { return []; }
  }

  /* ── 6. 웹→앱 CTA 링크 자동 계측 ───────────────────────────────────────
     앱 스토어(Play·App Store) 링크를 누르면 web_to_app_cta 로 기록합니다.
     (현재는 Play 공개 스위치 PLAY_PUBLIC_RELEASE 리다이렉트만 app.js 에서 따로 기록) */
  function bindStoreLinks() {
    try {
      document.addEventListener('click', function (e) {
        var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
        if (!a) return;
        var href = a.getAttribute('href') || '';
        if (/^https?:\/\/play\.google\.com\//i.test(href) || /^market:\/\//i.test(href)) {
          track('web_to_app_cta', { method: 'link', target: 'play_store', transport_type: 'beacon' });
        } else if (/^https?:\/\/apps\.apple\.com\//i.test(href)) {
          track('web_to_app_cta', { method: 'link', target: 'app_store', transport_type: 'beacon' });
        }
      }, true);
    } catch (e) { /* noop */ }
  }

  /* ── 7. 공개 API ─────────────────────────────────────────────────────── */
  window.JGA = {
    version: '1.0.0',
    measurementId: function () { return gaIdValid() ? GA4_MEASUREMENT_ID : ''; },
    isLive: function () { return gaIdValid(); },
    debug: debugOn,
    utm: utm,
    track: track,
    pageView: pageView,
    screenView: screenView,
    events: events
  };

  /* ── 8. 시작: UTM 먼저 잡고 GA4 연결 ─────────────────────────────────── */
  captureUtm();
  initGa();
  bindStoreLinks();
})();
