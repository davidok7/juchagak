/* =========================================================================
   주차각 v3 · app.js
   - 홈(신호등 + 기본빵 4요소) → 상세 페이지로 슬라이드 전환
   - 주차장 안내 지도(자체 벡터) 탭 → 핀을 누르면 아래 카드가 그 핀으로 바뀜
   - 우회 주차장 카드 → 상세(도보 동선 지도)
   ========================================================================= */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const pad = (n) => String(n).padStart(2, '0');

const ASSET = {
  olpark:  { hero: 'assets/olpark.jpg',  thumb: 'assets/olpark-t.jpg',  c1: '#2F6BFF', c2: '#86D8FF', short: '올림픽공원' },
  jamsil:  { hero: 'assets/jamsil.jpg',  thumb: 'assets/jamsil-t.jpg',  c1: '#0FA3B1', c2: '#9AE6D4', short: '잠실운동장' },
  gocheok: { hero: 'assets/gocheok.jpg', thumb: 'assets/gocheok-t.jpg', c1: '#6C5CE7', c2: '#BBAAFF', short: '고척돔' },
  coex:    { hero: 'assets/coex.jpg',    thumb: 'assets/coex-t.jpg',    c1: '#FF8A3D', c2: '#FFCE8A', short: '코엑스' },
  yeouido: { hero: 'assets/yeouido.jpg', thumb: 'assets/yeouido-t.jpg', c1: '#E4572E', c2: '#FFB08A', short: '여의도' }
};

const state = {
  venId: 'olpark',
  date: null,
  live: { weather: null, parking: null, at: null, mode: 'idle' },
  wx: null,
  hour: new Date().getHours(),
  pickHour: null,
  route: 'home',
  arg: null,
  depth: 0,
  mapFilter: 'all',
  mapPin: null,
  zoom: 1
};

const ROUTES = {
  home:  { title: '주차각', root: true },
  map:   { title: '주차장 지도', root: true },
  alts:  { title: '우회 주차장', root: true },
  venue: { title: '상세' },
  alt:   { title: '우회 주차장' },
  cafes: { title: '주변 카페' }
};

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
const eventsOn = (v, date) => v.events.filter((e) => e.date === date);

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
  const base = v.capacity * v.curve[dayType(date)][hour] / 100;
  const t = hour * 60 + 30;
  let ev = 0;
  eventsOn(v, date).forEach((e) => { ev += e.cars * parkedFraction(e, t); });
  const mult = weatherFactor(hour, date).mult;
  const raw = (base + ev) * mult;
  return { pct: clamp(Math.round(raw / v.capacity * 100), 0, 100) };
}
function series(v, date) {
  return Array.from({ length: 24 }, (_, h) => ({ h, ...occupancy(v, date, h) }));
}
function liveNowPct(v, date) {
  if (v.live !== 'ksponco' || state.live.parking == null || date !== isoDate()) return null;
  return clamp(Math.round(state.live.parking / v.capacity * 100), 0, 100);
}

/* ------------------------------------------------------- 지금 상태 한 덩어리 */
function statusNow(v, date) {
  const now = new Date();
  const today = date === isoDate();
  const curH = now.getHours();
  const livePct = liveNowPct(v, date);
  const s = series(v, date);
  const pct = livePct != null ? livePct : s[curH].pct;
  const scoped = today ? [{ h: curH, pct }, ...s.slice(curH + 1)] : s;
  const peak = scoped.reduce((a, b) => (b.pct > a.pct ? b : a), scoped[0]);
  const blocked = eventsOn(v, date).find((e) => e.blocksLot) || null;
  return {
    today, curH, pct, live: livePct != null, peak,
    level: levelOf(pct), peakLevel: levelOf(peak.pct), blocked,
    events: eventsOn(v, date)
  };
}

function computeVerdict(v, date) {
  const st = statusNow(v, date);
  if (st.blocked) {
    return { tone: 'blocked', word: '주차 불가', line: `${st.blocked.start} 공연 · 주차장 전면 통대관`, meta: '우회 주차장 3곳으로 안내할게요' };
  }
  const openMin = toMin(v.openFrom || '00:00');
  const arriveFor = (h, lead) => Math.max(openMin - 30, h * 60 - lead);
  const metaNow = st.today
    ? `지금 ${st.pct}%${st.live ? ` · 실시간 ${state.live.parking.toLocaleString()}대` : ''} · 최고 ${st.peak.pct}% (${pad(st.peak.h)}시)`
    : `최고 ${st.peak.pct}% (${pad(st.peak.h)}시) · 예상`;
  const curMin = new Date().getHours() * 60 + new Date().getMinutes();

  if (st.peakLevel.k === 4) {
    if (st.today && st.pct >= 90) {
      return { tone: 'bad', word: '만차', line: '지금 만차예요 · 우회주차를 보세요', meta: `지금 ${st.pct}%${st.live ? ' 실시간' : ''}` };
    }
    const arrive = arriveFor(st.peak.h, 90);
    const past = st.today && arrive <= curMin;
    return {
      tone: 'bad', word: '만차',
      line: past ? `${pad(st.peak.h)}시부터 만차예요 · 우회주차를 보세요` : `${hhmm(arrive)}까지 도착하면 여유`,
      meta: metaNow
    };
  }
  if (st.peakLevel.k === 3) {
    const arrive = arriveFor(st.peak.h, 60);
    const past = st.today && arrive <= curMin;
    return {
      tone: 'warn', word: '혼잡',
      line: past ? '지금이 가장 붐벼요' : `${hhmm(arrive)}까지 도착하면 한산해요`,
      meta: metaNow
    };
  }
  if (st.peakLevel.k === 2) {
    return { tone: 'ok', word: '보통', line: st.today ? `${pad(st.peak.h)}시 ${st.peak.pct}%까지 올라요` : `${pad(st.peak.h)}시에 가장 붐벼요`, meta: metaNow };
  }
  return { tone: 'ok', word: '여유', line: st.today ? '지금 여유로워요 · 바로 가도 좋아요' : '하루 종일 여유로워요', meta: metaNow };
}

