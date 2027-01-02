/* =========================================================================
   주차각 v4 · map.js
   화면 안에서 직접 그리는 '내비게이션 지도' (외부 타일·CDN 없음).

   · 도로망: OpenStreetMap 형상을 거점 좌표 기준 미터로 투영해 담은 GEO(mapdata_geo.js).
     간선도로는 흰 노면 + 회색 테두리, 고속화도로는 노란 노면, 공원 안 산책로는 점선.
   · 녹지·물·건물 블록을 실제 형상으로 깔고 도로명 라벨을 길 방향으로 눕혀 그립니다.
   · 그 위에 거점 본체, 진입 입구 → 추천 주차장 동선(굵은 화살표), 도보 동선, 핀, 범례를 얹습니다.
   · 확대는 viewBox 창을 좁히는 방식이라 배율이 그대로 화면에 반영됩니다(1 → 1.6 → 2.4 → 3.5).
     글자·핀은 확대 배율로 나눠 그려 화면에서는 같은 크기로 유지됩니다(진짜 지도처럼).
   ========================================================================= */

const MAPW = 360;

/* 위경도 → 원점(core) 기준 동/북 미터 */
function metersFrom(core, lat, lng) {
  const kx = 111320 * Math.cos(core.lat * Math.PI / 180);
  return { x: (lng - core.lng) * kx, y: (lat - core.lat) * 110540 };
}

/* 핀·물·동선이 모두 들어오도록 축척(k)을 계산 */
function projection(v, H) {
  const core = v.core;
  const pts = [];
  (v.pins || []).forEach((p) => pts.push(metersFrom(core, p.lat, p.lng)));
  (v.alts || []).forEach((a) => {
    const m = metersFrom(core, a.lat, a.lng);
    if (Math.hypot(m.x, m.y) < 1300) pts.push(m);
  });
  let mx = 300, my = 260;
  pts.forEach((p) => { mx = Math.max(mx, Math.abs(p.x)); my = Math.max(my, Math.abs(p.y)); });
  const pad = Math.max(24, Math.min(52, H * 0.11));
  const k = Math.min((MAPW / 2 - pad) / mx, (H / 2 - pad) / my, 0.62);
  return {
    k,
    xy(lat, lng) {
      const m = metersFrom(core, lat, lng);
      return { x: MAPW / 2 + m.x * k, y: H / 2 - m.y * k };
    },
    xyM(m) { return { x: MAPW / 2 + m.x * k, y: H / 2 - m.y * k }; }
  };
}

const clampN = (v, a, b) => Math.max(a, Math.min(b, v));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function labelW(text, size) {
  let w = 0;
  for (const ch of String(text)) {
    if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(ch)) w += size * 1.02;
    else if (/[A-Z0-9]/.test(ch)) w += size * 0.64;
    else w += size * 0.55;
  }
  return w;
}

/* 등급 색 */
function statusInk(pct) {
  if (pct == null) return '#16C47F';
  return pct >= 90 ? '#FF4D4F' : pct >= 70 ? '#FFB020' : '#16C47F';
}

/* 도로 등급별 노면 스타일 */
const ROAD_STYLE = [
  { w: 6.6, c: '#F4C689', cas: '#E3B173', dash: '' },        // 0 motorway
  { w: 5.9, c: '#F7D9A6', cas: '#E4BE86', dash: '' },        // 1 trunk
  { w: 5.0, c: '#FFFFFF', cas: '#D5DCE4', dash: '' },        // 2 primary
  { w: 4.0, c: '#FFFFFF', cas: '#D9DFE6', dash: '' },        // 3 secondary
  { w: 3.3, c: '#FFFFFF', cas: '#DDE2E8', dash: '' },        // 4 tertiary
  { w: 2.6, c: '#FFFFFF', cas: '#E1E6EB', dash: '' },        // 5 residential
  { w: 2.3, c: '#FDFEFF', cas: '#E2E7EC', dash: '' },        // 6 minor
  { w: 1.8, c: '#F9FBFC', cas: '#E5E9EE', dash: '' },        // 7 service
  { w: 2.3, c: '#F7F9FB', cas: '#E3E8ED', dash: '' },        // 8 pedestrian
  { w: 1.15, c: '#C7D5BF', cas: null, dash: '2.2 2.2' },     // 9 foot
  { w: 1.35, c: '#BBD2C0', cas: null, dash: '5 3' }          // 10 cycle
];
const ROAD_ORDER = [9, 10, 7, 8, 6, 5, 4, 3, 2, 1, 0];
const GREEN_FILL = {
  park: ['#CFE7C4', '#B4D6A6'],
  grass: ['#DCEFD2', '#C6E2B8'],
  wood: ['#C3DEB4', '#A9CE97'],
  pitch: ['#D8EBCB', '#C3DFB3'],
  water: ['#C6E1F2', '#A9CFE8']
};

/* 길 이름이 붙은 도로의 라벨 자리(폴리라인의 중심 근처, 길 방향) */
function roadLabelSpot(p, cx, cy) {
  let total = 0;
  const seg = [];
  for (let i = 0; i < p.length - 2; i += 2) {
    const len = Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]);
    seg.push(len); total += len;
  }
  if (total < 46) return null;
  let best = null, bestD = Infinity, acc = 0;
  for (let i = 0; i < seg.length; i++) {
    const x0 = p[i * 2], y0 = p[i * 2 + 1], x1 = p[i * 2 + 2], y1 = p[i * 2 + 3];
    const t = 0.5;
    const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
    const d = Math.hypot(mx - cx, my - cy);
    if (d < bestD) {
      bestD = d;
      let ang = Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI;
      if (ang > 90) ang -= 180;
      if (ang < -90) ang += 180;
      best = { x: mx, y: my, a: ang };
    }
    acc += seg[i];
  }
  return best;
}

function centroid(pts) {
  let x = 0, y = 0, n = 0;
  for (let i = 0; i < pts.length; i += 2) { x += pts[i]; y += pts[i + 1]; n++; }
  return { x: x / Math.max(1, n), y: y / Math.max(1, n) };
}

