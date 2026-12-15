/* =========================================================================
   주차각 v2 · app.js
   신호등 결론 → 한 줄 → 길안내. 설명은 전부 ⓘ 시트로.
   ========================================================================= */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const pad = (n) => String(n).padStart(2, '0');

/* 거점 사진 · 대체 그라데이션 (사진이 없어도 카드가 무너지지 않게) */
const ASSET = {
  olpark:  { hero: 'assets/olpark.jpg',  thumb: 'assets/olpark-t.jpg',  c1: '#2F6BFF', c2: '#7FD4FF' },
  jamsil:  { hero: 'assets/jamsil.jpg',  thumb: 'assets/jamsil-t.jpg',  c1: '#0FA3B1', c2: '#9AE6D4' },
  gocheok: { hero: 'assets/gocheok.jpg', thumb: 'assets/gocheok-t.jpg', c1: '#6C5CE7', c2: '#BBAAFF' },
  coex:    { hero: 'assets/coex.jpg',    thumb: 'assets/coex-t.jpg',    c1: '#FF8A3D', c2: '#FFCE8A' },
  yeouido: { hero: 'assets/yeouido.jpg', thumb: 'assets/yeouido-t.jpg', c1: '#E4572E', c2: '#FFB08A' }
};
/* 좁은 썸네일 아래에 쓰는 짧은 이름 */
const SHORT = { olpark: '올림픽공원', jamsil: '잠실운동장', gocheok: '고척돔', coex: '코엑스', yeouido: '여의도' };

const state = {
  venId: 'olpark',
  date: null,
  tab: 'juchagak',
  live: { weather: null, parking: null, at: null, mode: 'idle' },
  wx: null,
  hour: new Date().getHours(),
  pickHour: null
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
  return {
    pct: clamp(Math.round(raw / v.capacity * 100), 0, 100),
    basePct: Math.round(base / v.capacity * 100),
    evPct: Math.round(ev * mult / v.capacity * 100)
  };
}
function series(v, date) {
  return Array.from({ length: 24 }, (_, h) => ({ h, ...occupancy(v, date, h) }));
}

/* 지금 이 순간의 실제 주차대수(올림픽공원만 공개) — 예측 차트와는 별개 값 */
function liveNowPct(v, date) {
  if (v.live !== 'ksponco' || state.live.parking == null || date !== isoDate()) return null;
  return clamp(Math.round(state.live.parking / v.capacity * 100), 0, 100);
}

/* ------------------------------------------------------- 결론(신호등 1개) */
function computeVerdict(v, date) {
  const now = new Date();
  const today = date === isoDate();
  const curH = now.getHours();
  const curMin = curH * 60 + now.getMinutes();
  const s = series(v, date);
  const evs = eventsOn(v, date);
  const blocked = evs.find((e) => e.blocksLot);
  const from = today ? curH : 0;
  const livePct = liveNowPct(v, date);
  const cur = (livePct != null) ? { h: curH, pct: livePct, live: true } : { ...s[curH], live: false };
  const scoped = today ? [cur, ...s.slice(curH + 1)] : s;
  const peak = scoped.reduce((a, b) => (b.pct > a.pct ? b : a), scoped[0]);
  const lv = levelOf(peak.pct);
  const openMin = toMin(v.openFrom || '00:00');
  const liveNote = cur.live ? ` · 실시간 ${state.live.parking.toLocaleString()}대` : '';

  if (blocked) {
    return {
      tone: 'blocked', word: '주차 불가',
      line: `${blocked.start} 공연 · 주차장 전면 통대관`,
      meta: '아래 우회주차 탭에 대안 3곳'
    };
  }

  const arriveFor = (h, lead) => {
    let a = h * 60 - lead;
    if (a < openMin - 30) a = openMin - 30;
    return a;
  };
  const metaNow = today
    ? `지금 ${cur.pct}%${liveNote} · 최고 ${peak.pct}% (${pad(peak.h)}시)`
    : `최고 ${peak.pct}% (${pad(peak.h)}시) · 예상`;

  if (lv.k === 4) {
    if (today && cur.pct >= 90) {
      return { tone: 'bad', word: '만차', line: '지금 만차예요 · 우회주차를 보세요', meta: `지금 ${cur.pct}%${liveNote}` };
    }
    const arrive = arriveFor(peak.h, 90);
    const past = today && arrive <= curMin;
    return {
      tone: 'bad', word: '만차',
      line: past ? `${pad(peak.h)}시부터 만차예요 · 우회주차를 보세요` : `${hhmm(arrive)}까지 도착하면 여유`,
      meta: metaNow
    };
  }
  if (lv.k === 3) {
    const arrive = arriveFor(peak.h, 60);
    const past = today && arrive <= curMin;
    return {
      tone: 'warn', word: '혼잡',
      line: past ? '지금이 가장 붐벼요' : `${hhmm(arrive)}까지 도착하면 한산해요`,
      meta: metaNow
    };
  }
  if (lv.k === 2) {
    return {
      tone: 'ok', word: '보통',
      line: today ? `${pad(peak.h)}시 ${peak.pct}%까지 올라요` : `${pad(peak.h)}시에 가장 붐벼요`,
      meta: metaNow
    };
  }
  return {
    tone: 'ok', word: '여유',
    line: today ? '지금 여유로워요 · 바로 가도 좋아요' : '하루 종일 여유로워요',
    meta: metaNow
  };
}