/* ------------------------------------------------------------ 기본빵 4요소 */
const venue = () => VENUES.find((v) => v.id === state.venId);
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
  if (st.blocked) return { main: '0면', sub: '행사일 통대관 · 일반차 불가', tag: '불가', tone: 'bad' };
  if (st.live) {
    const remain = Math.max(0, cap - state.live.parking);
    return { main: `${remain.toLocaleString()}면`, sub: `${cap.toLocaleString()}면 중 · 실시간`, tag: '실시간', tone: levelOf(st.pct).tone };
  }
  const remain = Math.round(cap * (100 - st.pct) / 100);
  return { main: `약 ${remain.toLocaleString()}면`, sub: `${cap.toLocaleString()}면 중 · 추정`, tag: '추정', tone: levelOf(st.pct).tone };
}

function breadHTML(v, date, big) {
  const mv = mven(v);
  const p = mv.price || { main: v.fee, sub: '', note: '' };
  const e = mv.entry || { gate: '', lot: '', walk: '', note: '' };
  const s = seatsOf(v, date);
  const st = statusNow(v, date);
  const cls = big ? 'bread4 big4' : 'bread4';
  return `<div class="${cls}">
    <div class="bc bFee"><span class="bk">금액</span><b>${p.main}</b><i>${p.short || p.sub}</i></div>
    <div class="bc bPath"><span class="bk">진입 동선</span><b>${e.gate} → ${e.lot}</b><i>${e.walk}</i></div>
    <div class="bc bSeat"><span class="bk">자리</span><b>${s.main}</b><i>${s.sub}</i></div>
    <div class="bc bBusy"><span class="bk">붐빔</span><b>${st.blocked ? '불가' : st.level.label} · ${pad(st.peak.h)}시 피크</b><i>최고 ${st.peak.pct}%</i></div>
  </div>`;
}

/* -------------------------------------------------------------- 길안내 URL */
function navUrls(name, lat, lng) {
  const n = encodeURIComponent(name);
  return {
    tmap: `tmap://route?referrer=com.skt.Tmap&goalx=${lng}&goaly=${lat}&goalname=${n}`,
    kakao: `kakaonavi://navigate?name=${n}&x=${lng}&y=${lat}&coordType=wgs84`,
    web: `https://map.kakao.com/link/to/${n},${lat},${lng}`
  };
}
function navButtons(name, lat, lng, small) {
  const u = navUrls(name, lat, lng);
  return `<div class="nav3 ${small ? 'sm' : ''}">
    <a class="navBtn" href="${u.tmap}" aria-label="티맵으로 ${name} 길안내">
      <span class="ico tmap"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19c6 0 5-14 11-14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><circle cx="18" cy="5" r="2.6" fill="currentColor"/><circle cx="5" cy="19" r="2.6" fill="currentColor"/></svg></span>
      <span>티맵</span></a>
    <a class="navBtn" href="${u.kakao}" aria-label="카카오내비로 ${name} 길안내">
      <span class="ico kakao"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 20 21 12 16.5 4 21Z" fill="currentColor"/></svg></span>
      <span>카카오내비</span></a>
    <a class="navBtn" href="${u.web}" target="_blank" rel="noopener" aria-label="카카오맵에서 ${name} 보기">
      <span class="ico map"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11Z" fill="currentColor"/><circle cx="12" cy="11" r="2.6" fill="#fff"/></svg></span>
      <span>카카오맵</span></a>
  </div>`;
}

/* --------------------------------------------------------------- 실시간 */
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

let retryTimer = null;

async function loadLive(isRetry = false) {
  const chip = $('#liveChip');
  chip.classList.add('spin');
  state.hour = new Date().getHours();
  let weather = null, parking = null, mode = 'fail';

  if (typeof window.initialData !== 'undefined') {
    try {
      const r = await fetch('api/live', { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        weather = j.weather || null;
        parking = (j.parking && typeof j.parking.olpark === 'number') ? j.parking.olpark : null;
        if (weather) mode = 'backend';
      }
    } catch (e) { /* 백엔드 없음 — 직접 호출로 */ }
  }

  if (!weather) {
    try {
      const r = await fetch(LIVE_ENDPOINTS.weather, { cache: 'no-store' });
      if (r.ok) { weather = await r.json(); mode = 'direct'; }
    } catch (e) { /* CORS·네트워크 실패 */ }
  }
  if (parking == null) {
    try {
      const r = await fetch(LIVE_ENDPOINTS.ksponco, { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        const n = Array.isArray(j) ? j[0]?.parking_sum : j?.parking_sum;
        if (typeof n === 'number') parking = n;
        if (mode === 'fail' && weather) mode = 'direct';
      }
    } catch (e) { /* 실패 → 예측치로 */ }
  }

  const gotWx = !!weather, gotPark = parking != null;
  if (!weather && state.live.weather) { weather = state.live.weather; mode = state.live.mode; }
  if (parking == null && state.live.parking != null) parking = state.live.parking;

  state.live = { weather, parking, at: (gotWx || gotPark) ? new Date() : (state.live.at || new Date()), mode };
  state.wx = normalizeWeather(weather);
  chip.classList.remove('spin');
  renderLiveChips();
  render();

  const failed = !gotWx || !gotPark;
  if (failed && !isRetry) {
    clearTimeout(retryTimer);
    retryTimer = setTimeout(() => loadLive(true), 4000);
  }
  if (!failed) { clearTimeout(retryTimer); retryTimer = null; }
}

function renderLiveChips() {
  const chip = $('#liveChip'), txt = $('#liveTxt'), wxChip = $('#wxChip');
  const { weather, at } = state.live;
  chip.classList.remove('on', 'fail');
  if (weather && at) {
    chip.classList.add('on');
    txt.textContent = `실시간 ${pad(at.getHours())}:${pad(at.getMinutes())}`;
  } else {
    chip.classList.add('fail');
    txt.textContent = '예측 기준';
  }
  wxChip.textContent = weather ? `${Math.round(weather.current.temperature_2m)}°` : '–';
}

/* ------------------------------------------------------------------- 라우터 */
function go(route) {
  location.hash = '#/' + route;
}

function parseHash() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, '')) || 'home';
  const [route, arg] = h.split('/');
  return { route: ROUTES[route] ? route : 'home', arg };
}

