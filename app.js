/* =========================================================================
   주차각 · app.js — 실시간 연동 + 혼잡 예측 + 화면 렌더링
   ========================================================================= */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const pad = (n) => String(n).padStart(2, '0');

const state = {
  venueId: 'olpark',
  date: null,
  live: { weather: null, parking: null, at: null, mode: 'idle' }, // mode: backend|direct|fail
  wx: null,
  hour: new Date().getHours(),
  tipHour: null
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
function dateKo(dateStr) {
  const d = new Date(dateStr + 'T00:00:00');
  return `${d.getMonth() + 1}/${d.getDate()}(${DAY_KO[d.getDay()]})`;
}
function hhmm(min) {
  min = ((Math.round(min) % 1440) + 1440) % 1440;
  return `${pad(Math.floor(min / 60))}:${pad(min % 60)}`;
}
const toMin = (s) => { const [h, m] = s.split(':').map(Number); return h * 60 + m; };

/* -------------------------------------------------------------- 거리/위치 */
function haversine(a, b) {
  const R = 6371000, r = Math.PI / 180;
  const dLat = (b.lat - a.lat) * r, dLng = (b.lng - a.lng) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
function walkMin(v, p) {
  const m = haversine(v.anchor, p);
  if (m > 1600) return { m: Math.round(m), min: null };         // 도보권 밖
  return { m: Math.round(m), min: Math.max(3, Math.round(m * 1.3 / 75)) };
}

/* -------------------------------------------------------------- 등급 체계 */
const LEVELS = [
  { k: 1, min: 0,  label: '여유', varName: '--l1' },
  { k: 2, min: 55, label: '보통', varName: '--l2' },
  { k: 3, min: 72, label: '혼잡', varName: '--l3' },
  { k: 4, min: 88, label: '만차', varName: '--l4' }
];
function levelOf(pct) {
  let out = LEVELS[0];
  for (const l of LEVELS) if (pct >= l.min) out = l;
  return out;
}
function levelColor(l) { return `var(${l.varName})`; }

/* --------------------------------------------------------- 예측 모델(결정) */
const ARRIVAL = [[-180, 0], [-180, .05], [-120, .15], [-90, .30], [-60, .55], [-30, .75], [-15, .90], [0, 1], [10, 1]];
/* 전시·팝업·쇼핑처럼 개장 후 몇 시간에 걸쳐 들어오는 일정은 도착이 널게 퍼집니다 */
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

/* 날씨 계수: 시간대별 강수확률·강수량·적설 */
function weatherFactor(hour, date) {
  const wx = state.wx;
  const today = isoDate();
  const tomorrow = isoDate(new Date(Date.now() + 864e5));
  if (!wx || (date !== today && date !== tomorrow)) {
    return { mult: 1, why: '해당 날짜 예보 없음' };
  }
  const key = `${date}T${pad(hour)}:00`;   // Open-Meteo hourly time 형식(2026-12-16T06:00)
  const pp = wx.pp[key];
  const rain = wx.rain[key];
  const snow = wx.snow[key];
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

/* 도착 추천 문구 */
function advice(v, date, s) {
  const peak = s.reduce((a, b) => (b.pct > a.pct ? b : a), s[0]);
  const full = s.find((x) => x.pct >= 88 && x.h >= 6);
  const evs = eventsOn(v, date);
  const blocked = evs.some((e) => e.blocksLot);
  const firstStart = evs.length ? Math.min(...evs.map((e) => toMin(e.start))) : null;

  if (blocked) {
    const arrive = firstStart ? firstStart - 180 : null;
    return {
      main: `행사일 통대관 — 일반 차량 주차 불가`,
      sub: `${arrive != null ? hhmm(arrive) + '까지 우회 주차장에 세우고' : '우회 주차장에 세우고'} 걸어오는 편이 확실합니다.`,
      tone: 'bad'
    };
  }
  if (full) {
    const openMin = toMin(v.openFrom || '00:00');
    let arrive = full.h * 60 - 90;
    const earlyClamp = arrive < openMin - 30;
    if (earlyClamp) arrive = openMin - 30;          // 개장 전에는 도착할 수 없습니다
    const isNowPast = date === isoDate() && new Date().getHours() * 60 > arrive;
    return {
      main: `${pad(full.h)}:00 만차 예상 · ${hhmm(arrive)} 전 도착 추천`,
      sub: isNowPast
        ? '지금은 이미 붐비는 시간대입니다. 아래 우회각을 먼저 확인하세요.'
        : earlyClamp && evs.length
          ? `${v.openFrom} 개장 직후부터 차기 시작합니다. ${hhmm(arrive)} 전 도착하거나 우회각을 쓰세요.`
          : `${v.capNote}. ${pad(full.h)}시 전후가 가장 붐빕니다.`,
      tone: 'bad'
    };
  }
  if (peak.pct >= 72) {
    return {
      main: `${pad(peak.h)}:00 혼잡 예상 · ${hhmm(peak.h * 60 - 60)} 전 도착 추천`,
      sub: '만차까지는 가지 않지만 대기 가능성이 있습니다.',
      tone: 'warn'
    };
  }
  return {
    main: `하루 종일 여유`,
    sub: `가장 높은 예상은 ${pad(peak.h)}시 ${peak.pct}%입니다.`,
    tone: 'ok'
  };
}

/* ------------------------------------------------------------------ 실시간 */
function normalizeWeather(raw) {
  if (!raw || !raw.current) return null;
  const wx = {
    temp: raw.current.temperature_2m,
    code: raw.current.weather_code,
    precip: raw.current.precipitation,
    snowfall: raw.current.snowfall,
    wind: raw.current.wind_speed_10m,
    time: raw.current.time,
    pp: {}, rain: {}, snow: {}
  };
  (raw.hourly?.time || []).forEach((t, i) => {
    wx.pp[t] = raw.hourly.precipitation_probability?.[i];
    wx.rain[t] = raw.hourly.precipitation?.[i];
    wx.snow[t] = raw.hourly.snowfall?.[i];
  });
  return wx;
}

async function loadLive() {
  const btn = $('#refreshBtn');
  btn.classList.add('spin');
  state.hour = new Date().getHours();
  let weather = null, parking = null, mode = 'fail';

  // 1) 미니앱으로 열렸을 때만 백엔드를 부릅니다.
  //    미니앱은 page 첫 스크립트 전에 window.initialData 를 심어 두므로, 그게 있으면 백엔드가 있는 환경입니다.
  //    (정적 페이지에서는 부르지 않아 불필요한 404 요청이 생기지 않습니다.)
  if (typeof window.initialData !== 'undefined') {
    try {
      const r = await fetch('api/live', { cache: 'no-store' });
      if (r.ok) {
        const j = await r.json();
        weather = j.weather || null;
        parking = (j.parking && typeof j.parking.olpark === 'number') ? j.parking.olpark : null;
        if (weather) mode = 'backend';
      }
    } catch (e) { /* 백엔드 응답 실패 — 아래 직접 호출로 넘어갑니다 */ }
  }

  // 2) 없으면 브라우저에서 공개 API를 직접 호출합니다.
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

  state.live = { weather, parking, at: new Date(), mode };
  state.wx = normalizeWeather(weather);
  btn.classList.remove('spin');
  render();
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
function venue() { return VENUES.find((v) => v.id === state.venueId); }

function render() {
  const v = venue();
  renderTabs();
  renderDates();
  renderLiveChips();
  renderHero(v);
  renderWeather(v);
  renderEvents(v);
  renderChart(v);
  renderAlts(v);
  renderCafes(v);
  renderFoot(v);
}

function renderTabs() {
  const box = $('#venueTabs');
  box.innerHTML = VENUES.map((v) => {
    const pct = occupancy(v, state.date, state.hour).pct;
    const lv = levelOf(pct);
    return `<button class="tab ${v.id === state.venueId ? 'on' : ''}" type="button" role="tab"
      aria-selected="${v.id === state.venueId}" data-venue="${v.id}" style="--lvl:${levelColor(lv)}">
      <i></i>${v.name}</button>`;
  }).join('');
  $$('.tab', box).forEach((b) => b.addEventListener('click', () => {
    state.venueId = b.dataset.venue;
    state.tipHour = null;
    const today = isoDate();
    const week = Array.from({ length: 7 }, (_, i) => isoDate(new Date(Date.now() + i * 864e5)));
    const evDays = VENUES.find((x) => x.id === state.venueId).events.map((e) => e.date);
    if (!week.includes(state.date) && !evDays.includes(state.date)) state.date = today;
    render();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }));
}

function renderDates() {
  const box = $('#dateStrip');
  const v = venue();
  const today = isoDate();
  const base = Array.from({ length: 7 }, (_, i) => isoDate(new Date(Date.now() + i * 864e5)));
  // 7일 밖의 다음 행사일도 바로 눌러볼 수 있게 뒤에 붙입니다(최대 3일).
  const extra = [...new Set(v.events.map((e) => e.date))]
    .filter((d) => !base.includes(d) && d >= today)
    .sort().slice(0, 3);
  const days = [...base, ...extra];
  box.innerHTML = days.map((d) => {
    const hasEv = v.events.some((e) => e.date === d);
    const dObj = new Date(d + 'T00:00:00');
    const label = d === today ? '오늘'
      : d === isoDate(new Date(Date.now() + 864e5)) ? '내일'
      : extra.includes(d) ? '행사일'
      : DAY_KO[dObj.getDay()] + '요일';
    return `<button class="dateBtn ${d === state.date ? 'on' : ''} ${hasEv ? 'hasEv' : ''}" type="button" data-date="${d}">
      <b>${dObj.getMonth() + 1}/${dObj.getDate()}</b>${label}</button>`;
  }).join('');
  $$('.dateBtn', box).forEach((b) => b.addEventListener('click', () => {
    state.date = b.dataset.date;
    state.tipHour = null;
    render();
  }));
}

function renderLiveChips() {
  const w = $('#weatherChip'), p = $('#parkChip');
  const { weather, parking, at, mode } = state.live;
  const t = at ? `${pad(at.getHours())}:${pad(at.getMinutes())}` : '';

  if (weather) {
    w.className = 'liveChip isLive';
    w.innerHTML = `<i class="dot"></i>서울 실시간 ${Math.round(weather.current.temperature_2m)}°C · ${t}${mode === 'backend' ? '' : ''}`;
  } else {
    w.className = 'liveChip isFail';
    w.innerHTML = `<i class="dot"></i>날씨 연결 실패 — 예측 기준으로 표시`;
  }

  if (parking != null) {
    p.className = 'liveChip isLive';
    p.innerHTML = `<i class="dot"></i>올림픽공원 실시간 ${parking.toLocaleString()}대 · ${t}`;
  } else {
    p.className = 'liveChip';
    p.innerHTML = `<i class="dot"></i>${state.venueId === 'olpark' ? '올림픽공원 실시간 대기 중' : '이 거점은 실시간 미공개 · 예측'}`;
  }
}

function renderHero(v) {
  const s = series(v, state.date);
  const cur = s[state.hour];
  const adv = advice(v, state.date, s);
  const peak = s.reduce((a, b) => (b.pct > a.pct ? b : a), s[0]);
  const pctForGauge = peak.pct;               // 게이지 = 그날의 최고 주차각
  const lvGauge = levelOf(pctForGauge);
  const lv = levelOf(cur.pct);                // 칩 = 지금 상태

  $('#heroVenue').textContent = `${v.name} · ${v.sub}`;
  $('#levelChip').textContent = `지금 ${lv.label} ${cur.pct}%`;
  $('#levelChip').style.setProperty('--lvl', levelColor(lv));
  $('#advice').textContent = adv.main;
  $('#heroSub').textContent = adv.sub;

  // 게이지
  const deg = Math.round(pctForGauge * 0.9);
  $('#gDeg').textContent = `${deg}°`;
  $('#gArc').style.strokeDashoffset = String(314 * (1 - pctForGauge / 100));
  $('#hero').style.setProperty('--lvl', levelColor(lvGauge));
  $('#gNeedle').style.transform = `rotate(${pctForGauge * 1.8 - 90}deg)`;

  // 지금 값
  const nowVal = $('#nowVal'), nowLbl = $('#nowLbl');
  if (v.live === 'ksponco' && state.live.parking != null) {
    const n = state.live.parking;
    nowVal.textContent = `${n.toLocaleString()}대`;
    nowLbl.textContent = `/ ${v.capacity.toLocaleString()}면 · 실시간 ${Math.round(n / v.capacity * 100)}%`;
    nowLbl.title = '올림픽공원 동2문·남2문·북2문 실시간 합계';
  } else {
    nowVal.textContent = `${cur.pct}%`;
    nowLbl.textContent = `${pad(state.hour)}:00 예측${v.live ? '' : ' · 실시간 잔여면수 미공개'}`;
  }
}

function renderWeather(v) {
  const wx = state.wx;
  const src = $('#wxSrc');
  if (!wx) {
    $('#wxMain').innerHTML = `–<small>연결 실패</small>`;
    $('#wxNote').textContent = '날씨를 받지 못해 혼잡도에 날씨 가중을 넣지 않았습니다. 새로고침으로 다시 시도합니다.';
    src.textContent = '–';
    return;
  }
  const f = weatherFactor(state.hour, state.date);
  const desc = WMO[wx.code] || '–';
  $('#wxMain').innerHTML = `${Math.round(wx.temp)}°<small>${desc} · 바람 ${Math.round(wx.wind)}km/h</small>`;
  src.textContent = 'Open-Meteo 실시간';
  const rainNow = wx.precip > 0 ? `지금 강수 ${wx.precip}mm/1h. ` : '';
  $('#wxNote').textContent = `${rainNow}${pad(state.hour)}시 기준 혼잡도 가중 ${f.mult === 1 ? '없음' : '+' + Math.round((f.mult - 1) * 100) + '%'} (${f.why}). 비·눈이면 차량 방문이 늘어 예측이 올라갑니다.`;
}

function renderEvents(v) {
  const evs = eventsOn(v, state.date);
  $('#evSrc').textContent = v.evSrc;
  $('#evList').innerHTML = evs.length
    ? evs.map((e) => `<li><span class="t">${e.start}</span><span class="n">${e.title}<em>${e.hall}</em></span></li>`).join('')
    : `<li><span class="evEmpty" style="grid-column:1/-1">이 날짜에 확인된 행사가 없습니다.</span></li>`;
  $('#evNote').textContent = v.evNote;
}

function renderChart(v) {
  const s = series(v, state.date);
  const evs = eventsOn(v, state.date);
  const W = 360, H = 168;
  const L = 20, R = 356, T = 14, B = 128;
  const plotW = R - L, bw = plotW / 24;
  const y = (pct) => B - (pct / 100) * (B - T);

  let out = '';
  // 행사 구간 밴드
  evs.forEach((e) => {
    const from = Math.floor(toMin(e.start) / 60), to = Math.ceil(toMin(e.end) / 60);
    const x0 = L + from * bw, x1 = L + clamp(to, 0, 24) * bw;
    out += `<rect class="evBand" x="${x0.toFixed(1)}" y="${T}" width="${Math.max(2, x1 - x0).toFixed(1)}" height="${B - T}" rx="2"/>`;
    out += `<text class="evLbl" x="${(x0 + 2).toFixed(1)}" y="${T + 9}">행사</text>`;
  });
  // 그리드
  [0, 25, 50, 75, 100].forEach((p) => {
    out += `<line x1="${L}" x2="${R}" y1="${y(p)}" y2="${y(p)}" stroke="var(--line)" stroke-width="0.6" ${p ? 'stroke-dasharray="2 3"' : ''}/>`;
  });
  // 막대
  s.forEach((d, i) => {
    const lv = levelOf(d.pct);
    const h = Math.max(1.5, B - y(d.pct));
    const x = L + i * bw + 1;
    out += `<rect class="barBg" x="${x.toFixed(1)}" y="${T}" width="${(bw - 2).toFixed(1)}" height="${B - T}" rx="2" fill="var(--card2)"/>`;
    out += `<rect class="bar" data-hour="${i}" x="${x.toFixed(1)}" y="${(B - h).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${levelColor(lv)}" opacity="${state.tipHour === null || state.tipHour === i ? 1 : 0.5}"/>`;
  });
  // 최고점 라벨
  const peak = s.reduce((a, b) => (b.pct > a.pct ? b : a), s[0]);
  out += `<text class="peakLbl" x="${(L + peak.h * bw + bw / 2).toFixed(1)}" y="${(y(peak.pct) - 4).toFixed(1)}" text-anchor="middle">${peak.pct}%</text>`;
  // 시간축
  [0, 6, 12, 18, 23].forEach((h) => {
    out += `<text class="axis" x="${(L + h * bw + bw / 2).toFixed(1)}" y="${B + 14}" text-anchor="middle">${h}시</text>`;
  });
  // 현재 시각
  if (state.date === isoDate()) {
    const x = L + state.hour * bw + bw / 2;
    out += `<line class="nowLine" x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${T - 4}" y2="${B}"/>`;
    out += `<text class="axis" x="${x.toFixed(1)}" y="${T - 6}" text-anchor="middle" fill="var(--txt)">지금</text>`;
  }

  const svg = $('#chart');
  svg.innerHTML = out;
  $$('.bar', svg).forEach((b) => b.addEventListener('click', () => {
    const h = Number(b.dataset.hour);
    state.tipHour = state.tipHour === h ? null : h;
    renderChart(v);
  }));

  const tip = $('#chartTip');
  if (state.tipHour != null) {
    const d = s[state.tipHour];
    const lv = levelOf(d.pct);
    const f = weatherFactor(state.tipHour, state.date);
    tip.hidden = false;
    tip.innerHTML = `<b>${pad(state.tipHour)}:00 · ${lv.label} ${d.pct}%</b> — 기본수요 ${d.basePct}% + 행사 ${d.evPct}% · 날씨 계수 ${f.mult === 1 ? '없음' : '+' + Math.round((f.mult - 1) * 100) + '%'}`;
  } else {
    tip.hidden = true;
  }

  $('#chartLegend').innerHTML = `<span><i style="background:${levelColor(LEVELS[0])}"></i>여유 ~55%</span>`
    + `<span><i style="background:${levelColor(LEVELS[1])}"></i>보통 55~72%</span>`
    + `<span><i style="background:${levelColor(LEVELS[2])}"></i>혼잡 72~88%</span>`
    + `<span><i style="background:${levelColor(LEVELS[3])}"></i>만차 88%+</span>`
    + `<span><i style="background:color-mix(in srgb, var(--l3) 40%, transparent)"></i>행사 구간</span>`;
}

function renderAlts(v) {
  const s = series(v, state.date);
  const peak = Math.max(...s.map((x) => x.pct));
  const isWeekend = ['saturday', 'sunday'].includes(dayType(state.date));
  const wxHour = weatherFactor(12, state.date);
  const rain = wxHour.mult > 1;

  $('#altLead').textContent = `${v.name} 부설 주차장 기준 예상 최고 ${peak}%. 만차·혼잡일 때 아래 순서로 움직이면 차를 버리고 걷는 시간이 가장 짧습니다.`;

  $('#altList').innerHTML = v.alts.map((a, i) => {
    const w = walkMin(v, a);
    const freeRaw = a.freeBase + (65 - peak) * 0.2 - (isWeekend ? 8 : 0) - (rain ? 5 : 0);
    const free = clamp(Math.round(freeRaw), 3, 92);
    const lv = free >= 55 ? LEVELS[0] : free >= 30 ? LEVELS[1] : free >= 12 ? LEVELS[2] : LEVELS[3];
    const u = navUrls(a.name, a.lat, a.lng);
    const dist = w.min != null ? `도보 ${w.min}분 (${w.m}m)` : `${(w.m / 1000).toFixed(1)}km · 지하철 이동`;
    return `<article class="alt">
      <div class="altHead">
        <div class="altName">${i + 1}. ${a.name}</div>
        <span class="altKind ${a.inPark ? '' : 'out'}">${a.kind}</span>
      </div>
      <dl class="altGrid">
        <div><dt>거리</dt><dd>${dist}</dd></div>
        <div><dt>면수</dt><dd>${a.cap.toLocaleString()}면${a.capEst ? '(추정)' : ''}</dd></div>
        <div class="wide"><dt>요금</dt><dd>${a.fee}</dd></div>
        <div class="wide"><dt>운영</dt><dd>${a.hours}</dd></div>
      </dl>
      <div class="altFree" style="--lvl:${levelColor(lv)}">
        <span>예상 여유 <b>${free}%</b></span>
        <span class="bar"><i style="width:${free}%"></i></span>
        <span class="badge est">추정</span>
      </div>
      <p class="footNote" style="margin:0 0 10px">${a.why}</p>
      <div class="navRow">
        <a class="navBtn tmap" href="${u.tmap}" rel="noopener">티맵</a>
        <a class="navBtn kakao" href="${u.kakao}" rel="noopener">카카오내비</a>
        <a class="navBtn naver" href="${u.naver}" rel="noopener">네이버지도</a>
        <a class="navBtn web" href="${u.web}" rel="noopener" target="_blank">웹</a>
      </div>
    </article>`;
  }).join('');
}

function renderCafes(v) {
  $('#cafeList').innerHTML = v.cafes.map((c) => {
    const w = walkMin(v, c);
    const u = navUrls(c.name, c.lat, c.lng);
    return `<div class="cafe">
      <div>
        <b>${c.name}</b>
        <small>${w.min != null ? `도보 ${w.min}분 · ${w.m}m` : `${w.m}m`} · ${c.addr}</small>
        <small>${c.note}</small>
      </div>
      <a class="go" href="${u.web}" rel="noopener" target="_blank">지도</a>
    </div>`;
  }).join('');
}

function renderFoot(v) {
  $('#sourceList').textContent = `${v.sources} · 실시간 날씨 Open-Meteo · 혼잡도 곡선·행사 차량은 예측 모델 입력값(실측 아님)`;
  const at = state.live.at;
  $('#builtAt').textContent = `데이터 기준 ${isoDate()}`;
  $('#liveStamp').textContent = at
    ? `실시간 마지막 갱신 ${pad(at.getHours())}:${pad(at.getMinutes())} · 방식 ${state.live.mode === 'backend' ? '미니앱 백엔드 경유' : state.live.mode === 'direct' ? '브라우저 직접 호출' : '실시간 실패'}`
    : '실시간 데이터 없음';
}

/* --------------------------------------------------------------- 게이지 눈금 */
function buildTicks() {
  const g = $('#gTicks');
  let out = '';
  for (let i = 0; i <= 10; i++) {
    const ang = (-90 + i * 18) * Math.PI / 180;
    const r1 = 68, r2 = i % 5 === 0 ? 86 : 80;
    const x1 = 120 + r1 * Math.sin(ang), y1 = 116 - r1 * Math.cos(ang);
    const x2 = 120 + r2 * Math.sin(ang), y2 = 116 - r2 * Math.cos(ang);
    out += `<line class="${i % 5 === 0 ? 'major' : ''}" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"/>`;
  }
  g.innerHTML = out;
}

/* --------------------------------------------------------------------- 시작 */
state.date = isoDate();
buildTicks();
render();
loadLive();

$('#refreshBtn').addEventListener('click', () => loadLive());

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') {
    const at = state.live.at;
    if (!at || Date.now() - at.getTime() > 5 * 60 * 1000) {
      state.hour = new Date().getHours();
      loadLive();
    }
  }
});