/* ------------------------------------------------------------------ 실시간 */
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

  /* 1) 미니앱으로 열렸을 때는 백엔드가 대신 조회합니다. */
  if (typeof window.initialData !== 'undefined') {
    try {
      const r = await fetch('api/live', { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        weather = j.weather || null;
        parking = (j.parking && typeof j.parking.olpark === 'number') ? j.parking.olpark : null;
        if (weather) mode = 'backend';
      }
    } catch (e) { /* 백엔드 없음/실패 — 직접 호출로 */ }
  }

  /* 2) 정적 페이지에서는 공개 API를 직접 호출합니다. */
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
    } catch (e) { /* 실패 → 예측치로 대체 */ }
  }

  /* 이전 성공값이 있으면 표시를 유지합니다 */
  const gotWx = !!weather, gotPark = parking != null;
  if (!weather && state.live.weather) { weather = state.live.weather; mode = state.live.mode; }
  if (parking == null && state.live.parking != null) parking = state.live.parking;

  state.live = { weather, parking, at: (gotWx || gotPark) ? new Date() : (state.live.at || new Date()), mode };
  state.wx = normalizeWeather(weather);
  chip.classList.remove('spin');
  renderAll();

  /* 첫 호출이 일시 실패하면 4초 뒤 한 번만 다시 시도합니다 */
  const failed = !gotWx || !gotPark;
  if (failed && !isRetry) {
    clearTimeout(retryTimer);
    retryTimer = setTimeout(() => loadLive(true), 4000);
  }
  if (!failed) { clearTimeout(retryTimer); retryTimer = null; }
}

/* -------------------------------------------------------------------- 길안내 */
function navUrls(name, lat, lng) {
  const n = encodeURIComponent(name);
  return {
    tmap: `tmap://route?referrer=com.skt.Tmap&goalx=${lng}&goaly=${lat}&goalname=${n}`,
    kakao: `kakaonavi://navigate?name=${n}&x=${lng}&y=${lat}&coordType=wgs84`,
    naver: `nmap://route/car?dlat=${lat}&dlng=${lng}&dname=${n}&appname=com.pickle.juchagak`,
    web: `https://map.kakao.com/link/to/${n},${lat},${lng}`
  };
}

/* ------------------------------------------------------------------- 렌더 */
const venue = () => VENUES.find((v) => v.id === state.venId);

function renderAll() {
  const v = venue();
  renderVenues();
  renderDates();
  renderLive();
  renderResult(v);
  renderStrip(v);
  renderEvents(v);
  renderAlts(v);
  renderCafes(v);
  renderTabs();
}

function renderVenues() {
  const box = $('#venueRail');
  box.innerHTML = VENUES.map((v) => {
    const a = ASSET[v.id];
    const on = v.id === state.venId;
    return `<button class="venue ${on ? 'on' : ''}" type="button" data-id="${v.id}"
      aria-pressed="${on}" aria-label="${v.name} 주차각 보기">
      <span class="th" style="background:linear-gradient(140deg,${a.c1},${a.c2})">
        <img src="${a.thumb}" alt="${v.name} 사진" onerror="this.remove()" />
      </span>
      <b>${SHORT[v.id]}</b>
    </button>`;
  }).join('');
  $$('.venue', box).forEach((b) => b.addEventListener('click', () => {
    if (state.venId === b.dataset.id) return;
    state.venId = b.dataset.id;
    state.pickHour = null;
    renderAll();
    $('#result').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }));
}