function onRoute() {
  const prev = state.depth;
  const prevRoute = state.route;
  const { route, arg } = parseHash();
  state.route = route;
  state.arg = arg;
  state.depth = ROUTES[route].root ? 0 : 1;
  const dir = state.depth > prev ? 'push' : state.depth < prev ? 'pop' : 'fade';
  if (route === 'alt') state.mapPin = null;
  if (route !== 'map') state.zoom = 1;
  if (state.depth > prev && ROUTES[prevRoute] && ROUTES[prevRoute].root) navStack.push(prevRoute);
  render(dir);
  $('#view').scrollTop = 0;
  window.scrollTo(0, 0);
}

const navStack = [];

/* ------------------------------------------------------------------- 렌더 */
let animClass = '';

function render(dir) {
  const view = $('#view');
  const v = venue();
  let html = '';

  if (state.route === 'home') html = homeHTML(v);
  else if (state.route === 'map') html = mapPageHTML(v);
  else if (state.route === 'alts') html = altsHTML(v);
  else if (state.route === 'venue') html = venueHTML(v);
  else if (state.route === 'alt') html = altDetailHTML(v, Number(state.arg || 0));
  else if (state.route === 'cafes') html = cafesHTML(v);

  view.innerHTML = html;
  view.classList.toggle('noscroll', state.route === 'map');
  document.getElementById('app').classList.toggle('sub', state.depth > 0);
  $('#backBtn').hidden = state.depth === 0;
  $('#barTitle').textContent = state.depth === 0 ? '주차각' : (ROUTES[state.route].title === '상세' ? ASSET[v.id].short : ROUTES[state.route].title);
  $$('#tabbar .tab').forEach((b) => {
    const on = (state.route === 'map' && b.dataset.tab === 'map')
      || (state.route === 'alts' && b.dataset.tab === 'alts')
      || (['home', 'venue', 'cafes', 'alt'].includes(state.route) && b.dataset.tab === 'home');
    b.classList.toggle('on', on);
    b.setAttribute('aria-selected', String(on));
  });
  if (state.zoom !== 1 && state.route === 'map') applyZoom();

  if (dir && dir !== 'fade') {
    animClass = dir === 'push' ? 'anim-push' : 'anim-pop';
    view.classList.remove('anim-push', 'anim-pop');
    void view.offsetWidth;
    view.classList.add(animClass);
  } else if (dir === 'fade') {
    view.classList.remove('anim-push', 'anim-pop');
  }
  bindPage();
}

/* 미니 지도에는 추천 입구와 추천 주차장만 (핀 겹침 없이 크게) */
function miniVenue(mv) {
  const keep = new Set([(mv.route || {}).from, (mv.route || {}).to].filter(Boolean));
  return Object.assign({}, mv, { pins: (mv.pins || []).filter((p) => keep.has(p.id)), alts: [] });
}

/* --------------------------------------------------------------- 홈 화면 */
function homeHTML(v) {
  const st = statusNow(v, state.date);
  const ver = computeVerdict(v, state.date);
  const a = ASSET[v.id];
  const mv = mven(v);
  const nextAlt = v.alts[0];
  const w = walkMin(v, nextAlt);
  const cafe = v.cafes[0];
  const cw = walkMin(v, cafe);

  return `
  <section class="pick">
    <div class="secHead"><h2>어디 가나요?</h2><span class="secTag">5개 거점</span></div>
    <div class="rail" id="venueRail" role="group" aria-label="거점 선택">${venueChips(v)}</div>
  </section>

  <section class="when">
    <div class="secHead"><h2>언제 가나요?</h2><span class="secTag">${md(state.date)} ${DAY_KO[new Date(state.date + 'T00:00:00').getDay()]}요일</span></div>
    <div class="rail dates" id="dateRail" role="group" aria-label="날짜 선택">${dateChips(v)}</div>
  </section>

  <article class="heroCard" data-tone="${ver.tone}">
    <div class="heroPhoto" style="background:linear-gradient(140deg,${a.c1},${a.c2})">
      <img src="${a.hero}" alt="${v.name} 사진" onerror="this.remove()" />
      <div class="shade"></div>
      <span class="lvlBadge"><i style="background:${toneColor(ver.tone)}"></i><b>${ver.word}</b></span>
      <div class="heroTitle">
        <h1>${v.name}</h1>
        <p>${v.sub}</p>
      </div>
    </div>
    <div class="heroBody">
      <div class="verdict2">
        <div class="light" aria-hidden="true"><span class="lamp l1"></span><span class="lamp l2"></span><span class="lamp l3"></span></div>
        <div class="vTxt">
          <p class="vWord">${ver.word}</p>
          <p class="vLine">${ver.line}</p>
          <p class="vMeta">${ver.meta}</p>
        </div>
      </div>
      ${breadHTML(v, state.date)}
      <div class="heroCta">
        <button class="cta" type="button" data-act="page" data-route="venue">상세 동선·요금 보기</button>
        <button class="cta ghost" type="button" data-act="page" data-route="map">지도로 보기</button>
      </div>
    </div>
  </article>

  <div class="mapPreview" data-act="page" data-route="map" role="button" tabindex="0" aria-label="${v.name} 주차장 안내 지도 열기">
    <div class="miniMap">${mapSVG(mv, { H: 226, mini: true, filter: 'lot', active: (mv.route || {}).to || null })}</div>
    <div class="mpFoot">
      <div><b>주차장 안내 지도</b><span>입구 → 추천 주차장 → 우회 3곳</span></div>
      <span class="mpGo">열기</span>
    </div>
  </div>

  <article class="listCard">
    <div class="cardTop"><b>만차면 여기</b><span>도보 ${w.min != null ? w.min + '분' : '10분+'} · ${nextAlt.cap.toLocaleString()}면</span></div>
    <button class="rowBtn" type="button" data-act="alt" data-i="0" aria-label="${nextAlt.name} 상세 보기">
      <span class="rank">1</span>
      <span class="rowMain">
        <b>${nextAlt.name}</b>
        <em>${nextAlt.fee.replace(/\\([^)]*\\)/g, '').split('·')[0].trim()} · ${nextAlt.hours.split('·')[0].trim()}</em>
      </span>
      <span class="ar">›</span>
    </button>
    <button class="more" type="button" data-act="page" data-route="alts">우회 주차장 ${v.alts.length}곳 전체 보기</button>
  </article>

  <article class="listCard">
    <div class="cardTop"><b>일찍 왔다면</b><span>도보 ${cw.min != null ? cw.min + '분' : '10분+'}</span></div>
    <button class="rowBtn" type="button" data-act="page" data-route="cafes" aria-label="주변 카페 보기">
      <span class="rank cafe">☕</span>
      <span class="rowMain"><b>${cafe.name}</b><em>${cafe.addr}</em></span>
      <span class="ar">›</span>
    </button>
    <button class="more" type="button" data-act="page" data-route="cafes">주변 카페 ${v.cafes.length}곳</button>
  </article>

  <p class="footNote">금액·면수는 운영기관 공개 안내 기준(2026-12) · 혼잡도와 빈자리는 예측/추정입니다.</p>
  `;
}