/* 기본 레이어(도로·녹지·물·건물·철도) — 거점·높이마다 한 번만 만들어 캐시 */
const layerCache = new Map();
function baseLayers(v, H) {
  const key = v.id + '|' + H;
  if (layerCache.has(key)) return layerCache.get(key);
  const pr = projection(v, H);
  const geo = (typeof GEO !== 'undefined' && GEO.venues[v.id]) ? GEO.venues[v.id] : null;
  const names = (typeof GEO !== 'undefined' && GEO.names) || [];
  /* core 를 실제 건물 위치로 보정한 거점은 OSM 밑그림도 같은 미터만큼 같이 옮깁니다.
     (GEO 는 예전 core 기준으로 투영된 값이라 그대로 두면 도로·공원이 핀과 어긋납니다) */
  const gs = v.geoShift || { dx: 0, dy: 0 };
  const gx = (x) => x - gs.dx;
  const gy = (y) => y - gs.dy;
  const cx = MAPW / 2, cy = H / 2;
  const out = [];
  const labels = [];
  const areaLabels = [];

  out.push(`<rect x="-1200" y="-900" width="${MAPW + 2400}" height="${H + 1800}" fill="#F1F3F4"/>`);

  if (geo) {
    const px = (arr) => {
      let s = '';
      for (let i = 0; i < arr.length; i += 2) {
        const q = pr.xyM({ x: gx(arr[i]), y: gy(arr[i + 1]) });
        s += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      return s + 'Z';
    };

    /* 공원·녹지 */
    geo.g.forEach((g) => {
      const kind = g[0] || 'grass';
      const [fill, stroke] = GREEN_FILL[kind] || GREEN_FILL.grass;
      out.push(`<path d="${px(g[3])}" fill="${fill}" stroke="${stroke}" stroke-width=".7"/>`);
      const nm = names[g[1]];
      if (nm && nm.length >= 3 && g[2] > 24000) {
        const c = centroid(g[3]);
        areaLabels.push({ t: nm, ...pr.xyM({ x: gx(c.x), y: gy(c.y) }), s: 'park', a: g[2] });
      }
    });

    /* 물 */
    geo.w.forEach((w) => {
      out.push(`<path d="${px(w[2])}" fill="#C6E1F2" stroke="#A9CFE8" stroke-width=".8"/>`);
      const nm = names[w[0]];
      if (nm && w[1] > 3000) {
        const c = centroid(w[2]);
        areaLabels.push({ t: nm, ...pr.xyM({ x: gx(c.x), y: gy(c.y) }), s: 'water', a: w[1] });
      }
    });

    /* 하천 (선) */
    geo.s.forEach((s) => {
      const p = s[1];
      let d = '';
      for (let i = 0; i < p.length; i += 2) {
        const q = pr.xyM({ x: gx(p[i]), y: gy(p[i + 1]) });
        d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      out.push(`<path d="${d}" fill="none" stroke="#AFD2EA" stroke-width="3.2" stroke-linecap="round" opacity=".85"/>`);
      const nm = names[s[0]];
      if (nm && p.length > 12) {
        const mid = pr.xyM({ x: gx(p[Math.floor(p.length / 4) * 2]), y: gy(p[Math.floor(p.length / 4) * 2 + 1]) });
        areaLabels.push({ t: nm, x: mid.x, y: mid.y, s: 'stream', a: 0 });
      }
    });

    /* 철도 (지하철) */
    geo.m.forEach((r) => {
      const p = r[0];
      let d = '';
      for (let i = 0; i < p.length; i += 2) {
        const q = pr.xyM({ x: gx(p[i]), y: gy(p[i + 1]) });
        d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
      }
      out.push(`<path d="${d}" fill="none" stroke="#B9C2CC" stroke-width="1.6" stroke-dasharray="7 4" opacity=".8"/>`);
    });

    /* 건물 */
    geo.b.forEach((b) => {
      out.push(`<path d="${px(b)}" fill="#E4E8EC" stroke="#D6DCE2" stroke-width=".5"/>`);
    });

    /* 도로: 등급 낮은 것부터 그려 간선이 위로 오게 */
    ROAD_ORDER.forEach((cls) => {
      const st = ROAD_STYLE[cls];
      geo.r.forEach((r) => {
        if (r[0] !== cls) return;
        const p = r[2];
        let d = '';
        const pp = [];
        let minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9;
        for (let i = 0; i < p.length; i += 2) {
          const q = pr.xyM({ x: gx(p[i]), y: gy(p[i + 1]) });
          d += (i ? 'L' : 'M') + q.x.toFixed(1) + ' ' + q.y.toFixed(1);
          pp.push(q.x, q.y);
          minx = Math.min(minx, q.x); maxx = Math.max(maxx, q.x);
          miny = Math.min(miny, q.y); maxy = Math.max(maxy, q.y);
        }
        if (maxx < -260 || minx > MAPW + 260 || maxy < -260 || miny > H + 260) return;
        if (st.cas) {
          out.push(`<path d="${d}" fill="none" stroke="${st.cas}" stroke-width="${(st.w + 1.7).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`);
        }
        out.push(`<path d="${d}" fill="none" stroke="${st.c}" stroke-width="${st.w}" stroke-linecap="round" stroke-linejoin="round"${st.dash ? ` stroke-dasharray="${st.dash}"` : ''}/>`);
        const nm = names[r[1]];
        if (nm && cls <= 6 && p.length >= 4) {
          const spot = roadLabelSpot(pp, cx, cy);
          if (spot) labels.push({ t: nm, x: spot.x, y: spot.y, a: spot.a, cls, len: pp.length });
        }
      });
    });
  }

  const res = { html: out.join(''), labels, areaLabels, pr };
  layerCache.set(key, res);
  return res;
}

/* =========================================================================
   v6.1 · 지도 라벨 배치 엔진 + 추천 동선 강조
   -------------------------------------------------------------------------
   · 라벨 크기는 모두 '화면 px'로 설계하고 1/z 로 나눠 월드 좌표에 그립니다.
     (확대해도 글자·핀은 화면에서 같은 크기)
   · 배치는 중요도 순서(3 목적지 → 2 추천 주차장 → 1 추천 입구 → 보조 핀)로
     하고, 이미 놓인 라벨·본체·오버레이와 겹치면 12방향 × 8거리로 밀어낸 뒤
     실제 좌표까지 얇은 지시선을 붙입니다. → 기본 화면에서 핀 글자가 서로
     가리지 않습니다.
   · 추천 동선만 굵은 발광 화살표 + 번호 배지(1·2·3)로 띄우고, 나머지
     주차장·입구·우회 핀은 작고 톤다운된 칩으로 낮춥니다.
   ========================================================================= */

/* 창이 세계보다 클 때는 가운데 고정, 작을 때는 세계 밖으로 나가지 않게 */
function clampCenter(v, size, world) {
  if (size >= world) return world / 2;
  return clampN(v, size / 2, world - size / 2);
}

/* 라벨 폭 계산용 한글/영문 혼합 폭 (화면 px) */
function textPx(text, size) { return labelW(text, size); }

/* 추천 동선 기본 뷰 — 입구 → 추천 주차장 → 목적지가 화면 가운데 크게 */
function mapDefaultView(v, H, aspect) {
  const H0 = H || 430;
  const A0 = aspect || (MAPW / H0);
  const baseW = Math.max(MAPW, H0 * A0);
  const baseH = baseW / A0;
  const pr = projection(v, H0);
  const route = v.route || {};
  const g = (v.pins || []).find((p) => p.id === route.from);
  const l = (v.pins || []).find((p) => p.id === route.to);
  const pts = [{ x: MAPW / 2, y: H0 / 2 }];
  if (g) pts.push(pr.xy(g.lat, g.lng));
  if (l) pts.push(pr.xy(l.lat, l.lng));
  const xs = pts.map((q) => q.x), ys = pts.map((q) => q.y);
  const minx = Math.min.apply(null, xs), maxx = Math.max.apply(null, xs);
  const miny = Math.min.apply(null, ys), maxy = Math.max.apply(null, ys);
  const spanW = Math.max(56, maxx - minx), spanH = Math.max(56, maxy - miny);
  /* 라벨이 들어갈 여유(화면 px)를 빼고 배율 결정 */
  const zw = (baseW - 250) / spanW;
  const zh = (baseH - 250) / spanH;
  const z = clampN(Math.min(zw, zh), 1.25, 2.5);
  const vw = baseW / z, vh = baseH / z;
  const cx = clampCenter((minx + maxx) / 2, vw, MAPW);
  const cy = clampCenter((miny + maxy) / 2, vh, H0);
  return { z, cx, cy };
}

/* 우회 필터 기본 뷰 — 우회 주차장들이 한눈에 들어오게 */
function mapAltView(v, H, aspect) {
  const H0 = H || 430;
  const A0 = aspect || (MAPW / H0);
  const baseW = Math.max(MAPW, H0 * A0);
  const baseH = baseW / A0;
  const pr = projection(v, H0);
  const pts = (v.alts || [])
    .map((a) => metersFrom(v.core, a.lat, a.lng))
    .filter((m) => Math.hypot(m.x, m.y) <= 1300)
    .map((m) => pr.xyM(m));
  if (!pts.length) return null;
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  const minx = Math.min.apply(null, xs), maxx = Math.max.apply(null, xs);
  const miny = Math.min.apply(null, ys), maxy = Math.max.apply(null, ys);
  const spanW = Math.max(70, maxx - minx), spanH = Math.max(70, maxy - miny);
  const zw = (baseW - 230) / spanW;
  const zh = (baseH - 230) / spanH;
  const z = clampN(Math.min(zw, zh), 1, 2.2);
  const vw = baseW / z, vh = baseH / z;
  return {
    z,
    cx: clampCenter((minx + maxx) / 2, vw, MAPW),
    cy: clampCenter((miny + maxy) / 2, vh, H0)
  };
}

/* v6.6.39 — 핀 중심 뷰(우회 모달 '지도에서 보기'): 그 입구·주차장을 상단 컨트롤과 하단 핀 카드 사이
   가운데에 두고, 기본 뷰보다 한 단계 당겨 보여 줍니다. safe={top,bottom,Hpx} 는 화면 px 기준.
   반환값은 mapDefaultView 와 같은 {z, cx, cy} — state.zoom/mx/my 에 그대로 들어갑니다. */
function mapPinView(v, pinId, H, aspect, safe) {
  if (!pinId) return null;
  const H0 = H || 430;
  const A0 = aspect || (MAPW / H0);
  const baseW = Math.max(MAPW, H0 * A0);
  const baseH = baseW / A0;
  const pr = projection(v, H0);
  let lat = null, lng = null;
  const p = (v.pins || []).find((x) => x.id === pinId);
  if (p) { lat = p.lat; lng = p.lng; }
  else if (String(pinId).indexOf('alt') === 0) {
    const a = (v.alts || [])[Number(String(pinId).slice(3))];
    if (a) { lat = a.lat; lng = a.lng; }
  }
  if (lat == null || lng == null) return null;
  const q = pr.xy(lat, lng);
  const dv = mapDefaultView(v, H0, aspect);
  const s = safe || {};
  const Hpx = Number(s.Hpx) > 40 ? Number(s.Hpx) : H0;
  const topF = clampN((Number(s.top) || 0) / Hpx, 0, 0.5);
  const botF = clampN((Number(s.bottom) || 0) / Hpx, 0, 0.6);
  const target = clampN(topF + Math.max(0.12, 1 - topF - botF) / 2, 0.16, 0.62);  /* 핀을 둘 화면 높이 비율 */
  /* 기본 뷰보다 한 단계 당기되, 조금만 더 당기면 핀을 목표 자리(가운데)에 올 수 있으면 그만큼만 더 당깁니다(최대 3배).
     가장자리 핀은 중심 맞춤 한계(clampCenter)까지 붙여 보여 줍니다. */
  let z = clampN(dv.z * 1.45, 1.6, 2.8);
  const vhMax = Math.min(q.y / target, (H0 - q.y) / (1 - target));
  const vwMax = 2 * Math.min(q.x, MAPW - q.x);
  const zNeed = Math.max(baseH / Math.max(40, vhMax), baseW / Math.max(40, vwMax));
  if (zNeed <= 3.0) z = Math.max(z, zNeed);
  const vw = baseW / z, vh = baseH / z;
  return {
    z,
    cx: clampCenter(q.x, vw, MAPW),
    cy: clampCenter(q.y + vh * (0.5 - target), vh, H0)
  };
}

/* STEP 3 문구를 배지에 넣을 짧은 형태로: '도보 5분 (약 400m)' → '도보 5분' */
function walkBadgeText(v) {
  const s = (((v.steps || [])[2] || {}).s) || '';
  const m = String(s).match(/도보\s*\d+\s*분/);
  if (m) return m[0].replace(/\s+/g, ' ');
  return String(s).split('(')[0].trim().slice(0, 10) || '도보';
}

/**
 * opts: H, active, filter, walkTo, onlyGate, onlyAlt, mini,
 *       z(확대배율), cx, cy(중심), aspect(화면 가로/세로)
 */
function mapSVG(v, opts) {
  const o = Object.assign({
    H: 300, active: null, filter: 'all', walkTo: null, mini: false,
    onlyGate: null, onlyAlt: null, z: 1, cx: null, cy: null, aspect: null
  }, opts || {});
  const H = o.H;
  const z = o.z || 1;
  let inv = 1 / z;                          /* 1 화면px = inv 월드단위 */
  const base = baseLayers(v, H);
  const pr = base.pr;
  const core = v.core;
  const cpt = { x: MAPW / 2, y: H / 2 };
  const uid = 'm' + Math.random().toString(36).slice(2, 7);
  const out = [];

  /* 확대 창 (viewBox) — 화면 비율에 맞춰 잘리지 않게 */
  const A0 = o.aspect || (MAPW / H);
  const baseW = Math.max(MAPW, H * A0);
  const baseH = baseW / A0;
  const vw = baseW / z, vh = baseH / z;
  const ccx = clampCenter(o.cx == null ? MAPW / 2 : o.cx, vw, MAPW);
  const ccy = clampCenter(o.cy == null ? H / 2 : o.cy, vh, H);
  const vx = ccx - vw / 2, vy = ccy - vh / 2;
  /* 화면 px → 월드 단위: SVG가 화면 폭에 맞춰 늘어나므로 실제 화면 폭으로 나눕니다 */
  if (o.wpx) inv = vw / o.wpx;
  const inFrame = (x, y, m) => x > vx - (m || 0) && x < vx + vw + (m || 0)
    && y > vy - (m || 0) && y < vy + vh + (m || 0);

  out.push(`<defs>
    <filter id="sh-${uid}" x="-70%" y="-70%" width="240%" height="240%">
      <feDropShadow dx="0" dy="${1.6 * inv}" stdDeviation="${1.8 * inv}" flood-color="#0D1B2A" flood-opacity=".22"/>
    </filter>
    <filter id="gl-${uid}" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="${3.2 * inv}" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <marker id="ar-${uid}" viewBox="0 0 10 10" refX="7.2" refY="5" markerWidth="2.9" markerHeight="2.9"
      orient="auto-start-reverse" markerUnits="strokeWidth">
      <path d="M0 0.8 L10 5 L0 9.2 Z" fill="#079B8E"/>
    </marker>
    <marker id="aw-${uid}" viewBox="0 0 10 10" refX="7.4" refY="5" markerWidth="2.6" markerHeight="2.6"
      orient="auto-start-reverse" markerUnits="strokeWidth">
      <path d="M0 0.8 L10 5 L0 9.2 Z" fill="#2F6BFF"/>
    </marker>
    <clipPath id="cp-${uid}"><rect x="-1200" y="-900" width="${MAPW + 2400}" height="${H + 1800}"/></clipPath>
  </defs>`);

  /* 1. 바탕 + 실제 지도 형상 */
  out.push(`<g clip-path="url(#cp-${uid})">${base.html}</g>`);

  /* ------------------------------------------------ 라벨 배치 공간 관리 */
  const occ = [];                       /* 점유 사각형(월드) {l,t,r,b} */
  const PAD = 3 * inv;
  const free = (r) => !occ.some((q) => !(r.r + PAD <= q.l || r.l - PAD >= q.r || r.b + PAD <= q.t || r.t - PAD >= q.b));
  const inside = (r) => r.l >= vx + 3 * inv && r.t >= vy + 3 * inv
    && r.r <= vx + vw - 3 * inv && r.b <= vy + vh - 3 * inv;
  const mark = (r) => occ.push(r);

  /* 화면에 떠 있는 HTML 오버레이(상단 칩·동선 배너·핀 카드·확대 버튼·배율·범례)가 덮는 자리는 비워 둡니다 */
  if (!o.mini) {
    if (o.safeTop != null) {
      mark({ l: vx, t: vy, r: vx + vw, b: vy + (o.safeTop + 4) * inv });                  /* 상단 컨트롤 오버레이 */
      mark({ l: vx, t: vy + (o.safeTop + 4) * inv, r: vx + 34 * inv, b: vy + (o.safeTop + 42) * inv }); /* 북쪽 화살표 */
      /* '지도 밖' 칩 자리(최대 폭) — 핀 수는 뒤에서 세지만 추천 배지가 이 자리를 먼저 차지하지 않게 미리 비워 둡니다 */
      mark({ l: vx, t: vy + (o.safeTop + 44) * inv, r: vx + 172 * inv, b: vy + (o.safeTop + 70) * inv });
    }
    if (o.safeBottom != null) {
      mark({ l: vx, t: vy + vh - (o.safeBottom + 50) * inv, r: vx + vw, b: vy + vh });     /* 핀 카드 + 범례 */
    } else {
      mark({ l: vx, t: vy + vh - 28 * inv, r: vx + vw, b: vy + vh });                      /* legendBar */
    }
    /* 확대 버튼·배율 — 오른쪽 가운데 */
    mark({ l: vx + vw - 66 * inv, t: vy + vh / 2 - 98 * inv, r: vx + vw, b: vy + vh / 2 + 64 * inv });
  }

  /* 선호 방향을 먼저, 나머지는 가까운 각도 순으로 */
  const ring = (pref) => {
    const list = [];
    const add = (a) => { const n = ((a % 360) + 540) % 360 - 180; if (!list.includes(n)) list.push(n); };
    (pref && pref.length ? pref : [-90]).forEach((d) => [0, -45, 45, -90, 90, -135, 135, 180].forEach((k) => add(d + k)));
    [-90, 0, 90, 180, -45, 45, 135, -135].forEach(add);
    return list;
  };

  /* 겹치지 않는 자리를 찾아 라벨 상자를 놓습니다 (거리·방향 탐색) */
  const place = (ax, ay, wPx, hPx, pref) => {
    const w = wPx * inv, h = hPx * inv;
    for (const gapPx of [8, 14, 22, 32, 44, 58, 76, 96, 120]) {
      const dirs = ring(pref);
      for (let i = 0; i < dirs.length; i++) {
        const a = dirs[i] * Math.PI / 180;
        const dPx = gapPx + (wPx / 2) * Math.abs(Math.cos(a)) + (hPx / 2) * Math.abs(Math.sin(a));
        const rx = ax + Math.cos(a) * dPx * inv;
        const ry = ay + Math.sin(a) * dPx * inv;
        const r = { l: rx - w / 2, t: ry - h / 2, r: rx + w / 2, b: ry + h / 2 };
        if (inside(r) && free(r)) return { x: rx, y: ry, w, h, r };
      }
    }
    return null;
  };

  const leaderLine = (ax, ay, r, ink) => {
    const px2 = clampN(ax, r.l, r.r), py2 = clampN(ay, r.t, r.b);
    if (Math.hypot(px2 - ax, py2 - ay) < 5 * inv) return '';
    return `<line x1="${ax.toFixed(1)}" y1="${ay.toFixed(1)}" x2="${px2.toFixed(1)}" y2="${py2.toFixed(1)}"
      stroke="${ink || '#0D1B2A'}" stroke-width="${1.2 * inv}" opacity=".3" stroke-linecap="round"/>`;
  };

  /* 2. 길 이름 (길 방향으로 눕혀서) — 핀 라벨이 들어갈 자리는 미리 비켜 둡니다 */
  const placed = [];
  const roadFits = (x,y,w,h) => {
    const r = { l: x - w / 2 - 2, r: x + w / 2 + 2, t: y - h - 4, b: y + 4 };
    return !placed.some((p) => !(r.r < p.l || r.l > p.r || r.b < p.t || r.t > p.b));
  };

  /* ---------------------------------------------- 추천 동선·핀 데이터 준비 */
  const route = v.route || {};
  const showRoute = o.filter !== 'alt';
  const recGate = (v.pins || []).find((p) => p.id === route.from) || null;
  const recLot = (v.pins || []).find((p) => p.id === route.to) || null;
  const isRec = (p) => showRoute && (p === recGate || p === recLot);

  /* -------------------------------- 추천 라벨을 먼저 놓아 최적 자리를 차지 */
  const recPills = [];                 /* {n, pin, label, sub, anchor, box, fill} */
  const addPill = (n, pin, label, sub, ax, ay, pref, fill, aria) => {
    const d = { s1: 11.4, s2: 7.6 };
    const wPx = 14 + 18 + Math.max(textPx(label, d.s1), sub ? textPx(sub, d.s2) : 0);
    const hPx = (sub ? d.s1 + d.s2 + 1.8 : d.s1) + 9.2;
    const g = place(ax, ay, wPx, hPx, pref);
    if (!g) return;
    mark(g.r);
    recPills.push({ n, pin, label, sub, anchor: { x: ax, y: ay }, box: g, fill, aria, d });
  };

  /* 3. 거점 본체 (도착지) — 라벨 배치 전에 자리를 잡아 둠 */
  const cw = core.w, chh = core.h;
  mark({ l: cpt.x - cw / 2 - 3 * inv, t: cpt.y - chh / 2 - 3 * inv,
    r: cpt.x + cw / 2 + 3 * inv, b: cpt.y + chh / 2 + 3 * inv });

  /* 진입 동선이 지나는 자리는 비워 둡니다 — 1·2 배지가 동선을 가리지 않게 */
  if (showRoute && recGate && recLot) {
    const gq = pr.xy(recGate.lat, recGate.lng), lq = pr.xy(recLot.lat, recLot.lng);
    for (let t = 0.15; t <= 0.86; t += 0.14) {
      const mx2 = gq.x + (lq.x - gq.x) * t, my2 = gq.y + (lq.y - gq.y) * t;
      mark({ l: mx2 - 11 * inv, t: my2 - 11 * inv, r: mx2 + 11 * inv, b: my2 + 11 * inv });
    }
  }

  if (showRoute && recLot && !o.mini) {
    /* 3 목적지 — 거점 본체 위 */
    addPill('3', '', core.label, walkBadgeText(v), cpt.x, cpt.y - core.h / 2, [-90, 180, 0, 90], '#0D1B2A',
      `${core.label} 도착 지점`);
  }
  if (showRoute && recLot) {
    /* 2 추천 주차장 */
    const q = pr.xy(recLot.lat, recLot.lng);
    const ang = Math.atan2(q.y - cpt.y, q.x - cpt.x) * 180 / Math.PI;
    addPill('2', recLot.id, recLot.label, '추천 주차', q.x, q.y, [ang, ang - 45, ang + 45, -90],
      '#079B8E', `${recLot.name} 추천 주차장`);
  }
  if (showRoute && recGate) {
    /* 1 진입 입구 */
    const q = pr.xy(recGate.lat, recGate.lng);
    const ang = Math.atan2(q.y - cpt.y, q.x - cpt.x) * 180 / Math.PI;
    addPill('1', recGate.id, recGate.label, '진입 입구', q.x, q.y, [ang, ang - 45, ang + 45, -90],
      '#1B4A6B', `${recGate.name} 진입 입구`);
  }

  /* 3. 거점 본체 (도착지) */
  out.push(`<rect x="${(cpt.x - cw / 2).toFixed(1)}" y="${(cpt.y - chh / 2).toFixed(1)}" width="${cw}" height="${chh}"
    rx="${8 * inv}" fill="#0DA79A" opacity=".16" stroke="#0B8C82" stroke-width="${1.8 * inv}" stroke-dasharray="${5 * inv} ${3 * inv}"/>`);
  /* 목적지 배지를 놓았으면 본체 안 글자는 생략(이름은 배지가 말합니다) */
  const hasDestPill = recPills.some((p) => p.n === '3');
  if (!hasDestPill) {
    out.push(`<text x="${cpt.x.toFixed(1)}" y="${(cpt.y + 3.4 * inv).toFixed(1)}" text-anchor="middle"
      font-size="${9.6 * inv}" font-weight="700" fill="#0B8C82" stroke="#EAF3F1" stroke-width="${3 * inv}"
      paint-order="stroke" style="letter-spacing:-.02em">${esc(core.label)}</text>`);
  }

  /* 4. 진입 동선 (입구 → 추천 주차장): 굵은 발광 화살표 실선 */
  if (showRoute && recGate && recLot) {
    const s = pr.xy(recGate.lat, recGate.lng), e = pr.xy(recLot.lat, recLot.lng);
    const len = Math.hypot(e.x - s.x, e.y - s.y) || 1;
    const nx = -(e.y - s.y) / len, ny = (e.x - s.x) / len;
    const off = 7 * inv;                       /* 핀 점과 겹치지 않게 살짝 비껴 */
    const p0 = { x: s.x + nx * off, y: s.y + ny * off };
    const p1 = { x: e.x + nx * off, y: e.y + ny * off };
    const d = `M${p0.x.toFixed(1)} ${p0.y.toFixed(1)} L${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
    out.push(`<path d="${d}" fill="none" stroke="#FFFFFF" stroke-width="${(12 * inv).toFixed(2)}" stroke-linecap="round" opacity=".96"/>`);
    out.push(`<g filter="url(#gl-${uid})"><path d="${d}" fill="none" stroke="#079B8E" stroke-width="${(6.4 * inv).toFixed(2)}"
      stroke-linecap="round" opacity=".55"/></g>`);
    out.push(`<path d="${d}" fill="none" stroke="#079B8E" stroke-width="${(4.6 * inv).toFixed(2)}" stroke-linecap="round"
      marker-end="url(#ar-${uid})"/>`);
    /* 진행 방향 셰브론 */
    const dx = (p1.x - p0.x) / len, dy = (p1.y - p0.y) / len;
    [0.28, 0.52, 0.76].forEach((t) => {
      const mx2 = p0.x + (p1.x - p0.x) * t, my2 = p0.y + (p1.y - p0.y) * t;
      const cs = 3.6 * inv;
      out.push(`<path d="M${(mx2 - dx * cs - dy * cs).toFixed(1)} ${(my2 - dy * cs + dx * cs).toFixed(1)}
        L${mx2.toFixed(1)} ${my2.toFixed(1)}
        L${(mx2 - dx * cs + dy * cs).toFixed(1)} ${(my2 - dy * cs - dx * cs).toFixed(1)}"
        fill="none" stroke="#FFFFFF" stroke-width="${(2.4 * inv).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round"/>`);
    });
  }

  /* 5. 주차장 → 거점 도보 동선 */
  const walkFrom = o.walkTo || (showRoute ? recLot : null);
  if (walkFrom) {
    const s = pr.xy(walkFrom.lat, walkFrom.lng);
    const dist = Math.hypot(s.x - cpt.x, s.y - cpt.y);
    if (dist > 22 * inv) {
      out.push(`<path d="M${s.x.toFixed(1)} ${s.y.toFixed(1)} L${cpt.x.toFixed(1)} ${cpt.y.toFixed(1)}"
        fill="none" stroke="#2F6BFF" stroke-width="${(3.4 * inv).toFixed(2)}" stroke-dasharray="${(1.8 * inv).toFixed(2)} ${(6 * inv).toFixed(2)}"
        stroke-linecap="round" opacity=".9" marker-end="url(#aw-${uid})"/>`);
    }
  }

  /* --------------------------------------------- 길 이름·지명 (핀 자리 비켜) */
  if (!o.mini) {
    const roadLabels = base.labels
      .map((l) => ({ ...l, d: Math.hypot(l.x - ccx, l.y - ccy) }))
      .filter((l) => inFrame(l.x, l.y, 10))
      .sort((a, b) => a.cls - b.cls);
    let cnt = 0;
    const used = new Set();
    for (const l of roadLabels) {
      if (cnt >= 14) break;
      if (used.has(l.t)) continue;
      const w = textPx(l.t, 7.4) + 6;
      if (!roadFits(l.x, l.y, w, 9)) continue;
      if (occ.some((q) => !(l.x + w / 2 < q.l || l.x - w / 2 > q.r || l.y + 3 < q.t || l.y - 9 > q.b))) continue;
      used.add(l.t);
      placed.push({ l: l.x - w / 2, r: l.x + w / 2, t: l.y - 9, b: l.y + 3 });
      out.push(`<text x="${l.x.toFixed(1)}" y="${l.y.toFixed(1)}" font-size="${(7.4 * inv).toFixed(2)}" font-weight="600"
        fill="#6C7A87" stroke="#F1F3F4" stroke-width="${(2.4 * inv).toFixed(2)}" paint-order="stroke" stroke-linejoin="round"
        text-anchor="middle" transform="rotate(${l.a.toFixed(1)} ${l.x.toFixed(1)} ${l.y.toFixed(1)})"
        style="letter-spacing:-.01em">${esc(l.t)}</text>`);
      cnt++;
    }
    base.areaLabels.filter((a) => inFrame(a.x, a.y, 0)).sort((a, b) => b.a - a.a).slice(0, 6).forEach((a) => {
      const isWater = a.s === 'water' || a.s === 'stream';
      const size = a.a > 200000 ? 9.2 : 8;
      if (!roadFits(a.x, a.y, textPx(a.t, size) + 6, size)) return;
      if (occ.some((q) => !(a.x + 20 < q.l || a.x - 20 > q.r || a.y + 3 < q.t || a.y - 9 > q.b))) return;
      placed.push({ l: a.x - 20, r: a.x + 20, t: a.y - 9, b: a.y + 3 });
      out.push(`<text x="${a.x.toFixed(1)}" y="${a.y.toFixed(1)}" font-size="${(size * inv).toFixed(2)}" font-weight="600"
        fill="${isWater ? '#5E93B8' : '#5D8B52'}" stroke="${isWater ? '#C6E1F2' : '#D3E8C8'}"
        stroke-width="${(2.6 * inv).toFixed(2)}" paint-order="stroke" stroke-linejoin="round" text-anchor="middle"
        style="letter-spacing:.02em">${esc(a.t)}</text>`);
    });
  }

  /* ---------------------------------------------- 6. 보조 핀 (작은 칩) */
  const showLots = o.filter === 'all' || o.filter === 'lot';
  const showGates = o.filter === 'all' || o.filter === 'gate';
  const keepPin = (p) => {
    if (isRec(p)) return false;                                   /* 추천 핀은 배지로 따로 */
    if (p.kind === 'lot') return showLots || o.filter === 'lot';
    return showGates;
  };
  const lots = (v.pins || []).filter((p) => p.kind === 'lot' && keepPin(p));
  const gates = (v.pins || []).filter((p) => p.kind === 'gate' && keepPin(p));
  const alts = (o.filter === 'all' || o.filter === 'alt')
    ? (v.alts || []).map((a, i) => ({ ...a, i, xy: pr.xy(a.lat, a.lng) }))
      .filter((a) => o.onlyAlt == null || a.i === o.onlyAlt)
      .filter((a) => {
        const m = metersFrom(core, a.lat, a.lng);
        if (Math.hypot(m.x, m.y) > 1300) return false;
        return !(v.pins || []).some((p) => {
          if (p.kind !== 'lot') return false;
          const q2 = metersFrom(core, p.lat, p.lng);
          return Math.hypot(q2.x - m.x, q2.y - m.y) < 80;
        });
      })
    : [];

  const offPins = [];
  const chipOut = [];
  const CH_S = 8.4;

  /* 프레임 밖으로 나갈 핀 수를 먼저 세어 '지도 밖' 칩 자리를 비워 둡니다 */
  const offChipLabel = (n) => `지도 밖 ${n}곳 · 축소해서 보기`;
  const offChipBox = (n) => {
    const wPx = textPx(offChipLabel(n), 8.2) + 26, hPx = 21;
    return { wPx, hPx };
  };
  /* '지도 밖' 칩 자리 — 오버레이 지도에서는 상단 컨트롤 바로 아래, 일반 지도에서는 하단 왼쪽 */
  const offChipPos = (b) => (o.safeTop != null
    ? { x: vx + (9 + b.wPx / 2) * inv, y: vy + (o.safeTop + 46 + b.hPx / 2) * inv }
    : { x: vx + (9 + b.wPx / 2) * inv, y: vy + vh - (28 + 7 + b.hPx / 2) * inv });
  const outside = (q) => !inFrame(q.x, q.y, 2 * inv);
  const preOff = lots.filter((p) => outside(pr.xy(p.lat, p.lng))).length
    + gates.filter((p) => outside(pr.xy(p.lat, p.lng))).length
    + alts.filter((a) => outside(a.xy)).length;
  if (preOff && !o.mini) {
    const b = offChipBox(preOff);
    const q0 = offChipPos(b);
    const cx2 = q0.x, cy2 = q0.y;
    mark({ l: cx2 - b.wPx * inv / 2 - 2 * inv, t: cy2 - b.hPx * inv / 2 - 2 * inv,
      r: cx2 + b.wPx * inv / 2 + 2 * inv, b: cy2 + b.hPx * inv / 2 + 2 * inv });
  }

  const drawChip = (q, label, opt) => {
    const wPx = 10 + 5.2 + 3.4 + textPx(label, CH_S);
    const hPx = CH_S + 5.4;
    const g = place(q.x, q.y, wPx, hPx, opt.pref);
    if (!g) { chipOut.push(`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${2.8 * inv}" fill="${opt.dot}" stroke="#fff" stroke-width="${1.2 * inv}"/>`); return; }
    mark(g.r);
    const x0 = g.x - g.w / 2, y0 = g.y - g.h / 2;
    const s = CH_S * inv;
    chipOut.push(`${leaderLine(q.x, q.y, g.r, '#0D1B2A')}
      <circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${2.8 * inv}" fill="${opt.dot}" stroke="#FFFFFF" stroke-width="${1.2 * inv}"/>
      <g class="mp mpS ${o.active === opt.pin ? 'on' : ''}" data-pin="${esc(opt.pin)}" tabindex="0" role="button" aria-label="${esc(opt.aria)}">
        <rect x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${g.w.toFixed(1)}" height="${g.h.toFixed(1)}" rx="${(g.h / 2).toFixed(1)}"
          fill="#FFFFFF" fill-opacity=".96" stroke="${opt.stroke}" stroke-width="${1.2 * inv}" class="bb"/>
        <circle cx="${(x0 + 5 * inv + 2.6 * inv).toFixed(1)}" cy="${g.y.toFixed(1)}" r="${2.6 * inv}" fill="${opt.dot}"/>
        <text x="${(x0 + 10.2 * inv).toFixed(1)}" y="${(g.y + s * 0.36).toFixed(1)}" font-size="${s.toFixed(2)}"
          font-weight="700" fill="#33424F">${esc(label)}</text>
      </g>`);
  };

  /* 가까운 핀부터(중심 쪽이 우선권) */
  const distTo = (p) => Math.hypot(pr.xy(p.lat, p.lng).x - ccx, pr.xy(p.lat, p.lng).y - ccy);
  const orderedLots = lots.slice().sort((a, b) => distTo(a) - distTo(b));
  const orderedGates = gates.slice().sort((a, b) => distTo(a) - distTo(b));

  orderedGates.forEach((p) => {
    const q = pr.xy(p.lat, p.lng);
    if (!inFrame(q.x, q.y, 2 * inv)) { offPins.push(p); return; }
    const ang = Math.atan2(q.y - cpt.y, q.x - cpt.x) * 180 / Math.PI;
    drawChip(q, p.label, { dot: '#6B7A88', stroke: '#DCE3EA', pin: p.id, pref: [ang, -90], aria: p.name });
  });
  orderedLots.forEach((p) => {
    const q = pr.xy(p.lat, p.lng);
    if (!inFrame(q.x, q.y, 2 * inv)) { offPins.push(p); return; }
    const ink = p.blocked ? '#8B9AA8' : statusInk(p.pct);
    const ang = Math.atan2(q.y - cpt.y, q.x - cpt.x) * 180 / Math.PI;
    drawChip(q, p.label, { dot: ink, stroke: '#DCE3EA', pin: p.id, pref: [ang, -90], aria: `${p.name} ${p.cap ? '총 ' + p.cap + '대' : ''}` });
  });
  alts.forEach((a) => {
    if (!inFrame(a.xy.x, a.xy.y, 2 * inv)) { offPins.push(a); return; }
    drawChip(a.xy, '우회', { dot: '#2F6BFF', stroke: '#B9C9FF', pin: 'alt' + a.i, pref: [-90, 0], aria: `우회 주차장 ${a.name}` });
  });

  /* ------------------------------------- 7. 추천 배지 + 실제 좌표 점 그리기 */
  const recOut = [];
  recPills.forEach((p) => {
    const g = p.box;
    const x0 = g.x - g.w / 2, y0 = g.y - g.h / 2;
    const s1 = p.d.s1 * inv, s2 = p.d.s2 * inv;
    const badge = 14 * inv;
    const bx = x0 + 7 * inv + 7 * inv, by = g.y;
    const tx = (x0 + (7 + 14 + 2) * inv).toFixed(1);
    const l1y = p.sub ? (y0 + 4.6 * inv + s1 * 0.84) : (g.y + s1 * 0.35);
    const l2y = y0 + (4.6 + p.d.s1 + 1.8) * inv + s2 * 0.84;
    const isOn = o.active && o.active === p.pin;
    recOut.push(`${leaderLine(p.anchor.x, p.anchor.y, g.r, p.fill)}
      <g class="mp rec st${p.n}${isOn ? ' on' : ''}" ${p.pin ? `data-pin="${esc(p.pin)}" tabindex="0" role="button"` : 'aria-hidden="true"'} aria-label="${esc(p.aria)}">
        <rect x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${g.w.toFixed(1)}" height="${g.h.toFixed(1)}"
          rx="${(g.h / 2).toFixed(1)}" fill="${p.fill}" stroke="#FFFFFF" stroke-width="${2.2 * inv}"
          filter="url(#sh-${uid})" class="bb"/>
        <circle cx="${bx.toFixed(1)}" cy="${by.toFixed(1)}" r="${7 * inv}" fill="#FFFFFF"/>
        <text x="${bx.toFixed(1)}" y="${(by + 3.5 * inv).toFixed(1)}" text-anchor="middle"
          font-size="${9.3 * inv}" font-weight="800" fill="${p.fill}">${p.n}</text>
        <text x="${tx}" y="${l1y.toFixed(1)}" font-size="${s1.toFixed(2)}" font-weight="800" fill="#FFFFFF"
          style="letter-spacing:-.02em">${esc(p.label)}</text>
        ${p.sub ? `<text x="${tx}" y="${l2y.toFixed(1)}" font-size="${s2.toFixed(2)}" font-weight="700"
          fill="#FFFFFF" opacity=".8" style="letter-spacing:-.01em">${esc(p.sub)}</text>` : ''}
      </g>
      <circle cx="${p.anchor.x.toFixed(1)}" cy="${p.anchor.y.toFixed(1)}" r="${3.4 * inv}" fill="${p.fill}"
        stroke="#FFFFFF" stroke-width="${1.8 * inv}"/>`);
  });

  out.push(chipOut.join(''));
  out.push(recOut.join(''));

  /* 8. 지도 밖 핀 안내 칩 (프레임 밖으로 나간 보조 핀) */
  if (offPins.length && !o.mini) {
    const label = offChipLabel(offPins.length);
    const s = 8.2;
    const b = offChipBox(offPins.length);
    const wPx = b.wPx, hPx = b.hPx;
    const q1 = offChipPos(b);
    const cx2 = q1.x, cy2 = q1.y;
    const x0 = cx2 - wPx * inv / 2, y0 = cy2 - hPx * inv / 2;
    out.push(`<g class="mpOff" data-act="zoom" data-z="all" role="button" aria-label="지도 밖 주차장·입구 ${offPins.length}곳 보기">
      <rect x="${x0.toFixed(1)}" y="${y0.toFixed(1)}" width="${(wPx * inv).toFixed(1)}" height="${(hPx * inv).toFixed(1)}"
        rx="${(hPx * inv / 2).toFixed(1)}" fill="#FFFFFF" fill-opacity=".95" stroke="#B9C7D3" stroke-width="${1.2 * inv}" filter="url(#sh-${uid})"/>
      <path d="M${(x0 + 8 * inv).toFixed(1)} ${(cy2 - 2 * inv).toFixed(1)} l${(3.6 * inv).toFixed(1)} ${(3.4 * inv).toFixed(1)} l${(-3.6 * inv).toFixed(1)} ${(3.4 * inv).toFixed(1)}"
        fill="none" stroke="#41525F" stroke-width="${1.6 * inv}" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="${(x0 + 16 * inv).toFixed(1)}" y="${(cy2 + 3 * inv).toFixed(1)}" font-size="${(s * inv).toFixed(2)}"
        font-weight="700" fill="#33424F">${esc(label)}</text>
    </g>`);
  }

  /* 9. 북쪽 화살표 (좌상단) */
  if (!o.mini) {
    const nx2 = vx + 20 * inv, ny2 = vy + (o.safeTop != null ? o.safeTop + 22 : 22) * inv;
    out.push(`<g transform="translate(${nx2.toFixed(1)},${ny2.toFixed(1)})">
      <circle r="${10 * inv}" fill="#FFFFFF" opacity=".85"/>
      <path d="M0 ${-6.4 * inv} L${4 * inv} ${4 * inv} L0 ${1.8 * inv} L${-4 * inv} ${4 * inv} Z" fill="#5A6B7B"/>
      <text y="${9.4 * inv}" text-anchor="middle" font-size="${6.4 * inv}" font-weight="700" fill="#5A6B7B">N</text>
    </g>`);
  }

  return `<svg class="map" viewBox="${vx.toFixed(2)} ${vy.toFixed(2)} ${vw.toFixed(2)} ${vh.toFixed(2)}"
    data-mw="${MAPW}" data-mh="${H}" data-ww="${baseW.toFixed(2)}" data-wh="${baseH.toFixed(2)}"
    data-z="${z}" data-cx="${ccx.toFixed(2)}" data-cy="${ccy.toFixed(2)}"
    preserveAspectRatio="xMidYMid slice" role="group" aria-label="${esc(v.name)} 주차장 안내 지도">${out.join('')}</svg>`;
}