function renderDates() {
  const box = $('#dateRail');
  const v = venue();
  const today = isoDate();
  const tomorrow = isoDate(new Date(Date.now() + 864e5));
  const base = Array.from({ length: 7 }, (_, i) => isoDate(new Date(Date.now() + i * 864e5)));
  const extra = [...new Set(v.events.map((e) => e.date))]
    .filter((d) => !base.includes(d) && d >= today).sort().slice(0, 3);
  const days = [...base, ...extra];

  box.innerHTML = days.map((d) => {
    const dObj = new Date(d + 'T00:00:00');
    const hasEv = v.events.some((e) => e.date === d);
    const label = d === today ? '오늘'
      : d === tomorrow ? '내일'
      : extra.includes(d) ? '행사'
      : DAY_KO[dObj.getDay()] + '요일';
    const on = d === state.date;
    return `<button class="date ${on ? 'on' : ''} ${hasEv ? 'ev' : ''}" type="button"
      data-d="${d}" aria-pressed="${on}" aria-label="${dObj.getMonth() + 1}월 ${dObj.getDate()}일 ${label}">`
      + `<b>${label}</b><span>${md(d)}</span></button>`;
  }).join('');

  $$('.date', box).forEach((b) => b.addEventListener('click', () => {
    state.date = b.dataset.d;
    state.pickHour = null;
    renderAll();
  }));
}

function renderLive() {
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

function renderResult(v) {
  const a = ASSET[v.id];
  const ver = computeVerdict(v, state.date);

  const photo = $('#photo');
  photo.style.background = `linear-gradient(140deg,${a.c1},${a.c2})`;
  const img = $('#heroImg');
  if (img.getAttribute('src') !== a.hero) img.setAttribute('src', a.hero);
  img.setAttribute('alt', `${v.name} 사진`);

  $('#heroName').textContent = v.name;
  $('#heroSub').textContent = v.sub;

  const badge = $('#lvlBadge');
  badge.innerHTML = `<i style="background:${toneColor(ver.tone)}"></i><b>${ver.word}</b>`;

  const result = $('#result');
  result.dataset.tone = ver.tone;
  $('#vWord').textContent = ver.word;
  $('#vLine').textContent = ver.line;
  $('#vMeta').textContent = ver.meta;

  const u = navUrls(v.name, v.anchor.lat, v.anchor.lng);
  const t = $('#navTmap'), k = $('#navKakao'), m = $('#navMap');
  t.href = u.tmap; t.setAttribute('aria-label', `티맵으로 ${v.name} 길안내`);
  k.href = u.kakao; k.setAttribute('aria-label', `카카오내비로 ${v.name} 길안내`);
  m.href = u.web; m.setAttribute('aria-label', `카카오맵에서 ${v.name} 보기`);
}

function toneColor(tone) {
  return tone === 'ok' ? 'var(--green)' : tone === 'warn' ? 'var(--amber)' : 'var(--red)';
}

function renderStrip(v) {
  const s = series(v, state.date);
  const today = state.date === isoDate();
  const blocked = eventsOn(v, state.date).some((e) => e.blocksLot);
  const peak = s.reduce((a, b) => (b.pct > a.pct ? b : a), s[0]);

  const head = $('#peakTxt');
  if (blocked) {
    head.textContent = '주차 불가';
    head.style.color = 'var(--red)';
    $('#bars').setAttribute('aria-label', `${v.name} ${md(state.date)} 주차 불가 — 공연 준비로 주차장 전면 통대관`);
    $('#bars').innerHTML = '<div class="blockedNote">공연 준비로 주차장을 일반 차량에 열지 않는 날이에요 · 우회주차 3곳을 보세요</div>';
    $('#axis').innerHTML = '';
    return;
  }

  $('#bars').setAttribute('aria-label', `${v.name} ${md(state.date)} 시간대별 혼잡 예측, ${pad(peak.h)}시 최고 ${peak.pct}%`);
  $('#bars').innerHTML = s.map((d) => {
    const lv = levelOf(d.pct);
    const past = today && d.h < state.hour;
    const on = state.pickHour === d.h;
    return `<span class="b ${past ? 'past' : ''} ${on ? 'on' : ''}" data-h="${d.h}"
      style="height:${Math.max(5, d.pct)}%;--c:${lv.color}" title="${pad(d.h)}시 ${lv.label} ${d.pct}%"></span>`;
  }).join('');

  if (state.pickHour != null) {
    const d = s[state.pickHour], lv = levelOf(d.pct);
    head.textContent = `${pad(state.pickHour)}시 ${lv.label} ${d.pct}%`;
    head.style.color = lv.color;
  } else {
    head.textContent = `${pad(peak.h)}시 최고 ${peak.pct}%`;
    head.style.color = '';
  }

  $('#axis').innerHTML = ['0시', '6시', '12시', '18시', '23시']
    .map((t) => `<span>${t}</span>`).join('');

  $$('#bars .b').forEach((b) => b.addEventListener('click', () => {
    const h = Number(b.dataset.h);
    state.pickHour = state.pickHour === h ? null : h;
    renderStrip(v);
  }));
}

function renderEvents(v) {
  const evs = eventsOn(v, state.date);
  $('#evCount').textContent = evs.length ? `${evs.length}건` : '없음';
  const box = $('#evList');
  if (!evs.length) {
    const next = v.events.filter((e) => e.date > state.date).sort((a, b) => (a.date < b.date ? -1 : 1))[0];
    box.innerHTML = next
      ? `<button class="evNext" type="button" data-d="${next.date}">
           <span class="tag2">다음 행사</span>
           <span class="t">${md(next.date)} ${DAY_KO[new Date(next.date + 'T00:00:00').getDay()]}</span>
           <span class="n">${next.title}</span>
           <span class="ar">›</span>
         </button>`
      : `<p class="evNone">이 날짜엔 확인된 행사가 없어요</p>`;
    const btn = box.querySelector('.evNext');
    if (btn) btn.addEventListener('click', () => {
      state.date = btn.dataset.d;
      state.pickHour = null;
      renderAll();
    });
    return;
  }
  const shown = evs.slice(0, 3);
  box.innerHTML = shown.map((e) => `<div class="ev">
      <span class="t">${e.start}</span>
      <span class="n">${e.title}</span>
    </div>`).join('')
    + (evs.length > shown.length ? `<p class="evNone">+ ${evs.length - shown.length}건 더 (ⓘ에 전체)</p>` : '');
}

function renderAlts(v) {
  const s = series(v, state.date);
  const peak = Math.max(...s.map((x) => x.pct));
  const isWeekend = ['saturday', 'sunday'].includes(dayType(state.date));
  const rain = weatherFactor(12, state.date).mult > 1;

  $('#altList').innerHTML = v.alts.map((a, i) => {
    const w = walkMin(v, a);
    const free = clamp(Math.round(a.freeBase + (65 - peak) * 0.2 - (isWeekend ? 8 : 0) - (rain ? 5 : 0)), 3, 92);
    const lv = free >= 55 ? LEVELS[0] : free >= 30 ? LEVELS[1] : free >= 12 ? LEVELS[2] : LEVELS[3];
    const dist = w.min != null ? `도보 ${w.min}분` : `${(w.m / 1000).toFixed(1)}km`;
    const fee = a.fee.replace(/\([^)]*\)/g, '').split('·')[0].trim();
    const u = navUrls(a.name, a.lat, a.lng);
    return `<div class="altRow">
      <span class="rank">${i + 1}</span>
      <div class="altMain">
        <div class="altName">${a.name}</div>
        <div class="altMeta">${dist} · ${a.cap.toLocaleString()}면 · ${fee}</div>
        <div class="altAvail">
          <span class="altBar"><i style="width:${free}%;--c:${lv.color}"></i></span>
          <span class="altPct">빈자리 ${free}%</span>
        </div>
      </div>
      <a class="go" href="${u.web}" target="_blank" rel="noopener" aria-label="${a.name} 카카오맵으로 길안내">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M12 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </a>
    </div>`;
  }).join('');

  $('#altMicro').textContent = '빈자리 %는 면수·요금·거리로 계산한 추정치예요 · 실시간 잔여면수 아님';
}