function venueChips(v) {
  return VENUES.map((x) => {
    const a = ASSET[x.id];
    const on = x.id === v.id;
    const st = statusNow(x, state.date);
    const dot = st.blocked ? '#8B9AA8' : toneColor(st.level.tone);
    return `<button class="venue ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}"
      aria-pressed="${on}" aria-label="${x.name} 주차각 보기">
      <span class="th" style="background:linear-gradient(140deg,${a.c1},${a.c2})">
        <img src="${a.thumb}" alt="${x.name} 사진" onerror="this.remove()" />
        <i class="vdot" style="background:${dot}"></i>
      </span>
      <b>${a.short}</b>
    </button>`;
  }).join('');
}

function dateChips(v) {
  const today = isoDate();
  const tomorrow = isoDate(new Date(Date.now() + 864e5));
  const base = Array.from({ length: 7 }, (_, i) => isoDate(new Date(Date.now() + i * 864e5)));
  const extra = [...new Set(v.events.map((e) => e.date))]
    .filter((d) => !base.includes(d) && d >= today).sort().slice(0, 3);
  const days = [...base, ...extra];
  return days.map((d) => {
    const dObj = new Date(d + 'T00:00:00');
    const hasEv = v.events.some((e) => e.date === d);
    const label = d === today ? '오늘' : d === tomorrow ? '내일' : extra.includes(d) ? '행사' : DAY_KO[dObj.getDay()] + '요일';
    const on = d === state.date;
    return `<button class="date ${on ? 'on' : ''} ${hasEv ? 'ev' : ''}" type="button"
      data-act="date" data-d="${d}" aria-pressed="${on}"
      aria-label="${dObj.getMonth() + 1}월 ${dObj.getDate()}일 ${label}">
      <b>${label}</b><span>${md(d)}</span></button>`;
  }).join('');
}

/* ----------------------------------------------------------- 거점 상세 페이지 */
function venueHTML(v) {
  const mv = mven(v);
  const st = statusNow(v, state.date);
  const s = seatsOf(v, state.date);
  const a = ASSET[v.id];
  const p = mv.price;
  const e = mv.entry;
  const ver = computeVerdict(v, state.date);

  return `
  <div class="subHero" style="background:linear-gradient(140deg,${a.c1},${a.c2})">
    <img src="${a.hero}" alt="${v.name} 사진" onerror="this.remove()" />
    <div class="shade"></div>
    <span class="lvlBadge"><i style="background:${toneColor(ver.tone)}"></i><b>${ver.word}</b></span>
    <div class="heroTitle"><h1>${v.name}</h1><p>${v.sub}</p></div>
  </div>

  <section class="big4Wrap">
    <div class="b4" data-kind="fee">
      <div class="b4h"><span class="b4i">₩</span>금액</div>
      <div class="b4m">${p.main}</div>
      <p class="b4s">${p.sub}</p>
      <p class="b4n">${p.note}</p>
    </div>
    <div class="b4" data-kind="path">
      <div class="b4h"><span class="b4i">↱</span>위치 & 진입 동선</div>
      <div class="b4m">${e.gate} → ${e.lot}</div>
      <p class="b4s">${e.walk}</p>
      <p class="b4n">${e.note}</p>
    </div>
    <div class="b4" data-kind="seat">
      <div class="b4h"><span class="b4i">P</span>자리</div>
      <div class="b4m">${s.main}</div>
      <p class="b4s">${s.sub}</p>
      <div class="seatBar"><i style="width:${Math.max(4, 100 - st.pct)}%;--c:${toneColor(s.tone)}"></i></div>
    </div>
    <div class="b4" data-kind="busy">
      <div class="b4h"><span class="b4i">●</span>붐빔</div>
      <div class="b4m">${st.blocked ? '주차 불가' : st.level.label}</div>
      <p class="b4s">${st.blocked ? '공연일 통대관' : `${pad(st.peak.h)}시 최고 ${st.peak.pct}%`}</p>
      <div class="light big" aria-hidden="true"><span class="lamp l1"></span><span class="lamp l2"></span><span class="lamp l3"></span></div>
    </div>
  </section>

  <section class="card mapBox">
    <div class="cardTop"><b>주차장 안내 지도</b><span>핀을 눌러보세요</span></div>
    <div class="mapStage short" id="mapStage">${mapSVG(mv, { H: 280, active: (mv.route || {}).to || null, filter: 'lot', onlyGate: (mv.route || {}).from })}</div>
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

  <section class="card">
    <div class="cardTop"><b>길안내</b><span>${v.anchor.label}</span></div>
    ${navButtons(v.name, v.anchor.lat, v.anchor.lng)}
  </section>

  <p class="footNote">${v.capNote} · ${v.hours}</p>
  `;
}

function stripHTML(v) {
  const s = series(v, state.date);
  const today = state.date === isoDate();
  const blocked = eventsOn(v, state.date).some((e) => e.blocksLot);
  if (blocked) {
    return `<div class="blockedNote">공연 준비로 주차장을 일반 차량에 열지 않는 날이에요 · 우회주차 3곳을 보세요</div>`;
  }
  const peak = s.reduce((a, b) => (b.pct > a.pct ? b : a), s[0]);
  const sel = state.pickHour;
  const head = sel != null
    ? `${pad(sel)}시 ${levelOf(s[sel].pct).label} ${s[sel].pct}%`
    : `${pad(peak.h)}시 최고 ${peak.pct}%`;
  const bars = s.map((d) => {
    const lv = levelOf(d.pct);
    const past = today && d.h < state.hour;
    const on = sel === d.h;
    return `<button class="b ${past ? 'past' : ''} ${on ? 'on' : ''}" type="button" data-act="hour" data-h="${d.h}"
      style="height:${Math.max(5, d.pct)}%;--c:${lv.color}"
      aria-label="${pad(d.h)}시 ${lv.label} ${d.pct}%"></button>`;
  }).join('');
  return `<div class="barsBody">
    <div class="bars" role="img" aria-label="${v.name} ${md(state.date)} 시간대별 혼잡 예측">${bars}</div>
    <div class="axis"><span>0시</span><span>6시</span><span>12시</span><span>18시</span><span>23시</span></div>
    <p class="barHead" id="peakTxt2">${head}</p>
  </div>`;
}

function eventsHTML(v) {
  const evs = eventsOn(v, state.date);
  if (!evs.length) {
    const next = v.events.filter((e) => e.date > state.date).sort((a, b) => (a.date < b.date ? -1 : 1))[0];
    return next
      ? `<button class="evNext" type="button" data-act="date" data-d="${next.date}">
           <span class="tag2">다음 행사</span>
           <span class="t">${md(next.date)} ${DAY_KO[new Date(next.date + 'T00:00:00').getDay()]}</span>
           <span class="n">${next.title}</span><span class="ar">›</span>
         </button>`
      : `<p class="evNone">이 날짜엔 확인된 행사가 없어요</p>`;
  }
  return evs.slice(0, 4).map((e) => `<div class="ev">
      <span class="t">${e.start}</span>
      <span class="n">${e.title}</span>
      <span class="h">${e.hall}</span>
    </div>`).join('');
}

/* --------------------------------------------------------------- 지도 페이지 */
function mapPageHTML(v) {
  const mv = mven(v);
  const pin = currentPin(v);
  return `
  <div class="mapPage">
    <div class="mapTop">
      <div class="rail mini" role="group" aria-label="거점 선택">${VENUES.map((x) => {
        const a = ASSET[x.id];
        const on = x.id === v.id;
        return `<button class="mchip ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}" aria-pressed="${on}">
          <span class="mth" style="background:linear-gradient(140deg,${a.c1},${a.c2})"><img src="${a.thumb}" alt="" onerror="this.remove()" /></span>
          ${a.short}</button>`;
      }).join('')}</div>
      <div class="filters" role="group" aria-label="지도 필터">
        ${[['all', '전체'], ['lot', '주차장'], ['gate', '입구'], ['alt', '우회']].map(([k, t]) =>
          `<button class="filter ${state.mapFilter === k ? 'on' : ''}" type="button" data-act="filter" data-f="${k}" aria-pressed="${state.mapFilter === k}">${t}</button>`).join('')}
      </div>
    </div>

    <div class="mapStage tall" id="mapStage">
      ${mapSVG(mv, { H: 420, active: state.mapPin, filter: state.mapFilter })}
      <div class="zoomCtl">
        <button type="button" data-act="zoom" data-z="in" aria-label="지도 확대">＋</button>
        <button type="button" data-act="zoom" data-z="out" aria-label="지도 축소">−</button>
        <button type="button" data-act="zoom" data-z="reset" aria-label="지도 원래대로">⌖</button>
      </div>
    </div>

    <div class="pinCard" id="pinCard">${pinCardHTML(v, pin)}</div>
  </div>`;
}

function currentPin(v) {
  if (!state.mapPin) return null;
  if (state.mapPin.startsWith('alt')) {
    const i = Number(state.mapPin.slice(3));
    return v.alts[i] ? { kind: 'alt', i, data: v.alts[i] } : null;
  }
  const p = (mven(v).pins || []).find((x) => x.id === state.mapPin);
  return p ? { kind: 'pin', data: p } : null;
}