function renderCafes(v) {
  $('#cafeList').innerHTML = v.cafes.map((c) => {
    const w = walkMin(v, c);
    const u = navUrls(c.name, c.lat, c.lng);
    return `<div class="cafeRow">
      <div class="cafeMain">
        <div class="cafeName">${c.name}</div>
        <div class="cafeMeta">${w.min != null ? `도보 ${w.min}분` : `${(w.m / 1000).toFixed(1)}km`}</div>
        <p class="cafeNote">${c.note}</p>
      </div>
      <a class="go" href="${u.web}" target="_blank" rel="noopener" aria-label="${c.name} 카카오맵으로 보기">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M12 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </a>
    </div>`;
  }).join('');
}

function renderTabs() {
  $$('#tabbar .tab').forEach((b) => {
    const on = b.dataset.tab === state.tab;
    b.classList.toggle('on', on);
    b.setAttribute('aria-selected', String(on));
  });
  ['juchagak', 'alt', 'cafe'].forEach((k) => {
    const p = $('#panel-' + k);
    if (p) p.hidden = k !== state.tab;
  });
}

/* ------------------------------------------------------------- 정보 시트 */
const WMO_SHORT = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '안개', 51: '이슬비', 53: '이슬비', 55: '이슬비', 61: '약한 비', 63: '비', 65: '강한 비', 71: '약한 눈', 73: '눈', 75: '많은 눈', 80: '소나기', 81: '소나기', 82: '강한 소나기', 95: '천둥번개', 96: '천둥번개', 99: '천둥번개' };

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
    <p><span class="tag guess">추정</span>대안 주차장 여유는 공개 면수·요금·거리로 계산한 추정치이며 실시간 잔여면수가 아닙니다.</p>

    <h3>지금 연결</h3>
    <div class="kv"><span>날씨</span><span>${w ? `${Math.round(w.temp)}° ${WMO_SHORT[w.code] || '–'} · 바람 ${Math.round(w.wind)}km/h${pp != null ? ` · 강수확률 ${pp}%` : ''}` : '연결 실패 — 날씨 가중 없이 예측'}</span></div>
    <div class="kv"><span>혼잡 가중</span><span>${f.mult === 1 ? '없음' : '+' + Math.round((f.mult - 1) * 100) + '%'} · ${f.why}</span></div>
    <div class="kv"><span>주차 실시간</span><span>${parking != null ? `올림픽공원 ${parking.toLocaleString()}대 · 동2문·남2문·북2문 합계 (2,200면 기준 ${Math.round(parking / 2200 * 100)}%)` : '연결 실패 — 예측으로 표시'}</span></div>
    <div class="kv"><span>갱신</span><span>${at ? `${pad(at.getHours())}:${pad(at.getMinutes())} · ${mode === 'backend' ? '미니앱 백엔드 경유' : mode === 'direct' ? '브라우저 직접 호출' : '실시간 실패'}` : '–'}</span></div>

    <h3>${v.name}</h3>
    <p>올림픽공원은 <b>지금 주차대수만</b> 실시간값(2,200면 기준 %)으로 보여주고, 24시간 차트와 다른 거점·다른 시간은 예측값입니다.</p>
    <div class="kv"><span>면수</span><span>${v.capNote}</span></div>
    <div class="kv"><span>요금</span><span>${v.fee}</span></div>
    <div class="kv"><span>운영</span><span>${v.hours}</span></div>
    <div class="kv"><span>행사</span><span>${evs.length ? evs.map((e) => `${e.start} ${e.title} (${e.hall})`).join(' / ') : '이 날짜에 확인된 행사 없음'}</span></div>
    <div class="kv"><span>메모</span><span>${v.evNote}</span></div>

    <h3>우회 주차장</h3>
    <ul>${v.alts.map((a) => `<li><b>${a.name}</b> — ${a.cap.toLocaleString()}면${a.capEst ? '(추정)' : ''} · ${a.fee} · ${a.hours}<br>${a.why}</li>`).join('')}</ul>

    <h3>출처</h3>
    <p>${v.sources} · 실시간 날씨 Open-Meteo · 혼잡도 곡선과 행사 유입 차량은 예측 모델 입력값(실측 아님).</p>

    <h3>알려진 제한</h3>
    <p>서울시 공영주차장 실시간 잔여면수는 인증키가 필요해 아직 연동하지 않았습니다. 잠실·고척·코엑스·여의도는 행사 정보 기반 예측만 제공합니다. 서울시 주차요금 인상안(2026-11-26 입법예고)은 반영 전입니다.</p>

    <h3>준비 중</h3>
    <p>우회 주차장에서 걸어오는 길의 카페·식당과 제휴해 주차비 1시간을 돌려주는 영역을 만들고 있습니다.</p>

    <p style="margin-top:18px;color:var(--ink3);font-size:11px">주차각 v2 · 데이터 기준 ${isoDate()}${at ? ' ' + hhmm(at.getHours() * 60 + at.getMinutes()) : ''}</p>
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
renderAll();
loadLive();

$('#refreshBtn')?.addEventListener('click', () => loadLive());
$('#liveChip').addEventListener('click', () => loadLive());
$('#infoBtn').addEventListener('click', openSheet);
$('#sheetWrap').addEventListener('click', (e) => {
  if (e.target.closest('[data-close]')) closeSheet();
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#sheetWrap').hidden) closeSheet(); });

$$('#tabbar .tab').forEach((b) => b.addEventListener('click', () => {
  if (state.tab === b.dataset.tab) return;
  state.tab = b.dataset.tab;
  renderTabs();
  const p = $('#panel-' + state.tab);
  if (p) p.scrollIntoView({ behavior: 'smooth', block: 'start' });
}));

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    const at = state.live.at;
    if (!at || Date.now() - at.getTime() > 5 * 60 * 1000) {
      state.hour = new Date().getHours();
      loadLive();
    }
  }
});