function pinCardHTML(v, pin) {
  const mv = mven(v);
  const rec = (mv.route || {}).to;
  if (!pin) {
    const p = (mv.pins || []).find((x) => x.id === rec) || (mv.pins || [])[0];
    return p ? pinBodyHTML(v, p, true) : '';
  }
  if (pin.kind === 'alt') {
    const a = pin.data;
    const w = walkMin(v, a);
    const free = freeOf(v, a);
    return `<div class="pcHead">
        <span class="pcTag alt">우회</span><b>${a.name}</b>
        <button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>
      </div>
      <div class="pc4">
        <div><span>금액</span><b>${a.fee.split('·')[0].trim()}</b></div>
        <div><span>거리</span><b>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</b></div>
        <div><span>자리</span><b>약 ${free}%</b></div>
        <div><span>운영</span><b>${a.hours.split('·')[0].trim()}</b></div>
      </div>
      <p class="pcNote">${a.why}</p>
      <div class="pcAct">
        <button class="cta" type="button" data-act="alt" data-i="${pin.i}">상세 보기</button>
        <a class="cta ghost" href="${navUrls(a.name, a.lat, a.lng).web}" target="_blank" rel="noopener">카카오맵</a>
      </div>`;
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

  if (p.kind === 'gate') {
    return `<div class="pcHead">
        ${isDefault ? '<span class="pcTag rec">추천 진입</span>' : '<span class="pcTag gate">입구</span>'}<b>${p.name}</b>
        ${isDefault ? '' : '<button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>'}
      </div>
      <p class="pcNote">${p.note}</p>
      <div class="pc4">
        <div><span>연결 구역</span><b>${(mv.entry || {}).lot || '–'}</b></div>
        <div><span>진입 동선</span><b>${p.label} → ${(mv.entry || {}).lot || '–'}</b></div>
        <div><span>자리</span><b>${s.main}</b></div>
        <div><span>붐빔</span><b>${st.blocked ? '불가' : st.level.label}</b></div>
      </div>
      <div class="pcAct">
        <a class="cta" href="${navUrls(navName, v.anchor.lat, v.anchor.lng).tmap}">티맵</a>
        <a class="cta ghost" href="${navUrls(navName, v.anchor.lat, v.anchor.lng).web}" target="_blank" rel="noopener">카카오맵</a>
      </div>`;
  }

  return `<div class="pcHead">
      ${isRec ? '<span class="pcTag rec">추천</span>' : '<span class="pcTag lot">주차장</span>'}<b>${p.name}</b>
      <span class="pcCap">${p.cap ? p.cap.toLocaleString() + '면' : '면수 미공개'}</span>
      ${isDefault ? '' : '<button class="pcClose" type="button" data-act="pin" data-pin="" aria-label="닫기">×</button>'}
    </div>
    <div class="pc4">
      <div><span>금액</span><b>${mv.price.main}</b></div>
      <div><span>진입</span><b>${p.gate === p.label ? p.label + ' 진입' : p.gate + ' → ' + p.label}</b></div>
      <div><span>자리</span><b>${p.cap ? '약 ' + Math.round(p.cap * (100 - st.pct) / 100).toLocaleString() + '면' : s.main}</b></div>
      <div><span>붐빔</span><b>${st.blocked ? '불가' : st.level.label + ' · ' + st.pct + '%'}</b></div>
    </div>
    <p class="pcNote">${p.note}</p>
    <div class="pcAct">
      <a class="cta" href="${navUrls(navName, v.anchor.lat, v.anchor.lng).tmap}">티맵</a>
      <a class="cta ghost" href="${navUrls(navName, v.anchor.lat, v.anchor.lng).kakao}">카카오내비</a>
      <a class="cta ghost" href="${navUrls(navName, v.anchor.lat, v.anchor.lng).web}" target="_blank" rel="noopener">카카오맵</a>
    </div>`;
}

function applyZoom() {
  const svg = $('#mapStage svg');
  if (!svg) return;
  const H = 420;
  const s = state.zoom;
  svg.setAttribute('viewBox', `${(MAPW - MAPW / s) / 2} ${(H - H / s) / 2} ${MAPW / s} ${H / s}`);
}

/* ------------------------------------------------------------- 우회 주차장 */
function freeOf(v, a) {
  const s = series(v, state.date);
  const peak = Math.max(...s.map((x) => x.pct));
  const isWeekend = ['saturday', 'sunday'].includes(dayType(state.date));
  const rain = weatherFactor(12, state.date).mult > 1;
  return clamp(Math.round(a.freeBase + (65 - peak) * 0.2 - (isWeekend ? 8 : 0) - (rain ? 5 : 0)), 3, 92);
}

function altsHTML(v) {
  const a0 = ASSET[v.id];
  return `
  <div class="altsHead">
    <div class="rail mini" role="group" aria-label="거점 선택">${VENUES.map((x) => {
      const a = ASSET[x.id];
      const on = x.id === v.id;
      return `<button class="mchip ${on ? 'on' : ''}" type="button" data-act="venue" data-id="${x.id}" aria-pressed="${on}">
        <span class="mth" style="background:linear-gradient(140deg,${a.c1},${a.c2})"><img src="${a.thumb}" alt="" onerror="this.remove()" /></span>
        ${a.short}</button>`;
    }).join('')}</div>
    <p class="altsLine">${v.name}이 만차일 때 · ${md(state.date)} 기준</p>
  </div>
  ${v.alts.map((a, i) => {
    const w = walkMin(v, a);
    const free = freeOf(v, a);
    const lv = free >= 55 ? LEVELS[0] : free >= 30 ? LEVELS[1] : free >= 12 ? LEVELS[2] : LEVELS[3];
    const fee = a.fee.replace(/\([^)]*\)/g, '').split('·')[0].trim();
    return `<article class="altCard">
      <button class="altTop" type="button" data-act="alt" data-i="${i}" aria-label="${a.name} 상세 보기">
        <span class="rank">${i + 1}</span>
        <span class="altName">${a.name}</span>
        <span class="altWalk">${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span>
      </button>
      <div class="alt4">
        <div><span>금액</span><b>${fee}</b></div>
        <div><span>면수</span><b>${a.cap.toLocaleString()}면${a.capEst ? '(추정)' : ''}</b></div>
        <div><span>빈자리</span><b style="color:${lv.color === 'var(--green)' ? '#0E9C68' : lv.color}">약 ${free}%</b></div>
        <div><span>운영</span><b>${a.hours.split('·')[0].trim()}</b></div>
      </div>
      <div class="altBarWrap"><span class="altBar"><i style="width:${free}%;--c:${lv.color}"></i></span><em>${a.kind}</em></div>
      <div class="altActions">
        <button class="cta" type="button" data-act="alt" data-i="${i}">상세 보기</button>
        <a class="cta ghost" href="${navUrls(a.name, a.lat, a.lng).tmap}">티맵</a>
      </div>
    </article>`;
  }).join('')}
  <p class="footNote">빈자리 %는 면수·요금·거리로 계산한 추정치예요 · 실시간 잔여면수 아님</p>
  <p class="footNote">출처: ${v.sources}</p>
  `;
}

function altDetailHTML(v, i) {
  const a = v.alts[i] || v.alts[0];
  const w = walkMin(v, a);
  const free = freeOf(v, a);
  const mv = mven(v);
  return `
  <div class="subHero small" style="background:linear-gradient(140deg,${ASSET[v.id].c1},${ASSET[v.id].c2})">
    <div class="heroTitle"><h1>${a.name}</h1><p>${a.kind} · ${a.addr}</p></div>
  </div>

  <section class="card mapBox">
    <div class="cardTop"><b>${v.name}에서 걷는 길</b><span>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span></div>
    <div class="mapStage short">${mapSVG(mv, { H: 280, active: 'alt' + i, filter: 'alt', walkTo: a, onlyAlt: i })}</div>
    <p class="mapNote">파란 점선이 도보 동선, 초록 원이 거점 본체입니다. 핀 위치는 실제 좌표 기준 약도예요.</p>
  </section>

  <section class="big4Wrap">
    <div class="b4" data-kind="fee">
      <div class="b4h"><span class="b4i">₩</span>금액</div>
      <div class="b4m">${a.fee.split('·')[0].trim()}</div>
      <p class="b4s">${a.fee.split('·').slice(1).join('·').trim() || '추가 요금 없음'}</p>
      <p class="b4n">${a.hours}</p>
    </div>
    <div class="b4" data-kind="path">
      <div class="b4h"><span class="b4i">↱</span>위치 & 동선</div>
      <div class="b4m">${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</div>
      <p class="b4s">${v.anchor.label} 기준 직선 ${w.m}m</p>
      <p class="b4n">${a.addr}</p>
    </div>
    <div class="b4" data-kind="seat">
      <div class="b4h"><span class="b4i">P</span>자리</div>
      <div class="b4m">약 ${free}%</div>
      <p class="b4s">${a.cap.toLocaleString()}면${a.capEst ? ' (추정)' : ''} · 추정</p>
      <div class="seatBar"><i style="width:${free}%;--c:${free >= 55 ? 'var(--green)' : free >= 30 ? 'var(--amber)' : 'var(--red)'}"></i></div>
    </div>
    <div class="b4" data-kind="busy">
      <div class="b4h"><span class="b4i">●</span>이럴 때 씀</div>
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
  </section>
  `;
}

/* ------------------------------------------------------------------ 카페 */
function cafesHTML(v) {
  return `
  <div class="altsHead">
    <p class="altsLine">${v.name} 근처 · 도보 10분 안쪽</p>
  </div>
  ${v.cafes.map((c) => {
    const w = walkMin(v, c);
    return `<article class="cafeCard">
      <div class="cafeTop"><b>${c.name}</b><span>${w.min != null ? '도보 ' + w.min + '분' : (w.m / 1000).toFixed(1) + 'km'}</span></div>
      <p class="cafeAddr">${c.addr}</p>
      <p class="cafeNote">${c.note}</p>
      <div class="altActions">
        <a class="cta" href="${navUrls(c.name, c.lat, c.lng).tmap}">티맵</a>
        <a class="cta ghost" href="${navUrls(c.name, c.lat, c.lng).web}" target="_blank" rel="noopener">카카오맵</a>
      </div>
    </article>`;
  }).join('')}
  `;
}

/* ------------------------------------------------------------- 이벤트 바인딩 */
function bindPage() {
  const view = $('#view');

  view.onclick = (e) => {
    const mp = e.target.closest('.mp[data-pin]');
    if (mp) {
      const pin = mp.dataset.pin;
      if (state.route === 'map') { selectPin(pin); return; }
      /* 다른 화면의 핀을 누르면 그 핀을 연 채로 지도 화면으로 넘어갑니다 */
      state.mapPin = pin; go('map'); return;
    }
    const el = e.target.closest('[data-act]');
    if (!el) return;
    const act = el.dataset.act;

    if (act === 'venue') {
      const id = el.dataset.id;
      if (id === state.venId) return;
      state.venId = id;
      state.pickHour = null;
      state.mapPin = null;
      state.zoom = 1;
      render(null);
      if (state.route === 'home' || state.route === 'map' || state.route === 'alts') $('#view').scrollTop = 0;
      return;
    }
    if (act === 'date') {
      state.date = el.dataset.d;
      state.pickHour = null;
      render(null);
      return;
    }
    if (act === 'page') {
      go(el.dataset.route);
      return;
    }
    if (act === 'alt') {
      go('alt/' + el.dataset.i);
      return;
    }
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
      state.mapFilter = el.dataset.f;
      state.mapPin = null;
      render(null);
      return;
    }
    if (act === 'pin') {
      selectPin(el.dataset.pin || null);
      return;
    }
    if (act === 'zoom') {
      const z = el.dataset.z;
      state.zoom = z === 'reset' ? 1 : clamp(state.zoom + (z === 'in' ? 0.35 : -0.35), 1, 2.4);
      applyZoom();
      return;
    }
  };

  view.onkeydown = (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const mp = e.target.closest('.mp[data-pin]');
    if (mp) { e.preventDefault(); mp.dispatchEvent(new MouseEvent('click', { bubbles: true })); return; }
    const el = e.target.closest('[role="button"][data-act], [data-act][tabindex]');
    if (!el) return;
    e.preventDefault();
    el.click();
  };
}

/* 지도 핀 선택 — 지도와 아래 카드만 다시 그립니다 */
function selectPin(pin) {
  state.mapPin = pin || null;
  const v = venue();
  const mv = mven(v);
  const stage = $('#mapStage');
  if (stage) {
    stage.querySelectorAll('svg').forEach((s) => s.remove());
    stage.insertAdjacentHTML('afterbegin', mapSVG(mv, {
      H: state.route === 'map' ? 420 : 300,
      active: state.mapPin, filter: state.mapFilter
    }));
    if (state.zoom !== 1) applyZoom();
  }
  const card = $('#pinCard');
  if (card) card.innerHTML = pinCardHTML(v, currentPin(v));
}

/* ------------------------------------------------------------- 정보 시트 */
const WMO_SHORT = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '안개', 51: '이슬비', 53: '이슬비', 55: '이슬비', 61: '약한 비', 63: '비', 65: '강한 비', 71: '약한 눈', 73: '눈', 75: '많은 눈', 80: '소나기', 81: '소나기', 82: '강한 소나기', 95: '천둥번개', 96: '천둥번개' };

function openSheet() {
  const v = venue();
  const w = state.wx;
  const { parking, at, mode } = state.live;
  const f = weatherFactor(state.hour, state.date);
  const evs = eventsOn(v, state.date);
  const pp = w ? w.pp[`${state.date}T${pad(state.hour)}:00`] : null;

  $('#sheetBody').innerHTML = `
    <h3>이 화면의 숫자</h3>
    <p><span class="tag live">실시간</span>브라우저(또는 미니앱 백엔드)가 방금 받아온 값 — 서울 날씨 Open-Meteo, 올림픽공원 주차대수 한국체육산업개발 공개 API.</p>
    <p><span class="tag est">예측</span>행사 규모 × 도착·출차 분포 × 시간대 수요 곡선 × 날씨 계수로 계산한 값. 현장과 다를 수 있습니다.</p>
    <p><span class="tag guess">추정</span>우회 주차장 빈자리와 다른 거점의 잔여면수는 공개 면수·요금·거리로 계산한 추정치이며 실시간 잔여면수가 아닙니다.</p>

    <h3>지도</h3>
    <p>화면 안의 지도는 외부 지도 서비스 없이 좌표를 직접 그린 <b>약도</b>입니다. 핀의 방향·거리는 실제 좌표 기준이고, 도로·건물 윤곽은 단순화했습니다. 핀을 눌러 길안내를 열면 거점 공식 좌표로 안내합니다.</p>

    <h3>지금 연결</h3>
    <div class="kv"><span>날씨</span><span>${w ? `${Math.round(w.temp)}° ${WMO_SHORT[w.code] || '–'} · 바람 ${Math.round(w.wind)}km/h${pp != null ? ` · 강수확률 ${pp}%` : ''}` : '연결 실패 — 날씨 가중 없이 예측'}</span></div>
    <div class="kv"><span>혼잡 가중</span><span>${f.mult === 1 ? '없음' : '+' + Math.round((f.mult - 1) * 100) + '%'} · ${f.why}</span></div>
    <div class="kv"><span>주차 실시간</span><span>${parking != null ? `올림픽공원 ${parking.toLocaleString()}대 · 동2문·남2문·북2문 합계 (2,200면 기준 ${Math.round(parking / 2200 * 100)}%)` : '연결 실패 — 예측으로 표시'}</span></div>
    <div class="kv"><span>갱신</span><span>${at ? `${pad(at.getHours())}:${pad(at.getMinutes())} · ${mode === 'backend' ? '미니앱 백엔드 경유' : mode === 'direct' ? '브라우저 직접 호출' : '실시간 실패'}` : '–'}</span></div>

    <h3>${v.name}</h3>
    <div class="kv"><span>면수</span><span>${v.capNote}</span></div>
    <div class="kv"><span>요금</span><span>${v.fee}</span></div>
    <div class="kv"><span>운영</span><span>${v.hours}</span></div>
    <div class="kv"><span>행사</span><span>${evs.length ? evs.map((e) => `${e.start} ${e.title} (${e.hall})`).join(' / ') : '이 날짜에 확인된 행사 없음'}</span></div>
    <div class="kv"><span>메모</span><span>${v.evNote}</span></div>

    <h3>주차장 구역</h3>
    <ul>${(mven(v).pins || []).filter((p) => p.kind === 'lot').map((p) => `<li><b>${p.label}</b> ${p.name} — ${p.cap ? p.cap.toLocaleString() + '면' : '면수 미공개'} · ${p.gate} 진입</li>`).join('')}</ul>

    <h3>우회 주차장</h3>
    <ul>${v.alts.map((a) => `<li><b>${a.name}</b> — ${a.cap.toLocaleString()}면${a.capEst ? '(추정)' : ''} · ${a.fee} · ${a.hours}<br>${a.why}</li>`).join('')}</ul>

    <h3>출처</h3>
    <p>${v.sources}</p>
    <p>지도 핀 좌표는 공개 지도 기준 근사값 · 혼잡도 곡선과 행사 유입 차량은 예측 모델 입력값(실측 아님).</p>

    <h3>알려진 제한</h3>
    <p>서울시 공영주차장 실시간 잔여면수는 인증키가 필요해 아직 연동하지 않았습니다. 잠실·고척·코엑스·여의도는 행사 정보 기반 예측만 제공합니다. 서울시 주차요금 인상안(2026-11-26 입법예고)은 반영 전입니다.</p>

    <p style="margin-top:18px;color:var(--ink3);font-size:11px">주차각 v3 · 데이터 기준 ${isoDate()}${at ? ' ' + hhmm(at.getHours() * 60 + at.getMinutes()) : ''}</p>
  `;
  $('#sheetWrap').hidden = false;
  document.body.style.overflow = 'hidden';
}
function closeSheet() {
  $('#sheetWrap').hidden = true;
  document.body.style.overflow = '';
}

/* --------------------------------------------------------------------- 시작 */
state.date = isoDate();
window.addEventListener('hashchange', onRoute);
$('#backBtn').addEventListener('click', () => { go(navStack.pop() || 'home'); });
$('#liveChip').addEventListener('click', () => loadLive());
$('#infoBtn').addEventListener('click', openSheet);
$('#sheetWrap').addEventListener('click', (e) => { if (e.target.closest('[data-close]')) closeSheet(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#sheetWrap').hidden) closeSheet(); });
$$('#tabbar .tab').forEach((b) => b.addEventListener('click', () => {
  const t = b.dataset.tab;
  if (state.route === t) { $('#view').scrollTop = 0; return; }
  go(t === 'home' ? 'home' : t);
}));

if (!location.hash) history.replaceState(null, '', '#/home');
onRoute();
renderLiveChips();
loadLive();

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    const at = state.live.at;
    if (!at || Date.now() - at.getTime() > 5 * 60 * 1000) {
      state.hour = new Date().getHours();
      loadLive();
    }
  }
});
